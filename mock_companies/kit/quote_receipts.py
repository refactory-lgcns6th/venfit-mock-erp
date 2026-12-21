"""외부 견적 등록·접수 조회에 쓰는 공통 문서 처리."""

import json
import re
from datetime import date

from kit.web import HttpError, fingerprint, one


def reference(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", value):
        raise HttpError(400, "외부 참조는 영문·숫자·하이픈·밑줄 1~64자여야 합니다.")
    return value


def money_scale(currency):
    if currency in {"BIF", "CLP", "DJF", "GNF", "ISK", "JPY", "KMF", "KRW", "PYG", "RWF",
                    "UGX", "UYI", "VND", "VUV", "XAF", "XOF", "XPF"}:
        return 1
    if currency in {"BHD", "IQD", "JOD", "KWD", "LYD", "OMR", "TND"}:
        return 1000
    return 10000 if currency in {"CLF", "UYW"} else 100


def quote_input(data, vendor_field, number_field, unit_field):
    """두 기존 API의 필드 이름은 유지하면서 접수에 필요한 값만 정규화한다."""
    vendor = data.get(vendor_field)
    if not isinstance(vendor, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", vendor):
        raise HttpError(400, f"{vendor_field} 값이 올바르지 않습니다.")
    currency = data.get("currency", "KRW")
    if not isinstance(currency, str) or not re.fullmatch(r"[A-Z]{3}", currency):
        raise HttpError(400, "currency는 대문자 세 자리 통화 코드여야 합니다.")
    prior = data.get("previous_external_ref")
    result = {"external_ref": reference(data.get("external_ref")), "previous_external_ref": reference(prior) if prior is not None else None,
              "vendor": vendor, "currency": currency, "lines": []}
    for field in (number_field, "valid_till", "source_ref"):
        value = data.get(field)
        if value is not None and (not isinstance(value, str) or not value.strip()):
            raise HttpError(400, f"{field} 값이 올바르지 않습니다.")
        result[field] = value
    if result["valid_till"] is not None:
        check_date(result["valid_till"], "valid_till")
    if not isinstance(data.get("lines"), list) or not data["lines"]:
        raise HttpError(400, "견적 품목행이 필요합니다.")
    seen = set()
    for line in data["lines"]:
        if not isinstance(line, dict):
            raise HttpError(400, "견적 품목행은 객체여야 합니다.")
        values = {field: line.get(field) for field in
                  ("request_line", "offered_qty_milli", "quoted_total_minor", unit_field, "delivery_on", "lead_days")}
        for field in ("request_line", "offered_qty_milli", "quoted_total_minor", unit_field, "lead_days"):
            value = values[field]
            if value is None and field in (unit_field, "lead_days"):
                continue
            lower = 1 if field in ("request_line", "offered_qty_milli") else 0
            upper = (1 << 63) - 1 if field == "quoted_total_minor" else 1_000_000_000
            if type(value) is not int or not lower <= value <= upper:
                raise HttpError(400, f"{field} 값이 올바르지 않습니다.")
        if values["delivery_on"] is not None:
            check_date(values["delivery_on"], "delivery_on")
        elif values["lead_days"] is None:
            raise HttpError(400, "납기일 또는 리드타임이 필요합니다.")
        n = values["request_line"]
        if n in seen:
            raise HttpError(400, f"{n}번 요청 행이 중복되었습니다.")
        seen.add(n)
        result["lines"].append(values)
    result["lines"].sort(key=lambda item: item["request_line"])
    return result


def check_date(value, field):
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        raise HttpError(400, f"{field} 날짜 형식이 올바르지 않습니다.")
    try:
        date.fromisoformat(value)
    except ValueError as exc:
        raise HttpError(400, f"{field} 날짜가 올바르지 않습니다.") from exc


def lookup(c, scope, ref):
    return one(c.execute("SELECT * FROM integration_document WHERE company=? AND site=? AND document_type='quote' AND external_ref=?",
                         (*scope, reference(ref))))


def prior_quote(c, scope, request_no, data):
    ref = data["previous_external_ref"]
    if ref is None:
        return None
    prior = lookup(c, scope, ref)
    if not prior or prior["status"] != "accepted" or (prior["request_no"], prior["vendor"]) != (request_no, data["vendor"]):
        raise HttpError(422, "같은 요청·거래처의 기존 견적을 지정해 주세요.", code="INVALID_PREVIOUS_QUOTE")
    return prior["quote_id"]


def receipt_view(c, receipt, view):
    body = {key: receipt[key] for key in ("external_ref", "document_type", "request_no", "vendor", "status", "processed_at")}
    if receipt["status"] == "rejected":
        body["error"] = json.loads(receipt["error_json"])
        return {**body, "erp_registration_no": None, "lines": []}
    return {**body, "erp_registration_no": str(receipt["quote_id"]), **view(c, receipt["quote_id"])}


def get_receipt(store, scope, ref, view):
    with store.read() as c:
        found = lookup(c, scope, ref)
        if found is None:
            raise HttpError(404, "견적 접수 기록을 찾을 수 없습니다.")
        return receipt_view(c, found, view)


def receive_quote(store, scope, request_no, data, save, view):
    ref = data["external_ref"]
    digest = fingerprint([request_no, data])
    with store.write() as c:
        existing = lookup(c, scope, ref)
        if existing:
            if existing["content_hash"] != digest:
                raise HttpError(409, "같은 외부 참조에 다른 견적이 접수되었습니다.", code="EXTERNAL_REF_CONFLICT")
            status = 200 if existing["status"] == "accepted" else existing["http_status"]
            return status, receipt_view(c, existing, view)
        c.execute("SAVEPOINT quote_document")
        try:
            quote_id = save(c, prior_quote(c, scope, request_no, data))
        except HttpError as exc:
            if exc.status not in (409, 422):
                raise
            c.execute("ROLLBACK TO quote_document")
            status, state, quote_id = exc.status, "rejected", None
            error = json.dumps({"status": status, "message": exc.message, **exc.extra}, ensure_ascii=False)
        else:
            status, state, error = 201, "accepted", None
        c.execute("RELEASE quote_document")
        c.execute("INSERT INTO integration_document(company,site,document_type,external_ref,request_no,vendor,content_hash,status,http_status,quote_id,error_json) "
                  "VALUES (?,?,'quote',?,?,?,?,?,?,?,?)", (*scope, ref, request_no, data["vendor"], digest, state, status, quote_id, error))
        return status, receipt_view(c, lookup(c, scope, ref), view)


def lookup_document(c, scope, ref):
    # 사업장이 None 이면 회사 전체(VDF 연동 조회 계정). 외부 참조는 보내는 쪽이 회사 안에서 하나로 만든다
    return one(c.execute("SELECT * FROM document_receipt WHERE company=? AND site=COALESCE(?, site) "
                         "AND communication_user=? AND external_ref=?", (*scope, reference(ref))))


def receive_document(store, scope, operation, data, match, save):
    """Store the immutable confirmation alongside the document mutation."""
    ref = data["ExternalReference"]
    digest = fingerprint([operation, data, match])
    with store.write() as c:
        if existing := lookup_document(c, scope, ref):
            if existing["content_hash"] != digest:
                raise HttpError(409, "같은 외부 참조에 다른 내용이 접수되었습니다.", code="EXTERNAL_REFERENCE_CONFLICT")
            return (200 if existing["http_status"] == 201 else existing["http_status"],
                    json.loads(existing["response"]))
        c.execute("SAVEPOINT document")
        body = {"SupplierQuotation": None, "Revision": None, "SnapshotKey": None, "Items": []}
        try:
            status, body = save(c)
        except HttpError as exc:
            if exc.status != 422:
                raise
            c.execute("ROLLBACK TO document")
            status, code, message = 422, exc.extra["code"], exc.message
        else:
            code, message = "ACCEPTED", "문서가 접수되었습니다."
        c.execute("RELEASE document")
        timestamp = c.execute("SELECT strftime('%Y-%m-%dT%H:%M:%SZ','now')").fetchone()[0]
        receipt = {**body, "ExternalReference": ref, "Operation": operation,
                   "Status": "rejected" if status == 422 else "accepted", "ReceivedAt": timestamp,
                   "LogMessage": [{"LogMessageClass": "VDF", "LogMessageCode": code,
                                   "LogMessageSeverityCode": "E" if status == 422 else "S", "LogMessageText": message}]}
        response = receipt
        if status == 422:
            response = {"error": {"code": code, "message": message, "details": {"receipt": receipt}}}
        c.execute("INSERT INTO document_receipt VALUES (?,?,?,?,?,?,?)",
                  (*scope, ref, digest, status, json.dumps(response, ensure_ascii=False)))
        return status, response
