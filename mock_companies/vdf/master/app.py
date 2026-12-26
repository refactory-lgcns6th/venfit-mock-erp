"""VDF디스플레이 기준정보 서비스: 조직, 사용자, 거래처, 품목, 단가, 예시 재고."""
from pathlib import Path
from datetime import date
from math import gcd
from decimal import Decimal
from uuid import uuid4

from vdf.common import SEED_ENV, db_env, parse_user
from kit.auth import DUMMY_HASH, hash_secret, secret_tag, verify_secret
from kit.quote_receipts import money_scale
from kit.web import App, HttpError, Store, need, one, rows, save, scalars

store = Store(db_env("master"), Path(__file__).parent, "vdf-master.sqlite3", SEED_ENV)
app = App("vdf-master")


def check_duplicate_logins(db: Store):
    """002-accounts 는 login 을 회사 전체에서 하나로 만든다. 옛 DB 에 사업장만 다른 같은 login 이 있으면
    구매·메일 DB 의 요청자·작성자 참조가 끊기므로 자동으로 바꾸지 않고, 고칠 행을 알리고 멈춘다."""
    if not Path(db.path).exists():
        return
    with db.read() as c:
        if c.execute("PRAGMA user_version").fetchone()[0] >= 2 or not c.execute("SELECT 1 FROM sqlite_master WHERE name='member'").fetchone():
            return
        found = c.execute("SELECT login, group_concat(company_id || '/' || plant_code, ', ') FROM member GROUP BY login HAVING count(*) > 1").fetchall()
    if found:
        raise SystemExit("VDF 기준정보 DB 갱신(002-accounts)을 멈췄습니다. 로그인은 회사 전체에서 하나여야 하는데 사업장만 다른 같은 로그인이 있습니다: "
                         + "; ".join(f"{login} ({plants})" for login, plants in found)
                         + ". 한쪽 로그인을 바꾸거나(구매·메일 DB 의 요청자·작성자도 함께) run.py --reset 으로 DB 를 새로 만드세요.")


app.on_startup(lambda: check_duplicate_logins(store))
app.on_startup(store.init)


def _member(company, plant, login):
    with store.read() as c:
        return one(c.execute("SELECT company_id, plant_code, login, dept_code, role, name, locked FROM member "
                             "WHERE company_id=? AND plant_code=? AND login=?", (company, plant, login)))


def _staff(req):
    member = _member(*parse_user(req.header("X-Erp-User")))
    if not member or member["locked"]:
        raise HttpError(401, "사용자가 없거나 잠겼습니다.")
    return member


def _scope(req) -> tuple[str, str]:
    member = _staff(req)
    return member["company_id"], member["plant_code"]


# ---- 기준정보 관리 (관리자, 직원용 화면). 게이트웨이 허용 목록에 없어 Ven:Fit 은 못 부른다 ----
# 경로 이름: (테이블, 키 열, 값 열, 회사별 여부). 회사 열은 관리자의 회사로 채운다.
ADMIN = {
    "plants": ("plant", ("code",), ("name", "ship_to", "purchasing_dept"), True),
    "departments": ("department", ("plant_code", "code"), ("name",), True),
    "members": ("member", ("plant_code", "login"), ("dept_code", "role", "name", "locked"), True),
    "units": ("uom", ("code",), ("label_ko",), False),
    "items": ("item", ("code",), ("name", "specification", "uom_code", "pack_uom_code", "pack_qty_milli", "purchase_uom_code"), True),
    "suppliers": ("supplier", ("code",), ("name", "active", "tax_number"), True),
    "contacts": ("contact", ("vendor", "code"), ("name", "email"), True),
    "supplier-purchasing-orgs": ("supplier_purchasing_org", ("vendor", "purchasing_org"), ("blocked",), True),
    "prices": ("supplier_price", ("vendor", "item_code", "valid_from", "currency", "minimum_qty_milli"), ("valid_to", "unit_minor", "lead_days"), True),
    "stock": ("stock_hint", ("plant_code", "item_code"), ("qty_milli",), True),
}


def _admin(req) -> tuple[str, tuple]:
    entity = ADMIN.get(req.params["entity"])
    if not entity:
        raise HttpError(404, "경로 없음")
    m = _staff(req)
    if m["role"] != "admin":
        raise HttpError(403, f"기준정보는 관리자(admin)만 바꿀 수 있습니다. (현재 역할: {m['role']})")
    return m["company_id"], entity


@app.route("GET", "/admin/{entity}")
def admin_list(req):
    company, (table, keys, cols, scoped) = _admin(req)
    fields = ", ".join(("company_id", *keys, *cols)) if table == "member" else "*"
    with store.read() as c:
        where, args = ("WHERE company_id=?", (company,)) if scoped else ("", ())
        # 테이블·열 이름은 코드의 고정 목록, 값은 바인딩
        # nosemgrep: sqlalchemy-execute-raw-query, tainted-sql-string
        return rows(c.execute(f"SELECT {fields} FROM {table} {where} ORDER BY {', '.join(keys)}", args))


@app.route("PUT", "/admin/{entity}")
def admin_save(req):
    """등록과 수정을 같이 한다. 키가 같으면 보낸 값 열만 고친다."""
    company, (table, keys, cols, scoped) = _admin(req)
    d = req.json
    scalars(d, *keys, *cols)
    pk = {**({"company_id": company} if scoped else {}), **dict(zip(keys, need(d, *keys)))}
    values = {k: d[k] for k in cols if k in d}
    if table == "member" and "password" in d:
        values["password_hash"] = hash_secret(d["password"])
    fields = ", ".join((*pk, *cols)) if table == "member" else "*"
    with store.write() as c:
        save(c, table, pk, values)
        # 테이블·열 이름은 코드의 고정 목록, 값은 바인딩
        # nosemgrep: sqlalchemy-execute-raw-query, tainted-sql-string
        saved = one(c.execute(f"SELECT {fields} FROM {table} WHERE {' AND '.join(f'{k}=?' for k in pk)}", list(pk.values())))
        if table == "member" and ("password_hash" in values or ("locked" in values and saved["locked"])):
            c.execute("UPDATE oauth_grant SET revoked_at=CURRENT_TIMESTAMP WHERE company=? AND plant=? AND login=? AND revoked_at IS NULL",
                      (company, pk["plant_code"], pk["login"]))
        return saved


@app.route("GET", "/accounts")
def accounts(req):
    """직원용 조직 및 계정 목록."""
    with store.read() as c:
        return rows(c.execute(
            "SELECT m.company_id AS company, co.name AS company_name, m.plant_code AS plant, p.name AS plant_name, p.purchasing_dept, m.login, m.name, m.role, m.dept_code, d.name AS dept "
            "FROM member m JOIN company co ON co.id=m.company_id JOIN plant p ON p.company_id=m.company_id AND p.code=m.plant_code "
            "JOIN department d ON d.company_id=m.company_id AND d.plant_code=m.plant_code AND d.code=m.dept_code ORDER BY 1, 3, 5"))


# ---- 회사 안의 다른 서비스가 부르는 내부 API (게이트웨이가 막음) ----
@app.route("POST", "/internal/auth/password")
def authenticate(req):
    d = req.json
    scalars(d, "login")
    with store.read() as c:
        member = one(c.execute("SELECT company_id AS company, plant_code AS plant, login, role, name, locked, password_hash "
                               "FROM member WHERE login=?", (d.get("login"),)))
    # 없는 계정·비밀번호 없는 계정도 같은 시간을 써서 계정 유무가 응답 시간으로 드러나지 않게 한다
    if not verify_secret(d.get("password"), member and member["password_hash"] or DUMMY_HASH) or member["locked"]:
        raise HttpError(401, "로그인 정보가 올바르지 않습니다.")
    member["password_tag"] = secret_tag(member.pop("password_hash"))
    del member["locked"]
    return member


# mock 가정: 동의 만료는 최초 동의 시각부터 30일이다.
GRANT_FIELDS = ("grant_id, company, plant, login, client_id, scope, revoked_at IS NOT NULL AS revoked, "
                "datetime(created_at, '+30 days') AS expires_at")


@app.route("POST", "/internal/oauth/grants")
def create_grant(req):
    login, client_id, scope, password_tag = need(req.json, "login", "client_id", "scope", "password_tag")
    scalars(req.json, "login", "client_id", "scope", "password_tag")
    grant_id = uuid4().hex
    with store.write() as c:
        member = one(c.execute("SELECT company_id, plant_code, locked, password_hash FROM member WHERE login=?", (login,)))
        if not member or member["locked"] or password_tag != secret_tag(member["password_hash"]):
            raise HttpError(401, "유효한 직원 인증이 필요합니다.")
        c.execute("INSERT INTO oauth_grant(grant_id, company, plant, login, client_id, scope) VALUES (?,?,?,?,?,?)",
                  (grant_id, member["company_id"], member["plant_code"], login, client_id, scope))
    return 201, {"grant_id": grant_id}


@app.route("GET", "/internal/oauth/grants/{grant_id}")
def get_grant(req):
    with store.read() as c:
        grant = one(c.execute(
            f"SELECT {GRANT_FIELDS} FROM oauth_grant WHERE grant_id=? AND EXISTS ("
            "SELECT 1 FROM member WHERE company_id=oauth_grant.company AND plant_code=oauth_grant.plant "
            "AND login=oauth_grant.login AND locked=0)", (req.params["grant_id"],)))
    if not grant:
        raise HttpError(404, "OAuth 동의 없음")
    return {**grant, "revoked": bool(grant["revoked"])}


@app.route("GET", "/internal/oauth/grants")
def list_grants(req):
    login, = need(req.query, "login")
    with store.read() as c:
        return [{**grant, "revoked": bool(grant["revoked"])} for grant in rows(c.execute(
            f"SELECT {GRANT_FIELDS}, created_at FROM oauth_grant "
            "WHERE login=? ORDER BY created_at, grant_id", (login,)))]


@app.route("DELETE", "/internal/oauth/grants/{grant_id}")
def revoke_grant(req):
    login, = need(req.query, "login")
    with store.write() as c:
        changed = c.execute("UPDATE oauth_grant SET revoked_at=COALESCE(revoked_at, CURRENT_TIMESTAMP) WHERE grant_id=? AND login=?",
                            (req.params["grant_id"], login)).rowcount
        if not changed:
            raise HttpError(404, "OAuth 동의 없음")
    return 204, {}


@app.route("GET", "/internal/members/{company}/{plant}/{login}")
def internal_member(req):
    m = _member(**req.params)
    if not m:
        raise HttpError(404, "사용자 없음")
    with store.read() as c:
        stored = c.execute("SELECT password_hash FROM member WHERE login=?", (m["login"],)).fetchone()[0]
    return {**m, "password_tag": secret_tag(stored)}


@app.route("GET", "/internal/items/{company}/{code}")
def internal_item(req):
    p = req.params
    with store.read() as c:
        it = one(c.execute("SELECT i.*, u.label_ko AS uom_label FROM item i JOIN uom u ON u.code=i.uom_code WHERE i.company_id=? AND i.code=?", (p["company"], p["code"])))
    if not it:
        raise HttpError(404, "품목 없음")
    return it


@app.route("GET", "/internal/contacts/{company}/{vendor}/{code}")
def internal_contact(req):
    p = req.params
    with store.read() as c:
        ct = one(c.execute(
            "SELECT c.*, s.name AS vendor_name, s.active FROM contact c JOIN supplier s ON s.company_id=c.company_id AND s.code=c.vendor "
            "WHERE c.company_id=? AND c.vendor=? AND c.code=?", (p["company"], p["vendor"], p["code"])))
        if ct and (plant := req.query.get("plant")):
            blocked = one(c.execute(
                "SELECT s.blocked FROM supplier_purchasing_org s JOIN plant p ON p.company_id=s.company_id "
                "AND p.purchasing_dept=s.purchasing_org WHERE s.company_id=? AND s.vendor=? AND p.code=?",
                (p["company"], p["vendor"], plant)))
            ct["purchasing_blocked"] = bool(blocked and blocked["blocked"])
    if not ct:
        raise HttpError(404, "거래처 담당자 없음")
    return ct


@app.route("GET", "/internal/units/{code}")
def internal_unit(req):
    with store.read() as c:
        found = one(c.execute("SELECT * FROM uom WHERE code=?", (req.params["code"],)))
    if not found:
        raise HttpError(404, "수량 단위 없음")
    return found


@app.route("GET", "/internal/plants/{company}/{code}")
def internal_plant(req):
    p = req.params
    with store.read() as c:
        pl = one(c.execute("SELECT p.*, co.name AS company_name FROM plant p JOIN company co ON co.id=p.company_id WHERE p.company_id=? AND p.code=?", (p["company"], p["code"])))
    if not pl:
        raise HttpError(404, "사업장 없음")
    return pl


# ---- 외부(벤핏 등)에 공개하는 조회 API ----
@app.route("GET", "/me")
def me(req):
    return _staff(req)


@app.route("GET", "/items")
def items(req):
    company, _ = _scope(req)
    sql = ("SELECT i.code, i.name, i.specification, i.uom_code, u.label_ko AS uom_label, i.pack_uom_code, i.pack_qty_milli FROM item i "
           "JOIN uom u ON u.code=i.uom_code WHERE i.company_id=?")
    args: list = [company]
    if q := req.query.get("q"):
        sql += " AND (i.code LIKE ? OR i.name LIKE ? OR i.specification LIKE ?)"
        args += [f"%{q}%"] * 3
    with store.read() as c:
        return rows(c.execute(sql + " ORDER BY i.code", args))


@app.route("GET", "/suppliers")
def suppliers(req):
    company, _ = _scope(req)
    with store.read() as c:
        sup = rows(c.execute("SELECT code, name, active FROM supplier WHERE company_id=? ORDER BY code", (company,)))
        for s in sup:
            s["contacts"] = rows(c.execute("SELECT code, name, email FROM contact WHERE company_id=? AND vendor=?", (company, s["code"])))
    return sup


@app.route("GET", "/prices")
def prices(req):
    """거래처별 유효기간 단가. on=YYYY-MM-DD 를 주면 그날 유효한 단가만 준다."""
    company, _ = _scope(req)
    sql = ("SELECT p.vendor AS supplier, s.name AS supplier_name, p.item_code, p.valid_from, p.valid_to, p.currency, "
           "p.unit_minor, p.minimum_qty_milli, p.lead_days FROM supplier_price p "
           "JOIN supplier s ON s.company_id=p.company_id AND s.code=p.vendor WHERE p.company_id=?")
    args: list = [company]
    q = req.query
    if q.get("item"):
        sql += " AND p.item_code=?"; args.append(q["item"])
    if q.get("supplier"):
        sql += " AND p.vendor=?"; args.append(q["supplier"])
    if q.get("on"):
        sql += " AND p.valid_from<=? AND (p.valid_to IS NULL OR p.valid_to>=?)"; args += [q["on"], q["on"]]
    with store.read() as c:
        return rows(c.execute(sql + " ORDER BY p.item_code, p.unit_minor", args))


@app.route("GET", "/stock")
def stock(req):
    company, plant = _scope(req)
    sql = "SELECT item_code, qty_milli FROM stock_hint WHERE company_id=? AND plant_code=?"
    args: list = [company, plant]
    if req.query.get("item"):
        sql += " AND item_code=?"; args.append(req.query["item"])
    with store.read() as c:
        return rows(c.execute(sql, args))


def odata_date(value):
    if value is None:
        return None
    return f"/Date({(date.fromisoformat(value) - date(1970, 1, 1)).days * 86400000})/"


def projection(c, company, plant, entity):
    if entity.startswith("A_Product"):
        for item in rows(c.execute("SELECT * FROM item WHERE company_id=? ORDER BY code", (company,))):
            product = {"Product": item["code"]}
            if entity == "A_Product":
                yield {**product, "BaseUnit": item["uom_code"]}
            elif entity == "A_ProductDescription":
                yield {**product, "Language": "KO", "ProductDescription": item["name"][:40]}
            elif entity == "A_ProductSpecification":
                yield {**product, "Specification": item["specification"]}
            elif entity == "A_ProductProcurement":
                yield {**product, "PurchaseOrderQuantityUnit": item["purchase_uom_code"]}
            elif item["pack_uom_code"]:
                divisor = gcd(item["pack_qty_milli"], 1000)
                yield {**product, "AlternativeUnit": item["pack_uom_code"],
                       "QuantityNumerator": str(item["pack_qty_milli"] // divisor),
                       "QuantityDenominator": str(1000 // divisor)}
        return
    if entity == "A_Supplier":
        for supplier in rows(c.execute("SELECT * FROM supplier WHERE company_id=? ORDER BY code", (company,))):
            yield {"Supplier": supplier["code"], "SupplierName": supplier["name"],
                   "PurchasingIsBlocked": not supplier["active"]}
        return
    if entity == "A_BusinessPartnerTaxNumber":  # mock 가정: 비즈니스 파트너 번호는 거래처 코드와 같고, 한국 사업자등록번호 유형은 KR2
        for supplier in rows(c.execute("SELECT code, tax_number FROM supplier WHERE company_id=? AND tax_number IS NOT NULL ORDER BY code", (company,))):
            yield {"BusinessPartner": supplier["code"], "BPTaxType": "KR2", "BPTaxNumber": supplier["tax_number"]}
        return
    if entity == "A_SupplierContact":
        for contact in rows(c.execute("SELECT * FROM contact WHERE company_id=? ORDER BY vendor, code", (company,))):
            yield {"Supplier": contact["vendor"], "ContactCode": contact["code"], "ContactName": contact["name"],
                   "EmailAddress": contact["email"]}
        return
    if entity == "A_SupplierPurchasingOrg":
        for supplier in rows(c.execute(
            "SELECT DISTINCT s.code, p.purchasing_dept, COALESCE(o.blocked,0) AS blocked FROM supplier s "
            "JOIN plant p ON p.company_id=s.company_id LEFT JOIN supplier_purchasing_org o "
            "ON o.company_id=s.company_id AND o.vendor=s.code AND o.purchasing_org=p.purchasing_dept "
            "WHERE s.company_id=? AND p.code=COALESCE(?, p.code) ORDER BY s.code, p.purchasing_dept", (company, plant)
        )):
            yield {"Supplier": supplier["code"], "PurchasingOrganization": supplier["purchasing_dept"],
                   "PurchasingIsBlockedForSupplier": bool(supplier["blocked"])}
        return
    plants = rows(c.execute("SELECT code, purchasing_dept FROM plant WHERE company_id=? AND code=COALESCE(?, code) ORDER BY code", (company, plant)))
    for price in rows(c.execute(
        "SELECT p.rowid AS record_id, MIN(p.rowid) OVER (PARTITION BY vendor,item_code) AS info_id, "
        "p.*, i.uom_code FROM supplier_price p JOIN item i ON i.company_id=p.company_id AND i.code=p.item_code "
        "WHERE p.company_id=? ORDER BY p.rowid", (company,)
    )):
        info = f"{price['info_id']:010d}"
        condition = f"{price['record_id']:010d}"
        if entity == "A_PurgInfoRecdPrcgCndnValidity":
            yield {"ConditionRecord": condition, "ConditionValidityStartDate": odata_date(price["valid_from"]),
                   "ConditionValidityEndDate": odata_date(price["valid_to"])}
        elif entity == "A_PurchasingPriceCondition":
            yield {"PurchasingInfoRecord": info, "ConditionRecord": condition, "Currency": price["currency"],
                   "UnitPrice": format(Decimal(price["unit_minor"]) / money_scale(price["currency"]), "f"),
                   "PriceBasisQuantity": "1",
                   "MinimumQuantity": format(Decimal(price["minimum_qty_milli"]) / 1000, "f"),
                   "OrderQuantityUnit": price["uom_code"], "LeadDays": price["lead_days"]}
        elif price["record_id"] == price["info_id"]:
            if entity == "A_PurchasingInfoRecord":
                yield {"PurchasingInfoRecord": info, "Supplier": price["vendor"], "Material": price["item_code"]}
            else:
                for p in plants:
                    yield {"PurchasingInfoRecord": info, "PurchasingOrganization": p["purchasing_dept"], "Plant": p["code"],
                           "PurchasingInfoRecordCategory": "0"}


@app.route("GET", "/internal/sap/{entity}")
def sap_master(req):
    member = _staff(req)
    company, plant = member["company_id"], None if member["role"] == "reader" else member["plant_code"]  # 연동 조회 계정은 회사 전체 사업장
    entity = req.params["entity"]
    filters = {key: value for key, value in req.query.items() if key != "single"}
    if entity == "A_SupplierContact" and not filters.get("Supplier"):
        raise HttpError(400, "Supplier 필터가 필요합니다.")
    with store.read() as c:
        found = [entry for entry in projection(c, company, plant, entity)
                 if all(entry.get(key) == expected for key, expected in filters.items())]
    if "single" in req.query:
        if not found:
            raise HttpError(404, "기준정보를 찾을 수 없습니다.")
        return found[0]
    return found
