"""도담푸드 구매 서비스 (K-ERP 참고 모델): 청구품의 → (견적요청서 → 공급사 응답) → 발주.

벤핏이 쓰는 곳: 청구품의 등록(POST .../approval-requests, submit=true 면 상신까지), 견적 기록(.../quotes), 단가확정 기록(.../selections).
발주는 ERP 구매 담당자의 일이다(단가확정 건은 발주등록에서 불러온다). 단가 출처 다섯 가지와 잔량 규칙을 여기서 강제한다.
청구품의 항목과 견적요청서(RFQ)는 Ven:Fit 가상 고객사 구매요청서 양식과 RFQ 작성 정책(policy.py)을 따른다(2026-12-07).
"""
import base64
import json
import re
from datetime import date, datetime
from pathlib import Path

from dodam.common import COMPANY, MST, PRC_FIX, PUR_ORD, PUR_REQ, RCV, RFQ, SEED_ENV, URLS, authorize, db_env, master
from dodam.purchase import policy
from kit.events import consume
from kit.quote_receipts import get_receipt, quote_input, receive_quote, reference
from kit.web import App, HttpError, Store, call, fingerprint, need, objs, one, qty, rows, scalars

store = Store(db_env("purchase"), Path(__file__).parent, "dodam-purchase.sqlite3", SEED_ENV)
app = App("dodam-purchase")
app.on_startup(store.init)


@app.on_startup
def ensure_rfq_policy():
    """작성 정책 버전이 하나도 없으면 policy.py 의 기본값(정책 문서)으로 버전 1을 만든다.
    기본값을 policy.py 한 곳에만 두려고(VDF와 같은 표인지 테스트가 본다) bootstrap.sql 대신 여기서 넣는다."""
    with store.write() as c:
        if not c.execute("SELECT 1 FROM rfq_policy WHERE company_code=?", (COMPANY,)).fetchone():
            save_policy(c, "SYSTEM", "정책 문서 기본값", {f[0]: f[4] for f in policy.REQUIRE}, {f[0]: f[4] for f in policy.RESPOND})


DOC_TYPES = {"ZMNT": "설비 유지보수 자재", "ZCON": "일반 소모품", "ZCAP": "설비·자산", "ZDEV": "신규 개발 부품"}
ACTIONS = {"create": "작성", "submit": "상신", "approve": "승인", "reject": "반려", "close": "종결", "assign": "자재지정", "delete": "삭제"}
MAX_FILE = 4 * 1024 * 1024


def on_stock_posted(c, event):
    """입고 서비스가 재고에 반영했다 → 발주 라인별 반영 수량 사본에 기록한다."""
    d = event["data"]
    c.execute("INSERT OR IGNORE INTO order_line_receipt VALUES (?,?,?,?,?,?,?)",
              (COMPANY, d["site"], d["order_no"], d["order_line"], d["receipt_no"], d["qty_milli"], d["posted_at"]))


app.on_startup(lambda: consume(store, "dodam-purchase", ["dodam.receiving.events"], {"StockPosted": on_stock_posted}))


def now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def next_no(c, table: str, col: str, prefix: str, site: str, day: str, sep: str = "") -> str:
    base = f"{prefix}{sep}{day.replace('-', '')}{sep}"
    # 테이블·열 이름은 코드의 고정 목록, 값은 바인딩
    # nosemgrep: sqlalchemy-execute-raw-query
    n = c.execute(f"SELECT count(DISTINCT {col}) FROM {table} WHERE company_code=? AND site_code=? AND {col} LIKE ?", (COMPANY, site, base + "%")).fetchone()[0]
    return f"{base}{n + 1:03d}"


def to_milli(ln: dict, qty_key="qty", milli_key="qty_milli", default=0):
    if ln.get(milli_key) is not None:
        return int(ln[milli_key])
    if ln.get(qty_key) in (None, ""):
        return default
    return int(round(float(ln[qty_key]) * 1000))


def load_request(c, site: str, no: str) -> dict:
    r = one(c.execute("SELECT * FROM approval_request WHERE company_code=? AND site_code=? AND request_no=?", (COMPANY, site, no)))
    if not r:
        raise HttpError(404, "청구품의를 찾을 수 없습니다.")
    return r


def log_event(c, site: str, no: str, action: str, emp: str, comment: str = ""):
    seq = c.execute("SELECT COALESCE(MAX(seq),0)+1 FROM approval_request_event WHERE company_code=? AND site_code=? AND request_no=?",
                    (COMPANY, site, no)).fetchone()[0]
    c.execute("INSERT INTO approval_request_event(company_code,site_code,request_no,seq,action,emp,happened_at,comment) VALUES (?,?,?,?,?,?,?,?)",
              (COMPANY, site, no, seq, action, emp, now(), comment))


def add_files(c, site: str, emp: str, owner: str, owner_no: str, data: dict, line_no: int = 0):
    for f in objs(data, "attachments"):
        scalars(f, "filename", "mime_type")
        filename, mime, content = need(f, "filename", "mime_type", "content_base64")
        try:
            blob = base64.b64decode(content, validate=True)
        except ValueError:
            raise HttpError(400, f"첨부 {filename}: content_base64 가 올바르지 않습니다.")
        if len(blob) > MAX_FILE:
            raise HttpError(413, f"첨부 {filename}: 파일 하나에 4MB까지 올릴 수 있습니다.")
        c.execute("INSERT INTO attachment(company_code,site_code,owner,owner_no,line_no,filename,mime_type,content,uploaded_by) VALUES (?,?,?,?,?,?,?,?,?)",
                  (COMPANY, site, owner, owner_no, line_no, filename, mime, blob, emp))


def files_of(c, site: str, owner: str, owner_no: str) -> list[dict]:
    return rows(c.execute("SELECT id, line_no, filename, mime_type, bytes, uploaded_by, uploaded_at FROM attachment "
                          "WHERE company_code=? AND site_code=? AND owner=? AND owner_no=? ORDER BY line_no, id", (COMPANY, site, owner, owner_no)))


def attrs_of(c, table: str, cond: str, args) -> dict:
    """유형별 항목 값을 {line_no: {field: value}} 로. line_no 0 은 헤더."""
    out: dict = {}
    for line_no, field, value in c.execute(f"SELECT line_no, field, value FROM {table} WHERE {cond}", args):
        out.setdefault(line_no, {})[field] = value
    return out


def put_attrs(c, table: str, keys: dict, line_no: int, values: dict):
    cols = [*keys, "line_no", "field", "value"]
    c.executemany(f"INSERT INTO {table}({','.join(cols)}) VALUES ({','.join('?' * len(cols))})",
                  [(*keys.values(), line_no, k, v) for k, v in values.items()])


def permitted(site: str, emp: str, menu: str, action: str) -> bool:
    """권한이 있는지만 본다(없거나 사업장이 없으면 False). 응답 일부를 권한에 따라 빼거나 다른 사업장 자료를 참조할 때 쓴다."""
    status, res = master(f"/internal/permissions/{site}/{emp}/{menu}/{action}")
    if status not in (200, 403, 404):
        raise HttpError(502, "기준정보 서비스 응답 오류")
    return status == 200 and bool(res["allowed"])


def issued_milli(c, site: str, cond: str, args) -> int:
    """취소되지 않은 발주의 발주 수량 합계. 종결된 발주도 낸 수량만큼 센다."""
    return c.execute(
        "SELECT COALESCE(SUM(l.ordered_qty_milli),0) FROM purchase_order_line l JOIN purchase_order h "
        "ON h.company_code=l.company_code AND h.site_code=l.site_code AND h.order_no=l.order_no "
        f"WHERE l.company_code=? AND l.site_code=? AND {cond} AND h.order_state='issued'", (COMPANY, site, *args)).fetchone()[0]


def ordered_milli(c, site: str, no: str, line: int) -> int:
    return issued_milli(c, site, "l.source_request=? AND l.source_request_line=?", (no, line))


def request_lines(c, site, no):
    return rows(c.execute("SELECT line_no, item_code, requested_qty_milli, item_name, spec, uom_code, need_by, equipment, note, "
                          "deleted_at, deleted_by, deletion_reason FROM approval_request_line "
                          "WHERE company_code=? AND site_code=? AND request_no=? ORDER BY line_no", (COMPANY, site, no)))


def line_items(data: dict) -> list[dict]:
    """필수 품목행. objs 는 거짓값({}·false·0)을 빈 배열로 읽으므로 비었으면 여기서 400."""
    lines = objs(data, "lines")
    if not lines:
        raise HttpError(400, "lines 에 품목행이 하나 이상 필요합니다.")
    return lines


def request_view(c, r: dict, detail: bool, selections: bool = False) -> dict:
    """selections: 상세에 단가확정 건(확정 거래처·단가·사유)을 넣을지. 그 사업장의 PRC_FIX/read 가 있을 때만 True 로 부른다."""
    site, no = r["site_code"], r["request_no"]
    lines = request_lines(c, site, no)
    for ln in lines:
        o = ordered_milli(c, site, no, ln["line_no"])
        at, by, reason = ln.pop("deleted_at"), ln.pop("deleted_by"), ln.pop("deletion_reason")
        left = 0 if at else ln["requested_qty_milli"] - o
        # mock 가정: 삭제 정보는 종결과 같은 형식으로 보여 준다.
        ln.update(deleted={"at": at, "by": by, "reason": reason} if at else None,
                  ordered_qty_milli=o, remaining_qty_milli=left, requested=qty(ln["requested_qty_milli"]),
                  ordered=qty(o), remaining=qty(left), need_by=ln["need_by"] or r["need_by"])
        if detail and ln["item_code"]:
            st, it = master(f"/internal/items/{ln['item_code']}")
            if st == 200:
                ln.update(item_name=it["name"], spec=it["spec"], uom_code=it["uom_code"])
    out = {"site": site, "request_no": no, "requested_by": r["requested_by"], "requested_on": r["requested_on"], "need_by": r["need_by"],
           "reason": r["reason"], "approval_state": r["approval_state"], "approved_by": r["approved_by"], "approved_at": r["approved_at"],
           "closed": None if not r["closed_at"] else {"at": r["closed_at"], "by": r["closed_by"], "reason": r["closure_reason"]},
           "title": r["title"] or r["reason"], "doc_type": {"code": r["doc_type"], "label": DOC_TYPES[r["doc_type"]]}, "dept": r["dept"],
           "purchasing_org": r["purchasing_org"], "remark": r["remark"], "lines": lines}
    if lines and all(ln["deleted"] for ln in lines):
        out["deleted"] = max((ln["deleted"] for ln in lines), key=lambda d: d["at"])
    else:
        out["deleted"] = None
    if detail:
        status, found = master(f"/internal/sites/{site}")
        if status != 200:
            raise HttpError(502, "기준정보 서비스 응답 오류")
        out["buyer_emp_no"] = found["buyer_emp_no"]
        out["orders"] = rows(c.execute(
            "SELECT DISTINCT h.order_no, h.vendor_code, h.order_state FROM purchase_order h JOIN purchase_order_line l "
            "ON l.company_code=h.company_code AND l.site_code=h.site_code AND l.order_no=h.order_no "
            "WHERE h.company_code=? AND h.site_code=? AND l.source_request=? ORDER BY h.order_no", (COMPANY, site, no)))
        if selections:
            out["selections"] = selection_lines(c, "s.request_no=? AND s.superseded_at IS NULL", (site, no))  # 발주등록에서 불러올 확정 건
        out["rfqs"] = rows(c.execute(
            "SELECT DISTINCT r.rfq_no, r.rfq_type, r.title, r.due_at FROM rfq r JOIN rfq_line l ON l.company_code=r.company_code AND l.site_code=r.site_code "
            "AND l.rfq_no=r.rfq_no WHERE r.company_code=? AND r.site_code=? AND l.source_request=? ORDER BY r.rfq_no", (COMPANY, site, no)))
        out["attachments"] = files_of(c, site, "approval_request", no)
        out["history"] = [{**e, "label": ACTIONS[e["action"]]} for e in rows(c.execute(
            "SELECT seq, action, emp, happened_at, comment FROM approval_request_event WHERE company_code=? AND site_code=? AND request_no=? ORDER BY seq",
            (COMPANY, site, no)))]
    return out


def saved_view(site: str, no: str, selections: bool) -> dict:
    """저장한 뒤의 상세 응답. 기준정보 조회가 실패해도 저장은 끝났으므로 오류 대신 등록 응답과 같은 기본 항목만 준다."""
    with store.read() as c:
        r = load_request(c, site, no)
        try:
            return request_view(c, r, detail=True, selections=selections)
        except HttpError:
            return request_view(c, r, detail=False)


# ---------- 청구품의 ----------
@app.route("POST", "/sites/{site}/approval-requests")
def create_request(req):
    """벤핏 쓰기 지점 1 (수행계획서 v1.0 시나리오 02, FR-02). submit=true 면 바로 상신(submitted)한다.
    필수는 예전 그대로(reason, lines[item_code, qty]). 제목·문서유형·비고·첨부와 라인별 납기·설비·비고는 선택이다.
    등록되지 않은 품목은 item_code 대신 item_name, spec, uom_code 를 적는다(발주할 때 품목코드를 지정).
    interface_key(선택)는 연계 키다(국산 ERP 인터페이스 테이블의 연계 키). 같은 키가 또 오면 만들지 않고 409 와 처음 request_no 를 준다."""
    site = req.params["site"]
    emp = authorize(req, PUR_REQ, "create")
    data = req.json
    scalars(data, "reason", "title", "remark", "need_by", "requested_on", "doc_type", "interface_key")
    reason, _ = need(data, "reason", "lines")
    lines = line_items(data)
    ikey = str(data["interface_key"]) if data.get("interface_key") else None
    doc_type = data.get("doc_type") or "ZCON"
    if doc_type not in DOC_TYPES:
        raise HttpError(400, f"문서유형은 {', '.join(DOC_TYPES)} 중 하나입니다: {doc_type}")
    checked = []
    for i, ln in enumerate(lines, 1):
        scalars(ln, "item_name", "spec", "uom_code", "need_by", "equipment", "note")
        code, m = ln.get("item_code"), to_milli(ln)
        if m <= 0:
            raise HttpError(400, f"{i}번 라인의 수량이 필요합니다.")
        if code and master(f"/internal/items/{code}")[0] != 200:
            raise HttpError(400, f"등록되지 않은 품목입니다: {code} (미등록 품목이면 item_code 를 비우고 item_name·spec·uom_code 를 적습니다)")
        if not code and not (ln.get("item_name") and ln.get("spec") and ln.get("uom_code")):
            raise HttpError(400, f"{i}번 라인: item_code 를 적거나, 미등록 품목이면 item_name·spec·uom_code 를 적어 주세요.")
        checked.append({"line_no": int(ln.get("line_no") or i), "item_code": code or None, "requested_qty_milli": m,
                        "item_name": "" if code else ln["item_name"], "spec": "" if code else ln["spec"], "uom_code": "" if code else ln["uom_code"],
                        "need_by": ln.get("need_by") or None, "equipment": ln.get("equipment", ""), "note": ln.get("note", "")})
    st, me = call(URLS["master"], "GET", f"/sites/{site}/me", {"X-Emp-No": emp})
    today = data.get("requested_on") or date.today().isoformat()
    state = "submitted" if data.get("submit") else "draft"
    with store.write() as c:
        # 연계 키는 회사 전체에서 하나지만 처음 번호는 같은 사업장 요청에만 돌려준다(다른 사업장 품의 번호를 알려 주지 않는다, 감사 B18)
        if ikey and (dup := one(c.execute("SELECT site_code, request_no FROM approval_request WHERE company_code=? AND interface_key=?", (COMPANY, ikey)))):
            if dup["site_code"] != site:
                raise HttpError(409, "다른 사업장에서 이미 쓴 interface_key 입니다.")
            raise HttpError(409, "같은 interface_key 로 등록된 청구품의가 있습니다.", site=dup["site_code"], request_no=dup["request_no"])
        no = next_no(c, "approval_request", "request_no", "QP", site, today)
        c.execute("INSERT INTO approval_request(company_code,site_code,request_no,requested_by,requested_on,need_by,reason,approval_state,title,doc_type,dept,remark,interface_key) "
                  "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                  (COMPANY, site, no, emp, today, data.get("need_by"), reason, state, data.get("title") or reason, doc_type,
                   me.get("dept", "") if st == 200 else "", data.get("remark", ""), ikey))
        c.executemany("INSERT INTO approval_request_line(company_code,site_code,request_no,line_no,item_code,requested_qty_milli,item_name,spec,uom_code,need_by,equipment,note) "
                      "VALUES (:c,:s,:no,:line_no,:item_code,:requested_qty_milli,:item_name,:spec,:uom_code,:need_by,:equipment,:note)",
                      [{"c": COMPANY, "s": site, "no": no, **x} for x in checked])
        add_files(c, site, emp, "approval_request", no, data)
        log_event(c, site, no, "create", emp)
        if state == "submitted":
            log_event(c, site, no, "submit", emp)
        return 201, request_view(c, load_request(c, site, no), detail=False)


@app.route("GET", "/sites/{site}/approval-requests")
def list_requests(req):
    authorize(req, PUR_REQ, "read")
    site = req.params["site"]
    sql = "SELECT * FROM approval_request WHERE company_code=? AND site_code=?"
    args: list = [COMPANY, site]
    if req.query.get("state"):
        sql += " AND approval_state=?"; args.append(req.query["state"])
    if req.query.get("open") == "1":
        sql += " AND closed_at IS NULL"
    if req.query.get("interface_key"):  # 등록 응답을 못 받았을 때 연계 키로 먼저 찾는다(수행계획서 v1.0 E.6)
        sql += " AND interface_key=?"; args.append(req.query["interface_key"])
    with store.read() as c:
        return [request_view(c, r, detail=False) for r in rows(c.execute(sql + " ORDER BY request_no DESC", args))]


@app.route("GET", "/sites/{site}/approval-requests/{no}")
def get_request(req):
    """상세. 단가확정 건(selections)은 이 사업장의 단가확정 조회 권한(PRC_FIX/read)이 있을 때만 넣는다."""
    emp = authorize(req, PUR_REQ, "read")
    site = req.params["site"]
    show = permitted(site, emp, PRC_FIX, "read")
    with store.read() as c:
        return request_view(c, load_request(c, site, req.params["no"]), detail=True, selections=show)


@app.route("POST", "/sites/{site}/approval-requests/{no}/delete")
def delete_request(req):
    site, no = req.params["site"], req.params["no"]
    emp = authorize(req, PUR_REQ, "create")
    data = req.json
    reason = data.get("reason")
    if not isinstance(reason, str) or not reason.strip():
        raise HttpError(400, "삭제 사유가 필요합니다.")
    numbers = data.get("line_nos")
    if "line_nos" in data and (not isinstance(numbers, list) or not numbers or any(type(n) is not int or n <= 0 for n in numbers)):
        raise HttpError(400, "line_nos에 품목행 번호가 하나 이상 필요합니다.")
    show = permitted(site, emp, PRC_FIX, "read")
    with store.write() as c:
        r = load_request(c, site, no)
        if r["requested_by"] != emp:
            raise HttpError(403, "작성자만 삭제할 수 있습니다.")
        if r["closed_at"]:
            raise HttpError(409, "종결된 청구품의입니다.")
        lines = {ln["line_no"]: ln for ln in request_lines(c, site, no)}
        selected = sorted(set(numbers)) if numbers else [n for n, ln in lines.items() if not ln["deleted_at"]]
        if any(n not in lines for n in selected):
            raise HttpError(400, "청구품의에 없는 품목행입니다.")
        if not selected or any(lines[n]["deleted_at"] or ordered_milli(c, site, no, n) for n in selected):
            raise HttpError(409, "삭제되었거나 발주된 품목행은 삭제할 수 없습니다.")
        at, reason = datetime.now().isoformat(sep=" ", timespec="microseconds"), reason.strip()
        c.executemany(
            "UPDATE approval_request_line SET deleted_at=?, deleted_by=?, deletion_reason=? "
            "WHERE company_code=? AND site_code=? AND request_no=? AND line_no=?",
            [(at, emp, reason, COMPANY, site, no, n) for n in selected])
        log_event(c, site, no, "delete", emp, f"품목행 {', '.join(map(str, selected))} 삭제: {reason}")
    return saved_view(site, no, show)


def _move(req, action, frm, to, extra=""):
    site = req.params["site"]
    emp = authorize(req, PUR_REQ, "create" if action == "submit" else "approve")
    show = permitted(site, emp, PRC_FIX, "read")
    with store.write() as c:
        r = load_request(c, site, req.params["no"])
        if r["closed_at"]:
            raise HttpError(409, "종결된 청구품의입니다.")
        if all(ln["deleted_at"] for ln in request_lines(c, site, r["request_no"])):
            raise HttpError(409, "모든 품목행이 삭제된 청구품의입니다.")
        if r["approval_state"] not in frm:
            raise HttpError(409, f"{r['approval_state']} 상태에서는 할 수 없습니다.")
        c.execute(f"UPDATE approval_request SET approval_state=?{extra} WHERE company_code=? AND site_code=? AND request_no=?",
                  (to, *((emp, now()) if extra else ()), COMPANY, site, r["request_no"]))
        log_event(c, site, r["request_no"], action, emp, str(req.json.get("comment", "")).strip())
    return saved_view(site, r["request_no"], show)


@app.route("POST", "/sites/{site}/approval-requests/{no}/submit")
def submit(req):
    return _move(req, "submit", ("draft", "rejected"), "submitted")


@app.route("POST", "/sites/{site}/approval-requests/{no}/approve")
def approve(req):
    return _move(req, "approve", ("submitted",), "approved", ", approved_by=?, approved_at=?")


@app.route("POST", "/sites/{site}/approval-requests/{no}/reject")
def reject(req):
    return _move(req, "reject", ("submitted",), "rejected")


@app.route("POST", "/sites/{site}/approval-requests/{no}/close")
def close_request(req):
    """종결. 문서와 수량은 그대로 두고, 이후 발주만 막는다. 사유는 필수."""
    site = req.params["site"]
    emp = authorize(req, PUR_REQ, "close")
    (reason,) = need(req.json, "reason")
    show = permitted(site, emp, PRC_FIX, "read")
    with store.write() as c:
        r = load_request(c, site, req.params["no"])
        if r["closed_at"]:
            raise HttpError(409, "이미 종결되었습니다.")
        if all(ln["deleted_at"] for ln in request_lines(c, site, r["request_no"])):
            raise HttpError(409, "모든 품목행이 삭제된 청구품의입니다.")
        c.execute("UPDATE approval_request SET closed_at=?, closed_by=?, closure_reason=? WHERE company_code=? AND site_code=? AND request_no=?",
                  (now(), emp, reason, COMPANY, site, r["request_no"]))
        log_event(c, site, r["request_no"], "close", emp, reason)
    return saved_view(site, r["request_no"], show)


@app.route("GET", "/sites/{site}/attachments/{att_id}")
def get_attachment(req):
    """첨부 내려받기. 청구품의 첨부는 청구품의 조회 권한, 견적요청서 첨부는 견적요청 조회 권한이 있어야 한다."""
    site, aid = req.params["site"], req.params["att_id"]
    with store.read() as c:
        a = one(c.execute("SELECT * FROM attachment WHERE id=? AND company_code=? AND site_code=?", (int(aid) if aid.isdigit() else -1, COMPANY, site)))
    authorize(req, PUR_REQ if a and a["owner"] == "approval_request" else RFQ, "read")
    if not a:
        raise HttpError(404, "첨부를 찾을 수 없습니다.")
    return {"id": a["id"], "filename": a["filename"], "mime_type": a["mime_type"], "bytes": a["bytes"], "content_base64": base64.b64encode(a["content"]).decode()}


# ---------- 견적요청서(RFQ) ----------
def save_policy(c, emp: str, note: str, require: dict, respond: dict) -> int:
    v = c.execute("SELECT COALESCE(MAX(version), 0) + 1 FROM rfq_policy WHERE company_code=?", (COMPANY,)).fetchone()[0]
    c.execute("INSERT INTO rfq_policy(company_code,version,created_by,note) VALUES (?,?,?,?)", (COMPANY, v, emp, note))
    c.executemany("INSERT INTO rfq_policy_level(company_code,version,side,field_key,levels) VALUES (?,?,?,?,?)",
                  [(COMPANY, v, side, k, lv) for side, d in (("require", require), ("respond", respond)) for k, lv in d.items()])
    return v


def load_policy(c, version=None) -> tuple:
    """작성 정책 한 버전(비우면 최신)의 (버전, 입력 항목, 응답 항목). 항목 모양은 policy.REQUIRE 와 같고 수준만 그 버전 것이다."""
    try:
        v = int(version) if version not in (None, "") else c.execute("SELECT MAX(version) FROM rfq_policy WHERE company_code=?", (COMPANY,)).fetchone()[0]
    except (TypeError, ValueError):
        raise HttpError(400, "정책 버전은 숫자입니다.")
    if not one(c.execute("SELECT 1 FROM rfq_policy WHERE company_code=? AND version=?", (COMPANY, v))):
        raise HttpError(404, f"작성 정책 버전 {v}이(가) 없습니다.")
    lv: dict = {"require": {}, "respond": {}}
    for side, k, levels in c.execute("SELECT side, field_key, levels FROM rfq_policy_level WHERE company_code=? AND version=?", (COMPANY, v)):
        lv[side][k] = levels
    return v, policy.with_levels(policy.REQUIRE, lv["require"]), policy.with_levels(policy.RESPOND, lv["respond"])


def policy_admin_view(c) -> dict:
    return {**policy.as_json(*load_policy(c)),
            "history": rows(c.execute("SELECT version, created_by, created_at, note FROM rfq_policy WHERE company_code=? ORDER BY version DESC", (COMPANY,)))}


@app.route("GET", "/sites/{site}/admin/rfq-policy")
def admin_rfq_policy(req):
    """기준정보관리 › 견적요청정책: 최신 수준표와 버전 이력. 회사 전체에 하나이고, 품목·거래처처럼 기준정보 관리 권한으로 다룬다."""
    authorize(req, MST, "manage")
    with store.read() as c:
        return policy_admin_view(c)


@app.route("PUT", "/sites/{site}/admin/rfq-policy")
def admin_save_rfq_policy(req):
    """수준을 바꾼 새 버전을 만든다(고치지 않음). 새 견적요청서부터 쓰고, 이미 만든 견적요청서는 만든 때의 버전으로 응답을 받는다."""
    emp = authorize(req, MST, "manage")
    d = req.json
    require = policy.validate_levels(policy.REQUIRE, d.get("require"), "require")
    respond = policy.validate_levels(policy.RESPOND, d.get("respond"), "respond")
    with store.write() as c:
        _, cur_req, cur_resp = load_policy(c)
        if require == {f[0]: f[4] for f in cur_req} and respond == {f[0]: f[4] for f in cur_resp}:
            raise HttpError(400, "바뀐 항목이 없습니다.")
        save_policy(c, emp, str(d.get("note", "")).strip(), require, respond)
        return policy_admin_view(c)


def load_rfq(c, site: str, no: str) -> dict:
    r = one(c.execute("SELECT * FROM rfq WHERE company_code=? AND site_code=? AND rfq_no=?", (COMPANY, site, no)))
    if not r:
        raise HttpError(404, "견적요청서를 찾을 수 없습니다.")
    return r


def rfq_lines(c, site: str, no: str) -> list[dict]:
    return rows(c.execute(
        "SELECT r.*, p.deleted_at FROM rfq_line r JOIN approval_request_line p "
        "ON p.company_code=r.company_code AND p.site_code=r.site_code AND p.request_no=r.source_request AND p.line_no=r.source_line "
        "WHERE r.company_code=? AND r.site_code=? AND r.rfq_no=? ORDER BY r.line_no", (COMPANY, site, no)))


def require_live_line(c, site: str, no: str):
    if all(ln["deleted_at"] for ln in rfq_lines(c, site, no)):
        raise HttpError(409, "모든 품목이 삭제된 견적요청서입니다.")


def response_view(c, rid: int) -> dict:
    h = one(c.execute("SELECT * FROM rfq_response WHERE response_id=?", (rid,)))
    lines = rows(c.execute("SELECT l.*, q.source_request, q.source_line, q.item_name FROM rfq_response_line l JOIN rfq_line q "
                           "ON q.company_code=? AND q.site_code=? AND q.rfq_no=? AND q.line_no=l.line_no WHERE l.response_id=? ORDER BY l.line_no",
                           (h["company_code"], h["site_code"], h["rfq_no"], rid)))
    attrs = attrs_of(c, "rfq_response_attr", "response_id=?", (rid,))
    latest = c.execute("SELECT MAX(revision) FROM rfq_response WHERE company_code=? AND site_code=? AND rfq_no=? AND vendor_code=?",
                       (h["company_code"], h["site_code"], h["rfq_no"], h["vendor_code"])).fetchone()[0]
    supply = charges = 0
    for ln in lines:
        ln.update(offered=qty(ln["offered_qty_milli"]), is_substitute=bool(ln["is_substitute"]), attrs=attrs.get(ln["line_no"], {}),
                  amount_minor=(ln["offered_qty_milli"] * ln["unit_price_minor"] + 500) // 1000 if ln["unit_price_minor"] is not None else None)
        ln.pop("response_id")
        supply = supply + ln["amount_minor"] if supply is not None and ln["amount_minor"] is not None else None
        charges += sum(v for k, v in ln["attrs"].items() if k.endswith("_minor"))
    return {**{k: h[k] for k in ("response_id", "rfq_no", "vendor_code", "revision", "quote_no", "valid_till", "source_ref", "currency", "payment_terms",
                                 "shipping_minor", "exceptions", "received_by", "received_at")},
            "is_latest": h["revision"] == latest, "tax_included": bool(h["tax_included"]), "meets": bool(h["meets"]), "attrs": attrs.get(0, {}),
            "lines": lines, "supply_amount_minor": supply, "charges_minor": charges + h["shipping_minor"]}


def rfq_view(c, r: dict) -> dict:
    site, no = r["site_code"], r["rfq_no"]
    attrs = attrs_of(c, "rfq_attr", "company_code=? AND site_code=? AND rfq_no=?", (COMPANY, site, no))
    out = {k: r[k] for k in ("rfq_no", "rfq_type", "title", "requested_on", "buyer_emp", "contact", "due_at", "currency",
                             "payment_terms", "valid_days", "delivery_terms", "remark", "policy_version")}
    out.update(site=site, type_label=policy.TYPES[r["rfq_type"]], unit_label=policy.UNIT_LABEL.get(r["rfq_type"], "견적 단가"),
               urgent=bool(r["urgent"]), partial_ok=bool(r["partial_ok"]), attrs=attrs.get(0, {}))
    out["lines"] = [{**{k: ln[k] for k in ("line_no", "source_request", "source_line", "item_code", "item_name", "category", "spec", "maker", "model_no",
                                            "uom_code", "need_by", "ship_to", "quality", "note")},
                     "qty": qty(ln["qty_milli"]), "qty_milli": ln["qty_milli"], "substitute_ok": bool(ln["substitute_ok"]),
                     "deleted": bool(ln["deleted_at"]), "attrs": attrs.get(ln["line_no"], {})}
                    for ln in rfq_lines(c, site, no)]
    out["request_nos"] = sorted({ln["source_request"] for ln in out["lines"]})
    out["vendors"] = []
    for v in rows(c.execute("SELECT * FROM rfq_vendor WHERE company_code=? AND site_code=? AND rfq_no=? ORDER BY vendor_code", (COMPANY, site, no))):
        latest = c.execute("SELECT response_id FROM rfq_response WHERE company_code=? AND site_code=? AND rfq_no=? AND vendor_code=? ORDER BY revision DESC LIMIT 1",
                           (COMPANY, site, no, v["vendor_code"])).fetchone()
        out["vendors"].append({"vendor_code": v["vendor_code"], "sent_at": v["sent_at"], "sent_by": v["sent_by"],
                               "response": response_view(c, latest[0]) if latest else None})
    out["attachments"] = files_of(c, site, "rfq", no)
    return out


def add_vendors(c, site: str, no: str, vendors):
    for v in vendors or []:
        status, vendor = master(f"/internal/vendors/{v}")
        if status >= 500:
            raise HttpError(502, "기준정보 서비스 응답 오류")
        if status != 200 or vendor["use_yn"] != "Y":
            raise HttpError(400, f"등록되지 않은 거래처입니다: {v}")
        c.execute("INSERT OR IGNORE INTO rfq_vendor(company_code,site_code,rfq_no,vendor_code) VALUES (?,?,?,?)", (COMPANY, site, no, v))


@app.route("GET", "/sites/{site}/rfq-policy")
def rfq_policy(req):
    """화면용: RFQ 유형·유형별 항목 표(?version= 이면 그 버전, 없으면 최신)와 청구품의 문서유형."""
    authorize(req, RFQ, "read")
    with store.read() as c:
        return {**policy.as_json(*load_policy(c, req.query.get("version"))), "doc_types": DOC_TYPES}


@app.route("POST", "/sites/{site}/rfqs")
def create_rfq(req):
    """정책 §6~§7대로 견적요청서를 만든다. lines 는 승인되고 종결되지 않은 청구품의 라인을 가리킨다: {source_request, source_line, qty?, …덮어쓸 항목}."""
    site = req.params["site"]
    emp = authorize(req, RFQ, "create")
    data = req.json
    with store.write() as c:
        return 201, rfq_view(c, record_rfq(c, site, emp, data))


def record_rfq(c, site, emp, data):
    rtype, title, due_at, _ = need(data, "rfq_type", "title", "due_at", "lines")
    lines = line_items(data)
    datetime.fromisoformat(due_at)  # 틀리면 400
    st, me = call(URLS["master"], "GET", f"/sites/{site}/me", {"X-Emp-No": emp})
    site_name = next((s["name"] for s in master("/accounts")[1].get("sites", []) if s["site_code"] == site), site)
    today = date.today().isoformat()
    ver, require, _ = load_policy(c)  # 지금 정책으로 검사하고 그 버전을 남긴다(같은 트랜잭션이라 어긋나지 않음)
    head = policy.check(rtype, require, "header", data.get("attrs"), data.get("applies", ()))
    no = next_no(c, "rfq", "rfq_no", "RFQ", site, today, sep="-")
    c.execute("INSERT INTO rfq(company_code,site_code,rfq_no,rfq_type,title,urgent,requested_on,buyer_emp,contact,due_at,currency,payment_terms,valid_days,delivery_terms,partial_ok,remark,policy_version) "
              "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
              (COMPANY, site, no, rtype, title, int(bool(data.get("urgent"))), today, emp,
               data.get("contact") or (f"{me.get('dept', '')} {me.get('name', '')}".strip() if st == 200 else emp), due_at,
               data.get("currency") or "KRW", data.get("payment_terms", ""), int(data["valid_days"]) if data.get("valid_days") else None,
               data.get("delivery_terms", ""), int(data.get("partial_ok", True)), data.get("remark", ""), ver))
    put_attrs(c, "rfq_attr", {"company_code": COMPANY, "site_code": site, "rfq_no": no}, 0, head)
    for i, ln in enumerate(lines, 1):
        src, sline = ln.get("source_request", ""), int(ln.get("source_line") or 0)
        r = load_request(c, site, src)
        if r["approval_state"] != "approved" or r["closed_at"]:
            raise HttpError(409, f"{src}: 승인되고 종결되지 않은 청구품의만 견적요청할 수 있습니다.")
        rl = one(c.execute("SELECT * FROM approval_request_line WHERE company_code=? AND site_code=? AND request_no=? AND line_no=?", (COMPANY, site, src, sline)))
        if not rl:
            raise HttpError(400, f"{src}/{sline} 라인이 없습니다.")
        left = 0 if rl["deleted_at"] else rl["requested_qty_milli"] - ordered_milli(c, site, src, sline)
        m = to_milli(ln, default=left)
        if not 0 < m <= left:
            raise HttpError(409, f"{src}/{sline} 잔량({qty(left)})까지만 견적요청할 수 있습니다.")
        it = master(f"/internal/items/{rl['item_code']}")[1] if rl["item_code"] else {"name": rl["item_name"], "spec": rl["spec"], "uom_code": rl["uom_code"]}
        line_no = int(ln.get("line_no") or i * 10)
        c.execute("INSERT INTO rfq_line(company_code,site_code,rfq_no,line_no,source_request,source_line,item_code,item_name,category,spec,maker,model_no,"
                  "qty_milli,uom_code,need_by,ship_to,substitute_ok,quality,note) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                  (COMPANY, site, no, line_no, src, sline, rl["item_code"], ln.get("item_name") or it["name"], ln.get("category", ""),
                   ln.get("spec") or it["spec"], ln.get("maker", ""), ln.get("model_no", ""), m, it["uom_code"],
                   ln.get("need_by") or rl["need_by"] or r["need_by"] or due_at[:10], ln.get("ship_to") or site_name,
                   int(ln.get("substitute_ok", True)), ln.get("quality", ""), ln.get("note", "")))
        put_attrs(c, "rfq_attr", {"company_code": COMPANY, "site_code": site, "rfq_no": no}, line_no,
                  policy.check(rtype, require, "line", ln.get("attrs"), ln.get("applies", ())))
        add_files(c, site, emp, "rfq", no, ln, line_no)
    add_files(c, site, emp, "rfq", no, data)
    add_vendors(c, site, no, data.get("vendors"))
    return load_rfq(c, site, no)


@app.route("GET", "/sites/{site}/rfqs")
def list_rfqs(req):
    site = req.params["site"]
    authorize(req, RFQ, "read")
    with store.read() as c:
        out = rows(c.execute("SELECT rfq_no, rfq_type, title, urgent, requested_on, due_at, buyer_emp FROM rfq WHERE company_code=? AND site_code=? ORDER BY rfq_no DESC",
                             (COMPANY, site)))
        for r in out:
            r.update(type_label=policy.TYPES[r["rfq_type"]], urgent=bool(r["urgent"]))
            r["request_nos"] = [x[0] for x in c.execute("SELECT DISTINCT source_request FROM rfq_line WHERE company_code=? AND site_code=? AND rfq_no=? ORDER BY 1",
                                                        (COMPANY, site, r["rfq_no"]))]
            r["vendors"] = rows(c.execute(
                "SELECT v.vendor_code, v.sent_at, (SELECT MAX(revision) FROM rfq_response x WHERE x.company_code=v.company_code AND x.site_code=v.site_code "
                "AND x.rfq_no=v.rfq_no AND x.vendor_code=v.vendor_code) AS revision FROM rfq_vendor v WHERE v.company_code=? AND v.site_code=? AND v.rfq_no=? ORDER BY 1",
                (COMPANY, site, r["rfq_no"])))
        return out


@app.route("GET", "/sites/{site}/rfqs/{no}")
def get_rfq(req):
    site = req.params["site"]
    authorize(req, RFQ, "read")
    with store.read() as c:
        return rfq_view(c, load_rfq(c, site, req.params["no"]))


@app.route("POST", "/sites/{site}/rfqs/{no}/vendors")
def post_vendors(req):
    site = req.params["site"]
    authorize(req, RFQ, "create")
    (vendors,) = need(req.json, "vendors")
    with store.write() as c:
        r = load_rfq(c, site, req.params["no"])
        require_live_line(c, site, r["rfq_no"])
        add_vendors(c, site, r["rfq_no"], vendors)
        return rfq_view(c, r)


@app.route("POST", "/sites/{site}/rfqs/{no}/vendors/{vendor}/sent")
def mark_sent(req):
    """발송 처리. 메일은 ERP 밖에서 보내고 여기에는 보낸 일시·처리자만 남긴다. 다시 눌러도 처음 기록을 둔다."""
    site, vendor = req.params["site"], req.params["vendor"]
    emp = authorize(req, RFQ, "create")
    with store.write() as c:
        r = load_rfq(c, site, req.params["no"])
        require_live_line(c, site, r["rfq_no"])
        if not c.execute("UPDATE rfq_vendor SET sent_at=COALESCE(sent_at, ?), sent_by=COALESCE(sent_by, ?) WHERE company_code=? AND site_code=? AND rfq_no=? AND vendor_code=?",
                         (now(), emp, COMPANY, site, r["rfq_no"], vendor)).rowcount:
            raise HttpError(404, f"이 견적요청서의 발송 대상이 아닙니다: {vendor}")
        return rfq_view(c, r)


@app.route("POST", "/sites/{site}/rfqs/{no}/vendors/{vendor}/responses")
def add_response(req):
    """공급사 응답(정책 §8). 응답하지 않은 품목은 공급 불가로 본다. 같은 공급사에 다시 받으면 revision 이 오른다."""
    site, vendor = req.params["site"], req.params["vendor"]
    emp = authorize(req, RFQ, "create")
    data = req.json
    with store.write() as c:
        return 201, response_view(c, record_response(c, site, req.params["no"], vendor, emp, data))


def record_response(c, site, no, vendor, emp, data, *, external=False):
    lines = need(data, "lines")[0]
    quote_no, valid_till = (data.get("quote_no"), data.get("valid_till")) if external else need(data, "quote_no", "valid_till")
    if not data.get("meets", True) and not str(data.get("exceptions", "")).strip():
        raise HttpError(400, "요구조건을 충족하지 않으면 예외 및 변경사항을 적어 주세요.")
    r = load_rfq(c, site, no)
    if not one(c.execute("SELECT 1 FROM rfq_vendor WHERE company_code=? AND site_code=? AND rfq_no=? AND vendor_code=?", (COMPANY, site, r["rfq_no"], vendor))):
        raise HttpError(404, f"이 견적요청서의 발송 대상이 아닙니다: {vendor}")
    asked = {ln["line_no"]: ln for ln in rfq_lines(c, site, r["rfq_no"])}
    rattrs = attrs_of(c, "rfq_attr", "company_code=? AND site_code=? AND rfq_no=?", (COMPANY, site, r["rfq_no"]))
    _, _, respond = load_policy(c, r["policy_version"])  # 견적요청서를 만든 때의 정책으로 받는다
    head = policy.check(r["rfq_type"], respond, "header", data.get("attrs"), basis=rattrs.get(0, {}))
    got = {}
    for ln in lines:
        n = int(ln["line_no"])
        if n not in asked:
            raise HttpError(400, f"{n}번 품목은 이 견적요청에 없습니다.")
        if ln.get("is_substitute") and not asked[n]["substitute_ok"]:
            raise HttpError(409, f"{n}번 품목은 대체품을 받지 않습니다.")
        m = to_milli(ln, "offered_qty", "offered_qty_milli")
        if not external and asked[n]["deleted_at"] and m:
            raise HttpError(409, f"{n}번 견적요청 품목은 삭제되었습니다.")
        if m <= 0:
            continue
        unit = ln.get("unit_price_minor") if external else int(ln["unit_price_minor"])
        got[n] = {"offered_qty_milli": m, "unit_price_minor": policy.excl_tax(unit, 1000) if not external and data.get("tax_included") else unit,
                  "delivery_on": ln["delivery_on"], "lead_days": ln.get("lead_days") if external else None,
                  "basis_qty_milli": ln.get("basis_qty_milli") if external else None,
                  "quoted_total_minor": ln.get("quoted_total_minor") if external else None, "is_substitute": int(bool(ln.get("is_substitute"))), "offered_product": ln.get("offered_product", ""),
                  "maker": ln.get("maker", ""), "model_no": ln.get("model_no", ""), "moq_milli": to_milli(ln, "moq", "moq_milli", None), "note": ln.get("note", ""),
                  "attrs": policy.check(r["rfq_type"], respond, "line", ln.get("attrs"), basis=rattrs.get(n, {}))}
    if not got:
        raise HttpError(400, "공급 가능한 품목이 하나 이상 있어야 합니다.")
    if not r["partial_ok"] and any(n not in got or got[n]["offered_qty_milli"] < a["qty_milli"]
                                   for n, a in asked.items() if not a["deleted_at"]):
        raise HttpError(409, "부분 견적을 받지 않는 견적요청입니다. 모든 품목을 요청 수량만큼 견적해야 합니다.")
    rev = c.execute("SELECT COALESCE(MAX(revision),0)+1 FROM rfq_response WHERE company_code=? AND site_code=? AND rfq_no=? AND vendor_code=?",
                    (COMPANY, site, r["rfq_no"], vendor)).fetchone()[0]
    rid = c.execute("INSERT INTO rfq_response(company_code,site_code,rfq_no,vendor_code,revision,quote_no,valid_till,source_ref,currency,payment_terms,shipping_minor,tax_included,meets,exceptions,received_by) "
                    "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (COMPANY, site, r["rfq_no"], vendor, rev, quote_no, valid_till, data.get("source_ref") if external else None, data.get("currency") or r["currency"], data.get("payment_terms", ""),
                     int(data.get("shipping_minor") or 0), int(bool(data.get("tax_included"))), int(bool(data.get("meets", True))), data.get("exceptions", ""), emp)).lastrowid
    put_attrs(c, "rfq_response_attr", {"response_id": rid}, 0, head)
    for n, g in got.items():
        put_attrs(c, "rfq_response_attr", {"response_id": rid}, n, g.pop("attrs"))
        c.execute("INSERT INTO rfq_response_line(response_id,line_no,offered_qty_milli,unit_price_minor,delivery_on,lead_days,basis_qty_milli,quoted_total_minor,is_substitute,offered_product,maker,model_no,moq_milli,note) "
                  "VALUES (:rid,:n,:offered_qty_milli,:unit_price_minor,:delivery_on,:lead_days,:basis_qty_milli,:quoted_total_minor,:is_substitute,:offered_product,:maker,:model_no,:moq_milli,:note)", {"rid": rid, "n": n, **g})
    return rid


def external_response_view(c, response_id):
    quote = response_view(c, response_id)
    lines = [{**{field: line[field] for field in ("offered_qty_milli", "quoted_total_minor", "basis_qty_milli",
                                                  "unit_price_minor", "delivery_on", "lead_days")},
              "erp_line_ref": line["line_no"], "request_line": line["source_line"]} for line in quote["lines"]]
    return {**{field: quote[field] for field in ("revision", "currency", "source_ref", "quote_no", "valid_till")}, "lines": lines}


def check_deleted_lines(source, lines):
    for line in lines:
        n = line["request_line"]
        if source.get(n, {}).get("deleted_at"):
            raise HttpError(422, "삭제된 청구품의 품목행입니다.", code="PR_ITEM_DELETED", request_line=n)


@app.route("POST", "/sites/{site}/approval-requests/{no}/quotes")
def register_external_quote(req):
    site, no = req.params["site"], req.params["no"]
    emp = authorize(req, RFQ, "create")
    data = quote_input(req.json, "vendor_code", "quote_no", "unit_price_minor")
    with store.read() as c:
        load_request(c, site, no)

    def save(c, prior):
        request = load_request(c, site, no)
        source = {ln["line_no"]: ln for ln in request_lines(c, site, no)}
        check_deleted_lines(source, data["lines"])
        if request["approval_state"] != "approved":
            raise HttpError(422, "승인되지 않은 청구품의입니다.", code="REQUEST_NOT_APPROVED")
        if request["closed_at"]:
            raise HttpError(422, "종결된 청구품의입니다.", code="REQUEST_CLOSED")
        for line in data["lines"]:
            n = line["request_line"]
            if n not in source:
                raise HttpError(422, "청구품의에 없는 품목행입니다.", code="REQUEST_LINE_NOT_FOUND", request_line=n)
        try:
            if prior is None:
                rfq = record_rfq(c, site, emp, {"title": f"{no} 외부 견적", "rfq_type": "STANDARD",
                                                "currency": data["currency"], "due_at": f"{date.today()} 23:59",
                                                "vendors": [data["vendor"]],
                                                "lines": [{"source_request": no, "source_line": line["request_line"],
                                                           "line_no": line["request_line"]} for line in data["lines"]]})
                rfq_no = rfq["rfq_no"]
            else:
                current = response_view(c, prior)
                if not current["is_latest"]:
                    raise HttpError(409, "최신 견적판을 지정해 주세요.", code="QUOTE_VERSION_CONFLICT")
                rfq_no = current["rfq_no"]
            mapped = {row["source_line"]: row["line_no"] for row in rfq_lines(c, site, rfq_no) if row["source_request"] == no}
            lines = []
            for line in data["lines"]:
                n = line["request_line"]
                if n not in mapped:
                    raise HttpError(422, "견적요청에 없는 품목행입니다.", code="QUOTE_LINE_NOT_FOUND", request_line=n)
                lines.append({**line, "line_no": mapped[n], "basis_qty_milli": source[n]["requested_qty_milli"]})
            return record_response(c, site, rfq_no, data["vendor"], emp, {**data, "lines": lines}, external=True)
        except HttpError as exc:
            if exc.status not in (400, 409) or exc.extra.get("code"):
                raise
            raise HttpError(422, exc.message, code="QUOTE_REJECTED", **exc.extra) from exc

    return receive_quote(store, (COMPANY, site), no, data, save, external_response_view)


@app.route("GET", "/sites/{site}/integration-documents/quote/{external_ref}")
def get_external_quote_receipt(req):
    authorize(req, RFQ, "read")
    return get_receipt(store, (COMPANY, req.params["site"]), req.params["external_ref"], external_response_view)


# ---------- 단가확정 (Ven:Fit 선정 기록, #68) ----------
def selection_lines(c, cond: str, args) -> list[dict]:
    """단가확정 행과 근거 견적행의 확정 단가·통화. 발주등록 불러오기와 접수 조회가 같이 쓴다."""
    return rows(c.execute(
        "SELECT s.selection_no, s.request_line, s.vendor_code, s.reason, s.selected_by, s.selected_at, s.superseded_at, p.selection_no AS replaces, "
        "s.response_id AS quote_response, s.response_line AS quote_line, d.external_ref AS quote_external_ref, h.rfq_no, h.revision, h.currency, "
        "h.valid_till, l.unit_price_minor, l.quoted_total_minor, l.offered_qty_milli FROM supplier_selection s "
        "JOIN rfq_response h ON h.response_id=s.response_id JOIN rfq_response_line l ON l.response_id=s.response_id AND l.line_no=s.response_line "
        "LEFT JOIN supplier_selection p ON p.selection_id=s.replaces LEFT JOIN integration_document d ON d.document_type='quote' AND d.quote_id=s.response_id "
        f"WHERE s.company_code=? AND s.site_code=? AND {cond} ORDER BY s.request_line", (COMPANY, *args)))


def selection_input(data: dict, external: bool = True) -> dict:
    """형식 검사(400, 접수 기록 없음). 근거 견적행은 외부 연동이면 견적 외부 참조, 직원 확정이면 견적 응답 품목행(quote_response·quote_line).
    행은 품의 행 순서로 정렬해 같은 내용이면 같은 지문이 되게 한다."""
    vendor, lines = data.get("vendor_code"), objs(data, "lines")
    if not isinstance(vendor, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", vendor):
        raise HttpError(400, "vendor_code 값이 올바르지 않습니다.")
    if not lines:
        raise HttpError(400, "단가확정 품목행이 필요합니다.")
    out = []
    for ln in lines:
        n, reason = ln.get("request_line"), ln.get("reason")
        if type(n) is not int or not 1 <= n <= 1_000_000_000:
            raise HttpError(400, "request_line 값이 올바르지 않습니다.")
        if not isinstance(reason, str) or not reason.strip():
            raise HttpError(400, f"{n}번 품목행의 선정 사유(reason)가 필요합니다.")
        if external:
            basis = {"quote_external_ref": reference(ln.get("quote_external_ref"))}
        else:
            basis = {k: ln.get(k) for k in ("quote_response", "quote_line")}
            if any(type(v) is not int or not 1 <= v <= (1 << 62) for v in basis.values()):
                raise HttpError(400, f"{n}번 품목행의 quote_response·quote_line 값이 올바르지 않습니다.")
        out.append({"request_line": n, **basis, "reason": reason})
    if len({x["request_line"] for x in out}) != len(out):
        raise HttpError(400, "같은 품의 행이 중복되었습니다.")
    result = {"vendor_code": vendor, "lines": sorted(out, key=lambda x: x["request_line"])}
    return {**result, "external_ref": reference(data.get("external_ref"))} if external else result


def save_selection(c, site: str, no: str, emp: str, data: dict, corrects: str | None) -> str:
    """업무 검증과 저장. 거절(422·409)은 접수 결과로 남고 문서 전체가 저장되지 않는다. 정정은 대상 행의 이전 확정을 끝내고 새 확정으로 바꾼다."""
    request = load_request(c, site, no)
    source = {row["line_no"]: row for row in request_lines(c, site, no)}
    check_deleted_lines(source, data["lines"])
    if request["approval_state"] != "approved":
        raise HttpError(422, "승인되지 않은 청구품의입니다.", code="REQUEST_NOT_APPROVED")
    if request["closed_at"]:
        raise HttpError(422, "종결된 청구품의입니다.", code="REQUEST_CLOSED")
    number = next_no(c, "supplier_selection", "selection_no", "PF", site, date.today().isoformat())
    for ln in data["lines"]:
        n = ln["request_line"]
        if n not in source:
            raise HttpError(422, "청구품의에 없는 품목행입니다.", code="REQUEST_LINE_NOT_FOUND", request_line=n)
        if "quote_external_ref" in ln:  # 외부 연동: 접수된 견적판
            which, args = ("h.response_id=(SELECT quote_id FROM integration_document WHERE company=h.company_code AND site=h.site_code "
                           "AND document_type='quote' AND status='accepted' AND external_ref=?)"), (ln["quote_external_ref"],)
        else:  # 직원 확정: 견적 응답 품목행
            which, args = "h.response_id=? AND l.line_no=?", (ln["quote_response"], ln["quote_line"])
        quote = one(c.execute("SELECT l.response_id, l.line_no, l.unit_price_minor, h.valid_till FROM rfq_response h JOIN rfq_response_line l ON l.response_id=h.response_id "
                              "JOIN rfq_line q ON q.company_code=h.company_code AND q.site_code=h.site_code AND q.rfq_no=h.rfq_no AND q.line_no=l.line_no "
                              f"WHERE h.company_code=? AND h.site_code=? AND h.vendor_code=? AND q.source_request=? AND q.source_line=? AND {which}",
                              (COMPANY, site, data["vendor_code"], no, n, *args)))
        if not quote:
            raise HttpError(422, "이 품의 행·거래처로 접수된 견적행이 아닙니다.", code="QUOTE_LINE_NOT_FOUND", request_line=n)
        missing = [k for k in ("unit_price_minor", "valid_till") if quote[k] is None]
        if missing:  # 발주에 못 쓰는 확정이 유효하게 남지 않게 확정할 때 막는다(B4)
            raise HttpError(422, f"{n}번 품목행의 견적에 발주에 필요한 단가·유효기한이 없습니다.", code="QUOTE_NOT_ORDERABLE", request_line=n, missing=missing)
        current = one(c.execute("SELECT selection_id, selection_no FROM supplier_selection WHERE company_code=? AND site_code=? AND request_no=? "
                                "AND request_line=? AND superseded_at IS NULL", (COMPANY, site, no, n)))
        if corrects is None and current:
            raise HttpError(409, f"{n}번 품목행은 이미 단가확정되었습니다. 바꾸려면 정정하세요.", code="SELECTION_EXISTS",
                            request_line=n, selection_no=current["selection_no"])
        if corrects is not None and (not current or current["selection_no"] != corrects):
            raise HttpError(409, f"{n}번 품목행의 유효한 단가확정이 {corrects}이(가) 아닙니다.", code="SELECTION_SUPERSEDED", request_line=n)
        if current:
            c.execute("UPDATE supplier_selection SET superseded_at=? WHERE selection_id=?", (now(), current["selection_id"]))
        c.execute("INSERT INTO supplier_selection(company_code,site_code,selection_no,request_no,request_line,vendor_code,response_id,response_line,reason,selected_by,replaces) "
                  "VALUES (?,?,?,?,?,?,?,?,?,?,?)", (COMPANY, site, number, no, n, data["vendor_code"], quote["response_id"], quote["line_no"],
                                                    ln["reason"], emp, current and current["selection_id"]))
    return number


def selection_receipt(c, site: str, ref: str) -> dict | None:
    return one(c.execute("SELECT * FROM integration_document WHERE company=? AND site=? AND document_type='selection' AND external_ref=?", (COMPANY, site, reference(ref))))


def selection_receipt_view(c, receipt: dict) -> dict:
    body = {key: receipt[key] for key in ("external_ref", "document_type", "request_no", "vendor", "status", "processed_at")}
    if receipt["status"] == "rejected":
        return {**body, "error": json.loads(receipt["error_json"]), "erp_registration_no": None, "lines": []}
    return {**body, "erp_registration_no": receipt["selection_no"], "lines": selection_lines(c, "s.selection_no=?", (receipt["site"], receipt["selection_no"]))}


# shortcut: receive_quote와 같은 규칙의 중복, I1의 VDF 선정 접수와 통합할 때 kit로 합친다
def receive_selection(site: str, no: str, corrects: str | None, data: dict, emp: str):
    """같은 external_ref 재호출은 200과 같은 선정 번호를 주고, 본문은 처음 응답이 아니라 현재 상태(정정되면 superseded_at)다. 이력은 접수 조회 GET이 맡는다."""
    ref, digest = data["external_ref"], fingerprint([no, corrects, data])
    with store.write() as c:
        existing = selection_receipt(c, site, ref)
        if existing:
            if existing["content_hash"] != digest:
                raise HttpError(409, "같은 외부 참조에 다른 단가확정이 접수되었습니다.", code="EXTERNAL_REF_CONFLICT")
            return (200 if existing["status"] == "accepted" else existing["http_status"]), selection_receipt_view(c, existing)
        c.execute("SAVEPOINT selection_document")
        try:
            number, status, state, error = save_selection(c, site, no, emp, data, corrects), 201, "accepted", None
        except HttpError as exc:
            if exc.status not in (409, 422):
                raise
            c.execute("ROLLBACK TO selection_document")
            number, status, state = None, exc.status, "rejected"
            error = json.dumps({"status": exc.status, "message": exc.message, **exc.extra}, ensure_ascii=False)
        c.execute("RELEASE selection_document")
        c.execute("INSERT INTO integration_document(company,site,document_type,external_ref,request_no,vendor,content_hash,status,http_status,selection_no,error_json) "
                  "VALUES (?,?,'selection',?,?,?,?,?,?,?,?)", (COMPANY, site, ref, no, data["vendor_code"], digest, state, status, number, error))
        return status, selection_receipt_view(c, selection_receipt(c, site, ref))


def selection_target(c, site: str, no: str, corrects: str | None):
    """경로의 품의와 정정 대상 단가확정이 없으면 404(접수 기록 없음)."""
    load_request(c, site, no)
    if corrects and not c.execute("SELECT 1 FROM supplier_selection WHERE company_code=? AND site_code=? AND request_no=? AND selection_no=?",
                                  (COMPANY, site, no, corrects)).fetchone():
        raise HttpError(404, "단가확정을 찾을 수 없습니다.")


def record_selection(req, corrects: str | None):
    """Ven:Fit 이 승인받은 업체 선정을 단가확정으로 기록한다. 발주는 만들지 않는다(직원이 발주등록에서 불러온다)."""
    site, no = req.params["site"], req.params["no"]
    emp = authorize(req, PRC_FIX, "create")
    data = selection_input(req.json)
    with store.read() as c:
        selection_target(c, site, no, corrects)
    return receive_selection(site, no, corrects, data, emp)


def fix_price(req, corrects: str | None):
    """직원 단가확정(이카운트 [확정단가선택/수정] → [단가확정/저장]): 견적접수비교에서 견적 응답 품목행을 직접 고른다.
    외부 참조와 접수 기록(integration_document) 없이, 저장 규칙(행마다 유효한 확정 하나, 409, 정정)은 외부 선정과 같다."""
    site, no = req.params["site"], req.params["no"]
    emp = authorize(req, PRC_FIX, "create")
    data = selection_input(req.json, external=False)
    with store.write() as c:
        selection_target(c, site, no, corrects)
        number = save_selection(c, site, no, emp, data, corrects)
        return 201, {"selection_no": number, "request_no": no, "vendor_code": data["vendor_code"], "lines": selection_lines(c, "s.selection_no=?", (site, number))}


@app.route("POST", "/sites/{site}/approval-requests/{no}/price-fixes")
def staff_price_fix(req):
    return fix_price(req, None)


@app.route("POST", "/sites/{site}/approval-requests/{no}/price-fixes/{selection_no}/corrections")
def staff_price_fix_correction(req):
    return fix_price(req, req.params["selection_no"])


@app.route("POST", "/sites/{site}/approval-requests/{no}/selections")
def register_selection(req):
    """품의 행마다 유효한 단가확정은 하나다. 이미 확정된 행이 섞이면 문서 전체를 409 SELECTION_EXISTS 로 거절한다."""
    return record_selection(req, None)


@app.route("POST", "/sites/{site}/approval-requests/{no}/selections/{selection_no}/corrections")
def correct_selection(req):
    """URL 의 단가확정이 대상 행마다 지금 유효해야 한다. 이미 바뀌었으면 409 SELECTION_SUPERSEDED. 이전 확정은 원래 외부 참조로 계속 조회된다."""
    return record_selection(req, req.params["selection_no"])


@app.route("GET", "/sites/{site}/integration-documents/selection/{external_ref}")
def get_selection_receipt(req):
    site = req.params["site"]
    authorize(req, PRC_FIX, "read")
    with store.read() as c:
        found = selection_receipt(c, site, req.params["external_ref"])
        if found is None:
            raise HttpError(404, "단가확정 접수 기록을 찾을 수 없습니다.")
        return selection_receipt_view(c, found)


# ---------- 발주 ----------
def order_view(c, site: str, no: str) -> dict:
    h = one(c.execute("SELECT * FROM purchase_order WHERE company_code=? AND site_code=? AND order_no=?", (COMPANY, site, no)))
    if not h:
        raise HttpError(404, "발주를 찾을 수 없습니다.")
    lines = rows(c.execute(
        "SELECT l.line_no, l.source_request, l.source_request_line, r.item_code, l.ordered_qty_milli, l.price_basis, l.price_id, "
        "(SELECT COALESCE(SUM(x.qty_milli),0) FROM order_line_receipt x WHERE x.company_code=l.company_code AND x.site_code=l.site_code "
        "AND x.order_no=l.order_no AND x.order_line=l.line_no) AS posted_qty_milli, "
        "l.prior_order_site, l.prior_order_no, l.prior_order_line, l.currency, l.unit_price_minor, l.quote_response, l.quote_line, q.rfq_no AS quote_rfq, "
        "s.selection_no AS quote_selection FROM purchase_order_line l "
        "JOIN approval_request_line r ON r.company_code=l.company_code AND r.site_code=l.site_code AND r.request_no=l.source_request AND r.line_no=l.source_request_line "
        "LEFT JOIN rfq_response q ON q.response_id=l.quote_response LEFT JOIN supplier_selection s ON s.selection_id=l.selection_id "
        "WHERE l.company_code=? AND l.site_code=? AND l.order_no=? ORDER BY l.line_no", (COMPANY, site, no)))
    total = 0
    for ln in lines:
        ln["ordered"] = qty(ln["ordered_qty_milli"])
        ln["posted"] = qty(ln["posted_qty_milli"])
        ln["amount_minor"] = (ln["ordered_qty_milli"] * ln["unit_price_minor"] + 500) // 1000
        total += ln["amount_minor"]
        if ln["prior_order_no"]:
            ln["prior"] = {"site": ln.pop("prior_order_site"), "order_no": ln.pop("prior_order_no"), "line": ln.pop("prior_order_line")}
        else:
            for k in ("prior_order_site", "prior_order_no", "prior_order_line"):
                ln.pop(k)
        quote = {"response_id": ln.pop("quote_response"), "line": ln.pop("quote_line"), "rfq_no": ln.pop("quote_rfq"), "selection_no": ln.pop("quote_selection")}
        if quote["response_id"]:
            ln["quote"] = quote
    return {"site": site, "order_no": no, "vendor_code": h["vendor_code"], "policy_version": h["policy_version"], "ordered_on": h["ordered_on"],
            "ordered_by": h["ordered_by"], "order_state": h["order_state"],
            "closed": None if not h["closed_at"] else {"at": h["closed_at"], "by": h["closed_by"], "reason": h["closure_reason"]},
            "lines": lines, "supply_amount_minor": total}


def _price_for(c, site: str, emp: str, ln: dict, item: str, vendor: str, ordered_on: str, src: tuple, m: int, quoted: dict) -> tuple:
    """단가 출처 규칙. 반환: (price_id, prior(site,no,line), quote(response,line,selection_id), currency, unit_price)
    quoted: 이번 발주에서 견적 응답 품목행별로 앞 라인들이 쓴 수량(같은 견적행 분할 발주의 합계 검사용)."""
    basis, none3 = ln.get("price_basis"), (None, None, None)
    if basis in ("item", "vendor"):
        pid = ln.get("price_id")
        if not pid:
            raise HttpError(400, f"price_basis={basis} 에는 price_id 가 필요합니다.")
        st, p = master(f"/internal/prices/{pid}")
        if st != 200:
            raise HttpError(400, f"단가 버전이 없습니다: {pid}")
        if p["item_code"] != item:
            raise HttpError(409, f"단가 {pid} 는 다른 품목({p['item_code']})의 단가입니다.")
        if basis == "item" and p["vendor_code"] is not None:
            raise HttpError(409, f"공통 품목 단가가 아닙니다: {pid} (거래처 {p['vendor_code']} 단가)")
        if basis == "vendor" and p["vendor_code"] != vendor:
            raise HttpError(409, f"발주 거래처({vendor})의 단가가 아닙니다: {pid}")
        if not (p["valid_from"] <= ordered_on and (p["valid_to"] is None or ordered_on < p["valid_to"])):
            raise HttpError(409, f"발주일 {ordered_on} 에 유효하지 않은 단가입니다: {pid} ({p['valid_from']} ~ {p['valid_to'] or ''})")
        return pid, none3, none3, p["currency"], p["unit_price_minor"]
    if basis in ("last_item", "last_vendor"):
        prior = ln.get("prior") or {}
        if not isinstance(prior, dict):
            raise HttpError(400, "prior 는 객체여야 합니다.")
        scalars(prior, "site", "order_no", "line")
        psite, pno, pline = str(prior.get("site") or site), prior.get("order_no"), prior.get("line")
        if not pno or not pline:
            raise HttpError(400, f"price_basis={basis} 에는 prior.order_no 와 prior.line 이 필요합니다.")
        if psite != site and not permitted(psite, emp, PUR_ORD, "read"):
            raise HttpError(403, f"권한이 없습니다: {psite} / {PUR_ORD} / read (다른 사업장의 직전 발주를 참조하려면 그 사업장의 발주 조회 권한이 필요합니다)")
        pl = one(c.execute(
            "SELECT l.*, h.vendor_code, h.order_state, r.item_code FROM purchase_order_line l "
            "JOIN purchase_order h ON h.company_code=l.company_code AND h.site_code=l.site_code AND h.order_no=l.order_no "
            "JOIN approval_request_line r ON r.company_code=l.company_code AND r.site_code=l.site_code AND r.request_no=l.source_request AND r.line_no=l.source_request_line "
            "WHERE l.company_code=? AND l.site_code=? AND l.order_no=? AND l.line_no=?", (COMPANY, psite, pno, int(pline))))
        if not pl or pl["order_state"] != "issued":
            raise HttpError(400, f"직전 발주 라인을 찾을 수 없습니다: {psite}/{pno}/{pline}")
        if pl["item_code"] != item:
            raise HttpError(409, f"직전 발주 라인의 품목({pl['item_code']})이 다릅니다.")
        if basis == "last_vendor" and pl["vendor_code"] != vendor:
            raise HttpError(409, f"직전 발주 라인의 거래처({pl['vendor_code']})가 다릅니다.")
        return None, (psite, pno, int(pline)), none3, pl["currency"], pl["unit_price_minor"]
    if basis == "quote":
        rid, qline, sel = ln.get("quote_response"), ln.get("quote_line"), None
        if ln.get("selection_no"):  # 단가확정 불러오기(이카운트 발주서입력 [단가요청]): 확정 건이 가리키는 견적판의 견적행으로 발주한다
            sel = one(c.execute("SELECT selection_id, response_id, response_line FROM supplier_selection WHERE company_code=? AND site_code=? AND selection_no=? "
                                "AND request_no=? AND request_line=? AND superseded_at IS NULL", (COMPANY, site, ln["selection_no"], *src)))
            if not sel:
                raise HttpError(409, f"{src[0]}/{src[1]} 의 유효한 단가확정이 아닙니다: {ln['selection_no']}")
            rid, qline = sel["response_id"], sel["response_line"]
        if not rid or not qline:
            raise HttpError(400, "price_basis=quote 에는 selection_no 나 quote_response·quote_line 이 필요합니다.")
        q = one(c.execute("SELECT h.*, l.offered_qty_milli, l.unit_price_minor, q.source_request, q.source_line FROM rfq_response h "
                          "JOIN rfq_response_line l ON l.response_id=h.response_id "
                          "JOIN rfq_line q ON q.company_code=h.company_code AND q.site_code=h.site_code AND q.rfq_no=h.rfq_no AND q.line_no=l.line_no "
                          "WHERE h.response_id=? AND l.line_no=? AND h.company_code=? AND h.site_code=?", (int(rid), int(qline), COMPANY, site)))
        if not q:
            raise HttpError(400, f"견적 응답 라인을 찾을 수 없습니다: {rid}/{qline}")
        if q["vendor_code"] != vendor:
            raise HttpError(409, f"발주 거래처({vendor})의 견적이 아닙니다: {q['rfq_no']} {q['vendor_code']}")
        latest = c.execute("SELECT MAX(revision) FROM rfq_response WHERE company_code=? AND site_code=? AND rfq_no=? AND vendor_code=?",
                           (COMPANY, site, q["rfq_no"], vendor)).fetchone()[0]
        # 단가확정은 확정할 때의 견적판(읽기 전용 스냅샷, G2)을 가리킨다. 견적이 나중에 개정돼도 그 판으로 발주하고, 새 판으로 바꾸려면 정정한다
        if not sel and q["revision"] < latest:
            raise HttpError(409, f"{q['rfq_no']} {vendor} 응답 {q['revision']}회차는 {latest}회차로 바뀌었습니다. 최신 회차로 발주하세요.")
        if q["unit_price_minor"] is None or q["valid_till"] is None:
            raise HttpError(409, "견적 단가와 유효기간을 확인한 뒤 발주하세요.")
        if q["valid_till"] < ordered_on:
            raise HttpError(409, f"견적 유효기간({q['valid_till']})이 지났습니다.")
        if (q["source_request"], q["source_line"]) != src:
            raise HttpError(409, f"이 견적 라인은 {q['source_request']}/{q['source_line']} 의 견적입니다.")
        key = (int(rid), int(qline))  # 같은 견적행을 여러 발주(행)로 나눠도 합계가 견적 수량을 넘지 않는다. 취소분은 품의 잔량처럼 빼고 센다
        used, planned = issued_milli(c, site, "l.quote_response=? AND l.quote_line=?", key), quoted.get(key, 0) + m
        if used + planned > q["offered_qty_milli"]:
            left = q["offered_qty_milli"] - used
            raise HttpError(409, f"견적 수량({qty(q['offered_qty_milli'])}) 중 남은 {qty(left)}보다 많이 발주할 수 없습니다.",
                            remaining=qty(left), requested=qty(planned))
        quoted[key] = planned
        return None, none3, (*key, sel and sel["selection_id"]), q["currency"], q["unit_price_minor"]
    raise HttpError(400, "price_basis 는 item | vendor | last_item | last_vendor | quote 중 하나입니다.")


def assign_item(c, site: str, rl: dict, code: str | None, emp: str) -> str:
    """미등록 품목 라인에 품목코드를 지정한다(발주·입고에는 품목코드가 있어야 한다). 이미 있으면 그대로 쓴다."""
    if rl["item_code"]:
        if code and code != rl["item_code"]:
            raise HttpError(409, f"{rl['request_no']}/{rl['line_no']} 은 이미 품목 {rl['item_code']} 입니다.")
        return rl["item_code"]
    if not code:
        raise HttpError(409, f"{rl['request_no']}/{rl['line_no']} 은 미등록 품목입니다. 기준정보에 품목을 등록하고 lines[].item_code 로 지정해 발주하세요.")
    st, it = master(f"/internal/items/{code}")
    if st != 200:
        raise HttpError(400, f"등록되지 않은 품목입니다: {code}")
    if it["uom_code"] != rl["uom_code"]:
        raise HttpError(409, f"품목 {code} 의 단위({it['uom_code']})가 청구 단위({rl['uom_code']})와 다릅니다.")
    c.execute("UPDATE approval_request_line SET item_code=? WHERE company_code=? AND site_code=? AND request_no=? AND line_no=?",
              (code, COMPANY, site, rl["request_no"], rl["line_no"]))
    c.execute("UPDATE rfq_line SET item_code=? WHERE company_code=? AND site_code=? AND source_request=? AND source_line=?",
              (code, COMPANY, site, rl["request_no"], rl["line_no"]))
    log_event(c, site, rl["request_no"], "assign", emp, f"{rl['line_no']}번 {rl['item_name']} → {code}")
    return code


@app.route("POST", "/sites/{site}/purchase-orders")
def create_order(req):
    site = req.params["site"]
    emp = authorize(req, PUR_ORD, "create")
    data = req.json
    scalars(data, "vendor_code", "ordered_on")
    vendor, _ = need(data, "vendor_code", "lines")
    lines = line_items(data)
    ordered_on = data.get("ordered_on") or date.today().isoformat()
    if master(f"/internal/vendors/{vendor}")[0] != 200:
        raise HttpError(400, f"등록되지 않은 거래처입니다: {vendor}")
    st, stage = master(f"/internal/policies/{site}/current")
    if st != 200:
        raise HttpError(409, "사업장 구매 단계 설정이 없습니다.")
    with store.write() as c:
        planned: dict[tuple, int] = {}
        quoted: dict[tuple, int] = {}
        built = []
        for i, ln in enumerate(lines, 1):
            scalars(ln, "source_request", "selection_no")
            src, src_line, m = ln.get("source_request"), ln.get("source_line"), to_milli(ln)
            if not src or not src_line or m <= 0:
                raise HttpError(400, f"{i}번 라인의 source_request, source_line, 수량이 필요합니다.")
            r = load_request(c, site, src)
            if r["approval_state"] != "approved":
                raise HttpError(409, f"{src} 는 승인된 청구품의가 아닙니다. ({r['approval_state']})")
            if r["closed_at"]:
                raise HttpError(409, f"{src} 는 종결된 청구품의입니다.")
            rl = one(c.execute("SELECT * FROM approval_request_line WHERE company_code=? AND site_code=? AND request_no=? AND line_no=?",
                               (COMPANY, site, src, int(src_line))))
            if not rl:
                raise HttpError(400, f"{src}/{src_line} 라인이 없습니다.")
            key = (src, int(src_line))
            planned[key] = planned.get(key, 0) + m
            remaining = 0 if rl["deleted_at"] else rl["requested_qty_milli"] - ordered_milli(c, site, src, int(src_line))
            if planned[key] > remaining:
                raise HttpError(409, f"{src}/{src_line} 잔량({qty(remaining)})보다 많이 발주할 수 없습니다.", remaining=qty(remaining), requested=qty(planned[key]))
            item = assign_item(c, site, rl, ln.get("item_code"), emp)
            pid, prior, quote, cur, unit = _price_for(c, site, emp, ln, item, vendor, ordered_on, key, m, quoted)
            built.append({"line_no": i, "source_request": src, "source_request_line": int(src_line), "ordered_qty_milli": m, "price_basis": ln["price_basis"],
                          "price_id": pid, "prior_order_site": prior[0], "prior_order_no": prior[1], "prior_order_line": prior[2],
                          "currency": cur, "unit_price_minor": unit, "quote_response": quote[0], "quote_line": quote[1], "selection_id": quote[2]})
        currencies = sorted({b["currency"] for b in built})
        if len(currencies) > 1:
            raise HttpError(409, f"통화가 다른 단가({', '.join(currencies)})는 한 발주로 묶을 수 없습니다. 통화별로 나눠 발주하세요.")
        no = next_no(c, "purchase_order", "order_no", "PO", site, ordered_on)
        c.execute("INSERT INTO purchase_order(company_code,site_code,order_no,vendor_code,policy_version,ordered_on,ordered_by,order_state) VALUES (?,?,?,?,?,?,?,'issued')",
                  (COMPANY, site, no, vendor, stage["policy_version"], ordered_on, emp))
        cols = ["company_code", "site_code", "order_no", *built[0]]
        c.executemany(f"INSERT INTO purchase_order_line({','.join(cols)}) VALUES ({','.join(':' + k for k in cols)})",
                      [{"company_code": COMPANY, "site_code": site, "order_no": no, **b} for b in built])
        return 201, order_view(c, site, no)


@app.route("GET", "/sites/{site}/purchase-orders")
def list_orders(req):
    site = req.params["site"]
    authorize(req, PUR_ORD, "read")
    with store.read() as c:
        if req.query.get("request_no"):
            nos = rows(c.execute("SELECT DISTINCT order_no FROM purchase_order_line WHERE company_code=? AND site_code=? AND source_request=? ORDER BY order_no",
                                 (COMPANY, site, req.query["request_no"])))
        else:
            nos = rows(c.execute("SELECT order_no FROM purchase_order WHERE company_code=? AND site_code=? ORDER BY order_no DESC", (COMPANY, site)))
        return [order_view(c, site, n["order_no"]) for n in nos]


@app.route("GET", "/sites/{site}/purchase-orders/{no}")
def get_order(req):
    site = req.params["site"]
    authorize(req, PUR_ORD, "read")
    with store.read() as c:
        return order_view(c, site, req.params["no"])


@app.route("GET", "/sites/{site}/receipt-orders")
def receipt_orders(req):
    authorize(req, RCV, "read")
    with store.read() as c:
        orders = rows(c.execute("SELECT order_no, vendor_code FROM purchase_order WHERE company_code=? AND site_code=? "
                                "AND order_state='issued' AND closed_at IS NULL ORDER BY order_no DESC",
                                (COMPANY, req.params["site"])))
        for order in orders:
            order["lines"] = rows(c.execute("SELECT line_no FROM purchase_order_line WHERE company_code=? AND site_code=? AND order_no=? ORDER BY line_no",
                                            (COMPANY, req.params["site"], order["order_no"])))
        return orders


@app.route("POST", "/sites/{site}/purchase-orders/{no}/cancel")
def cancel_order(req):
    site = req.params["site"]
    authorize(req, PUR_ORD, "close")
    st, got = call(URLS["receiving"], "GET", f"/internal/orders/{site}/{req.params['no']}/received")
    if st != 200:
        raise HttpError(502, "입고 서비스 응답 오류")
    if got["received_milli"]:  # 취소하면 그 수량을 다시 발주할 수 있게 되므로, 입고가 있으면 종결로만 끝낸다
        raise HttpError(409, "입고된 발주는 취소할 수 없습니다. 남은 수량을 더 받지 않으려면 종결처리하세요.")
    with store.write() as c:
        o = order_view(c, site, req.params["no"])
        if o["closed"]:
            raise HttpError(409, "종결된 발주는 취소할 수 없습니다.")
        c.execute("UPDATE purchase_order SET order_state='cancelled' WHERE company_code=? AND site_code=? AND order_no=?", (COMPANY, site, o["order_no"]))
        return order_view(c, site, o["order_no"])


@app.route("POST", "/sites/{site}/purchase-orders/{no}/close")
def close_order(req):
    """발주 종결. 미입고 잔량은 조회로 남고, 이후 입고가 막힌다."""
    site = req.params["site"]
    emp = authorize(req, PUR_ORD, "close")
    (reason,) = need(req.json, "reason")
    with store.write() as c:
        o = order_view(c, site, req.params["no"])
        if o["closed"]:
            raise HttpError(409, "이미 종결되었습니다.")
        c.execute("UPDATE purchase_order SET closed_at=?, closed_by=?, closure_reason=? WHERE company_code=? AND site_code=? AND order_no=?",
                  (now(), emp, reason, COMPANY, site, o["order_no"]))
        return order_view(c, site, o["order_no"])


@app.route("GET", "/internal/orders/{site}/{no}/lines/{line}")
def internal_order_line(req):
    """입고 서비스용. 발주 라인 상태, 품목, 수량, 적용된 구매 단계 설정 버전."""
    p = req.params
    with store.read() as c:
        o = order_view(c, p["site"], p["no"])
    ln = next((x for x in o["lines"] if x["line_no"] == int(p["line"])), None)
    if not ln:
        raise HttpError(404, "발주 라인 없음")
    return {"order_state": o["order_state"], "closed": o["closed"], "vendor_code": o["vendor_code"], "policy_version": o["policy_version"],
            "item_code": ln["item_code"], "ordered_qty_milli": ln["ordered_qty_milli"]}


@app.route("GET", "/sites/{site}/purchase-history")
def history(req):
    """발주 이력과 확정 단가. 벤핏이 직전 단가·기존 거래처 실적을 볼 때 쓴다.
    납기 실적(수행계획서 v1.0 §3.4)은 입고 반영 수량(received)과 마지막 입고 반영일(last_received_at, 아직 없으면 null).
    SAP 발주 이력의 입고 전기일과 같은 자리이고, 입고 서비스가 알려 온 사본(order_line_receipt)에서 읽는다."""
    site = req.params["site"]
    authorize(req, PUR_ORD, "read")
    rcv = ("FROM order_line_receipt x WHERE x.company_code=l.company_code AND x.site_code=l.site_code "
           "AND x.order_no=l.order_no AND x.order_line=l.line_no")
    sql = ("SELECT h.order_no, h.vendor_code, h.ordered_on, r.item_code, l.ordered_qty_milli, l.price_basis, l.unit_price_minor, l.currency, "
           f"(SELECT COALESCE(SUM(x.qty_milli),0) {rcv}) AS received_qty_milli, (SELECT MAX(x.posted_at) {rcv}) AS last_received_at "
           "FROM purchase_order_line l JOIN purchase_order h ON h.company_code=l.company_code AND h.site_code=l.site_code AND h.order_no=l.order_no "
           "JOIN approval_request_line r ON r.company_code=l.company_code AND r.site_code=l.site_code AND r.request_no=l.source_request AND r.line_no=l.source_request_line "
           "WHERE h.company_code=? AND h.site_code=? AND h.order_state='issued'")
    args: list = [COMPANY, site]
    if req.query.get("item"):
        sql += " AND r.item_code=?"; args.append(req.query["item"])
    if req.query.get("vendor"):
        sql += " AND h.vendor_code=?"; args.append(req.query["vendor"])
    with store.read() as c:
        out = rows(c.execute(sql + " ORDER BY h.ordered_on DESC, h.order_no DESC", args))
    for r in out:
        r["ordered"], r["received"] = qty(r["ordered_qty_milli"]), qty(r["received_qty_milli"])
    return out
