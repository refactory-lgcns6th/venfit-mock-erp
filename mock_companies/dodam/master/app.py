"""도담푸드 기준정보 서비스: 사업장, 사번 권한, 품목, 거래처, 단가 이력, 구매 단계 설정."""
from pathlib import Path
from secrets import token_urlsafe

from dodam.common import COMPANY, MST, SEED_ENV, db_env, emp_no
from kit.auth import DUMMY_HASH, hash_secret, secret_tag, verify_secret
from kit.web import App, HttpError, Store, need, one, rows, save, scalars

store = Store(db_env("master"), Path(__file__).parent, "dodam-master.sqlite3", SEED_ENV)
app = App("dodam-master")
app.on_startup(store.init)


def _site(c, site: str):
    if not one(c.execute("SELECT 1 FROM site WHERE company_code=? AND site_code=?", (COMPANY, site))):
        raise HttpError(404, "사업장을 찾을 수 없습니다.")


def _allowed(c, site, emp, menu, action) -> bool:
    return bool(one(c.execute("SELECT 1 FROM site_permission JOIN employee USING(company_code, employee_id) "
                              "WHERE company_code=? AND site_code=? AND employee_id=? AND menu_code=? AND action_code=? AND locked=0",
                              (COMPANY, site, emp, menu, action))))


def _guard(req):
    emp, site = emp_no(req), req.params["site"]
    with store.read() as c:
        _site(c, site)
        if not _allowed(c, site, emp, MST, "read"):
            raise HttpError(403, f"권한이 없습니다: {site} / {MST} / read")


# ---- 기준정보 관리 (MST/manage 권한, 직원용 화면). 게이트웨이 허용 목록에 없어 Ven:Fit 은 못 부른다 ----
# 경로 이름: (테이블, 키 열, 값 열). 기준정보는 회사 공통이고, 권한은 요청 경로의 사업장에서 본다.
ADMIN = {
    "sites": ("site", ("site_code",), ("name",)),
    "employees": ("employee", ("employee_id",), ("name", "dept", "locked")),
    "permissions": ("site_permission", ("site_code", "employee_id", "menu_code", "action_code"), ()),
    "items": ("item", ("item_code",), ("name", "spec", "uom_code", "pack_uom_code", "pack_qty_milli")),
    "vendors": ("vendor", ("vendor_code",), ("name", "biz_no", "use_yn")),
    "prices": ("item_price_version", ("price_id",), ("item_code", "vendor_code", "currency", "unit_price_minor", "valid_from", "valid_to")),
    "policies": ("purchase_stage_policy", ("site_code", "policy_version"), ("advice_required", "inspection_required")),
}
HEAD_OFFICE = "HQ"  # bootstrap.sql 의 본사 사업장. 본사에서 기준정보 관리 권한이 있으면 모든 사업장의 권한·설정을 관리한다
INSERT_ONLY = {"policies"}  # 발주·입고가 설정 버전 번호로 규칙을 다시 읽으므로, 고치지 않고 새 버전을 만든다


def _admin(req) -> tuple:
    emp, site = emp_no(req), req.params["site"]
    entity = ADMIN.get(req.params["entity"])
    if not entity:
        raise HttpError(404, "경로 없음")
    with store.read() as c:
        _site(c, site)
        if not _allowed(c, site, emp, MST, "manage"):
            raise HttpError(403, f"권한이 없습니다: {site} / {MST} / manage")
    return entity


def _site_scope(req, target):
    """권한·구매단계설정·사업장처럼 사업장이 정해진 행은 그 사업장 관리자나 본사 관리자만 고친다(경로의 사업장과 다를 수 있음)."""
    emp = emp_no(req)
    with store.read() as c:
        if target and not (_allowed(c, target, emp, MST, "manage") or _allowed(c, HEAD_OFFICE, emp, MST, "manage")):
            raise HttpError(403, f"권한이 없습니다: {target} / {MST} / manage")


def _changes_login(c, emp, d) -> bool:
    if "password" in d:
        return True
    if "locked" not in d:
        return False
    if d["locked"] not in (0, 1):
        raise HttpError(400, "잠금 값은 0 또는 1이어야 합니다.")
    old = one(c.execute("SELECT locked FROM employee WHERE company_code=? AND employee_id=?", (COMPANY, emp)))
    return bool(d["locked"]) != bool(old and old["locked"])


@app.route("GET", "/sites/{site}/admin/{entity}")
def admin_list(req):
    table, keys, cols = _admin(req)
    fields = ", ".join(("company_code", *keys, *cols, "api_key_version")) if table == "employee" else "*"
    with store.read() as c:
        # 테이블·열 이름은 코드의 고정 목록, 값은 바인딩
        # nosemgrep: sqlalchemy-execute-raw-query, tainted-sql-string
        return rows(c.execute(f"SELECT {fields} FROM {table} WHERE company_code=? ORDER BY {', '.join(keys)}", (COMPANY,)))


@app.route("PUT", "/sites/{site}/admin/{entity}")
def admin_save(req):
    """등록과 수정을 같이 한다. 키가 같으면 보낸 값 열만 고친다(구매 단계 설정은 새 버전만)."""
    table, keys, cols = _admin(req)
    d = req.json
    _site_scope(req, d.get("site_code"))
    pk = {"company_code": COMPANY, **dict(zip(keys, need(d, *keys)))}
    values = {k: d[k] for k in cols if k in d}
    fields = ", ".join((*pk, *cols, "api_key_version")) if table == "employee" else "*"
    with store.write() as c:
        if table == "employee" and _changes_login(c, pk["employee_id"], d):
            if not _allowed(c, HEAD_OFFICE, emp_no(req), MST, "manage"):
                raise HttpError(403, f"권한이 없습니다: {HEAD_OFFICE} / {MST} / manage")
            if "password" in d:
                values["password_hash"] = hash_secret(d["password"])
        save(c, table, pk, values, insert_only=req.params["entity"] in INSERT_ONLY)
        # 테이블·열 이름은 코드의 고정 목록, 값은 바인딩
        # nosemgrep: sqlalchemy-execute-raw-query, tainted-sql-string
        return one(c.execute(f"SELECT {fields} FROM {table} WHERE {' AND '.join(f'{k}=?' for k in pk)}", list(pk.values())))


@app.route("DELETE", "/sites/{site}/admin/{entity}")
def admin_delete(req):
    """권한 회수만 지운다. 다른 기준정보는 지난 거래가 참조하므로 지우지 않는다."""
    table, keys, _ = _admin(req)
    if req.params["entity"] != "permissions":
        raise HttpError(405, "권한만 회수할 수 있습니다. 다른 기준정보는 지우지 않습니다.")
    vals = need(req.query, *keys)
    _site_scope(req, req.query.get("site_code"))
    with store.write() as c:
        c.execute(f"DELETE FROM {table} WHERE company_code=? AND {' AND '.join(f'{k}=?' for k in keys)}", (COMPANY, *vals))
    return dict(zip(keys, vals))


@app.route("GET", "/accounts")
def accounts(req):
    """직원용 사원 및 사업장 목록."""
    with store.read() as c:
        emps = rows(c.execute("SELECT employee_id, name, dept FROM employee WHERE company_code=? ORDER BY employee_id", (COMPANY,)))
        for e in emps:
            e["sites"] = [r["site_code"] for r in rows(c.execute(
                "SELECT DISTINCT site_code FROM site_permission WHERE company_code=? AND employee_id=? ORDER BY 1", (COMPANY, e["employee_id"])))]
        return {"sites": rows(c.execute("SELECT site_code, name FROM site WHERE company_code=? ORDER BY 1", (COMPANY,))), "employees": emps}


# ---- 내부 API ----
@app.route("POST", "/internal/auth/password")
def authenticate(req):
    d = req.json
    scalars(d, "emp_no")
    with store.read() as c:
        e = one(c.execute("SELECT employee_id AS emp_no, name, dept, locked, password_hash FROM employee "
                          "WHERE company_code=? AND employee_id=?", (COMPANY, d.get("emp_no"))))
    # 없는 사번·비밀번호 없는 사번도 같은 시간을 써서 사번 유무가 응답 시간으로 드러나지 않게 한다
    if not verify_secret(d.get("password"), e and e["password_hash"] or DUMMY_HASH) or e["locked"]:
        raise HttpError(401, "로그인 정보가 올바르지 않습니다.")
    e["password_tag"] = secret_tag(e.pop("password_hash"))
    del e["locked"]
    return e


@app.route("POST", "/internal/auth/api-key/{emp_no}")
def issue_key(req):
    key = token_urlsafe(32)
    digest = hash_secret(key, iterations=1)  # 무작위 256비트 키라 대입 공격이 안 된다. 느린 해시는 연동 로그인마다 약 0.2초만 쓴다
    with store.write() as c:
        e = one(c.execute("UPDATE employee SET api_key_hash=?, api_key_version=api_key_version+1 "
                          "WHERE company_code=? AND employee_id=? AND locked=0 RETURNING api_key_version AS version",
                          (digest, COMPANY, req.params["emp_no"])))
        if not e:
            raise HttpError(404, "발급할 수 있는 사원 없음")
    return 200, {"api_cert_key": key, **e}, {"Cache-Control": "no-store"}


@app.route("POST", "/internal/auth/api-key")
def authenticate_key(req):
    d = req.json
    scalars(d, "user_id")
    with store.read() as c:
        e = one(c.execute("SELECT employee_id AS emp_no, api_key_version AS version, locked, api_key_hash, password_hash FROM employee "
                          "WHERE company_code=? AND employee_id=?", (COMPANY, d.get("user_id"))))
    if not e or e["locked"] or not verify_secret(d.get("api_cert_key"), e["api_key_hash"]):
        raise HttpError(401, "API 인증 정보가 올바르지 않습니다.")
    return {"emp_no": e["emp_no"], "version": e["version"], "password_tag": secret_tag(e["password_hash"])}


@app.route("GET", "/internal/employees/{emp_no}")
def internal_employee(req):
    with store.read() as c:
        e = one(c.execute("SELECT employee_id AS emp_no, name, dept, locked, api_key_version, password_hash FROM employee "
                          "WHERE company_code=? AND employee_id=?", (COMPANY, req.params["emp_no"])))
    if not e:
        raise HttpError(404, "사원 없음")
    e["password_tag"] = secret_tag(e.pop("password_hash"))
    return e


@app.route("GET", "/internal/permissions/{site}/{emp}/{menu}/{action}")
def internal_perm(req):
    p = req.params
    with store.read() as c:
        _site(c, p["site"])
        e = one(c.execute("SELECT locked FROM employee WHERE company_code=? AND employee_id=?", (COMPANY, p["emp"])))
        if e and e["locked"]:
            raise HttpError(403, "잠긴 사원입니다.")
        return {"allowed": _allowed(c, p["site"], p["emp"], p["menu"], p["action"])}


@app.route("GET", "/internal/items/{code}")
def internal_item(req):
    with store.read() as c:
        it = one(c.execute("SELECT * FROM item WHERE company_code=? AND item_code=?", (COMPANY, req.params["code"])))
    if not it:
        raise HttpError(404, "품목 없음")
    return it


@app.route("GET", "/internal/vendors/{code}")
def internal_vendor(req):
    with store.read() as c:
        v = one(c.execute("SELECT * FROM vendor WHERE company_code=? AND vendor_code=?", (COMPANY, req.params["code"])))
    if not v:
        raise HttpError(404, "거래처 없음")
    return v


@app.route("GET", "/internal/prices/{price_id}")
def internal_price(req):
    with store.read() as c:
        p = one(c.execute("SELECT * FROM item_price_version WHERE company_code=? AND price_id=?", (COMPANY, req.params["price_id"])))
    if not p:
        raise HttpError(404, "단가 버전 없음")
    return p


@app.route("GET", "/internal/policies/{site}/current")
def internal_policy_current(req):
    with store.read() as c:
        p = one(c.execute("SELECT * FROM purchase_stage_policy WHERE company_code=? AND site_code=? ORDER BY policy_version DESC LIMIT 1",
                          (COMPANY, req.params["site"])))
    if not p:
        raise HttpError(404, "구매 단계 설정 없음")
    return p


@app.route("GET", "/internal/policies/{site}/{version}")
def internal_policy(req):
    with store.read() as c:
        p = one(c.execute("SELECT * FROM purchase_stage_policy WHERE company_code=? AND site_code=? AND policy_version=?",
                          (COMPANY, req.params["site"], int(req.params["version"]))))
    if not p:
        raise HttpError(404, "구매 단계 설정 없음")
    return p


# ---- 공개 조회 API ----
@app.route("GET", "/sites/{site}/me")
def me(req):
    emp, site = emp_no(req), req.params["site"]
    with store.read() as c:
        _site(c, site)
        e = one(c.execute("SELECT employee_id, name, dept FROM employee WHERE company_code=? AND employee_id=? AND locked=0",
                          (COMPANY, emp)))
        if not e:
            raise HttpError(401, "등록되지 않은 사번입니다.")
        e["permissions"] = rows(c.execute("SELECT menu_code AS menu, action_code AS action FROM site_permission "
                                          "WHERE company_code=? AND site_code=? AND employee_id=? ORDER BY 1,2", (COMPANY, site, emp)))
        e["can_manage_employee_login"] = _allowed(c, HEAD_OFFICE, emp, MST, "manage")
    return e


@app.route("GET", "/sites/{site}/items")
def items(req):
    _guard(req)
    with store.read() as c:
        return rows(c.execute("SELECT item_code, name, spec, uom_code, pack_uom_code, pack_qty_milli FROM item WHERE company_code=? ORDER BY item_code", (COMPANY,)))


@app.route("GET", "/sites/{site}/vendors")
def vendors(req):
    _guard(req)
    with store.read() as c:
        return rows(c.execute("SELECT vendor_code, name, biz_no, use_yn FROM vendor WHERE company_code=? ORDER BY vendor_code", (COMPANY,)))


@app.route("GET", "/sites/{site}/prices")
def prices(req):
    """단가 이력. vendor_code 가 비어 있으면 공통 품목 단가, 있으면 거래처 단가."""
    _guard(req)
    q = req.query
    sql = "SELECT price_id, item_code, vendor_code, currency, unit_price_minor, valid_from, valid_to FROM item_price_version WHERE company_code=?"
    args: list = [COMPANY]
    if q.get("item"):
        sql += " AND item_code=?"; args.append(q["item"])
    if q.get("vendor"):
        sql += " AND vendor_code=?"; args.append(q["vendor"])
    if q.get("on"):
        sql += " AND valid_from<=? AND (valid_to IS NULL OR valid_to>?)"; args += [q["on"], q["on"]]
    with store.read() as c:
        return rows(c.execute(sql + " ORDER BY item_code, vendor_code IS NOT NULL, valid_from", args))


@app.route("GET", "/sites/{site}/policies/current")
def policy_current(req):
    _guard(req)
    return internal_policy_current(req)
