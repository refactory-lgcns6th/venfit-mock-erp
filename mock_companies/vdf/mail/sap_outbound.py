"""SAP형 연계 메일 초안과 승인된 발송."""
import base64
import json
import os
import re
import smtplib
from email.message import EmailMessage
from urllib.parse import urlencode

from kit.quote_receipts import reference
from kit.web import HttpError, call, fingerprint, objs, one, rows, scalars
from vdf.common import URLS, doc_no, require_role, resolve_user
from vdf.mail import app as mail

store = mail.store


def message_id(doc):
    return f"<{doc['id']}.{doc['company_id']}@mail.vdf.example>"


def string(data, key):
    scalars(data, key)
    value = data.get(key)
    if not isinstance(value, str) or not value.strip():
        raise HttpError(400, f"{key} 값이 올바르지 않습니다.")
    return value


def purchase_call(user, method, path, data=None):
    status, body = call(URLS["purchase"], method, "/internal/mail-rfq/" + path, {"X-Erp-User": user.header}, data)
    if status != 200:
        error = body["error"]
        raise HttpError(status, error["message"], code=error.get("code"))
    return body


def load(c, user, doc_id):
    doc = mail.load_doc(c, user, doc_id)
    if doc["template"] == "PO":
        raise HttpError(403, "발주서 메일은 직원 전용입니다.")
    meta = one(c.execute("SELECT * FROM outbound_document WHERE document_id=?", (doc["id"],)))
    return doc, meta


def attachments(c, doc):
    return rows(c.execute("SELECT filename, mime_type, content FROM outbound_attachment WHERE document_id=? ORDER BY seq", (doc["id"],)))


def view(c, doc, meta):
    delivery = one(c.execute("SELECT * FROM mail_delivery WHERE message_id=?", (doc["id"],)))
    files = attachments(c, doc)
    if not meta and doc["attachment_id"]:
        files = rows(c.execute("SELECT filename, mime_type, content FROM attachment WHERE company_id=? AND id=?",
                               (doc["company_id"], doc["attachment_id"])))
    if meta:
        status, count = meta["status"], meta["attempt_count"]
    else:
        status = {"queued": "not_sent", "accepted": "accepted", "failed": "failed"}.get(delivery and delivery["status"], "not_sent")
        count = c.execute("SELECT COUNT(*) FROM mail_attempt WHERE message_id=?", (doc["id"],)).fetchone()[0]
    return {**{k: doc[k] for k in ("id", "revision", "subject", "body", "recipient", "state")},
            "external_ref": meta["external_ref"] if meta else None, "kind": meta["kind"] if meta else "RFQ",
            "attachments": [{"filename": f["filename"], "mime_type": f["mime_type"], "bytes": len(f["content"])} for f in files],
            "approval_key": delivery["approval_key"] if delivery else None,
            "request_for_quotation": meta["request_for_quotation"] if meta else doc_no("RFQ", doc["res_id"]),
            "delivery_status": status, "message_id": message_id(doc) if count else None,
            "attempt_count": count, "last_error": meta["last_error"] if meta else None}


def replay_draft(c, user, ref, digest):
    prev = one(c.execute("SELECT * FROM outbound_document WHERE company_id=? AND plant_code=? AND external_ref=?",
                         (user.company, user.plant, ref)))
    if prev:
        if prev["content_hash"] != digest:
            raise HttpError(409, "같은 외부 참조로 다른 메일이 등록되었습니다.", code="MAIL_REFERENCE_CONFLICT")
        return 201, view(c, *load(c, user, str(prev["document_id"])))


def create(req, user):
    data = req.json
    if data.get("kind") == "PO" or data.get("template") == "PO":
        raise HttpError(403, "발주서 메일은 직원 전용입니다.")
    ref = reference(data.get("external_ref"))
    kind = string(data, "kind")
    if kind not in {"RFQ", "REMINDER", "INQUIRY", "NEGOTIATION"}:
        raise HttpError(400, "메일 유형이 올바르지 않습니다.")
    subject, body, recipient = (string(data, field) for field in ("subject", "body", "recipient"))
    if "\n" in subject or "\r" in subject or not re.fullmatch(r"[^\s,<>@]+@[^\s,<>@]+", recipient):
        raise HttpError(400, "메일 제목 또는 수신자가 올바르지 않습니다.")
    files = []
    for item in objs(data, "attachments"):
        filename, mime, content = (string(item, field) for field in ("filename", "mime_type", "content_base64"))
        if not re.fullmatch(r"[\w.+-]+/[\w.+-]+", mime) or "\n" in filename or "\r" in filename:
            raise HttpError(400, "첨부 파일 이름 또는 형식이 올바르지 않습니다.")
        try:
            content = base64.b64decode(content, validate=True)
        except ValueError:
            raise HttpError(400, "첨부 본문이 Base64 형식이어야 합니다.") from None
        if len(content) > 4 * 1024 * 1024:
            raise HttpError(400, "첨부는 파일 하나에 4MB까지입니다.")
        files.append((filename, mime, content))
    digest = fingerprint(data)
    with store.read() as c:
        if replay := replay_draft(c, user, ref, digest):
            return replay
    rfq_input, rfq_no, res_id = None, None, 0
    if kind == "RFQ":
        rfq_input = {key: data.get(key) for key in ("external_ref", "purchase_requisition", "items", "supplier",
                                                   "contact_code", "currency", "submission_deadline", "recipient")}
        purchase_call(user, "POST", "validate", rfq_input)
    else:
        rfq_no = string(data, "request_for_quotation")
        if not re.fullmatch(r"[0-9]{10}", rfq_no):
            raise HttpError(400, "견적요청 번호는 10자리여야 합니다.")
        rfq = purchase_call(user, "GET", rfq_no + "?" + urlencode({"recipient": recipient}))
        res_id = rfq["order_id"]
    with store.write() as c:
        if replay := replay_draft(c, user, ref, digest):
            return replay
        doc_id = c.execute(
            "INSERT INTO mail_document(company_id,res_id,author,plant_code,template,subject,body,recipient) "
            "VALUES (?,?,?,?,'RFQ',?,?,?)", (user.company, res_id, user.login, user.plant, subject, body, recipient)
        ).lastrowid
        c.execute(
            "INSERT INTO outbound_document(document_id,company_id,plant_code,external_ref,content_hash,kind,rfq_input,request_for_quotation) "
            "VALUES (?,?,?,?,?,?,?,?)",
            (doc_id, user.company, user.plant, ref, digest, kind, json.dumps(rfq_input) if rfq_input else None, rfq_no)
        )
        c.executemany("INSERT INTO outbound_attachment VALUES (?,?,?,?,?)", [(doc_id, n, *file) for n, file in enumerate(files, 1)])
        return 201, view(c, *load(c, user, str(doc_id)))


def approval_input(req):
    data = req.json
    key = string(data, "approval_key")
    revision = data.get("revision")
    if type(revision) is not int or not 0 < revision < 2**63:
        raise HttpError(400, "revision은 양의 정수여야 합니다.")
    return key, revision


def check_revision(doc, revision):
    if revision != doc["revision"]:
        raise HttpError(409, "이미 메일 판이 변경되었습니다.", code="STALE_REVISION")


def approve(req, user):
    with store.write() as c:
        doc, meta = load(c, user, req.params["doc_id"])
        key, revision = approval_input(req)
        if not meta:
            raise HttpError(409, "SAP형 메일 초안을 등록해 주세요.", code="MAIL_APPROVAL_CONFLICT")
        check_revision(doc, revision)
        prev = one(c.execute("SELECT * FROM mail_delivery WHERE company_id=? AND approval_key=?",
                             (user.company, key)))
        if prev and prev["message_id"] == doc["id"] and prev["revision"] == revision:
            return view(c, doc, meta)
        if doc["state"] == "closed":
            raise HttpError(409, "메일이 닫혔습니다.", code="MAIL_CLOSED")
        if prev or doc["state"] != "draft":
            raise HttpError(409, "승인 키 또는 메일이 이미 승인에 사용되었습니다.", code="MAIL_APPROVAL_CONFLICT")
        c.execute("UPDATE mail_document SET state='queued' WHERE id=?", (doc["id"],))
        c.execute("INSERT INTO mail_delivery VALUES (?,?,?,?,?,'queued')", (user.company, doc["id"], doc["recipient"], key, revision))
        return view(c, *load(c, user, str(doc["id"])))


def smtp_send(doc, files):
    message = EmailMessage()
    message["From"] = "purchasing@vdf.example"
    message["To"] = doc["recipient"]
    message["Subject"] = doc["subject"]
    message["Message-ID"] = message_id(doc)
    message.set_content(doc["body"])
    for file in files:
        main, sub = file["mime_type"].split("/", 1)
        message.add_attachment(file["content"], maintype=main, subtype=sub, filename=file["filename"])
    try:
        smtp = smtplib.SMTP(os.environ.get("VDF_SMTP_HOST", "127.0.0.1"), int(os.environ.get("VDF_SMTP_PORT", "1025")), timeout=5)
    except (OSError, smtplib.SMTPException) as exc:
        return "failed", type(exc).__name__
    try:
        smtp.send_message(message)
        return "accepted", None
    except (smtplib.SMTPRecipientsRefused, smtplib.SMTPResponseException, smtplib.SMTPSenderRefused) as exc:
        return "failed", type(exc).__name__
    except (OSError, smtplib.SMTPException) as exc:
        return "unknown", type(exc).__name__
    finally:
        smtp.close()


def acknowledged(doc):
    url = os.environ.get("VDF_MAILPIT_URL", "http://127.0.0.1:8025")
    mid = message_id(doc).strip("<>")
    try:
        status, result = call(url, "GET", "/api/v1/search?" + urlencode({"query": "message-id:" + mid}), timeout=3)
    except HttpError:
        return False
    return status == 200 and any(str(row.get("MessageID", "")).strip("<>") == mid for row in result.get("messages", []))


def check_dispatch(c, doc, meta, key, revision):
    check_revision(doc, revision)
    delivery = one(c.execute("SELECT * FROM mail_delivery WHERE company_id=? AND message_id=? AND approval_key=?",
                             (doc["company_id"], doc["id"], key)))
    status = meta["status"] if meta else delivery and delivery["status"]
    if doc["state"] == "closed" and status not in ("pending", "unknown", "accepted"):
        raise HttpError(409, "메일이 닫혔습니다.", code="MAIL_CLOSED")
    if not delivery:
        raise HttpError(409, "이 메일 판이 승인되지 않았습니다.", code="MAIL_NOT_APPROVED")
    if not meta and delivery["status"] != "accepted":
        raise HttpError(409, "SAP형 메일 초안을 등록해 주세요.", code="MAIL_NOT_APPROVED")


def dispatch(req, user):
    doc_id = req.params["doc_id"]
    with store.read() as c:
        doc, meta = load(c, user, doc_id)
        key, revision = approval_input(req)
        check_dispatch(c, doc, meta, key, revision)
        if not meta:
            return view(c, doc, meta)
    status = meta["status"]
    if status in ("not_sent", "failed"):
        rfq = None
        if meta["kind"] == "RFQ":
            rfq = purchase_call(user, "POST", "prepare", json.loads(meta["rfq_input"]))
        else:
            purchase_call(user, "GET", meta["request_for_quotation"] + "?" + urlencode({"recipient": doc["recipient"]}))
        with store.write() as c:
            doc, current = load(c, user, doc_id)
            check_dispatch(c, doc, current, key, revision)
            if (current["status"], current["attempt_count"]) != (status, meta["attempt_count"]):
                return (202 if current["status"] in ("pending", "unknown") else 200), view(c, doc, current)
            if rfq:
                c.execute("UPDATE mail_document SET res_id=? WHERE id=?", (rfq["order_id"], doc["id"]))
                c.execute("UPDATE outbound_document SET request_for_quotation=? WHERE document_id=?",
                          (rfq["request_for_quotation"], doc["id"]))
            c.execute("UPDATE outbound_document SET status='pending', attempt_count=attempt_count+1 WHERE document_id=?", (doc["id"],))
            files = attachments(c, doc)
        status, error = smtp_send(doc, files)
    elif status in ("pending", "unknown"):
        if not acknowledged(doc):
            return 202, view_after_dispatch(user, doc_id)
        status, error = "accepted", None
    else:
        error = None
    with store.write() as c:
        current, meta = load(c, user, doc_id)
        if meta["status"] != "accepted":
            c.execute("UPDATE outbound_document SET status=?, last_error=? WHERE document_id=?", (status, error, doc["id"]))
            if status in ("accepted", "failed"):
                c.execute("UPDATE mail_delivery SET status=? WHERE message_id=?", (status, doc["id"]))
                c.execute("INSERT INTO mail_attempt(company_id,message_id,recipient,attempt,outcome) VALUES (?,?,?,?,?)",
                          (user.company, doc["id"], doc["recipient"], meta["attempt_count"], status))
            if status == "accepted" and meta["kind"] == "RFQ":
                mail.emit(c, "vdf.mail.events", "MailDispatched", current["res_id"],
                          {"company": user.company, "plant": user.plant, "login": user.login,
                           "order_id": current["res_id"], "message_id": doc["id"]})
        else:
            status = "accepted"
    if status == "accepted" and meta["kind"] == "RFQ":
        purchase_call(user, "POST", "publish", {"external_ref": meta["external_ref"]})
    return (202 if status == "unknown" else 200), view_after_dispatch(user, doc_id)


def view_after_dispatch(user, doc_id):
    with store.read() as c:
        return view(c, *load(c, user, doc_id))


def api(req):
    user = resolve_user(req)
    if req.method == "GET":
        require_role(user, "buyer", "reader")
        return view_after_dispatch(user, req.params["doc_id"])
    require_role(user, "buyer")
    action = req.params.get("action")
    if action is None:
        return create(req, user)
    return {"approve": approve, "dispatch": dispatch}[action](req, user)


def mount(app):
    app.route("POST", "/internal/sap-mail/documents")(api)
    app.route("GET", "/internal/sap-mail/documents/{doc_id}")(api)
    app.route("POST", "/internal/sap-mail/documents/{doc_id}/{action}")(api)


mount(mail.app)
