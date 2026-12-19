"""VDF디스플레이 구매 서비스.

구매요청(PR) → 1차 승인(요청 부서 팀장) → 2차 승인(구매팀) → 견적요청서(RFQ, Ven:Fit 가상 고객사 RFQ 정책)
→ 공급사별 발송 건(purchase_order draft/sent) → 공급사 회신 견적 → 추천 견적 수신 → 같은 발송 건을 발주로 전환.
PR 과 RFQ 는 품목 단위로 연결된다: PR 하나를 여러 RFQ 로 나누거나, 여러 PR 의 품목을 RFQ 하나로 묶을 수 있다.
벤핏이 쓰는 곳은 두 군데다: PR 등록(POST /purchase-requests), 추천 견적 수신(POST /quote-handoffs).
RFQ 작성, 회신 견적 입력, 발주 확정(award)은 ERP 구매 담당자의 일이며 벤핏 범위 밖이다.
"""
import base64
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import urlencode

from vdf.common import SEED_ENV, URLS, User, db_env, master, require_role, resolve_user
from vdf.purchase import policy
from kit.events import consume, emit, start_relay
from kit.quote_receipts import get_receipt, quote_input, receive_quote
from kit.web import App, HttpError, Store, call, fingerprint, need, one, qty, rows

store = Store(db_env("purchase"), Path(__file__).parent, "vdf-purchase.sqlite3", SEED_ENV)
app = App("vdf-purchase")
app.on_startup(store.init)
app.on_startup(lambda: start_relay(store))

STATUS = {"10": "등록", "20": "1차 승인(팀장)", "30": "2차 승인(구매팀)"}  # bootstrap.sql code_detail 과 같게
MAX_FILE = 4 * 1024 * 1024


# ---------- 공통 ----------
def pr_id(key: str) -> int:
    raw = str(key).upper().removeprefix("PR-")
    if not raw.isdigit():
        raise HttpError(404, "요청을 찾을 수 없습니다.")
    return int(raw)


def pr_key(i: int) -> str:
    return f"PR-{i}"


def to_milli(d: dict, qty_key: str, milli_key: str, default=None):
    """사람이 읽는 수량(qty_key) 또는 1/1000 정수(milli_key)를 1/1000 정수로."""
    if d.get(milli_key) is not None:
        return int(d[milli_key])
    if d.get(qty_key) in (None, ""):
        return default
    return int(round(float(d[qty_key]) * 1000))


def audit(c, user: User, entity: str, record: str, before, after, reason: str):
    c.execute("INSERT INTO audit_event(company_id,plant_code,actor,entity,record_id,before_state,after_state,reason) VALUES (?,?,?,?,?,?,?,?)",
              (user.company, user.plant, user.login, entity, record, before, after, reason))


def load_pr(c, user: User, key: str) -> dict:
    """회사·사업장이 같아야 연다. 범위 밖이면 존재 여부도 알려 주지 않고 404."""
    pr = one(c.execute("SELECT * FROM purchase_request WHERE id=? AND company_id=? AND plant_code=?",
                       (pr_id(key), user.company, user.plant)))
    if not pr:
        raise HttpError(404, "요청을 찾을 수 없습니다.")
    if user.role == "requester" and pr["requested_by"] != user.login:
        raise HttpError(404, "요청을 찾을 수 없습니다.")
    return pr


def load_order(c, user: User, order_id) -> dict:
    o = one(c.execute("SELECT * FROM purchase_order WHERE id=? AND company_id=? AND plant_code=?",
                      (int(order_id) if str(order_id).isdigit() else -1, user.company, user.plant)))
    if not o:
        raise HttpError(404, "문서를 찾을 수 없습니다.")
    return o


def load_rfq(c, user: User, rfq_id) -> dict:
    r = one(c.execute("SELECT * FROM rfq WHERE id=? AND company_id=? AND plant_code=?",
                      (int(rfq_id) if str(rfq_id).isdigit() else -1, user.company, user.plant)))
    if not r:
        raise HttpError(404, "견적요청서를 찾을 수 없습니다.")
    return r


def item_info(company: str, code: str) -> dict:
    status, it = master(f"/internal/items/{company}/{code}")
    if status != 200:
        raise HttpError(400, f"등록되지 않은 품목입니다: {code}")
    return it


def attrs_of(c, table: str, key: str, company: str, owner_id: int) -> dict:
    """유형별 항목을 {line_no: {항목: 값}} 으로. line_no 0 = 머리."""
    out: dict = {}
    for r in c.execute(f"SELECT line_no, field, value FROM {table} WHERE company_id=? AND {key}=?", (company, owner_id)):
        out.setdefault(r["line_no"], {})[r["field"]] = r["value"]
    return out


def put_attrs(c, table: str, key: str, company: str, owner_id: int, line_no: int, values: dict):
    c.executemany(f"INSERT INTO {table}(company_id,{key},line_no,field,value) VALUES (?,?,?,?,?)",
                  [(company, owner_id, line_no, k, v) for k, v in values.items()])


def add_files(c, user: User, owner: str, owner_id: int, files, line_no: int = 0):
    """첨부를 base64 JSON 으로 받는다. 파일 하나 4MB 까지."""
    for f in files or []:
        filename, mime, content = need(f, "filename", "mime_type", "content_base64")
        try:
            blob = base64.b64decode(content, validate=True)
        except ValueError:
            raise HttpError(400, f"첨부 {filename}: content_base64 가 올바르지 않습니다.")
        if len(blob) > MAX_FILE:
            raise HttpError(413, f"첨부 {filename}: 파일 하나에 4MB까지 올릴 수 있습니다.")
        c.execute("INSERT INTO attachment(company_id,plant_code,owner,owner_id,line_no,filename,mime_type,content,uploaded_by) VALUES (?,?,?,?,?,?,?,?,?)",
                  (user.company, user.plant, owner, owner_id, line_no, filename, mime, blob, user.login))


def files_of(c, company: str, owner: str, owner_id: int) -> list[dict]:
    return rows(c.execute("SELECT id, line_no, filename, mime_type, bytes, uploaded_by, uploaded_at FROM attachment "
                          "WHERE company_id=? AND owner=? AND owner_id=? ORDER BY line_no, id", (company, owner, owner_id)))


def pr_lines(c, company: str, rid: int, exclude_order: int | None = None) -> list[dict]:
    lines = rows(c.execute(
        "SELECT line_no, product_code, item_name, specification, uom_code, qty_milli AS requested_milli, need_by, equipment, note "
        "FROM purchase_request_line WHERE company_id=? AND request_id=? ORDER BY line_no", (company, rid)))
    for ln in lines:
        sql = ("SELECT COALESCE(SUM(l.qty_milli),0) FROM purchase_order_line l JOIN purchase_order h "
               "ON h.company_id=l.company_id AND h.id=l.order_id WHERE h.state='purchase' AND l.company_id=? "
               "AND l.request_id=? AND l.request_idx=?")
        args = [company, rid, ln["line_no"]]
        if exclude_order is not None:
            sql += " AND l.order_id<>?"; args.append(exclude_order)
        ln["ordered_milli"] = c.execute(sql, args).fetchone()[0]
        ln["remaining_milli"] = ln["requested_milli"] - ln["ordered_milli"]
    return lines


def stamp(c, company: str, record: str, after: str) -> dict | None:
    return one(c.execute("SELECT actor AS by, happened_at AS at FROM audit_event WHERE company_id=? AND entity='purchase_request' "
                         "AND record_id=? AND after_state=? ORDER BY id DESC LIMIT 1", (company, record, after)))


def code_label(c, menu: str, code: str) -> str:
    r = c.execute("SELECT label_ko FROM code_detail WHERE menu_cd=? AND base_cd=?", (menu, code)).fetchone()
    return r[0] if r else code


def pr_view(c, user: User, pr: dict, detail: bool) -> dict:
    key = pr_key(pr["id"])
    out = {
        "request_key": key, "company": pr["company_id"], "plant": pr["plant_code"],
        "requested_by": pr["requested_by"], "requested_on": pr["requested_on"], "need_by": pr["need_by"],
        "reason": pr["reason"], "status": {"code": pr["pa_001"], "label": STATUS.get(pr["pa_001"], pr["pa_001"])},
        "review": stamp(c, pr["company_id"], key, "20"), "approval": stamp(c, pr["company_id"], key, "30"),
        "title": pr["title"] or pr["reason"], "doc_type": {"code": pr["doc_type"], "label": code_label(c, "PRT", pr["doc_type"])},
        "dept": pr["dept_code"], "purchasing_dept": pr["purchasing_dept"], "remark": pr["remark"],
    }
    out["lines"] = []
    for ln in pr_lines(c, pr["company_id"], pr["id"]):
        row = {"line_no": ln["line_no"], "item_code": ln["product_code"], "uom": ln["uom_code"],
               "requested": qty(ln["requested_milli"]), "ordered": qty(ln["ordered_milli"]),
               "remaining": qty(ln["remaining_milli"]), "requested_milli": ln["requested_milli"],
               "ordered_milli": ln["ordered_milli"], "remaining_milli": ln["remaining_milli"],
               "need_by": ln["need_by"] or pr["need_by"], "equipment": ln["equipment"], "note": ln["note"]}
        if ln["product_code"] is None:  # 미등록 자재: 요청서에 적힌 품목명·규격
            row.update(item_name=ln["item_name"], specification=ln["specification"], uom_label=ln["uom_code"])
        elif detail:
            it = item_info(pr["company_id"], ln["product_code"])
            row.update(item_name=it["name"], specification=it["specification"], uom_label=it["uom_label"])
        out["lines"].append(row)
    if detail:
        out["documents"] = rows(c.execute(
            "SELECT DISTINCT h.id AS order_id, h.name, h.partner_id AS supplier, h.alternative_group, h.state FROM purchase_order h "
            "JOIN purchase_order_line l ON l.company_id=h.company_id AND l.order_id=h.id WHERE h.company_id=? AND l.request_id=? ORDER BY h.id",
            (pr["company_id"], pr["id"])))
        out["rfqs"] = rows(c.execute(
            "SELECT DISTINCT r.id, r.name, r.rfq_type, r.title, r.due_at FROM rfq r JOIN rfq_line l ON l.company_id=r.company_id AND l.rfq_id=r.id "
            "WHERE r.company_id=? AND l.request_id=? ORDER BY r.id", (pr["company_id"], pr["id"])))
        out["attachments"] = files_of(c, pr["company_id"], "purchase_request", pr["id"])
        out["approvals"] = [{"step": STATUS[a["after_state"]], "by": a["actor"], "result": "승인", "at": a["happened_at"], "comment": a["reason"]}
                            for a in rows(c.execute("SELECT actor, after_state, reason, happened_at FROM audit_event WHERE company_id=? AND entity='purchase_request' "
                                                    "AND record_id=? AND after_state IN ('20','30') ORDER BY id", (pr["company_id"], key)))]
        out["handoffs"] = [h["approval_key"] for h in rows(c.execute(
            "SELECT approval_key FROM quote_handoff WHERE company_id=? AND request_key=? ORDER BY created_at", (pr["company_id"], key)))]
        out["history"] = rows(c.execute(
            "SELECT actor, before_state, after_state, reason, happened_at FROM audit_event WHERE company_id=? AND record_id=? ORDER BY id",
            (pr["company_id"], key)))
    return out


# ---------- 구매요청 ----------
@app.route("POST", "/purchase-requests")
def create_pr(req):
    """벤핏 쓰기 지점 1 (수행계획서 v1.0 시나리오 02, FR-02). 요청자 본인 계정으로 등록한다.
    필수는 예전 그대로(need_by, reason, lines[item_code, qty]). 제목·문서유형·비고·첨부와 품목별 납기·설비·비고는 선택이다.
    자재코드가 없는 미등록 자재는 item_name, specification, uom 을 적는다.
    external_id(선택)는 보낸 쪽의 요청 키다(Odoo External ID 와 같은 자리). 같은 키가 또 오면 만들지 않고 409 와 처음 request_key 를 준다."""
    user = resolve_user(req)
    require_role(user, "requester", "buyer")
    data = req.json
    need_by, reason, lines = need(data, "need_by", "reason", "lines")
    ext = str(data["external_id"]) if data.get("external_id") else None
    requested_on = data.get("requested_on") or date.today().isoformat()
    if not isinstance(lines, list):
        raise HttpError(400, "lines 는 배열이어야 합니다.")
    checked = []
    for i, ln in enumerate(lines, 1):
        code, milli = ln.get("item_code"), to_milli(ln, "qty", "qty_milli", 0)
        no = int(ln.get("line_no") or i)
        if milli <= 0:
            raise HttpError(400, f"{i}번 라인의 수량(qty 또는 qty_milli)이 필요합니다.")
        if code:
            uom, name, spec = item_info(user.company, code)["uom_code"], "", ""
        elif ln.get("item_name") and ln.get("specification") and ln.get("uom"):
            uom, name, spec = ln["uom"], ln["item_name"], ln["specification"]
        else:
            raise HttpError(400, f"{i}번 라인: item_code 를 적거나, 미등록 자재면 item_name·specification·uom 을 적어 주세요.")
        checked.append({"line_no": no, "product_code": code or None, "item_name": name, "specification": spec, "uom_code": uom,
                        "qty_milli": milli, "need_by": ln.get("need_by"), "equipment": ln.get("equipment", ""), "note": ln.get("note", "")})
    st, plant = master(f"/internal/plants/{user.company}/{user.plant}")
    with store.write() as c:
        if ext and (dup := c.execute("SELECT id FROM purchase_request WHERE company_id=? AND external_id=?", (user.company, ext)).fetchone()):
            raise HttpError(409, "같은 external_id 로 등록된 구매요청이 있습니다.", request_key=pr_key(dup[0]))
        doc_type = data.get("doc_type") or "ZMNT"
        if not c.execute("SELECT 1 FROM code_detail WHERE menu_cd='PRT' AND base_cd=?", (doc_type,)).fetchone():
            raise HttpError(400, f"문서유형은 ZMNT, ZCON, ZCAP, ZDEV 중 하나입니다: {doc_type}")
        cur = c.execute("INSERT INTO purchase_request(company_id,plant_code,requested_by,requested_on,need_by,reason,title,dept_code,purchasing_dept,remark,doc_type,pa_001,external_id) "
                        "VALUES (?,?,?,?,?,?,?,?,?,?,?,'10',?)",
                        (user.company, user.plant, user.login, requested_on, need_by, reason, data.get("title") or reason, user.dept,
                         plant.get("purchasing_dept", "PUR") if st == 200 else "PUR", data.get("remark", ""), doc_type, ext))
        rid = cur.lastrowid
        c.executemany("INSERT INTO purchase_request_line(company_id,request_id,line_no,product_code,item_name,specification,uom_code,qty_milli,need_by,equipment,note) "
                      "VALUES (:company,:rid,:line_no,:product_code,:item_name,:specification,:uom_code,:qty_milli,:need_by,:equipment,:note)",
                      [{"company": user.company, "rid": rid, **x} for x in checked])
        add_files(c, user, "purchase_request", rid, data.get("attachments"))
        audit(c, user, "purchase_request", pr_key(rid), None, "10", data.get("source", "구매요청 등록"))
        return 201, pr_view(c, user, load_pr(c, user, pr_key(rid)), detail=False)


@app.route("GET", "/purchase-requests")
def list_pr(req):
    user = resolve_user(req)
    sql = "SELECT * FROM purchase_request WHERE company_id=? AND plant_code=?"
    args: list = [user.company, user.plant]
    if user.role == "requester":
        sql += " AND requested_by=?"; args.append(user.login)
    if req.query.get("status"):
        sql += " AND pa_001=?"; args.append(req.query["status"])
    if req.query.get("external_id"):  # 등록 응답을 못 받았을 때 보낸 쪽 요청 키로 먼저 찾는다(수행계획서 v1.0 E.6)
        sql += " AND external_id=?"; args.append(req.query["external_id"])
    with store.read() as c:
        return [pr_view(c, user, pr, detail=False) for pr in rows(c.execute(sql + " ORDER BY id DESC", args))]


@app.route("GET", "/purchase-requests/{key}")
def get_pr(req):
    user = resolve_user(req)
    with store.read() as c:
        return pr_view(c, user, load_pr(c, user, req.params["key"]), detail=True)


def _transition(req, before, after, dept_col, who):
    user = resolve_user(req)
    require_role(user, "approver")
    with store.write() as c:
        pr = load_pr(c, user, req.params["key"])
        if user.dept != pr[dept_col]:
            raise HttpError(403, f"{STATUS[after]}은 {who}({pr[dept_col]}) 승인자만 할 수 있습니다. (내 부서: {user.dept})")
        if pr["pa_001"] != before:
            raise HttpError(409, f"{STATUS[before]} 상태에서만 {STATUS[after]}을 할 수 있습니다. (현재: {STATUS.get(pr['pa_001'])})")
        c.execute("UPDATE purchase_request SET pa_001=? WHERE id=?", (after, pr["id"]))
        audit(c, user, "purchase_request", pr_key(pr["id"]), before, after, req.json.get("comment") or STATUS[after])
        return pr_view(c, user, load_pr(c, user, req.params["key"]), detail=True)


@app.route("POST", "/purchase-requests/{key}/review")
def review_pr(req):
    """1차 승인: 요청 부서 팀장(그 부서의 approver)."""
    return _transition(req, "10", "20", "dept_code", "요청 부서")


@app.route("POST", "/purchase-requests/{key}/approve")
def approve_pr(req):
    """2차 승인: 구매 담당 조직(사업장의 구매팀)의 approver."""
    return _transition(req, "20", "30", "purchasing_dept", "구매 담당 조직")


# ---------- 견적요청서(RFQ) ----------
@app.route("GET", "/rfq-policy")
def rfq_policy(req):
    """화면용: RFQ 유형·유형별 항목 표와 PR 문서유형."""
    resolve_user(req)
    with store.read() as c:
        return {**policy.as_json(), "pr_types": dict(c.execute("SELECT base_cd, label_ko FROM code_detail WHERE menu_cd='PRT' ORDER BY rowid").fetchall())}


def make_rfq(c, user: User, data: dict) -> dict:
    """정책 §6~§7대로 RFQ 를 만든다. lines 는 승인 완료(30)된 PR 품목을 가리킨다: {request_key, request_line, qty?, …덮어쓸 항목}."""
    rtype = data.get("rfq_type") or "STANDARD"
    title, due_at, lines = need(data, "title", "due_at", "lines")
    datetime.fromisoformat(due_at)  # YYYY-MM-DD 또는 YYYY-MM-DD HH:MM, 틀리면 400
    head = policy.check(rtype, policy.REQUIRE, "header", data.get("attrs"), data.get("applies", ()))
    st, plant = master(f"/internal/plants/{user.company}/{user.plant}")
    today = date.today()
    n = c.execute("SELECT count(*) FROM rfq WHERE company_id=? AND name LIKE ?", (user.company, f"RFQ-{today:%Y%m%d}-%")).fetchone()[0]
    cur = c.execute("INSERT INTO rfq(company_id,plant_code,name,rfq_type,title,urgent,requested_on,buyer,contact,due_at,currency,payment_terms,valid_days,delivery_terms,partial_ok,remark) "
                    "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (user.company, user.plant, f"RFQ-{today:%Y%m%d}-{n + 1:03d}", rtype, title, int(bool(data.get("urgent"))), today.isoformat(),
                     user.login, data.get("contact") or user.name or user.login, due_at, data.get("currency") or "KRW", data.get("payment_terms", ""),
                     int(data["valid_days"]) if data.get("valid_days") else None, data.get("delivery_terms", ""),
                     int(data.get("partial_ok", True)), data.get("remark", "")))
    rid = cur.lastrowid
    put_attrs(c, "rfq_attr", "rfq_id", user.company, rid, 0, head)
    for i, ln in enumerate(lines, 1):
        pr = load_pr(c, user, ln.get("request_key", ""))
        if pr["pa_001"] != "30":
            raise HttpError(409, f"{pr_key(pr['id'])}: 2차 승인(구매팀)까지 끝난 요청만 견적요청할 수 있습니다.")
        src = next((x for x in pr_lines(c, user.company, pr["id"]) if x["line_no"] == int(ln.get("request_line", 0))), None)
        if not src:
            raise HttpError(400, f"{pr_key(pr['id'])}에 {ln.get('request_line')}번 품목이 없습니다.")
        milli = to_milli(ln, "qty", "qty_milli", src["remaining_milli"])
        if not 0 < milli <= src["remaining_milli"]:
            raise HttpError(409, f"{pr_key(pr['id'])}/{src['line_no']} 잔량({qty(src['remaining_milli'])})까지만 견적요청할 수 있습니다.")
        it = item_info(user.company, src["product_code"]) if src["product_code"] else {"name": src["item_name"], "specification": src["specification"]}
        no = int(ln.get("line_no") or i * 10)
        c.execute("INSERT INTO rfq_line(company_id,rfq_id,line_no,request_id,request_idx,item_code,item_name,category,specification,maker,model_no,"
                  "qty_milli,uom_code,need_by,ship_to,substitute_ok,quality,note) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                  (user.company, rid, no, pr["id"], src["line_no"], src["product_code"], ln.get("item_name") or it["name"], ln.get("category", ""),
                   ln.get("specification") or it["specification"], ln.get("maker", ""), ln.get("model_no", ""), milli, src["uom_code"],
                   ln.get("need_by") or src["need_by"] or pr["need_by"], ln.get("ship_to") or plant.get("ship_to", ""),
                   int(ln.get("substitute_ok", True)), ln.get("quality", ""), ln.get("note", "")))
        put_attrs(c, "rfq_attr", "rfq_id", user.company, rid, no, policy.check(rtype, policy.REQUIRE, "line", ln.get("attrs"), ln.get("applies", ())))
        add_files(c, user, "rfq", rid, ln.get("attachments"), line_no=no)
    add_files(c, user, "rfq", rid, data.get("attachments"))
    audit(c, user, "rfq", str(rid), None, "created", f"견적요청서 작성 ({policy.TYPES[rtype]})")
    r = load_rfq(c, user, rid)
    return {"rfq": r, "documents": [add_supplier(c, user, r, s) for s in data.get("suppliers", [])]}


def add_supplier(c, user: User, r: dict, s: dict) -> dict:
    """RFQ 를 공급사 한 곳에 보낼 발송 건(draft)을 만든다. 같은 공급사에 다시 보내면 -2, -3 을 붙인다."""
    vendor, contact = s.get("supplier"), s.get("contact", "S1")
    st, ct = master(f"/internal/contacts/{user.company}/{vendor}/{contact}")
    if st >= 500:
        raise HttpError(502, "기준정보 서비스 응답 오류")
    if st != 200 or not ct.get("active"):
        raise HttpError(400, f"사용할 수 없는 거래처입니다: {vendor}/{contact}")
    name = f"{r['name']}-{vendor}"
    if n := c.execute("SELECT count(*) FROM purchase_order WHERE company_id=? AND (name=? OR name LIKE ?)", (user.company, name, name + "-%")).fetchone()[0]:
        name += f"-{n + 1}"
    st, plant = master(f"/internal/plants/{user.company}/{user.plant}")
    cur = c.execute("INSERT INTO purchase_order(company_id,name,rfq_id,alternative_group,partner_id,contact_code,plant_code,currency,ship_to,state) "
                    "VALUES (?,?,?,?,?,?,?,?,?,'draft')", (user.company, name, r["id"], r["name"], vendor, contact, user.plant, r["currency"], plant.get("ship_to", "")))
    oid = cur.lastrowid
    c.execute("INSERT INTO purchase_order_line(company_id,order_id,line_no,request_id,request_idx,product_code,uom_code,qty_milli) "
              "SELECT company_id, ?, line_no, request_id, request_idx, item_code, uom_code, qty_milli FROM rfq_line WHERE company_id=? AND rfq_id=?",
              (oid, user.company, r["id"]))
    audit(c, user, "purchase_order", str(oid), None, "draft", f"{r['name']} 발송 건 생성 ({vendor})")
    return order_view(c, load_order(c, user, oid))


@app.route("POST", "/rfqs")
def create_rfq(req):
    user = resolve_user(req)
    require_role(user, "buyer")
    need(req.json, "rfq_type")
    with store.write() as c:
        made = make_rfq(c, user, req.json)
        return 201, {**rfq_view(c, made["rfq"]), "documents": made["documents"]}


@app.route("GET", "/rfqs")
def list_rfqs(req):
    user = resolve_user(req)
    with store.read() as c:
        out = rows(c.execute("SELECT id, name, rfq_type, title, urgent, requested_on, due_at, buyer FROM rfq WHERE company_id=? AND plant_code=? ORDER BY id DESC",
                             (user.company, user.plant)))
        for r in out:
            r["type_label"] = policy.TYPES[r["rfq_type"]]
            r["request_keys"] = [pr_key(x[0]) for x in c.execute("SELECT DISTINCT request_id FROM rfq_line WHERE company_id=? AND rfq_id=? ORDER BY 1", (user.company, r["id"]))]
            r["suppliers"] = rows(c.execute("SELECT id AS order_id, partner_id AS supplier, state FROM purchase_order WHERE company_id=? AND rfq_id=? ORDER BY id", (user.company, r["id"])))
        return out


@app.route("GET", "/rfqs/{rfq_id}")
def get_rfq(req):
    user = resolve_user(req)
    with store.read() as c:
        return rfq_view(c, load_rfq(c, user, req.params["rfq_id"]))


@app.route("POST", "/rfqs/{rfq_id}/suppliers")
def add_suppliers(req):
    user = resolve_user(req)
    require_role(user, "buyer")
    (suppliers,) = need(req.json, "suppliers")
    with store.write() as c:
        r = load_rfq(c, user, req.params["rfq_id"])
        return 201, {"rfq_id": r["id"], "name": r["name"], "documents": [add_supplier(c, user, r, s) for s in suppliers]}


def rfq_lines(c, company: str, rfq_id: int) -> list[dict]:
    return rows(c.execute("SELECT * FROM rfq_line WHERE company_id=? AND rfq_id=? ORDER BY line_no", (company, rfq_id)))


def rfq_view(c, r: dict) -> dict:
    """RFQ 본문(요구사항), 공급사별 발송 건과 최신 회신(응답)을 나눠서 보여 준다."""
    attrs = attrs_of(c, "rfq_attr", "rfq_id", r["company_id"], r["id"])
    out = {k: r[k] for k in ("id", "name", "rfq_type", "title", "requested_on", "buyer", "contact", "due_at", "currency",
                             "payment_terms", "valid_days", "delivery_terms", "remark")}
    out.update(type_label=policy.TYPES[r["rfq_type"]], unit_label=policy.UNIT_LABEL.get(r["rfq_type"], "견적 단가"),
               urgent=bool(r["urgent"]), partial_ok=bool(r["partial_ok"]), plant=r["plant_code"], attrs=attrs.get(0, {}))
    out["lines"] = [{**{k: ln[k] for k in ("line_no", "item_code", "item_name", "category", "specification", "maker", "model_no", "uom_code",
                                            "need_by", "ship_to", "quality", "note")},
                     "qty": qty(ln["qty_milli"]), "qty_milli": ln["qty_milli"], "substitute_ok": bool(ln["substitute_ok"]),
                     "request_line": f"{pr_key(ln['request_id'])}/{ln['request_idx']}", "attrs": attrs.get(ln["line_no"], {})}
                    for ln in rfq_lines(c, r["company_id"], r["id"])]
    out["request_keys"] = sorted({ln["request_line"].split("/")[0] for ln in out["lines"]})
    out["suppliers"] = []
    for o in rows(c.execute("SELECT * FROM purchase_order WHERE company_id=? AND rfq_id=? ORDER BY id", (r["company_id"], r["id"]))):
        latest = c.execute("SELECT id FROM vendor_offer WHERE company_id=? AND order_id=? ORDER BY revision DESC LIMIT 1", (r["company_id"], o["id"])).fetchone()
        out["suppliers"].append({"order_id": o["id"], "name": o["name"], "supplier": o["partner_id"], "contact": o["contact_code"], "state": o["state"],
                                 "offer": offer_view(c, r["company_id"], latest[0]) if latest else None})
    out["attachments"] = files_of(c, r["company_id"], "rfq", r["id"])
    return out


def show(key: str, v) -> str:
    kind = next((f[3] for f in policy.REQUIRE + policy.RESPOND if f[0] == key), "text")
    return {"qty": lambda: str(qty(v)), "money": lambda: f"{v:,}원", "days": lambda: f"{v}일", "bool": lambda: "예" if v else "아니오"}.get(kind, lambda: str(v))()


def rfq_text(c, company: str, rfq_id: int) -> str:
    """공급사에게 보내는 견적요청 본문(정책 §6~§9). PR 번호 같은 내부 연결은 넣지 않는다."""
    r = one(c.execute("SELECT * FROM rfq WHERE company_id=? AND id=?", (company, rfq_id)))
    attrs = attrs_of(c, "rfq_attr", "rfq_id", company, rfq_id)
    st, plant = master(f"/internal/plants/{company}/{r['plant_code']}")
    t, yn = r["rfq_type"], (lambda b: "허용" if b else "불가")
    out = (["[긴급]"] if r["urgent"] else []) + [
        f"견적요청서 {r['name']} ({policy.TYPES[t]})", f"제목: {r['title']}",
        f"구매기업: {plant.get('company_name', '')} / 구매 담당자: {r['contact']}",
        f"요청일: {r['requested_on']} / 견적 제출 기한: {r['due_at']}",
        f"통화: {r['currency']}" + (f" / 지급 조건: {r['payment_terms']}" if r["payment_terms"] else "")]
    out += [f"요구 견적 유효기간: 견적 제출일로부터 {r['valid_days']}일 이상"] if r["valid_days"] else []
    out += [f"납품 조건: {r['delivery_terms']}"] if r["delivery_terms"] else []
    out += [f"부분 견적: {yn(r['partial_ok'])}"] + [f"{policy.LABELS[k]}: {show(k, v)}" for k, v in attrs.get(0, {}).items()]
    out += ["", "[구매 요청 품목]"]
    for ln in rfq_lines(c, company, rfq_id):
        out.append(" / ".join([f"{ln['line_no']}. {ln['item_name']}", ln["specification"], *([f"모델 {ln['model_no']}"] if ln["model_no"] else []),
                               *([f"제조사 {ln['maker']}"] if ln["maker"] else []), f"{qty(ln['qty_milli'])} {ln['uom_code']}",
                               f"요구 납기 {ln['need_by']}", f"납품 장소 {ln['ship_to']}", f"대체품 {yn(ln['substitute_ok'])}"]))
        extra = ([f"품질 요구사항 {ln['quality']}"] if ln["quality"] else []) + ([f"비고 {ln['note']}"] if ln["note"] else []) \
            + [f"{policy.LABELS[k]} {show(k, v)}" for k, v in attrs.get(ln["line_no"], {}).items()]
        if extra:
            out.append("    " + " / ".join(extra))
    i = list(policy.TYPES).index(t)
    more = [label + {"R": "*", "C": " (해당 시)"}.get(lv[i], "") for _, label, _, _, lv, _ in policy.RESPOND if lv[i] != "-"]
    out += ["", "[회신 항목] 품목마다 적어 주세요. 공급하지 않는 품목은 비워 두시면 됩니다.", ", ".join(policy.COMMON_RESPONSE)]
    out += [f"{policy.TYPES[t]} 추가 항목(* 꼭 적어 주세요): " + ", ".join(more)] if more else []
    if r["remark"]:
        out += ["", "[기타 견적 조건]"] + [f"- {x.strip()}" for x in r["remark"].splitlines() if x.strip()]
    if files := files_of(c, company, "rfq", rfq_id):
        out += ["", "[첨부]"] + [f"- {f['filename']} ({f['bytes'] / 1048576:.1f} MB)" if f["bytes"] >= 1048576 else f"- {f['filename']} ({f['bytes'] / 1024:.1f} KB)" for f in files]
    return "\n".join(out + ["", "본 견적요청은 발주를 보장하지 않습니다."])


@app.route("POST", "/purchase-requests/{key}/rfqs")
def create_rfqs(req):
    """지름길: 승인된 PR 의 잔량 품목으로 일반 물품 RFQ 를 바로 만들고 공급사별 발송 건을 만든다(제출 기한 3일 뒤 18:00)."""
    user = resolve_user(req)
    require_role(user, "buyer")
    data = req.json
    (suppliers,) = need(data, "suppliers")
    with store.write() as c:
        pr = load_pr(c, user, req.params["key"])
        lines = [{"request_key": pr_key(pr["id"]), "request_line": ln["line_no"], "line_no": ln["line_no"]}
                 for ln in pr_lines(c, user.company, pr["id"]) if ln["remaining_milli"] > 0 and (not data.get("line_nos") or ln["line_no"] in data["line_nos"])]
        if pr["pa_001"] != "30":
            raise HttpError(409, "2차 승인(구매팀)까지 끝난 요청만 견적요청할 수 있습니다.")
        if not lines:
            raise HttpError(409, "RFQ로 보낼 잔량이 없습니다.")
        made = make_rfq(c, user, {"rfq_type": "STANDARD", "title": pr["title"] or pr["reason"], "due_at": f"{date.today() + timedelta(days=3)} 18:00",
                                  "lines": lines, "suppliers": suppliers})
        return 201, {"request_key": pr_key(pr["id"]), "alternative_group": made["rfq"]["name"], "rfq_id": made["rfq"]["id"], "documents": made["documents"]}


# ---------- 공급사별 발송 건 ----------
def order_view(c, o: dict) -> dict:
    lines = rows(c.execute("SELECT l.line_no, l.request_id, l.request_idx, l.product_code AS item_code, r.item_name, r.specification, l.uom_code, l.qty_milli, "
                           "l.unit_minor, l.tax_bp, l.delivery_on, l.net_minor, l.tax_minor FROM purchase_order_line l "
                           "JOIN rfq_line r ON r.company_id=l.company_id AND r.rfq_id=? AND r.line_no=l.line_no "
                           "WHERE l.company_id=? AND l.order_id=? ORDER BY l.line_no", (o["rfq_id"], o["company_id"], o["id"])))
    keys: list = []
    for ln in lines:
        ln["qty"] = qty(ln["qty_milli"])
        k = pr_key(ln.pop("request_id"))
        ln["request_line"] = f"{k}/{ln['request_idx']}"
        keys += [] if k in keys else [k]
    award = one(c.execute("SELECT offer_id, actor, awarded_at FROM award WHERE company_id=? AND order_id=?", (o["company_id"], o["id"])))
    total_net = sum(ln["net_minor"] or 0 for ln in lines)
    total_tax = sum(ln["tax_minor"] or 0 for ln in lines)
    return {"order_id": o["id"], "name": o["name"], "request_key": keys[0] if keys else None, "request_keys": keys, "rfq_id": o["rfq_id"],
            "supplier": o["partner_id"], "contact": o["contact_code"], "alternative_group": o["alternative_group"], "state": o["state"],
            "currency": o["currency"], "confirmed_at": o["confirmed_at"], "lines": lines, "award": award,
            "total": {"net_minor": total_net, "tax_minor": total_tax, "gross_minor": total_net + total_tax}}


@app.route("GET", "/purchase-orders")
def list_orders(req):
    """발송 건·발주 목록(직원용 화면). state=draft,sent 처럼 쉼표로 여러 상태를 고른다."""
    user = resolve_user(req)
    sql, args = "SELECT * FROM purchase_order WHERE company_id=? AND plant_code=?", [user.company, user.plant]
    if req.query.get("state"):
        states = req.query["state"].split(",")
        sql += f" AND state IN ({','.join('?' * len(states))})"; args += states
    with store.read() as c:
        return [order_view(c, o) for o in rows(c.execute(sql + " ORDER BY id DESC", args))]


@app.route("GET", "/purchase-orders/{order_id}")
def get_order(req):
    user = resolve_user(req)
    with store.read() as c:
        o = load_order(c, user, req.params["order_id"])
        return {**order_view(c, o), "history": rows(c.execute(
            "SELECT actor, before_state, after_state, reason, happened_at FROM audit_event WHERE company_id=? AND entity='purchase_order' AND record_id=? ORDER BY id",
            (user.company, str(o["id"]))))}


@app.route("POST", "/purchase-orders/{order_id}/sent")
def mark_sent(req):
    user = resolve_user(req)
    require_role(user, "buyer")
    with store.write() as c:
        return _sent(c, user, req.params["order_id"], "견적요청 발송 처리")


def _sent(c, user, order_id, reason):
    o = load_order(c, user, order_id)
    if o["state"] == "draft":
        c.execute("UPDATE purchase_order SET state='sent' WHERE id=?", (o["id"],))
        audit(c, user, "purchase_order", str(o["id"]), "draft", "sent", reason)
    return order_view(c, load_order(c, user, order_id))


def on_mail_dispatched(c, event):
    """메일 서비스가 RFQ 메일 첫 발송에 성공했다 → 문서를 draft → sent 로."""
    d = event["data"]
    _sent(c, User(d["company"], d["plant"], d["login"], "", ""), str(d["order_id"]), f"견적요청 메일 {d['message_id']} 발송")


app.on_startup(lambda: consume(store, "vdf-purchase", ["vdf.mail.events"], {"MailDispatched": on_mail_dispatched}))


@app.route("GET", "/internal/purchase-orders/{order_id}")
def internal_order(req):
    """메일 서비스용. rfq_text = 공급사에게 보낼 견적요청 본문."""
    user = resolve_user(req)
    with store.read() as c:
        o = load_order(c, user, req.params["order_id"])
        return {**order_view(c, o), "rfq_text": rfq_text(c, user.company, o["rfq_id"])}


@app.route("GET", "/attachments/{att_id}")
def get_attachment(req):
    """첨부 내려받기. 소유 문서(PR·RFQ)를 열 수 있는 사람만."""
    user = resolve_user(req)
    with store.read() as c:
        a = one(c.execute("SELECT * FROM attachment WHERE id=? AND company_id=?", (int(req.params["att_id"]) if req.params["att_id"].isdigit() else -1, user.company)))
        if not a:
            raise HttpError(404, "첨부를 찾을 수 없습니다.")
        load_pr(c, user, pr_key(a["owner_id"])) if a["owner"] == "purchase_request" else load_rfq(c, user, a["owner_id"])
    return {"id": a["id"], "filename": a["filename"], "mime_type": a["mime_type"], "bytes": a["bytes"],
            "content_base64": base64.b64encode(a["content"]).decode()}


# ---------- 공급사 회신 견적 ----------
@app.route("POST", "/purchase-orders/{order_id}/offers")
def add_offer(req):
    """회신 견적(정책 §8). 응답하지 않은 품목은 공급 불가로 본다. 같은 발송 건에 다시 받으면 revision 이 오른다."""
    user = resolve_user(req)
    require_role(user, "buyer")
    with store.write() as c:
        return 201, offer_view(c, user.company, record_offer(c, user, req.params["order_id"], req.json))


def record_offer(c, user: User, order_id, data: dict, *, external=False) -> int:
    """회신 견적 한 건을 검사하고 저장한다. 직원 입력(add_offer)과 Ven:Fit 견적 내용 수신(receive_handoff)이 같이 쓴다."""
    lines = need(data, "lines")[0]
    number, valid_till = (data.get("external_number"), data.get("valid_till")) if external else need(data, "external_number", "valid_till")
    if not data.get("meets", True) and not str(data.get("exceptions", "")).strip():
        raise HttpError(400, "요구조건을 충족하지 않으면 예외 및 변경사항을 적어 주세요.")
    o = load_order(c, user, order_id)
    if o["state"] not in ("draft", "sent"):
        raise HttpError(409, f"{o['state']} 상태 문서에는 견적을 등록할 수 없습니다.")
    r = one(c.execute("SELECT * FROM rfq WHERE company_id=? AND id=?", (user.company, o["rfq_id"])))
    asked = {ln["line_no"]: ln for ln in rfq_lines(c, user.company, r["id"])}
    rattrs = attrs_of(c, "rfq_attr", "rfq_id", user.company, r["id"])
    head = policy.check(r["rfq_type"], policy.RESPOND, "header", data.get("attrs"), basis=rattrs.get(0, {}))
    got = {}
    for ln in lines:
        n = int(ln["order_line"])
        if n not in asked:
            raise HttpError(400, f"{n}번 품목은 이 견적요청에 없습니다.")
        if ln.get("is_substitute") and not asked[n]["substitute_ok"]:
            raise HttpError(409, f"{n}번 품목은 대체품을 받지 않습니다.")
        unit = ln.get("unit_minor") if external else int(ln["unit_minor"])
        tax = None if external else int(ln.get("tax_bp", 1000))
        got[n] = {"offered_milli": to_milli(ln, "offered_qty", "offered_milli", 0),
                  "unit_minor": policy.excl_tax(unit, tax) if not external and data.get("tax_included") else unit, "tax_bp": tax,
                  "delivery_on": ln["delivery_on"], "lead_days": ln.get("lead_days") if external else None,
                  "quoted_total_minor": ln.get("quoted_total_minor") if external else None,
                  "basis_qty_milli": ln.get("basis_qty_milli") if external else None,
                  "is_substitute": int(bool(ln.get("is_substitute"))), "offered_product": ln.get("offered_product", ""), "maker": ln.get("maker", ""),
                  "model_no": ln.get("model_no", ""), "moq_milli": to_milli(ln, "moq", "moq_milli"), "note": ln.get("note", ""),
                  "attrs": policy.check(r["rfq_type"], policy.RESPOND, "line", ln.get("attrs"), basis=rattrs.get(n, {}))}
    if not r["partial_ok"] and any(n not in got or got[n]["offered_milli"] < a["qty_milli"] for n, a in asked.items()):
        raise HttpError(409, "부분 견적을 받지 않는 견적요청입니다. 모든 품목을 요청 수량만큼 견적해야 합니다.")
    rev = c.execute("SELECT COALESCE(MAX(revision),0)+1 FROM vendor_offer WHERE company_id=? AND order_id=?", (user.company, o["id"])).fetchone()[0]
    cur = c.execute("INSERT INTO vendor_offer(company_id,order_id,revision,external_number,valid_till,attachment_id,source_ref,currency,payment_terms,shipping_minor,tax_included,meets,exceptions) "
                    "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (user.company, o["id"], rev, number, valid_till, data.get("attachment_id"), data.get("source_ref") if external else None, data.get("currency") or r["currency"],
                     data.get("payment_terms", ""), int(data.get("shipping_minor", 0)), int(bool(data.get("tax_included"))),
                     int(bool(data.get("meets", True))), data.get("exceptions", "")))
    oid = cur.lastrowid
    put_attrs(c, "offer_attr", "offer_id", user.company, oid, 0, head)
    for n, g in got.items():
        put_attrs(c, "offer_attr", "offer_id", user.company, oid, n, g.pop("attrs"))
        c.execute("INSERT INTO vendor_offer_line(company_id,offer_id,order_id,order_line,offered_milli,unit_minor,tax_bp,delivery_on,lead_days,quoted_total_minor,basis_qty_milli,is_substitute,offered_product,maker,model_no,moq_milli,note) "
                  "VALUES (:company,:offer,:order,:n,:offered_milli,:unit_minor,:tax_bp,:delivery_on,:lead_days,:quoted_total_minor,:basis_qty_milli,:is_substitute,:offered_product,:maker,:model_no,:moq_milli,:note)",
                  {"company": user.company, "offer": oid, "order": o["id"], "n": n, **g})
    audit(c, user, "vendor_offer", str(oid), None, f"rev{rev}", f"{o['name']} 회신 견적 등록")
    return oid


def offer_view(c, company: str, offer_id: int, request_id: int | None = None) -> dict:
    """회신 견적. request_id 를 주면 그 PR 의 품목만 담는다(여러 PR 을 묶은 RFQ 에서 Ven:Fit 이 PR 별로 볼 때)."""
    o = one(c.execute("SELECT v.*, h.partner_id AS supplier, h.rfq_id, r.name AS rfq_name, r.rfq_type FROM vendor_offer v "
                      "JOIN purchase_order h ON h.company_id=v.company_id AND h.id=v.order_id JOIN rfq r ON r.company_id=h.company_id AND r.id=h.rfq_id "
                      "WHERE v.company_id=? AND v.id=?", (company, offer_id)))
    sql = ("SELECT v.order_line, l.product_code AS item_code, q.item_name, l.request_id, l.request_idx, v.offered_milli, v.unit_minor, v.tax_bp, v.delivery_on, v.lead_days, v.quoted_total_minor, v.basis_qty_milli, "
           "v.is_substitute, v.offered_product, v.maker, v.model_no, v.moq_milli, v.note FROM vendor_offer_line v "
           "JOIN purchase_order_line l ON l.company_id=v.company_id AND l.order_id=v.order_id AND l.line_no=v.order_line "
           "JOIN rfq_line q ON q.company_id=l.company_id AND q.rfq_id=? AND q.line_no=l.line_no WHERE v.company_id=? AND v.offer_id=?")
    args = [o["rfq_id"], company, offer_id]
    if request_id is not None:
        sql += " AND l.request_id=?"; args.append(request_id)
    lines = rows(c.execute(sql + " ORDER BY v.order_line", args))
    attrs = attrs_of(c, "offer_attr", "offer_id", company, offer_id)
    keys = [pr_key(x[0]) for x in c.execute("SELECT DISTINCT request_id FROM purchase_order_line WHERE company_id=? AND order_id=? ORDER BY 1", (company, o["order_id"]))]
    net = tax = charges = 0
    for ln in lines:
        ln["offered"] = qty(ln["offered_milli"])
        ln["net_minor"] = (ln["offered_milli"] * ln["unit_minor"] + 500) // 1000 if ln["unit_minor"] is not None else None
        ln["tax_minor"] = (ln["net_minor"] * ln["tax_bp"] + 5000) // 10000 if ln["net_minor"] is not None and ln["tax_bp"] is not None else None
        ln["is_substitute"] = bool(ln["is_substitute"])
        ln["request_line"] = f"{pr_key(ln.pop('request_id'))}/{ln['request_idx']}"
        ln["attrs"] = attrs.get(ln["order_line"], {})
        net = net + ln["net_minor"] if net is not None and ln["net_minor"] is not None else None
        tax = tax + ln["tax_minor"] if tax is not None and ln["tax_minor"] is not None else None
        charges += sum(v for k, v in ln["attrs"].items() if k.endswith("_minor"))
    latest = c.execute("SELECT MAX(revision) FROM vendor_offer WHERE company_id=? AND order_id=?", (company, o["order_id"])).fetchone()[0]
    return {"offer_id": o["id"], "order_id": o["order_id"], "supplier": o["supplier"], "request_key": pr_key(request_id) if request_id else (keys[0] if keys else None),
            "request_keys": keys, "rfq": o["rfq_name"], "rfq_type": o["rfq_type"],
            "revision": o["revision"], "is_latest": o["revision"] == latest, "external_number": o["external_number"],
            "valid_till": o["valid_till"], "attachment_id": o["attachment_id"], "source_ref": o["source_ref"], "received_at": o["received_at"],
            "currency": o["currency"], "payment_terms": o["payment_terms"], "shipping_minor": o["shipping_minor"], "tax_included": bool(o["tax_included"]),
            "meets": bool(o["meets"]), "exceptions": o["exceptions"], "attrs": attrs.get(0, {}),
            "lines": lines, "total": {"net_minor": net, "tax_minor": tax, "gross_minor": net + tax if net is not None and tax is not None else None, "charges_minor": charges + o["shipping_minor"]}}


@app.route("GET", "/purchase-requests/{key}/offers")
def compare_offers(req):
    """견적 비교용. 이 PR 품목이 든 발송 건마다 최신 회신 견적 한 건씩, 이 PR 품목만."""
    user = resolve_user(req)
    with store.read() as c:
        pr = load_pr(c, user, req.params["key"])
        latest = rows(c.execute(
            "SELECT v.id FROM vendor_offer v JOIN purchase_order h ON h.company_id=v.company_id AND h.id=v.order_id "
            "WHERE h.company_id=? AND h.state<>'cancel' AND EXISTS(SELECT 1 FROM purchase_order_line l WHERE l.company_id=h.company_id AND l.order_id=h.id AND l.request_id=?) "
            "AND v.revision=(SELECT MAX(revision) FROM vendor_offer x WHERE x.company_id=v.company_id AND x.order_id=v.order_id) ORDER BY h.id", (user.company, pr["id"])))
        offers = [offer_view(c, user.company, r["id"], pr["id"]) for r in latest]
        return {"request_key": pr_key(pr["id"]), "need_by": pr["need_by"], "offers": [o for o in offers if o["lines"]]}


def external_offer_view(c, company, offer_id):
    quote = offer_view(c, company, offer_id)
    lines = [{**{field: line[field] for field in ("quoted_total_minor", "basis_qty_milli", "unit_minor", "delivery_on", "lead_days")},
              "erp_line_ref": line["order_line"], "request_line": line["request_idx"],
              "offered_qty_milli": line["offered_milli"]} for line in quote["lines"]]
    return {**{field: quote[field] for field in ("revision", "currency", "source_ref", "external_number", "valid_till")}, "lines": lines}


@app.route("POST", "/purchase-requests/{key}/quotes")
def register_external_quote(req):
    user = resolve_user(req)
    require_role(user, "buyer")
    data = quote_input(req.json, "supplier", "external_number", "unit_minor")
    with store.read() as c:
        key = pr_key(load_pr(c, user, req.params["key"])["id"])

    def save(c, prior):
        pr = load_pr(c, user, key)
        if pr["pa_001"] != "30":
            raise HttpError(422, "2차 승인된 PR만 견적을 접수합니다.", code="REQUEST_NOT_APPROVED")
        source = {row["line_no"]: row for row in pr_lines(c, user.company, pr["id"])}
        for line in data["lines"]:
            n = line["request_line"]
            if n not in source:
                raise HttpError(422, "PR에 없는 품목행입니다.", code="REQUEST_LINE_NOT_FOUND", request_line=n)
        try:
            if prior is None:
                status, suppliers = call(URLS["master"], "GET", "/suppliers", {"X-Erp-User": user.header})
                if status != 200:
                    raise HttpError(502, "기준정보 서비스 응답 오류")
                supplier = next((row for row in suppliers if row["code"] == data["vendor"] and row["active"]), None)
                if not supplier or not supplier["contacts"]:
                    raise HttpError(422, "사용 가능한 거래처 담당자가 없습니다.", code="SUPPLIER_UNAVAILABLE")
                made = make_rfq(c, user, {"title": f"{key} 외부 견적", "currency": data["currency"],
                                         "due_at": f"{date.today()} 23:59",
                                         "suppliers": [{"supplier": data["vendor"], "contact": supplier["contacts"][0]["code"]}],
                                         "lines": [{"request_key": key, "request_line": row["request_line"],
                                                    "line_no": row["request_line"]} for row in data["lines"]]})
                order_id = made["documents"][0]["order_id"]
            else:
                current = offer_view(c, user.company, prior)
                if not current["is_latest"]:
                    raise HttpError(409, "최신 견적판을 지정해 주세요.", code="QUOTE_VERSION_CONFLICT")
                order_id = current["order_id"]
            order = load_order(c, user, order_id)
            if order["currency"] != data["currency"]:
                raise HttpError(422, "공급사 문서의 통화와 일치해야 합니다.", code="QUOTE_CURRENCY_MISMATCH")
            order_lines = {row["request_idx"]: row["line_no"] for row in rows(c.execute(
                "SELECT request_idx,line_no FROM purchase_order_line WHERE company_id=? AND order_id=? AND request_id=?",
                (user.company, order_id, pr["id"])))}
            lines = []
            for line in data["lines"]:
                n = line["request_line"]
                if n not in order_lines:
                    raise HttpError(422, "공급사 문서에 없는 품목행입니다.", code="QUOTE_LINE_NOT_FOUND", request_line=n)
                lines.append({**line, "order_line": order_lines[n], "offered_milli": line["offered_qty_milli"],
                              "basis_qty_milli": source[n]["requested_milli"]})
            return record_offer(c, user, order_id, {**data, "lines": lines}, external=True)
        except HttpError as exc:
            if exc.status not in (400, 409) or exc.extra.get("code"):
                raise
            raise HttpError(422, exc.message, code="QUOTE_REJECTED", **exc.extra) from exc

    return receive_quote(store, (user.company, user.plant), key, data, save,
                         lambda c, offer_id: external_offer_view(c, user.company, offer_id))


@app.route("GET", "/integration-documents/quote/{external_ref}")
def get_external_quote_receipt(req):
    user = resolve_user(req)
    require_role(user, "buyer")
    return get_receipt(store, (user.company, user.plant), req.params["external_ref"],
                       lambda c, offer_id: external_offer_view(c, user.company, offer_id))


# ---------- 추천 견적 수신 (벤핏 쓰기 지점 2) ----------
@app.route("POST", "/quote-handoffs")
def receive_handoff(req):
    """수행계획서 v1.0 시나리오 07 / FR-15: 추천 업체 전부의 견적을 순위(배열 순서)와 함께 받는다. 둘 중 하나만 보낸다.
    - offer_ids: ERP 에 이미 등록된 회신 견적 ID.
    - offers: Ven:Fit 이 받은 공급사 견적 내용. 견적요청서와 공급사별 발송 건을 만들고 회신 견적으로 기록한다
      (SAP Ariba 연동이 S/4HANA 에 공급사 견적을 만드는 것과 같은 자리). 직원은 이 견적으로 바로 발주할 수 있다.
    발주는 만들지 않는다. 같은 approval_key 로 같은 내용을 다시 보내면 처음 결과를, 다른 내용이면 409."""
    user = resolve_user(req)
    require_role(user, "buyer")
    data = req.json
    key, approval_key, reason = need(data, "request_key", "approval_key", "selection_reason")
    offer_ids, offers = data.get("offer_ids"), data.get("offers")
    if (offer_ids is None) == (offers is None):
        raise HttpError(400, "offer_ids(등록된 견적 ID)와 offers(견적 내용) 중 하나만 보내 주세요.")
    if not isinstance(offers if offer_ids is None else offer_ids, list) or not (offer_ids or offers):
        raise HttpError(400, "offer_ids 는 견적 ID 배열, offers 는 견적 배열이어야 합니다.")
    with store.write() as c:
        pr = load_pr(c, user, key)
        if pr["pa_001"] != "30":
            raise HttpError(409, "2차 승인(구매팀)까지 끝난 요청만 추천 견적을 받을 수 있습니다.")
        prev = one(c.execute("SELECT * FROM quote_handoff WHERE company_id=? AND approval_key=?", (user.company, approval_key)))
        sent = fingerprint([pr_key(pr["id"]), offers if offer_ids is None else [str(x) for x in offer_ids]])
        if prev:
            if prev["content_hash"] != sent:
                raise HttpError(409, "같은 approval_key 로 다른 내용이 이미 전송되었습니다.")
            return 200, handoff_view(c, user.company, approval_key, replay=True)
        wanted = [str(x) for x in (offer_ids if offers is None else record_handoff_offers(c, user, pr, offers))]
        if len(set(wanted)) != len(wanted):
            raise HttpError(400, "같은 견적이 두 번 들어 있습니다.")
        for oid in wanted:
            ov = one(c.execute("SELECT v.revision, v.order_id, h.state FROM vendor_offer v JOIN purchase_order h ON h.company_id=v.company_id AND h.id=v.order_id "
                               "WHERE v.company_id=? AND v.id=? AND EXISTS(SELECT 1 FROM vendor_offer_line x JOIN purchase_order_line l ON l.company_id=x.company_id "
                               "AND l.order_id=x.order_id AND l.line_no=x.order_line WHERE x.company_id=v.company_id AND x.offer_id=v.id AND l.request_id=?)",
                               (user.company, int(oid) if oid.isdigit() else -1, pr["id"])))
            if not ov:
                raise HttpError(400, f"이 요청의 견적이 아닙니다: {oid}")
            latest = c.execute("SELECT MAX(revision) FROM vendor_offer WHERE company_id=? AND order_id=?", (user.company, ov["order_id"])).fetchone()[0]
            if ov["revision"] != latest or ov["state"] == "cancel":
                raise HttpError(409, f"최신 견적이 아니거나 취소된 문서입니다: {oid}")
        day = f"QH-{date.today():%Y%m%d}-"  # 견적요청서 번호(RFQ-…)와 같은 방식: 그날 몇 번째인가
        n = c.execute("SELECT count(*) FROM quote_handoff WHERE company_id=? AND receipt_no LIKE ?", (user.company, day + "%")).fetchone()[0]
        c.execute("INSERT INTO quote_handoff(company_id,plant_code,approval_key,request_key,actor,selection_reason,content_hash,receipt_no) VALUES (?,?,?,?,?,?,?,?)",
                  (user.company, user.plant, approval_key, pr_key(pr["id"]), user.login, reason, sent, f"{day}{n + 1:03d}"))
        c.executemany("INSERT INTO quote_handoff_offer VALUES (?,?,?,?)", [(user.company, approval_key, oid, i) for i, oid in enumerate(wanted, 1)])
        audit(c, user, "quote_handoff", approval_key, None, "received", f"{pr_key(pr['id'])} 추천 견적 {len(wanted)}건 수신")
        return 201, handoff_view(c, user.company, approval_key, replay=False)


def record_handoff_offers(c, user: User, pr: dict, offers: list) -> list[int]:
    """Ven:Fit 이 보낸 견적 내용을 ERP 문서로 남긴다: 견적요청서 하나 + 공급사별 발송 건(sent) + 회신 견적. 회신 견적 ID 를 순서대로 돌려준다.
    품목은 request_line(PR 줄 번호)으로 가리키고, 견적요청서 줄 번호도 같은 번호로 둔다. ERP 에 없는 공급사·품목은 400.
    shortcut: 새 approval_key 로 다시 보내면 견적요청서가 하나 더 생긴다. 기존 발송 건에 revision 으로 쌓아야 하면 바꾼다."""
    key = pr_key(pr["id"])
    nos = sorted({int(ln.get("request_line", 0)) for off in offers for ln in off.get("lines", [])})
    made = make_rfq(c, user, {"title": f"Ven:Fit 추천 견적 {key}", "due_at": f"{date.today()} 23:59",
                              "lines": [{"request_key": key, "request_line": n, "line_no": n} for n in nos],
                              "suppliers": [{"supplier": need(off, "supplier")[0], "contact": off.get("contact", "S1")} for off in offers]})
    out = []
    for off, doc in zip(offers, made["documents"]):
        _sent(c, user, doc["order_id"], "Ven:Fit 으로 견적요청·회신")
        out.append(record_offer(c, user, doc["order_id"], {**off, "lines": [{**ln, "order_line": ln.get("request_line")} for ln in off.get("lines", [])]}))
    return out


def handoff_view(c, company: str, approval_key: str, replay: bool) -> dict:
    h = one(c.execute("SELECT * FROM quote_handoff WHERE company_id=? AND approval_key=?", (company, approval_key)))
    offers = rows(c.execute("SELECT native_offer_key, rank FROM quote_handoff_offer WHERE company_id=? AND approval_key=? ORDER BY rank", (company, approval_key)))
    return {"receipt_no": h["receipt_no"], "approval_key": approval_key, "request_key": h["request_key"], "actor": h["actor"], "selection_reason": h["selection_reason"],
            "received_at": h["created_at"], "replay": replay,
            "offers": [{"rank": o["rank"], **offer_view(c, company, int(o["native_offer_key"]), pr_id(h["request_key"]))} for o in offers]}


@app.route("GET", "/quote-handoffs")
def list_handoffs(req):
    user = resolve_user(req)
    with store.read() as c:
        sql = "SELECT approval_key FROM quote_handoff WHERE company_id=? AND plant_code=?"
        args: list = [user.company, user.plant]
        if req.query.get("request_key"):
            sql += " AND request_key=?"; args.append(req.query["request_key"].upper())
        return [handoff_view(c, user.company, r["approval_key"], replay=False) for r in rows(c.execute(sql + " ORDER BY created_at", args))]


# ---------- 발주 확정·취소 (ERP 구매 담당자의 일) ----------
@app.route("POST", "/purchase-orders/{order_id}/award")
def award(req):
    """선택한 견적으로 같은 문서를 발주(purchase)로 바꾼다. lines 로 품목별 수량을 줄일 수 있다(부분 발주, 수량을 안 적으면 견적 수량).
    미등록 자재 품목은 lines[].item_code 로 기준정보의 자재코드를 지정해야 발주할 수 있다."""
    user = resolve_user(req)
    require_role(user, "buyer")
    data = req.json
    (offer_id,) = need(data, "offer_id")
    with store.write() as c:
        o = load_order(c, user, req.params["order_id"])
        if o["state"] not in ("draft", "sent"):
            raise HttpError(409, f"{o['state']} 상태 문서는 발주할 수 없습니다.")
        offer = one(c.execute("SELECT * FROM vendor_offer WHERE company_id=? AND id=? AND order_id=?", (user.company, int(offer_id), o["id"])))
        if not offer:
            raise HttpError(400, "이 문서의 견적이 아닙니다.")
        latest = c.execute("SELECT MAX(revision) FROM vendor_offer WHERE company_id=? AND order_id=?", (user.company, o["id"])).fetchone()[0]
        if offer["revision"] < latest:
            raise HttpError(409, f"rev{offer['revision']} 견적은 rev{latest}로 바뀌었습니다. 최신 견적으로 발주하세요.")
        olines = {r["order_line"]: r for r in rows(c.execute("SELECT * FROM vendor_offer_line WHERE company_id=? AND offer_id=?", (user.company, offer["id"])))}
        given = {int(ln["order_line"]): ln for ln in data.get("lines", [])}
        wanted = {n: to_milli(ln, "qty", "qty_milli", (olines.get(n) or {}).get("offered_milli", 0)) for n, ln in given.items()} if given \
            else {k: v["offered_milli"] for k, v in olines.items()}
        if not any(v > 0 for v in wanted.values()):
            raise HttpError(400, "발주 수량이 모두 0입니다.")
        plines = {r["line_no"]: r for r in rows(c.execute("SELECT * FROM purchase_order_line WHERE company_id=? AND order_id=?", (user.company, o["id"])))}
        for n, m in wanted.items():
            if m and n not in olines:
                raise HttpError(400, f"{n}번 라인에 견적이 없습니다.")
            if m > (olines.get(n) or {}).get("offered_milli", 0):
                raise HttpError(409, f"{n}번 라인: 견적 수량보다 많이 발주할 수 없습니다.")
            if m and (olines[n]["unit_minor"] is None or olines[n]["delivery_on"] is None):
                raise HttpError(409, f"{n}번 라인의 단가와 납기일을 확인한 뒤 발주하세요.")
            code = (given.get(n) or {}).get("item_code")
            if m and code and code != plines[n]["product_code"]:
                if item_info(user.company, code)["uom_code"] != plines[n]["uom_code"]:
                    raise HttpError(409, f"{n}번 라인: 자재 {code}의 단위가 요청 단위({plines[n]['uom_code']})와 다릅니다.")
                c.execute("UPDATE purchase_order_line SET product_code=? WHERE company_id=? AND order_id=? AND line_no=?", (code, user.company, o["id"], n))
                c.execute("UPDATE rfq_line SET item_code=? WHERE company_id=? AND rfq_id=? AND line_no=?", (code, user.company, o["rfq_id"], n))
            elif m and not plines[n]["product_code"]:
                raise HttpError(409, f"{n}번 라인은 미등록 자재입니다. 기준정보에 자재를 등록하고 lines[].item_code 로 지정해 발주하세요.")
        place(c, user, o, {n: (m, olines[n]["unit_minor"], olines[n]["tax_bp"] if olines[n]["tax_bp"] is not None else 1000,
                               olines[n]["delivery_on"]) for n, m in wanted.items() if m})
        c.execute("INSERT INTO award(company_id,order_id,offer_id,actor) VALUES (?,?,?,?)", (user.company, o["id"], offer["id"], user.login))
        audit(c, user, "purchase_order", str(o["id"]), o["state"], "purchase", f"견적 {offer['id']}로 발주 확정")
        emit(c, "vdf.purchase.events", "PurchaseOrderAwarded", o["id"], {"company": user.company, "order_id": o["id"], "offer_id": offer["id"]})
        return order_view(c, load_order(c, user, str(o["id"])))


def place(c, user: User, o: dict, prices: dict):
    """발주 확정 공통. prices = {라인: (수량 milli, 단가, 세율 bp, 납기)}, 빠진 라인은 0으로 둔다. 요청 잔량을 넘으면 409."""
    req_lines: dict = {}
    for pl in rows(c.execute("SELECT * FROM purchase_order_line WHERE company_id=? AND order_id=?", (user.company, o["id"]))):
        m, unit, tax, due = prices.get(pl["line_no"], (0, None, None, None))
        if pl["request_id"] not in req_lines:
            req_lines[pl["request_id"]] = {ln["line_no"]: ln for ln in pr_lines(c, user.company, pl["request_id"], exclude_order=o["id"])}
        rl = req_lines[pl["request_id"]][pl["request_idx"]]
        if m > rl["remaining_milli"]:
            raise HttpError(409, f"요청 {pr_key(pl['request_id'])}/{pl['request_idx']} 잔량({qty(rl['remaining_milli'])})보다 많이 발주할 수 없습니다.",
                            remaining=qty(rl["remaining_milli"]), requested=qty(m))
        c.execute("UPDATE purchase_order_line SET qty_milli=?, unit_minor=?, tax_bp=?, delivery_on=? WHERE company_id=? AND order_id=? AND line_no=?",
                  (m, unit, tax, due, user.company, o["id"], pl["line_no"]))
    c.execute("UPDATE purchase_order SET state='purchase', confirmed_at=CURRENT_TIMESTAMP WHERE id=?", (o["id"],))


@app.route("POST", "/purchase-orders/{order_id}/confirm")
def confirm(req):
    """회신 견적 없이 바로 발주 확정. 단가는 거래처 단가표에서 오늘 유효하고
    최소 수량을 채우는 것 중 최소 수량이 가장 큰 것, 같으면 싼 것."""
    user = resolve_user(req)
    require_role(user, "buyer")
    today = date.today()
    with store.read() as c:
        o = load_order(c, user, req.params["order_id"])
        plines = rows(c.execute("SELECT * FROM purchase_order_line WHERE company_id=? AND order_id=? AND qty_milli>0", (user.company, o["id"])))
    if not plines:
        raise HttpError(400, "발주할 수량이 있는 라인이 없습니다.")
    prices = {}
    for pl in plines:
        if not pl["product_code"]:
            raise HttpError(409, f"{pl['line_no']}번 라인은 미등록 자재라 단가표가 없습니다. 회신 견적을 등록해 발주하세요.")
        st, found = call(URLS["master"], "GET", "/prices?" + urlencode({"supplier": o["partner_id"], "item": pl["product_code"], "on": today.isoformat()}),
                         {"X-Erp-User": user.header})
        ok = [p for p in (found if st == 200 else []) if p["currency"] == o["currency"] and p["minimum_qty_milli"] <= pl["qty_milli"]]
        if not ok:
            raise HttpError(409, f"{pl['line_no']}번 라인 {pl['product_code']}: {o['partner_id']} 단가표에 오늘 쓸 수 있는 단가가 없습니다. 회신 견적을 등록해 확정하세요.")
        p = min(ok, key=lambda p: (-p["minimum_qty_milli"], p["unit_minor"]))
        # shortcut: 세율은 부가세 10% 고정 → 품목별 세금 설정이 생기면 거기서 읽는다
        prices[pl["line_no"]] = (pl["qty_milli"], p["unit_minor"], 1000, (today + timedelta(days=p["lead_days"])).isoformat())
    with store.write() as c:
        o = load_order(c, user, req.params["order_id"])
        if o["state"] not in ("draft", "sent"):
            raise HttpError(409, f"{o['state']} 상태 문서는 발주할 수 없습니다.")
        place(c, user, o, prices)
        audit(c, user, "purchase_order", str(o["id"]), o["state"], "purchase", "단가표 단가로 바로 발주 확정")
        emit(c, "vdf.purchase.events", "PurchaseOrderConfirmed", o["id"], {"company": user.company, "order_id": o["id"]})
        return order_view(c, load_order(c, user, str(o["id"])))


@app.route("POST", "/purchase-orders/{order_id}/cancel")
def cancel(req):
    user = resolve_user(req)
    require_role(user, "buyer")
    with store.write() as c:
        o = load_order(c, user, req.params["order_id"])
        if o["state"] == "cancel":
            return order_view(c, o)
        c.execute("UPDATE purchase_order SET state='cancel' WHERE id=?", (o["id"],))
        audit(c, user, "purchase_order", str(o["id"]), o["state"], "cancel", req.json.get("reason", "취소"))
        emit(c, "vdf.purchase.events", "PurchaseOrderCancelled", o["id"], {"company": user.company, "order_id": o["id"]})
        return order_view(c, load_order(c, user, str(o["id"])))


@app.route("GET", "/purchase-history")
def history(req):
    """발주 확정 이력. 벤핏이 기존 거래처 실적과 직전 단가를 볼 때 쓴다."""
    user = resolve_user(req)
    sql = ("SELECT h.id AS order_id, h.name, h.partner_id AS supplier, l.request_id, l.product_code AS item_code, l.qty_milli, l.unit_minor, "
           "l.tax_bp, l.delivery_on, COALESCE(a.awarded_at, h.confirmed_at) AS awarded_at FROM purchase_order_line l JOIN purchase_order h ON h.company_id=l.company_id AND h.id=l.order_id "
           "LEFT JOIN award a ON a.company_id=h.company_id AND a.order_id=h.id WHERE h.company_id=? AND h.state='purchase' AND l.qty_milli>0")
    args: list = [user.company]
    if req.query.get("item"):
        sql += " AND l.product_code=?"; args.append(req.query["item"])
    if req.query.get("supplier"):
        sql += " AND h.partner_id=?"; args.append(req.query["supplier"])
    with store.read() as c:
        out = rows(c.execute(sql + " ORDER BY COALESCE(a.awarded_at, h.confirmed_at) DESC", args))
    for r in out:
        r["qty"] = qty(r["qty_milli"]); r["request_key"] = pr_key(r.pop("request_id"))
    return out
