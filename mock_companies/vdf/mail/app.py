"""VDF디스플레이 메일 서비스: 견적요청 메일 초안, 발송 승인, 로컬 발송 큐(스텁).

실제 SMTP 발송은 하지 않는다. dispatch 의 outcome 으로 성공·실패를 흉내 낸다.
첫 발송이 성공하면 MailDispatched 이벤트로 구매 서비스에 알린다(RFQ 문서 draft → sent).
구매 서비스가 발주 확정·취소를 알려 오면(PurchaseOrderAwarded/Confirmed/Cancelled) 그 문서의 견적요청(RFQ) 메일을 closed 로 닫는다.
공급사가 회신한 메일은 받은 메일(/inbox)로 본다. 실제 수신은 없고 시연 데이터만 있다.
발주서(PO) 메일은 발주가 확정된 문서에만 쓴다. 견적요청 본문({rfq})은 구매 서비스가 RFQ 작성 정책대로 만들어 준다.
"""
import base64
import uuid
from pathlib import Path

from vdf.common import SEED_ENV, URLS, db_env, master, require_role, resolve_user
from kit.events import consume, emit, start_relay
from kit.web import App, HttpError, Store, call, need, one, qty, rows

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


def require_open(d: dict):
    if d["state"] == "closed":
        raise HttpError(409, "발주가 확정되거나 취소되어 닫힌 메일입니다. 보낼 수 없습니다.")


def load_doc(c, user, doc_id: str) -> dict:
    d = one(c.execute("SELECT * FROM mail_document WHERE id=? AND company_id=? AND plant_code=?",
                      (int(doc_id) if doc_id.isdigit() else -1, user.company, user.plant)))
    if not d:
        raise HttpError(404, "메일 문서를 찾을 수 없습니다.")
    return d


def doc_view(c, d: dict) -> dict:
    out = {k: d[k] for k in ("id", "res_id", "author", "template", "subject", "body", "attachment_id", "recipient", "revision", "state")}
    out["order_id"] = out.pop("res_id")
    out["deliveries"] = rows(c.execute("SELECT recipient, approval_key, revision, status FROM mail_delivery WHERE company_id=? AND message_id=?", (d["company_id"], d["id"])))
    out["attempts"] = rows(c.execute("SELECT recipient, attempt, outcome, happened_at FROM mail_attempt WHERE company_id=? AND message_id=? ORDER BY attempt", (d["company_id"], d["id"])))
    out["replies"] = c.execute("SELECT COUNT(*) FROM mail_inbound WHERE company_id=? AND reply_to=?", (d["company_id"], d["id"])).fetchone()[0]
    return out


@app.route("POST", "/attachments")
def upload(req):
    user = resolve_user(req)
    require_role(user, "buyer")
    filename, mime, content = need(req.json, "filename", "mime_type", "content_base64")
    try:
        blob = base64.b64decode(content, validate=True)
    except ValueError:
        raise HttpError(400, "content_base64 가 올바르지 않습니다.")
    if len(blob) > 4 * 1024 * 1024:
        raise HttpError(413, "첨부는 4MB까지입니다.")
    aid = uuid.uuid4().hex[:12]
    with store.write() as c:
        c.execute("INSERT INTO attachment VALUES (?,?,?,?,?)", (user.company, aid, filename, mime, blob))
    return 201, {"attachment_id": aid, "filename": filename, "bytes": len(blob)}


@app.route("GET", "/templates")
def templates(req):
    user = resolve_user(req)
    with store.read() as c:
        return rows(c.execute("SELECT id, subject, body FROM mail_template WHERE company_id=?", (user.company,)))


@app.route("POST", "/documents")
def create_draft(req):
    """RFQ 문서(order_id)에 대한 메일 초안. 수신자는 거래처 담당자 이메일로 채운다.
    template=RFQ(기본)는 견적요청 중인 문서에, template=PO 는 발주 확정된 문서에만 쓴다."""
    user = resolve_user(req)
    require_role(user, "buyer")
    data = req.json
    (order_id,) = need(data, "order_id")
    st, order = call(URLS["purchase"], "GET", f"/internal/purchase-orders/{order_id}", {"X-Erp-User": user.header})
    if st != 200:
        raise HttpError(404 if st == 404 else 502, "구매 문서를 찾을 수 없습니다.")
    template_id = data.get("template", "RFQ")
    if order["state"] not in (("purchase",) if template_id == "PO" else ("draft", "sent")):
        raise HttpError(409, f"{order['state']} 상태 문서에는 {'발주서' if template_id == 'PO' else '견적요청'} 메일을 쓸 수 없습니다.")
    st, contact = master(f"/internal/contacts/{user.company}/{order['supplier']}/{order['contact']}")
    st2, plant = master(f"/internal/plants/{user.company}/{user.plant}")
    with store.write() as c:
        tpl = one(c.execute("SELECT * FROM mail_template WHERE company_id=? AND id=?", (user.company, template_id)))
        if not tpl:
            raise HttpError(400, f"메일 템플릿 없음: {template_id}")
        lines = "\n".join(f"- {ln['item_code'] or ln['item_name']} {qty(ln['qty_milli'])}{ln['uom_code']}"
                          + (f" × {ln['unit_minor']:,}원, 납기 {ln['delivery_on']}" if ln["unit_minor"] is not None else "")
                          for ln in order["lines"] if ln["qty_milli"] > 0)
        fill = {"name": order["name"], "vendor_name": contact.get("vendor_name", order["supplier"]), "lines": lines, "ship_to": plant.get("ship_to", ""),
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
    sql, args = "SELECT * FROM mail_document WHERE company_id=? AND plant_code=?", [user.company, user.plant]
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
    approval_key, revision = need(req.json, "approval_key", "revision")
    with store.write() as c:
        d = load_doc(c, user, req.params["doc_id"])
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


INBOX = ("SELECT i.id, i.reply_to, d.template AS reply_to_template, d.subject AS reply_to_subject, i.res_id AS order_id, i.sender, i.sender_name, "
         "i.subject, i.body, i.attachment_name, i.received_at, i.read_at FROM mail_inbound i LEFT JOIN mail_document d ON d.id=i.reply_to "
         "WHERE i.company_id=? AND i.plant_code=?")


@app.route("GET", "/inbox")
def inbox(req):
    """받은 메일(공급사 회신), 최근 것부터. order_id 를 주면 그 구매 문서의 회신만."""
    user = resolve_user(req)
    sql, args = INBOX, [user.company, user.plant]
    if "order_id" in req.query:
        sql += " AND i.res_id=?"; args.append(int(req.query["order_id"]) if req.query["order_id"].isdigit() else -1)
    with store.read() as c:
        return rows(c.execute(sql + " ORDER BY i.received_at DESC, i.id DESC", args))


def load_inbound(c, user, mail_id: str) -> dict:
    m = one(c.execute(INBOX + " AND i.id=?", (user.company, user.plant, int(mail_id) if mail_id.isdigit() else -1)))
    if not m:
        raise HttpError(404, "받은 메일을 찾을 수 없습니다.")
    return m


@app.route("GET", "/inbox/{mail_id}")
def get_inbound(req):
    user = resolve_user(req)
    with store.read() as c:
        return load_inbound(c, user, req.params["mail_id"])


@app.route("POST", "/inbox/{mail_id}/read")
def read_inbound(req):
    """읽음 표시. 이미 읽은 메일은 처음 읽은 시각을 그대로 둔다."""
    user = resolve_user(req)
    with store.write() as c:
        m = load_inbound(c, user, req.params["mail_id"])
        c.execute("UPDATE mail_inbound SET read_at=CURRENT_TIMESTAMP WHERE id=? AND read_at IS NULL", (m["id"],))
        return load_inbound(c, user, req.params["mail_id"])


from vdf.mail import sap_outbound
