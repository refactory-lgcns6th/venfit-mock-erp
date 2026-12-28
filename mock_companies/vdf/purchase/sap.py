"""SAP형 구매 조회와 문서 단위 쓰기."""
import json
import re
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from kit.events import emit
from kit.quote_receipts import check_date, lookup_document, money_scale, receive_document, reference
from kit.web import HttpError, objs, one, rows, scalars
from vdf.common import doc_id, doc_no, master, require_role, resolve_user
from vdf.purchase import app as purchase

store = purchase.store
EPOCH = date(1970, 1, 1)


def text(data, name, limit=None, optional=False):
    scalars(data, name)
    value = data.get(name)
    if value is None and optional:
        return None
    if not isinstance(value, str) or not value.strip() or (limit is not None and len(value) > limit):
        raise HttpError(400, f"{name} 값이 올바르지 않습니다.")
    return value


def number(value, width):
    return f"{value:0{width}d}"


def key(data, name, width):
    value = text(data, name, width)
    if not re.fullmatch(rf"[0-9]{{{width}}}", value) or int(value) == 0:
        raise HttpError(400, f"{name}은 {width}자리 번호여야 합니다.")
    return int(value)


def decimal(data, name, scale, maximum, minimum=1):
    value = text(data, name, 32)
    if not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", value):
        raise HttpError(400, f"{name}은 십진 문자열이어야 합니다.")
    scaled = Decimal(value) * scale
    if scaled != scaled.to_integral_value() or not minimum <= scaled <= maximum:
        raise HttpError(422, f"{name} 값이 허용 범위를 벗어났습니다.", code="QUOTE_INVALID")
    return int(scaled)


def units(value, scale=1000):
    return None if value is None else format(Decimal(value) / scale, "f")


def timestamp(value):
    if not value:
        return None
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def odata_date(value):
    if not value:
        return None
    return f"/Date({(date.fromisoformat(value[:10]) - EPOCH).days * 86400000})/"


def parse_delivery(value):
    match = re.fullmatch(r"/Date\((-?[0-9]{1,16})\)/", value)
    if not match or int(match[1]) % 86400000:
        raise HttpError(400, "DeliveryDate는 OData UTC 자정 날짜여야 합니다.")
    try:
        return EPOCH + timedelta(days=int(match[1]) // 86400000)
    except OverflowError:
        raise HttpError(400, "DeliveryDate 범위를 벗어났습니다.") from None


def item_list(data, name):
    found = objs(data, name)
    if not found:
        raise HttpError(400, f"{name} 품목이 필요합니다.")
    return found


def fields(data, *allowed):
    if unknown := sorted(set(data) - set(allowed)):
        raise HttpError(400, "지원하지 않는 항목입니다. " + ", ".join(unknown))


# SAP Manage Purchase Requisitions 상태명. 20(1차 승인 뒤)도 다단계 승인 중이라 Awaiting Approval, 화면 ST.pr 과 같다
PR_STATUS = {"10": "Awaiting Approval", "20": "Awaiting Approval", "30": "Approved"}


def pr_summary(pr):
    return {"PurchaseRequisition": doc_no("PR", pr["id"]), "PurchaseRequisitionType": pr["doc_type"],
            "PurReqnDescription": pr["title"] or pr["reason"]}


def plant_buyer(company, plant):
    status, found = master(f"/internal/plants/{company}/{plant}")
    if status != 200:
        raise HttpError(502, "기준정보 서비스 응답 오류")
    return found["buyer"]


def pr_items(c, pr, buyer):
    for ln in purchase.pr_lines(c, pr["company_id"], pr["id"]):
        # mock 가정: SAP 삭제 표시 IsDeleted는 삭제 시 "X", 그 외에는 빈 문자열이다.
        yield {"PurchaseRequisition": doc_no("PR", pr["id"]), "PurchaseRequisitionItem": number(ln["line_no"], 5),
               "IsDeleted": "X" if ln["deleted_at"] else "",
               "Material": ln["product_code"], "Plant": pr["plant_code"],
               "PurchaseRequisitionItemText": ln["item_name"] or None,
               "RequestedQuantity": units(ln["requested_milli"]), "BaseUnit": ln["uom_code"],
               "DeliveryDate": odata_date(ln["need_by"] or pr["need_by"]),
               "PurReqnExternalReference": pr["external_id"], "PurReqnExternalSystemId": ln["external_system_id"],
               "PurReqnItemExternalReference": ln["item_external_ref"],
               # mock 가정: 담당 구매자 사번은 표준 필드 대신 고객 확장 필드(YY1_)로 준다.
               "YY1_ResponsibleBuyer": buyer,
               "ProcurementStatus": PR_STATUS[pr["pa_001"]]}


def create_pr(req, user):
    require_role(user, "requester")
    data = req.json
    fields(data, "PurchaseRequisitionType", "PurReqnDescription", "to_PurchaseReqnItem")
    doc_type = text(data, "PurchaseRequisitionType")
    title = text(data, "PurReqnDescription", 40)
    lines = []
    today = date.today()
    for item in item_list(data, "to_PurchaseReqnItem"):
        fields(item, "PurchaseRequisitionItem", "Material", "PurchaseRequisitionItemText", "RequestedQuantity",
               "BaseUnit", "DeliveryDate", "PurReqnExternalReference", "PurReqnExternalSystemId", "PurReqnItemExternalReference")
        line_no = key(item, "PurchaseRequisitionItem", 5)
        ref = text(item, "PurReqnExternalReference", 35)
        system = text(item, "PurReqnExternalSystemId", 60)
        item_ref = text(item, "PurReqnItemExternalReference", 10)
        material = text(item, "Material", optional=True)
        description = text(item, "PurchaseRequisitionItemText", 40, optional=True)
        uom = text(item, "BaseUnit")
        delivery = parse_delivery(text(item, "DeliveryDate"))
        try:
            amount = decimal(item, "RequestedQuantity", 1000, 1_000_000_000)
        except HttpError as exc:
            if exc.status != 422:
                raise
            raise HttpError(422, exc.message, code="PR_ITEM_INVALID") from exc
        if material:
            status, info = master(f"/internal/items/{user.company}/{material}")
            if status >= 500:
                raise HttpError(502, "기준정보 서비스 응답 오류")
            valid = status == 200 and uom == info["uom_code"]
        else:
            status, _ = master(f"/internal/units/{uom}")
            if status >= 500:
                raise HttpError(502, "기준정보 서비스 응답 오류")
            valid = bool(description) and status == 200
        if not valid or delivery < today:
            raise HttpError(422, "구매요청의 자재·단위·납기일을 확인해 주세요.", code="PR_ITEM_INVALID")
        lines.append((line_no, ref, system, item_ref, material, description or "", uom, delivery.isoformat(), amount))
    if len({ln[1:3] for ln in lines}) != 1 or len({ln[0] for ln in lines}) != len(lines) or len({ln[3] for ln in lines}) != len(lines):
        raise HttpError(400, "구매요청 외부 참조·시스템은 같아야 하며 품목 키와 참조는 중복될 수 없습니다.")
    status, plant = master(f"/internal/plants/{user.company}/{user.plant}")
    if status != 200:
        raise HttpError(502, "기준정보 서비스 응답 오류")
    with store.write() as c:
        duplicate = one(c.execute("SELECT * FROM purchase_request WHERE company_id=? AND external_id=?", (user.company, ref)))
        if duplicate:
            details = {}
            if duplicate["plant_code"] == user.plant and (user.role != "requester" or duplicate["requested_by"] == user.login):
                details["PurchaseRequisition"] = doc_no("PR", duplicate["id"])
            raise HttpError(409, "같은 외부 참조로 등록된 구매요청이 있습니다.",
                            code="PR_EXTERNAL_REFERENCE_EXISTS", details=details)
        if not c.execute("SELECT 1 FROM code_detail WHERE menu_cd='PRT' AND base_cd=?", (doc_type,)).fetchone():
            raise HttpError(400, "지원하지 않는 구매요청 유형입니다.")
        rid = c.execute(
            "INSERT INTO purchase_request(company_id,plant_code,requested_by,requested_on,need_by,reason,title,"
            "dept_code,purchasing_dept,doc_type,pa_001,external_id) VALUES (?,?,?,?,?,?,?,?,?,?,'10',?)",
            (user.company, user.plant, user.login, today.isoformat(), min(ln[7] for ln in lines), title, title,
             user.dept, plant["purchasing_dept"], doc_type, ref)
        ).lastrowid
        c.executemany(
            "INSERT INTO purchase_request_line(company_id,request_id,line_no,product_code,item_name,specification,"
            "uom_code,qty_milli,need_by,external_system_id,item_external_ref) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            [(user.company, rid, n, mat, name, name if mat is None else "", uom, qty, due, sys, ext)
             for n, _, sys, ext, mat, name, uom, due, qty in lines]
        )
        purchase.audit(c, user, "purchase_request", purchase.pr_key(rid), None, "10", "구매요청 등록")
        pr = purchase.load_pr(c, user, str(rid))
        return 201, {**pr_summary(pr), "to_PurchaseReqnItem": {"results": list(pr_items(c, pr, plant["buyer"]))}}


def scoped_orders(c, user):
    return rows(c.execute(
        "SELECT p.*, b.published_at, r.due_at FROM purchase_order p JOIN rfq_bidder b ON b.order_id=p.id "
        "JOIN rfq r ON r.id=p.rfq_id WHERE p.company_id=? AND p.plant_code=COALESCE(?, p.plant_code) ORDER BY p.id",
        (user.company, user.view_plant)
    ))


def rfq_items(c, order):
    return purchase.rfq_lines(c, order["company_id"], order["rfq_id"])


def current_offer(c, order):
    return one(c.execute("SELECT * FROM vendor_offer WHERE company_id=? AND order_id=? ORDER BY revision DESC LIMIT 1",
                         (order["company_id"], order["id"])))


def selection(c, order):
    return one(c.execute("SELECT * FROM quotation_selection WHERE order_id=?", (order["id"],)))


def etag(offer, awarded=False):
    return f'"rev-{offer["revision"] + int(awarded)}"'


def quote_head(order, offer, awarded):
    return {"SupplierQuotation": doc_no("QTN", order["id"]), "SupplierQuotationExternalID": offer["external_number"],
            "RequestForQuotation": doc_no("RFQ", order["id"]), "Supplier": order["partner_id"],
            "QTNLifecycleStatus": "Awarded" if awarded else "Cancelled" if order["state"] == "cancel" else "Submitted",
            "DocumentCurrency": offer["currency"], "QuotationSubmissionDate": odata_date(offer["received_at"]),
            "BindingPeriodValidityEndDate": odata_date(offer["valid_till"])}


def quote_items(c, order, offer, awarded=None):
    amounts = {r["line_no"]: r["awarded_milli"] for r in rows(c.execute(
        "SELECT line_no, awarded_milli FROM quotation_selection_item WHERE order_id=?", (order["id"],)
    ))} if awarded else {}
    source = {line["line_no"]: line for line in rfq_items(c, order)}
    sap_pricing = c.execute("SELECT 1 FROM quotation_snapshot WHERE offer_id=?", (offer["id"],)).fetchone()
    for ln in rows(c.execute("SELECT * FROM vendor_offer_line WHERE company_id=? AND offer_id=? ORDER BY order_line",
                             (offer["company_id"], offer["id"]))):
        no = ln["order_line"]
        origin = source[no]
        yield {"SupplierQuotation": doc_no("QTN", order["id"]), "SupplierQuotationItem": number(no, 5),
               "RequestForQuotation": doc_no("RFQ", order["id"]), "RequestForQuotationItem": number(no, 5),
               "PurchaseRequisition": doc_no("PR", origin["request_id"]),
               "PurchaseRequisitionItem": number(origin["request_idx"], 5),
               "ScheduleLineOrderQuantity": units(ln["offered_milli"]), "OrderQuantityUnit": origin["uom_code"],
               "NetPriceQuantity": units(purchase.price_basis(ln, sap_pricing)),
               "NetPriceAmount": units(ln["unit_minor"], money_scale(offer["currency"])),
               "DocumentCurrency": offer["currency"], "ScheduleLineDeliveryDate": odata_date(ln["delivery_on"]),
               "AwardedQuantity": units(amounts.get(no, 0))}


def purchase_history(c, order):
    if order["state"] != "purchase":
        return
    by_item = {}
    for receipt in rows(c.execute("SELECT * FROM goods_receipt WHERE order_id=? ORDER BY posting_date, reference_document", (order["id"],))):
        by_item.setdefault(receipt["line_no"], []).append(receipt)
    for ln in rows(c.execute("SELECT * FROM purchase_order_line WHERE order_id=? AND qty_milli>0 ORDER BY line_no", (order["id"],))):
        yield {"PurchaseOrder": doc_no("PO", order["id"]), "PurchaseOrderItem": number(ln["line_no"], 5),
               "Supplier": order["partner_id"], "Material": ln["product_code"], "Plant": order["plant_code"],
               "OrderDate": odata_date(order["confirmed_at"]), "OrderQuantity": units(ln["qty_milli"]),
               "OrderQuantityUnit": ln["uom_code"], "NetPriceAmount": units(ln["unit_minor"], money_scale(order["currency"])),
               "PriceBasisQuantity": units(ln["basis_qty_milli"]), "Currency": order["currency"],
               "AgreedDeliveryDate": odata_date(ln["delivery_on"]),
               "GoodsReceipts": [{"PostingDate": odata_date(r["posting_date"]), "Quantity": units(r["qty_milli"]),
                                 "Unit": ln["uom_code"], "GoodsMovementType": r["movement_type"],
                                 "IsReversal": bool(r["is_reversal"]), "ReferenceDocument": r["reference_document"]}
                                for r in by_item.get(ln["line_no"], [])]}


def supplier_contact(user, vendor, contact, recipient=None):
    status, data = master(f"/internal/contacts/{user.company}/{vendor}/{contact}?plant={user.plant}")
    if status >= 500:
        raise HttpError(502, "기준정보 서비스 응답 오류")
    if status != 200 or not data["active"] or data.get("purchasing_blocked"):
        return False
    return recipient is None or data["email"].casefold() == recipient.casefold()


def check_rfq(c, user, data):
    ref = reference(data.get("external_ref"))
    code = data.get("purchase_requisition")
    items = data.get("items")
    if not isinstance(items, list) or not items:
        raise HttpError(400, "RFQ 구매요청 품목이 필요합니다.")
    numbers = [key({"item": item}, "item", 5) for item in items]
    if len(numbers) != len(set(numbers)):
        raise HttpError(400, "RFQ 품목이 중복되었습니다.")
    vendor = reference(data.get("supplier"))
    contact = reference(data.get("contact_code"))
    recipient = text(data, "recipient")
    currency = text(data, "currency", 3)
    if not re.fullmatch("[A-Z]{3}", currency):
        raise HttpError(400, "currency는 대문자 세 자리 통화 코드여야 합니다.")
    deadline = text(data, "submission_deadline")
    try:
        parsed_deadline = datetime.fromisoformat(deadline)
    except ValueError:
        raise HttpError(400, "submission_deadline은 ISO 8601 날짜 또는 시각이어야 합니다.") from None
    try:
        pr = purchase.load_pr(c, user, str(doc_id("PR", key({"pr": code}, "pr", 10))))
    except HttpError as exc:
        if exc.status != 404:
            raise
        raise HttpError(422, "RFQ의 구매요청을 찾을 수 없습니다.", code="RFQ_INPUT_INVALID") from exc
    available = {ln["line_no"] for ln in purchase.pr_lines(c, user.company, pr["id"]) if ln["remaining_milli"] > 0}
    now = datetime.now(parsed_deadline.tzinfo)
    if (pr["pa_001"] != "30" or not set(numbers) <= available or parsed_deadline <= now
            or not supplier_contact(user, vendor, contact, recipient)):
        raise HttpError(422, "RFQ 구매요청·수량·기한·수신자를 확인해 주세요.", code="RFQ_INPUT_INVALID")
    args = {"title": pr["title"] or pr["reason"], "due_at": deadline, "currency": currency,
            "lines": [{"request_key": purchase.pr_key(pr["id"]), "request_line": n, "line_no": n} for n in numbers],
            "suppliers": [{"supplier": vendor, "contact": contact}]}
    return ref, args


def prepare_rfq(req):
    user = resolve_user(req)
    require_role(user, "buyer")
    data = req.json
    scope = (user.company, user.plant, reference(data.get("external_ref")))
    with store.write() as c:
        existing = one(c.execute("SELECT * FROM rfq_bidder WHERE company_id=? AND plant_code=? AND mail_ref=?", scope))
        if req.params["action"] == "validate":
            check_rfq(c, user, data)
            return {}
        if req.params["action"] == "publish":
            if not existing:
                raise HttpError(404, "RFQ를 찾을 수 없습니다.")
            purchase._sent(c, user, existing["order_id"], "견적요청 메일 발송")
            return {"request_for_quotation": doc_no("RFQ", existing["order_id"]), "order_id": existing["order_id"]}
        if existing:
            if not existing["published_at"]:
                check_rfq(c, user, data)
            return {"request_for_quotation": doc_no("RFQ", existing["order_id"]), "order_id": existing["order_id"]}
        ref, args = check_rfq(c, user, data)
        made = purchase.make_rfq(c, user, args)
        oid = made["documents"][0]["order_id"]
        c.execute("UPDATE rfq_bidder SET mail_ref=? WHERE order_id=?", (ref, oid))
        return {"request_for_quotation": doc_no("RFQ", oid), "order_id": oid}


def parsed_quote(data):
    fields(data, "ExternalReference", "ApprovalReference", "RequestForQuotation", "Supplier",
           "SupplierQuotationExternalID", "Currency", "QuotationSubmissionDate", "BindingPeriodValidityEndDate",
           "SourceReference", "SupplierQuotation", "Items")
    ref = reference(data.get("ExternalReference"))
    parsed = {"ExternalReference": ref, "ApprovalReference": text(data, "ApprovalReference"),
              "RequestForQuotation": number(key(data, "RequestForQuotation", 10), 10),
              "Supplier": reference(data.get("Supplier")),
              "Currency": text(data, "Currency", 3), "QuotationSubmissionDate": text(data, "QuotationSubmissionDate")}
    if not re.fullmatch("[A-Z]{3}", parsed["Currency"]):
        raise HttpError(400, "Currency는 대문자 세 자리 통화 코드여야 합니다.")
    currency_places = len(str(money_scale(parsed["Currency"]))) - 1
    check_date(parsed["QuotationSubmissionDate"], "QuotationSubmissionDate")
    for field, limit in (("SupplierQuotationExternalID", 10), ("BindingPeriodValidityEndDate", None), ("SourceReference", None)):
        value = text(data, field, limit, optional=True)
        if value is not None:
            if field == "BindingPeriodValidityEndDate":
                check_date(value, field)
            parsed[field] = value
    if "SupplierQuotation" in data:
        parsed["SupplierQuotation"] = number(key(data, "SupplierQuotation", 10), 10)
    items = []
    for item in item_list(data, "Items"):
        fields(item, "ExternalItemID", "RequestForQuotationItem", "PurchaseRequisition", "PurchaseRequisitionItem",
               "OrderQuantityUnit", "ScheduleLineDeliveryDate", "LeadDays", "ScheduleLineOrderQuantity", "PriceBasisQuantity",
               "NetPriceAmount", "QuotedTotalAmount")
        values = {field: text(item, field) for field in
                  ("ExternalItemID", "OrderQuantityUnit", "ScheduleLineOrderQuantity", "QuotedTotalAmount")}
        # 공급사가 총액이나 납품 소요일만 낸 견적도 기록한다. 빠진 단가·납기일은 발주 전에 직원이 채운다
        for field in ("ScheduleLineDeliveryDate", "PriceBasisQuantity", "NetPriceAmount"):
            if (value := text(item, field, optional=True)) is not None:
                values[field] = value
        if ("NetPriceAmount" in values) != ("PriceBasisQuantity" in values):
            raise HttpError(400, "NetPriceAmount와 PriceBasisQuantity는 함께 보내야 합니다.")
        if (days := item.get("LeadDays")) is not None:
            if type(days) is not int or not 0 <= days <= 10**9:
                raise HttpError(400, "LeadDays는 0 이상의 정수여야 합니다.")
            values["LeadDays"] = days
        if "ScheduleLineDeliveryDate" in values:
            check_date(values["ScheduleLineDeliveryDate"], "ScheduleLineDeliveryDate")
        elif "LeadDays" not in values:
            raise HttpError(400, "ScheduleLineDeliveryDate 또는 LeadDays가 필요합니다.")
        for field, width in (("RequestForQuotationItem", 5), ("PurchaseRequisition", 10), ("PurchaseRequisitionItem", 5)):
            values[field] = number(key(item, field, width), width)
        for field, places in (("ScheduleLineOrderQuantity", None), ("PriceBasisQuantity", None),
                              ("NetPriceAmount", currency_places), ("QuotedTotalAmount", currency_places)):
            if field in values:
                values[field] = normalized_decimal(values[field], field, places)
        items.append(values)
    if len({item["ExternalItemID"] for item in items}) != len(items):
        raise HttpError(400, "ExternalItemID가 중복되었습니다.")
    parsed["Items"] = sorted(items, key=lambda item: (item["RequestForQuotationItem"], item["ExternalItemID"]))
    return parsed


def normalized_decimal(value, field, places=None):
    if len(value) > 32 or not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", value):
        raise HttpError(400, f"{field}은 십진 문자열이어야 합니다.")
    whole, _, fraction = value.partition(".")
    fraction = fraction.rstrip("0")  # 12.340·120000.00 처럼 끝자리 0은 자릿수로 세지 않는다
    if places is not None and len(fraction) > places:
        raise HttpError(400, f"{field}의 통화 소수 자릿수를 초과했습니다.")
    return str(int(whole)) + ("." + fraction if fraction else "")


def check_match(match, required):
    if (required or match is not None) and (match is None or not re.fullmatch(r'"rev-[1-9][0-9]*"', match)):
        raise HttpError(400, 'If-Match는 "rev-N" 형식이어야 합니다.')


def record_quote(c, user, data, match):
    oid = doc_id("RFQ", data["RequestForQuotation"])
    order = next((row for row in scoped_orders(c, user) if row["id"] == oid), None)
    if not order or not order["published_at"]:
        raise HttpError(422, "발행한 RFQ를 찾을 수 없습니다.", code="RFQ_NOT_PUBLISHED")
    if data["Supplier"] != order["partner_id"] or not supplier_contact(user, data["Supplier"], order["contact_code"]):
        raise HttpError(422, "RFQ의 거래처를 사용할 수 없습니다.", code="SUPPLIER_UNAVAILABLE")
    asked = {number(ln["line_no"], 5): ln for ln in rfq_items(c, order)}
    check_deleted_items(data["Items"], asked, "RequestForQuotationItem")
    current = current_offer(c, order)
    editing = "SupplierQuotation" in data
    if order["state"] != "sent" or selection(c, order):
        raise HttpError(409, "견적이 마감되었습니다.", code="QUOTE_CLOSED")
    if editing:
        if data["SupplierQuotation"] != doc_no("QTN", oid) or current is None:
            raise HttpError(404, "수정할 견적을 찾을 수 없습니다.")
        if match != etag(current):
            raise HttpError(409, "다른 견적판이 이미 반영되었습니다.", code="STALE_REVISION")
    elif current:
        raise HttpError(409, "이미 RFQ에 견적이 있습니다.", code="QUOTE_EXISTS")
    if data["Currency"] != order["currency"] or data.get("BindingPeriodValidityEndDate", "9999-12-31") < data["QuotationSubmissionDate"]:
        raise HttpError(422, "견적 통화 또는 유효기간을 확인해 주세요.", code="QUOTE_INVALID")
    scale = money_scale(data["Currency"])
    lines, snapshot_items = [], []
    seen = set()
    for item in data["Items"]:
        key_no = item["RequestForQuotationItem"]
        origin = asked.get(key_no)
        if (origin is None or key_no in seen or item["PurchaseRequisition"] != doc_no("PR", origin["request_id"])
                or item["PurchaseRequisitionItem"] != number(origin["request_idx"], 5)):
            raise HttpError(422, "견적 품목과 RFQ·구매요청 품목이 일치하지 않습니다.", code="RFQ_ITEM_MISMATCH")
        seen.add(key_no)
        if purchase.load_pr(c, user, str(origin["request_id"]))["pa_001"] != "30":
            raise HttpError(422, "승인된 구매요청만 견적을 등록할 수 있습니다.", code="PR_NOT_APPROVED")
        if item["OrderQuantityUnit"] != origin["uom_code"] or item.get("ScheduleLineDeliveryDate", "9999-12-31") < data["QuotationSubmissionDate"]:
            raise HttpError(422, "견적 품목의 단위와 납기를 확인해 주세요.", code="QUOTE_INVALID")
        lines.append({"order_line": int(key_no), "offered_milli": decimal(item, "ScheduleLineOrderQuantity", 1000, 10**9),
                      "unit_minor": decimal(item, "NetPriceAmount", scale, 10**9, 0) if "NetPriceAmount" in item else None,
                      "quoted_total_minor": decimal(item, "QuotedTotalAmount", scale, 2**63-1, 0),
                      "basis_qty_milli": decimal(item, "PriceBasisQuantity", 1000, 10**9) if "PriceBasisQuantity" in item else None,
                      "delivery_on": item.get("ScheduleLineDeliveryDate"), "lead_days": item.get("LeadDays")})
        snapshot_items.append({"SupplierQuotationItem": key_no, **item})
    try:
        offer_id = purchase.record_offer(
            c, user, oid, {"lines": lines, "external_number": data.get("SupplierQuotationExternalID"),
                           "valid_till": data.get("BindingPeriodValidityEndDate"), "source_ref": data.get("SourceReference"),
                           "currency": data["Currency"]}, external=True
        )
    except HttpError as exc:
        if exc.status not in (400, 409, 422):
            raise
        raise HttpError(422, exc.message, code="QUOTE_INVALID") from exc
    c.execute("UPDATE vendor_offer SET received_at=? WHERE id=?", (data["QuotationSubmissionDate"], offer_id))
    offer = current_offer(c, order)
    snap = {**data, "SupplierQuotation": doc_no("QTN", oid), "Revision": offer["revision"], "SnapshotKey": number(offer_id, 10),
            "Items": snapshot_items}
    c.execute("INSERT INTO quotation_snapshot VALUES (?,?,?)",
              (offer_id, data["ExternalReference"], json.dumps(snap, ensure_ascii=False)))
    return (200 if editing else 201), {"SupplierQuotation": snap["SupplierQuotation"], "Revision": snap["Revision"],
                                       "SnapshotKey": snap["SnapshotKey"], "Items": snapshot_items,
                                       "__etag": etag(offer)}


def parsed_award(data):
    fields(data, "ExternalReference", "ApprovalReference", "SupplierQuotation", "Revision", "Note", "Items")
    parsed = {"ExternalReference": reference(data.get("ExternalReference")),
              "ApprovalReference": text(data, "ApprovalReference"),
              "SupplierQuotation": number(key(data, "SupplierQuotation", 10), 10), "Note": text(data, "Note")}
    revision = data.get("Revision")
    if type(revision) is not int or revision < 1:
        raise HttpError(400, "Revision은 양의 정수여야 합니다.")
    parsed["Revision"] = revision
    items = []
    for item in item_list(data, "Items"):
        fields(item, "SupplierQuotationItem", "PurchaseRequisition", "PurchaseRequisitionItem", "AwardedQuantity")
        values = {field: number(key(item, field, width), width) for field, width in
                  (("SupplierQuotationItem", 5), ("PurchaseRequisition", 10), ("PurchaseRequisitionItem", 5))}
        values["AwardedQuantity"] = normalized_decimal(text(item, "AwardedQuantity"), "AwardedQuantity")
        items.append(values)
    parsed["Items"] = sorted(items, key=lambda item: item["SupplierQuotationItem"])
    return parsed


def check_deleted_items(items, asked, item_key):
    for item in items:
        origin = asked.get(item[item_key])
        if (origin and origin["deleted_at"] and item["PurchaseRequisition"] == doc_no("PR", origin["request_id"])
                and item["PurchaseRequisitionItem"] == number(origin["request_idx"], 5)):
            n = origin["request_idx"]
            raise HttpError(422, f"{n}번 구매요청 품목행은 삭제되었습니다.", code="PR_ITEM_DELETED")


def record_award(c, user, data, match):
    oid = doc_id("QTN", data["SupplierQuotation"])
    order = next((row for row in scoped_orders(c, user) if row["id"] == oid), None)
    offer = current_offer(c, order) if order else None
    if not offer:
        raise HttpError(404, "견적을 찾을 수 없습니다.")
    asked = {number(ln["line_no"], 5): ln for ln in rfq_items(c, order)}
    check_deleted_items(data["Items"], asked, "SupplierQuotationItem")
    if order["state"] != "sent" or selection(c, order):
        raise HttpError(409, "견적이 마감되었습니다.", code="QUOTE_CLOSED")
    if match != etag(offer) or data["Revision"] != offer["revision"]:
        raise HttpError(409, "다른 견적판이 이미 반영되었습니다.", code="STALE_REVISION")
    offered = {item["SupplierQuotationItem"]: item for item in quote_items(c, order, offer)}
    c.execute("INSERT INTO quotation_selection VALUES (?,?,?)", (oid, offer["id"], data["Note"]))
    seen = set()
    for item in data["Items"]:
        no = item["SupplierQuotationItem"]
        prior = offered.get(no)
        try:
            amount = decimal(item, "AwardedQuantity", 1000, 10**9)
        except HttpError as exc:
            if exc.status != 422:
                raise
            raise HttpError(422, exc.message, code="AWARD_INVALID") from exc
        if (not prior or no in seen or item["PurchaseRequisition"] != prior["PurchaseRequisition"]
                or item["PurchaseRequisitionItem"] != prior["PurchaseRequisitionItem"]
                or amount > Decimal(prior["ScheduleLineOrderQuantity"]) * 1000):
            raise HttpError(422, "선정 품목과 수량이 견적 범위를 벗어났습니다.", code="AWARD_INVALID")
        seen.add(no)
        pr = purchase.load_pr(c, user, str(doc_id("PR", item["PurchaseRequisition"])))
        line = next(ln for ln in purchase.pr_lines(c, user.company, pr["id"]) if ln["line_no"] == int(item["PurchaseRequisitionItem"]))
        if pr["pa_001"] != "30" or amount > purchase.available_to_award(c, user.company, pr["id"], line, oid):
            raise HttpError(422, "선정 수량이 구매요청의 승인 범위를 벗어났습니다.", code="AWARD_INVALID")
        c.execute("INSERT INTO quotation_selection_item VALUES (?,?,?)", (oid, int(no), amount))
    purchase.audit(c, user, "vendor_offer", str(offer["id"]), "Submitted", "Awarded", data["Note"])
    emit(c, "vdf.purchase.events", "SupplierQuotationAwarded", oid,
         {"company": user.company, "order_id": oid, "offer_id": offer["id"]})
    return 200, {"SupplierQuotation": data["SupplierQuotation"], "Revision": offer["revision"],
                 "SnapshotKey": number(offer["id"], 10), "Items": data["Items"], "__etag": etag(offer, True)}


def legacy_snapshot(c, order, offer, ref):
    header = quote_head(order, offer, False)
    header["QuotationSubmissionDate"] = offer["received_at"][:10]
    header["BindingPeriodValidityEndDate"] = offer["valid_till"]
    header["Currency"] = header.pop("DocumentCurrency")
    header.pop("QTNLifecycleStatus")
    lines = []
    for item in quote_items(c, order, offer):
        details = one(c.execute("SELECT * FROM vendor_offer_line WHERE offer_id=? AND order_line=?",
                                (offer["id"], int(item["SupplierQuotationItem"]))))
        for field in ("SupplierQuotation", "RequestForQuotation", "DocumentCurrency", "AwardedQuantity"):
            item.pop(field)
        item["ScheduleLineDeliveryDate"] = details["delivery_on"]
        item["PriceBasisQuantity"] = item.pop("NetPriceQuantity")
        item["QuotedTotalAmount"] = units(details["quoted_total_minor"], money_scale(offer["currency"]))
        item["ExternalItemID"] = item["SupplierQuotationItem"]
        if details["lead_days"] is not None:
            item["LeadDays"] = details["lead_days"]
        lines.append(item)
    return {**header, "ExternalReference": ref, "SourceReference": offer["source_ref"],
            "Revision": offer["revision"], "SnapshotKey": number(offer["id"], 10), "Items": lines}


def legacy_receipt(c, user, ref):
    return one(c.execute("SELECT * FROM integration_document WHERE company=? AND site=COALESCE(?, site) AND external_ref=?",
                         (user.company, user.view_plant, ref)))


def receipt_body(found):
    response = json.loads(found["response"])
    if found["http_status"] == 422:
        return response["error"]["details"]["receipt"]
    response.pop("__etag", None)
    return response


def get_receipt(c, user, ref):
    ref = reference(ref)
    if found := lookup_document(c, (user.company, user.view_plant, "default"), ref):
        return receipt_body(found)
    old = legacy_receipt(c, user, ref)
    if not old:
        raise HttpError(404, "접수 기록을 찾을 수 없습니다.")
    return legacy_body(c, user, ref, old)


def legacy_body(c, user, ref, old):
    snap = {}
    log = {"code": "ACCEPTED", "message": "문서가 접수되었습니다."}
    if old["status"] == "accepted":
        offer = one(c.execute("SELECT * FROM vendor_offer WHERE id=?", (old["quote_id"],)))
        order = purchase.load_order(c, user, offer["order_id"])
        snap = legacy_snapshot(c, order, offer, ref)
    else:
        log = json.loads(old["error_json"])
    return {"ExternalReference": ref, "Operation": "QUOTE", "Status": old["status"],
            "SupplierQuotation": snap.get("SupplierQuotation"), "Revision": snap.get("Revision"),
            "SnapshotKey": snap.get("SnapshotKey"), "Items": snap.get("Items", []), "ReceivedAt": timestamp(old["processed_at"]),
            "LogMessage": [{"LogMessageClass": "VDF", "LogMessageCode": log.get("code", "QUOTE_INVALID"),
                            "LogMessageSeverityCode": "E" if old["status"] == "rejected" else "S",
                            "LogMessageText": log["message"]}]}


def history(c, user, query):
    if not query.get("ExternalReference") and not query.get("SupplierQuotation"):
        raise HttpError(400, "ExternalReference 또는 SupplierQuotation 필터가 필요합니다.")
    if "ExternalReference" in query:
        reference(query["ExternalReference"])
    if "Revision" in query and not re.fullmatch(r"[1-9][0-9]*", query["Revision"]):
        raise HttpError(400, "Revision 필터는 양의 정수 문자열이어야 합니다.")
    result = []
    for order in scoped_orders(c, user):
        if "SupplierQuotation" in query and query["SupplierQuotation"] != doc_no("QTN", order["id"]):
            continue
        for offer in rows(c.execute("SELECT * FROM vendor_offer WHERE order_id=? ORDER BY revision", (order["id"],))):
            if "Revision" in query and query["Revision"] != str(offer["revision"]):
                continue
            snapshot = one(c.execute("SELECT * FROM quotation_snapshot WHERE offer_id=?", (offer["id"],)))
            if snapshot:
                if "ExternalReference" not in query or snapshot["external_ref"] == query["ExternalReference"]:
                    result.append(json.loads(snapshot["payload"]))
                continue
            legacy = rows(c.execute("SELECT external_ref FROM integration_document WHERE quote_id=? ORDER BY external_ref", (offer["id"],)))
            refs = [row["external_ref"] for row in legacy] or [None]
            for ref in refs:
                if "ExternalReference" not in query or ref == query["ExternalReference"]:
                    result.append(legacy_snapshot(c, order, offer, ref))
    if not result and ("ExternalReference" in query or "Revision" in query):
        raise HttpError(404, "견적판을 찾을 수 없습니다.")
    return result


def view_orders(c, user, entity):
    for order in scoped_orders(c, user):
        rfq = {"RequestForQuotation": doc_no("RFQ", order["id"])}
        if entity == "A_RequestForQuotation":
            lifecycle = "Cancelled" if order["state"] == "cancel" else "Published" if order["published_at"] else "InPreparation"
            yield {**rfq, "RFQLifecycleStatus": lifecycle, "RFQPublishingDate": odata_date(order["published_at"]),
                   "QuotationLatestSubmissionDate": odata_date(order["due_at"])}
        elif entity == "A_RequestForQuotationBidder":
            yield {**rfq, "Supplier": order["partner_id"]}
        elif entity == "A_RequestForQuotationItem":
            for line in rfq_items(c, order):
                yield {**rfq, "RequestForQuotationItem": number(line["line_no"], 5),
                       "PurchaseRequisition": doc_no("PR", line["request_id"]),
                       "PurchaseRequisitionItem": number(line["request_idx"], 5), "Material": line["item_code"]}
        elif entity == "A_PurchaseOrderHistory":
            yield from purchase_history(c, order)
        elif offer := current_offer(c, order):
            awarded = selection(c, order)
            if entity == "A_SupplierQuotation":
                yield {**quote_head(order, offer, awarded), "__etag": etag(offer, awarded is not None)}
            elif entity == "A_SupplierQuotationItem":
                yield from quote_items(c, order, offer, awarded)


def view_prs(c, user, entity, single):
    args = [user.company, user.view_plant]
    sql = "SELECT * FROM purchase_request WHERE company_id=? AND plant_code=COALESCE(?, plant_code)"
    if user.role == "requester":
        sql += " AND requested_by=?"
        args.append(user.login)
    # 조건은 고정 문구만 붙이고 값은 바인딩
    # nosemgrep: sqlalchemy-execute-raw-query
    buyers = {}  # 사업장마다 한 번만 묻는다
    for pr in rows(c.execute(sql + " ORDER BY id", args)):
        if (entity != "A_PurchaseRequisitionHeader" or single) and pr["plant_code"] not in buyers:
            buyers[pr["plant_code"]] = plant_buyer(user.company, pr["plant_code"])
        buyer = buyers.get(pr["plant_code"])
        if entity == "A_PurchaseRequisitionHeader":
            header = pr_summary(pr)
            if single:
                header["to_PurchaseReqnItem"] = {"results": list(pr_items(c, pr, buyer))}
            yield header
        else:
            yield from pr_items(c, pr, buyer)


def read(req):
    user = resolve_user(req)
    entity = req.params["entity"]
    single = "single" in req.query
    query = {k: v for k, v in req.query.items() if k != "single"}
    with store.read() as c:
        if entity.startswith("A_PurchaseRequisition"):
            output = view_prs(c, user, entity, single)
        else:
            require_role(user, "buyer", "admin", "approver", "reader")
            if entity == "A_IntegrationDocument":
                require_role(user, "buyer", "reader")
                return [get_receipt(c, user, query.get("ExternalReference"))]
            if entity == "A_SupplierQuotationHistory":
                require_role(user, "buyer", "reader")
                return history(c, user, query)
            output = view_orders(c, user, entity)
        found = [entry for entry in output if all(str(entry.get(k) or "") == v for k, v in query.items())]
        if single:
            if not found:
                raise HttpError(404, "문서를 찾을 수 없습니다.")
            return found[0]
        for entry in found:
            entry.pop("__etag", None)
        return found


def write(req):
    user = resolve_user(req)
    entity = req.params["entity"]
    if entity == "A_PurchaseRequisitionHeader":
        return create_pr(req, user)
    require_role(user, "buyer")
    is_quote = entity == "SupplierQuotationS4Request_In"
    data = parsed_quote(req.json) if is_quote else parsed_award(req.json)
    match = req.header("If-Match")
    check_match(match, not is_quote or "SupplierQuotation" in data)
    if is_quote and "SupplierQuotation" not in data and match is not None:
        raise HttpError(400, "신규 견적에는 If-Match를 지정할 수 없습니다.")
    save = record_quote if is_quote else record_award
    return receive_document(store, (user.company, user.plant, "default"), "QUOTE" if is_quote else "AWARD", data, match,
                            lambda c: save_new_receipt(c, user, data, match, save))


def save_new_receipt(c, user, data, match, save):
    if legacy_receipt(c, user, data["ExternalReference"]):
        raise HttpError(409, "이미 사용된 외부 참조입니다.", code="EXTERNAL_REFERENCE_CONFLICT")
    return save(c, user, data, match)


def get_rfq_for_mail(req):
    user = resolve_user(req)
    require_role(user, "buyer")
    oid = doc_id("RFQ", key(req.params, "number", 10))
    with store.read() as c:
        order = purchase.load_order(c, user, oid)
        found = one(c.execute("SELECT published_at FROM rfq_bidder WHERE order_id=?", (oid,)))
        if not found["published_at"] or order["state"] != "sent":
            raise HttpError(422, "발행 중인 RFQ를 찾을 수 없습니다.", code="RFQ_INPUT_INVALID")
        if not supplier_contact(user, order["partner_id"], order["contact_code"], req.query.get("recipient")):
            raise HttpError(422, "RFQ 수신자를 확인해 주세요.", code="RFQ_INPUT_INVALID")
        return {"request_for_quotation": doc_no("RFQ", oid), "order_id": oid}


def list_receipts(req):
    """직원용 인터페이스 처리 결과: 이 사업장의 접수 R(구형 견적 접수 포함), 최근 것부터.
    from·to = 접수일(UTC, YYYY-MM-DD), operation = QUOTE|AWARD, status = accepted|rejected."""
    user = resolve_user(req)
    require_role(user, "buyer")
    q = req.query
    for name in ("from", "to"):
        if name in q:
            check_date(q[name], name)
    if q.get("operation", "QUOTE") not in ("QUOTE", "AWARD") or q.get("status", "accepted") not in ("accepted", "rejected"):
        raise HttpError(400, "operation은 QUOTE·AWARD, status는 accepted·rejected 중 하나입니다.")
    scope = (user.company, user.plant)
    with store.read() as c:
        found = [receipt_body(r) for r in rows(c.execute("SELECT * FROM document_receipt WHERE company=? AND site=?", scope))]
        found += [legacy_body(c, user, r["external_ref"], r) for r in rows(c.execute("SELECT * FROM integration_document WHERE company=? AND site=?", scope))]
    keep = [r for r in found if q.get("from", "") <= r["ReceivedAt"][:10] <= q.get("to", "9999-12-31")
            and q.get("operation", r["Operation"]) == r["Operation"] and q.get("status", r["Status"]) == r["Status"]]
    return sorted(keep, key=lambda r: r["ReceivedAt"], reverse=True)


def quotation_history(req):
    """직원용 견적판 이력(읽기 전용 스냅샷). 외부 A_SupplierQuotationHistory 와 같은 내용."""
    user = resolve_user(req)
    require_role(user, "buyer")
    with store.read() as c:
        order = purchase.load_order(c, user, req.params["order_id"])
        return history(c, user, {"SupplierQuotation": doc_no("QTN", order["id"])})


def mount(app):
    app.route("GET", "/integration-documents")(list_receipts)
    app.route("GET", "/purchase-orders/{order_id}/quotation-history")(quotation_history)
    app.route("GET", "/internal/sap/{entity}")(read)
    app.route("POST", "/internal/sap/{entity}")(write)
    app.route("POST", "/internal/mail-rfq/{action}")(prepare_rfq)
    app.route("GET", "/internal/mail-rfq/{number}")(get_rfq_for_mail)


mount(purchase.app)
