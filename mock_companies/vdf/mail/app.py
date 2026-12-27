"""VDF디스플레이 메일 서비스: 견적요청 메일 초안, 발송 승인, 로컬 발송 큐(스텁).

실제 SMTP 발송은 하지 않는다. dispatch 의 outcome 으로 성공·실패를 흉내 낸다.
첫 발송이 성공하면 MailDispatched 이벤트로 구매 서비스에 알린다(RFQ 문서 draft → sent).
구매 서비스가 발주 확정·취소를 알려 오면(PurchaseOrderAwarded/Confirmed/Cancelled) 그 문서의 견적요청(RFQ) 메일을 closed 로 닫는다.
메일 서버가 넘긴 공급사 회신은 사업장 메일함에 넣는다(/internal/inbox). 같은 Message-ID 는 한 번만 저장하고,
In-Reply-To·References 로 우리가 실제로 보낸(발송 수락된) 메일을 찾아 그 구매 문서·RFQ·공급사에 잇는다. 근거가 모자라면 미연결로 둔다. 받은 메일은 /inbox 로 본다.
발주서(PO) 메일은 발주가 확정된 문서에만 쓴다. 견적요청 본문({rfq})은 구매 서비스가 RFQ 작성 정책대로 만들어 준다.
"""
import base64
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path

from vdf.common import SEED_ENV, URLS, db_env, doc_no, master, require_role, resolve_user
from kit.events import consume, emit, start_relay
from kit.web import App, HttpError, Store, call, need, objs, one, qty, rows, scalars

store = Store(db_env("mail"), Path(__file__).parent, "vdf-mail.sqlite3", SEED_ENV)
app = App("vdf-mail")
app.on_startup(store.init)
app.on_startup(lambda: start_relay(store))


def on_order_closed(c, event):
    """발주가 확정되면 견적요청 메일을, 취소되면 발주서 메일까지 닫는다(아직 안 보낸 것만)."""
    closing = ("RFQ", "PO") if event["type"] == "PurchaseOrderCancelled" else ("RFQ",)
    c.execute(f"UPDATE mail_document SET state='closed' WHERE company_id=? AND res_id=? AND template IN ({','.join('?' * len(closing))}) AND state IN ('draft','queued')",
              (event["data"]["company"], event["data"]["order_id"], *closing))


app.on_startup(lambda: consume(store, "vdf-mail", ["vdf.purchase.events"],
                               {"PurchaseOrderAwarded": on_order_closed, "PurchaseOrderConfirmed": on_order_closed,
                                "PurchaseOrderCancelled": on_order_closed, "SupplierQuotationAwarded": on_order_closed}))


MAIL_HOST = "mail.vdf.example"
MSG_ID = re.compile(r"<[^<>\s]+@[^<>\s]+>")
MAX_FILES, MAX_BYTES = 10, 16 * 1024 * 1024  # 받은 메일 한 통의 첨부 개수·디코딩 총량


def message_id(d: dict) -> str:
    """보낸 메일의 RFC Message-ID. 공급사 회신의 In-Reply-To·References 가 이 값을 가리킨다.
    shortcut: 실제 발송이 없어 문서 번호로 만든다, SMTP 를 붙이면 발송 때 받은 값을 저장한다"""
    return f"<{d['id']}.{d['company_id']}@{MAIL_HOST}>"


def decode(content) -> bytes:
    try:
        blob = base64.b64decode(str(content), validate=True)
    except ValueError:
        raise HttpError(400, "content_base64 가 올바르지 않습니다.")
    if len(blob) > 4 * 1024 * 1024:
        raise HttpError(413, "첨부는 4MB까지입니다.")
    return blob


def utc(text) -> str:
    """시간대가 있는 ISO-8601 문자열(날짜와 시각 사이는 T 또는 공백) → CURRENT_TIMESTAMP 와 같은 UTC 'YYYY-MM-DD HH:MM:SS'."""
    try:
        if not (isinstance(text, str) and re.fullmatch(r"[^\sT]+[T ][^\sT]+", text)):
            raise ValueError
        t = datetime.fromisoformat(text)
        if t.tzinfo is None:
            raise ValueError
        return t.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    except (ValueError, OverflowError):
        raise HttpError(400, "received_at 은 시간대가 있는 ISO-8601 이어야 합니다(예: 2026-12-20T09:30:00+09:00).")


def require_open(d: dict):
    if d["state"] == "closed":
        raise HttpError(409, "발주가 확정되거나 취소되어 닫힌 메일입니다. 보낼 수 없습니다.")


def load_doc(c, user, doc_id: str) -> dict:
    d = one(c.execute("SELECT * FROM mail_document WHERE id=? AND company_id=? AND plant_code=COALESCE(?, plant_code)",
                      (int(doc_id) if doc_id.isdigit() else -1, user.company, user.view_plant)))
    if not d:
        raise HttpError(404, "메일 문서를 찾을 수 없습니다.")
    return d


def doc_view(c, d: dict) -> dict:
    out = {k: d[k] for k in ("id", "res_id", "author", "template", "subject", "body", "attachment_id", "recipient", "revision", "state")}
    out["order_id"] = out.pop("res_id")
    out["message_id"] = message_id(d)
    out["external_ref"] = (c.execute("SELECT external_ref FROM outbound_document WHERE document_id=?", (d["id"],)).fetchone() or [None])[0]  # 연계 메일이면 외부 참조
    out["deliveries"] = rows(c.execute("SELECT recipient, approval_key, revision, status FROM mail_delivery WHERE company_id=? AND message_id=?", (d["company_id"], d["id"])))
    out["attempts"] = rows(c.execute("SELECT recipient, attempt, outcome, happened_at FROM mail_attempt WHERE company_id=? AND message_id=? ORDER BY attempt", (d["company_id"], d["id"])))
    out["replies"] = c.execute("SELECT COUNT(*) FROM mail_inbound WHERE company_id=? AND plant_code=? AND reply_to=?",
                               (d["company_id"], d["plant_code"], d["id"])).fetchone()[0]
    return out


@app.route("POST", "/attachments")
def upload(req):
    user = resolve_user(req)
    require_role(user, "buyer")
    filename, mime, content = need(req.json, "filename", "mime_type", "content_base64")
    blob = decode(content)
    aid = uuid.uuid4().hex[:12]
    with store.write() as c:
        c.execute("INSERT INTO attachment VALUES (?,?,?,?,?)", (user.company, aid, filename, mime, blob))
    return 201, {"attachment_id": aid, "filename": filename, "bytes": len(blob)}


@app.route("GET", "/templates")
def templates(req):
    user = resolve_user(req)
    with store.read() as c:
        return rows(c.execute("SELECT id, subject, body FROM mail_template WHERE company_id=?", (user.company,)))


def per_basis(milli: int) -> str:
    """단가가 1개당이 아니면 기준수량을 붙인다."""
    return "" if milli == 1000 else f" / {qty(milli)}단위"


@app.route("POST", "/documents")
def create_draft(req):
    """RFQ 문서(order_id)에 대한 메일 초안. 수신자는 거래처 담당자 이메일로 채운다.
    template=RFQ(기본)는 견적요청 중인 문서에, template=PO 는 발주 확정된 문서에만 쓴다."""
    user = resolve_user(req)
    require_role(user, "buyer")
    data = req.json
    scalars(data, "order_id", "template", "subject", "body", "attachment_id", "recipient")
    (order_id,) = need(data, "order_id")
    if not re.fullmatch(r"\d{1,18}", str(order_id)):
        raise HttpError(400, "order_id 는 구매 문서 번호(숫자)여야 합니다.")
    st, order = call(URLS["purchase"], "GET", f"/internal/purchase-orders/{order_id}", {"X-Erp-User": user.header})
    if st != 200:
        raise HttpError(404 if st == 404 else 502, "구매 문서를 찾을 수 없습니다.")
    template_id = data.get("template", "RFQ")
    if order["state"] not in (("purchase",) if template_id == "PO" else ("draft", "sent")):
        raise HttpError(409, f"{order['state']} 상태 문서에는 {'발주서' if template_id == 'PO' else '견적요청'} 메일을 쓸 수 없습니다.")
    if template_id == "RFQ" and not order["rfq_text"]:
        raise HttpError(409, "구매요청 품목이 모두 삭제되어 견적요청 메일을 쓸 수 없습니다.")
    st, contact = master(f"/internal/contacts/{user.company}/{order['supplier']}/{order['contact']}")
    st2, plant = master(f"/internal/plants/{user.company}/{user.plant}")
    with store.write() as c:
        tpl = one(c.execute("SELECT * FROM mail_template WHERE company_id=? AND id=?", (user.company, template_id)))
        if not tpl:
            raise HttpError(400, f"메일 템플릿 없음: {template_id}")
        lines = "\n".join(f"- {ln['item_code'] or ln['item_name']} {qty(ln['qty_milli'])}{ln['uom_code']}"
                          + (f" × {ln['unit_minor']:,}원{per_basis(ln['basis_qty_milli'])}, 납기 {ln['delivery_on']}" if ln["unit_minor"] is not None else "")
                          for ln in order["lines"] if ln["qty_milli"] > 0)
        fill = {"name": doc_no("PO" if template_id == "PO" else "RFQ", int(order_id)), "vendor_name": contact.get("vendor_name", order["supplier"]), "lines": lines, "ship_to": plant.get("ship_to", ""),
                "rfq": order.get("rfq_text", "")}
        subject = data.get("subject") or tpl["subject"].format(**fill)
        body = data.get("body") or tpl["body"].format(**fill)
        cur = c.execute("INSERT INTO mail_document(company_id,res_id,author,plant_code,template,subject,body,attachment_id,recipient) VALUES (?,?,?,?,?,?,?,?,?)",
                        (user.company, int(order_id), user.login, user.plant, template_id, subject, body, data.get("attachment_id"), data.get("recipient") or contact["email"]))
        return 201, doc_view(c, load_doc(c, user, str(cur.lastrowid)))


@app.route("GET", "/documents")
def list_docs(req):
    """보낸 메일(초안 포함) 목록. 직원용 화면에서 쓴다. order_id 를 주면 그 구매 문서(RFQ 발송 건·발주)의 메일만."""
    user = resolve_user(req)
    sql, args = "SELECT * FROM mail_document WHERE company_id=? AND plant_code=COALESCE(?, plant_code)", [user.company, user.view_plant]
    if "order_id" in req.query:
        sql += " AND res_id=?"; args.append(int(req.query["order_id"]) if req.query["order_id"].isdigit() else -1)
    with store.read() as c:
        return [doc_view(c, d) for d in rows(c.execute(sql + " ORDER BY id", args))]


@app.route("GET", "/documents/{doc_id}")
def get_doc(req):
    user = resolve_user(req)
    with store.read() as c:
        return doc_view(c, load_doc(c, user, req.params["doc_id"]))


@app.route("PUT", "/documents/{doc_id}")
def revise(req):
    """초안 수정. 수정할 때마다 revision 이 올라가서, 예전 버전을 본 승인은 거절된다."""
    user = resolve_user(req)
    require_role(user, "buyer")
    data = req.json
    scalars(data, "subject", "body", "recipient", "attachment_id", "revision")
    with store.write() as c:
        d = load_doc(c, user, req.params["doc_id"])
        if c.execute("SELECT 1 FROM outbound_document WHERE document_id=?", (d["id"],)).fetchone():
            raise HttpError(409, "연계 메일 수정은 새 외부 참조로 초안을 등록해 주세요.")
        require_open(d)
        if d["state"] != "draft":
            raise HttpError(409, "발송 승인된 메일은 고칠 수 없습니다. 새 초안을 만드세요.")
        if data.get("revision") is not None and int(data["revision"]) != d["revision"]:
            raise HttpError(409, f"다른 사람이 먼저 고쳤습니다. 현재 revision={d['revision']}")
        c.execute("UPDATE mail_document SET subject=?, body=?, recipient=?, attachment_id=?, revision=revision+1 WHERE id=?",
                  (data.get("subject", d["subject"]), data.get("body", d["body"]), data.get("recipient", d["recipient"]),
                   data.get("attachment_id", d["attachment_id"]), d["id"]))
        return doc_view(c, load_doc(c, user, req.params["doc_id"]))


@app.route("POST", "/documents/{doc_id}/approve")
def approve(req):
    """발송 승인. 담당자가 본 revision 과 승인 키를 같이 보낸다. 같은 키 재요청은 처음 결과를 돌려준다."""
    user = resolve_user(req)
    require_role(user, "buyer")
    scalars(req.json, "approval_key", "revision")
    approval_key, revision = need(req.json, "approval_key", "revision")
    with store.write() as c:
        d = load_doc(c, user, req.params["doc_id"])
        if c.execute("SELECT 1 FROM outbound_document WHERE document_id=?", (d["id"],)).fetchone():
            raise HttpError(409, "연계 메일은 외부 시스템이 승인 키와 판을 지정해 승인합니다.")
        require_open(d)
        prev = one(c.execute("SELECT * FROM mail_delivery WHERE company_id=? AND approval_key=?", (user.company, approval_key)))
        if prev:
            if prev["message_id"] != d["id"] or prev["revision"] != int(revision):
                raise HttpError(409, "같은 승인 키가 다른 메일·버전에 이미 쓰였습니다.")
            return doc_view(c, d)
        if int(revision) != d["revision"]:
            raise HttpError(409, f"검토한 버전({revision})이 최신({d['revision']})이 아닙니다. 다시 확인하고 승인하세요.")
        if d["state"] != "draft":
            raise HttpError(409, "이미 승인된 메일입니다.")
        c.execute("UPDATE mail_document SET state='queued' WHERE id=?", (d["id"],))
        c.execute("INSERT INTO mail_delivery VALUES (?,?,?,?,?,'queued')", (user.company, d["id"], d["recipient"], approval_key, d["revision"]))
        return doc_view(c, load_doc(c, user, req.params["doc_id"]))


@app.route("POST", "/documents/{doc_id}/dispatch")
def dispatch(req):
    """로컬 발송 스텁. outcome=accepted|failed. 이미 성공한 수신자는 다시 보내지 않는다."""
    user = resolve_user(req)
    require_role(user, "buyer")
    outcome = req.json.get("outcome", "accepted")
    if outcome not in ("accepted", "failed"):
        raise HttpError(400, "outcome 은 accepted 또는 failed")
    first_success = False
    with store.write() as c:
        d = load_doc(c, user, req.params["doc_id"])
        if c.execute("SELECT 1 FROM outbound_document WHERE document_id=?", (d["id"],)).fetchone():
            raise HttpError(409, "연계 메일은 승인 키와 판을 지정해 발송해 주세요.")
        require_open(d)
        dels = rows(c.execute("SELECT * FROM mail_delivery WHERE company_id=? AND message_id=?", (user.company, d["id"])))
        if not dels:
            raise HttpError(409, "발송 승인 전입니다.")
        for dl in dels:
            if dl["status"] == "accepted":
                continue
            n = c.execute("SELECT COALESCE(MAX(attempt),0)+1 FROM mail_attempt WHERE company_id=? AND message_id=? AND recipient=?",
                          (user.company, d["id"], dl["recipient"])).fetchone()[0]
            c.execute("INSERT INTO mail_attempt(company_id,message_id,recipient,attempt,outcome) VALUES (?,?,?,?,?)", (user.company, d["id"], dl["recipient"], n, outcome))
            c.execute("UPDATE mail_delivery SET status=? WHERE company_id=? AND message_id=? AND recipient=?", (outcome, user.company, d["id"], dl["recipient"]))
            first_success = first_success or outcome == "accepted"
        if first_success:
            emit(c, "vdf.mail.events", "MailDispatched", d["res_id"],
                 {"company": user.company, "plant": user.plant, "login": user.login, "order_id": d["res_id"], "message_id": d["id"]})
        return doc_view(c, load_doc(c, user, req.params["doc_id"]))


# 받은 메일 한 통. 보낸 메일(d)은 같은 회사·사업장 것만 잇고, 그 밖을 가리키면 미연결로 본다. order_id·supplier 도 이었을 때만 낸다.
# request_for_quotation = 회신한 견적요청 메일의 발송 건 번호(gateway 가 SAP RFQ 번호로 바꿔 낸다), 발주서 메일 회신·미연결이면 null.
INBOX = ("SELECT i.id, i.message_id, i.in_reply_to, i.references_header AS \"references\", d.id AS reply_to, d.template AS reply_to_template, "
         "d.subject AS reply_to_subject, CASE WHEN d.id IS NULL THEN 'unlinked' ELSE 'linked' END AS link_state, "
         "CASE d.template WHEN 'RFQ' THEN CAST(i.res_id AS TEXT) END AS request_for_quotation, "
         "CASE WHEN d.id IS NOT NULL THEN i.res_id END AS order_id, CASE WHEN d.id IS NOT NULL THEN i.supplier END AS supplier, "
         "i.sender, i.sender_name, i.subject, i.body, "
         "COALESCE(i.attachment_name, (SELECT filename FROM inbound_attachment WHERE inbound_id=i.id ORDER BY idx LIMIT 1)) AS attachment_name, "
         "i.received_at, i.read_at FROM mail_inbound i "
         "LEFT JOIN mail_document d ON d.id=i.reply_to AND d.company_id=i.company_id AND d.plant_code=i.plant_code "
         "WHERE i.company_id=? AND i.plant_code=COALESCE(?, i.plant_code)")  # 사업장 None = 회사 전체(연동 조회 계정)


def inbound_view(c, m: dict, content: bool = False) -> dict:
    """첨부 메타데이터(이름·형식·크기)를 붙인다. 상세(content)에는 내용도 base64 로. 예전 시연 데이터는 이름만 있다."""
    # 붙는 열은 고정 문구 ', content'뿐이고 값은 바인딩
    # nosemgrep: sqlalchemy-execute-raw-query
    files = rows(c.execute(f"SELECT filename, mime_type, length(content) AS bytes{', content' if content else ''} FROM inbound_attachment WHERE inbound_id=? ORDER BY idx",
                           (m["id"],)))
    files = files or ([{"filename": m["attachment_name"], "mime_type": None, "bytes": None}] if m["attachment_name"] else [])
    for f in files if content else ():
        blob = f.pop("content", None)
        f["content_base64"] = None if blob is None else base64.b64encode(blob).decode()
    return {**m, "attachments": files}


@app.route("GET", "/inbox")
def inbox(req):
    """받은 메일(공급사 회신), 최근 것부터. 구매 담당자가 자기 사업장 메일함만 본다.
    order_id 를 주면 그 구매 문서의 회신만, request_for_quotation 을 주면 그 RFQ 견적요청 메일의 회신만, link_state=linked|unlinked 로 연결 여부를 거른다."""
    user = resolve_user(req)
    require_role(user, "buyer", "reader")
    sql, args = INBOX, [user.company, user.view_plant]
    if "order_id" in req.query:
        sql += " AND d.id IS NOT NULL AND i.res_id=?"; args.append(int(req.query["order_id"]) if req.query["order_id"].isdigit() else -1)
    if "request_for_quotation" in req.query:
        sql += " AND d.template='RFQ' AND i.res_id=?"; args.append(int(req.query["request_for_quotation"]) if req.query["request_for_quotation"].isdigit() else -1)
    if "link_state" in req.query:
        if req.query["link_state"] not in ("linked", "unlinked"):
            raise HttpError(400, "link_state 는 linked 또는 unlinked 입니다.")
        sql += " AND d.id IS NOT NULL" if req.query["link_state"] == "linked" else " AND d.id IS NULL"
    with store.read() as c:
        # 조건은 고정 문구만 붙이고 값은 바인딩
        # nosemgrep: sqlalchemy-execute-raw-query
        return [inbound_view(c, m) for m in rows(c.execute(sql + " ORDER BY i.received_at DESC, i.id DESC", args))]


def load_inbound(c, company: str, plant: str, mail_id: str) -> dict:
    # 조건은 고정 문구만 붙이고 값은 바인딩
    # nosemgrep: sqlalchemy-execute-raw-query
    m = one(c.execute(INBOX + " AND i.id=?", (company, plant, int(mail_id) if mail_id.isdigit() else -1)))
    if not m:
        raise HttpError(404, "받은 메일을 찾을 수 없습니다.")
    return inbound_view(c, m, content=True)


@app.route("GET", "/inbox/{mail_id}")
def get_inbound(req):
    user = resolve_user(req)
    require_role(user, "buyer", "reader")
    with store.read() as c:
        return load_inbound(c, user.company, user.view_plant, req.params["mail_id"])


@app.route("POST", "/inbox/{mail_id}/read")
def read_inbound(req):
    """읽음 표시. 이미 읽은 메일은 처음 읽은 시각을 그대로 둔다."""
    user = resolve_user(req)
    require_role(user, "buyer")
    with store.write() as c:
        m = load_inbound(c, user.company, user.plant, req.params["mail_id"])
        c.execute("UPDATE mail_inbound SET read_at=CURRENT_TIMESTAMP WHERE id=? AND read_at IS NULL", (m["id"],))
        return load_inbound(c, user.company, user.plant, req.params["mail_id"])


def replied_doc(c, company: str, plant: str, in_reply_to: str, references: str) -> dict | None:
    """In-Reply-To, 그다음 References(가까운 것부터)에서 이 메일함이 실제로 보낸 메일을 찾는다.
    발송이 수락된(mail_delivery accepted) 메일만 후보다. 초안·발송 실패 메일을 가리키면 근거가 없어 미연결."""
    for ref in MSG_ID.findall(in_reply_to) + MSG_ID.findall(references)[::-1]:
        m = re.fullmatch(rf"<(\d{{1,18}})\.{re.escape(company)}@{re.escape(MAIL_HOST)}>", ref)
        d = m and one(c.execute("SELECT * FROM mail_document d WHERE id=? AND company_id=? AND plant_code=? AND EXISTS "
                                "(SELECT 1 FROM mail_delivery WHERE company_id=d.company_id AND message_id=d.id AND status='accepted')",
                                (int(m[1]), company, plant)))
        if d:
            return d
    return None


@app.route("POST", "/internal/inbox/{company}/{plant}")
def receive(req):
    """메일 서버가 사업장 메일함에 들어온 메일을 넘긴다. 새 메일은 201, 같은 메일함에 이미 받은 Message-ID 는 처음 저장한 것을 200 으로 돌려준다.
    같은 회사의 다른 메일함에 있는 Message-ID 면 원문 없이 409. received_at(선택) = 메일함 도착 시각, 없으면 지금.
    shortcut: Mailpit 을 읽지 않고 메일 서버·시연 도구가 이 내부 API 로 넣는다, 수신 연동(Mailpit API·IMAP 폴링)이 정해지면 그 폴러가 이 경로를 부른다"""
    company, plant, data = req.params["company"], req.params["plant"], req.json
    scalars(data, "message_id", "in_reply_to", "references", "sender", "sender_name", "subject", "body", "received_at")
    mid, sender, subject = (str(v).strip() for v in need(data, "message_id", "sender", "subject"))
    if not MSG_ID.fullmatch(mid):
        raise HttpError(400, "message_id 는 <아이디@도메인> 형식이어야 합니다.")
    received_at = utc(data["received_at"]) if "received_at" in data else None
    items, files, total = objs(data, "attachments"), [], 0
    if len(items) > MAX_FILES:
        raise HttpError(413, f"첨부는 한 통에 {MAX_FILES}개까지입니다.")
    for a in items:
        scalars(a, "filename", "mime_type", "content_base64")
        (name,) = need(a, "filename")
        blob = decode(a["content_base64"]) if a.get("content_base64") else None
        total += len(blob or b"")
        if total > MAX_BYTES:
            raise HttpError(413, f"첨부는 한 통에 모두 {MAX_BYTES >> 20}MiB까지입니다.")
        files.append((str(name), str(a.get("mime_type") or "application/octet-stream"), blob))
    if master(f"/internal/plants/{company}/{plant}")[0] != 200:
        raise HttpError(404, "메일함(사업장)을 찾을 수 없습니다.")
    in_reply_to = str(data.get("in_reply_to") or "").strip() or None
    references = None if data.get("references") is None else str(data["references"])  # 원문 그대로 보관하고, 앞뒤 공백은 후보 탐색에서만 자른다
    with store.read() as c:
        d = replied_doc(c, company, plant, in_reply_to or "", (references or "").strip())
    o = None
    if d:  # 발송 건의 공급사. 구매 서비스가 확인해 주지 못하면 미연결로 받는다(재시도는 하지 않는다)
        try:
            st, o = call(URLS["purchase"], "GET", f"/internal/purchase-orders/{d['res_id']}", {"X-Erp-User": f"{company}/{plant}/{d['author']}"})
        except HttpError:
            st = 503
        d, o = (d, o) if st == 200 else (None, None)
    with store.write() as c:
        old = one(c.execute("SELECT id, plant_code FROM mail_inbound WHERE company_id=? AND message_id=?", (company, mid)))
        if old and old["plant_code"] != plant:
            raise HttpError(409, "같은 Message-ID 메일이 다른 메일함에 이미 있습니다.")
        if old:
            return 200, load_inbound(c, company, plant, str(old["id"]))
        cur = c.execute("INSERT INTO mail_inbound(company_id,plant_code,message_id,in_reply_to,references_header,reply_to,res_id,supplier,"
                        "sender,sender_name,subject,body,received_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,COALESCE(?,CURRENT_TIMESTAMP))",
                        (company, plant, mid, in_reply_to, references, d and d["id"], d and d["res_id"], o and o["supplier"],
                         sender, str(data.get("sender_name") or sender), subject, str(data.get("body") or ""), received_at))
        c.executemany("INSERT INTO inbound_attachment(inbound_id,idx,filename,mime_type,content) VALUES (?,?,?,?,?)",
                      [(cur.lastrowid, n, *f) for n, f in enumerate(files, 1)])
        return 201, load_inbound(c, company, plant, str(cur.lastrowid))


from vdf.mail import sap_outbound
