"""SAP Communication Arrangement에 해당하는 VDF 외부 허용표."""
import hmac
import os
import re
import secrets
from urllib.parse import urlencode

from kit.oidc import TokenVerifier
from kit.web import App, HttpError, call
from vdf.common import URLS

ODATA = "/sap/opu/odata/sap"
ARRANGEMENTS = {
    "API_PRODUCT_SRV": {
        "A_Product": ("master", "Product", "Product"),
        "A_ProductDescription": ("master", "Product Language", ""),
        "A_ProductUnitsOfMeasure": ("master", "Product AlternativeUnit", ""),
        "A_ProductProcurement": ("master", "Product", ""),
    },
    "API_PURCHASEREQ_PROCESS_SRV": {
        "A_PurchaseRequisitionHeader": ("purchase", "PurchaseRequisition", "PurchaseRequisition"),
        "A_PurchaseRequisitionItem": ("purchase", "PurchaseRequisition PurReqnExternalReference PurReqnExternalSystemId",
                                      "PurchaseRequisition PurchaseRequisitionItem"),
    },
    "API_BUSINESS_PARTNER": {
        "A_Supplier": ("master", "Supplier", "Supplier"),
        "A_SupplierPurchasingOrg": ("master", "Supplier PurchasingOrganization", ""),
        "A_BusinessPartnerTaxNumber": ("master", "BusinessPartner BPTaxType BPTaxNumber", "BusinessPartner BPTaxType"),
    },
    "API_INFORECORD_PROCESS_SRV": {
        "A_PurchasingInfoRecord": ("master", "Supplier Material", ""),
        "A_PurgInfoRecdOrgPlantData": ("master", "PurchasingInfoRecord PurchasingOrganization Plant", ""),
        "A_PurgInfoRecdPrcgCndnValidity": ("master", "ConditionRecord", ""),
    },
    "API_RFQ_PROCESS_SRV": {
        "A_RequestForQuotation": ("purchase", "", "RequestForQuotation"),
        "A_RequestForQuotationItem": ("purchase", "RequestForQuotation PurchaseRequisition", ""),
        "A_RequestForQuotationBidder": ("purchase", "RequestForQuotation Supplier", ""),
    },
    "API_QTN_PROCESS_SRV": {
        "A_SupplierQuotation": ("purchase", "SupplierQuotationExternalID RequestForQuotation Supplier", "SupplierQuotation"),
        "A_SupplierQuotationItem": ("purchase", "SupplierQuotation PurchaseRequisition", ""),
    },
    "ZMOCK_PROCUREMENT_SRV": {
        "A_ProductSpecification": ("master", "Product", ""),
        "A_SupplierContact": ("master", "Supplier", ""),
        "A_PurchasingPriceCondition": ("master", "PurchasingInfoRecord", ""),
        "A_IntegrationDocument": ("purchase", "ExternalReference", ""),
        "A_SupplierQuotationHistory": ("purchase", "ExternalReference SupplierQuotation Revision", ""),
        "A_PurchaseOrderHistory": ("purchase", "Supplier Material PurchaseOrder", ""),
        "SupplierQuotationS4Request_In": ("purchase", "", ""),
        "RecordAward": ("purchase", "", ""),
    },
}
WRITES = {"A_PurchaseRequisitionHeader", "SupplierQuotationS4Request_In", "RecordAward"}
COMMANDS = WRITES - {"A_PurchaseRequisitionHeader"}
MAIL = {
    "GET": re.compile(r"/api/mail/(documents/[0-9]+|inbox(?:/[0-9]+)?)"),
    "POST": re.compile(r"/api/mail/(documents(?:/[0-9]+/(?:approve|dispatch))?)"),
}
MAIL_ROOT = "/api/mail"
MAIL_SERVICE = "ZMOCK_MAIL_SRV"  # mock 가정
CSRF_KEY = (os.environ.get("VDF_CSRF_KEY") or secrets.token_urlsafe(32)).encode()
ERROR_CODES = {400: "INVALID_REQUEST", 401: "UNAUTHENTICATED", 403: "FORBIDDEN",
               404: "NOT_FOUND", 409: "CONFLICT", 422: "UNPROCESSABLE_ENTITY"}

app = App("vdf-gateway", extra_methods=True)
verify = TokenVerifier("erp-vdf")
READER = "VENFIT_COMM"  # 연동 조회 전용 계정. 관리자가 역할을 바꿔도 연동으로는 조회만 함


def error_response(status, error):
    message = error.get("message", "")
    result = {"code": error.get("code") or ERROR_CODES.get(status, "SERVER_ERROR"),
              "message": message if isinstance(message, dict) else {"value": message}}
    if "details" in error:
        result["details"] = error["details"]
    return status, {"error": result}


def filters(expression, allowed):
    values = {}
    term = re.compile(r"([A-Za-z][A-Za-z0-9]*)\s+eq\s+'((?:[^']|'')*)'")
    while expression:
        match = term.match(expression)
        if not match or match[1] not in allowed or match[1] in values:
            raise HttpError(400, "$filter 속성 또는 식이 올바르지 않습니다.")
        values[match[1]] = match[2].replace("''", "'")
        expression = expression[match.end():]
        if expression:
            joiner = re.match(r"\s+and\s+(?=\S)", expression)
            if not joiner:
                raise HttpError(400, "$filter는 문자열 eq와 and만 지원합니다.")
            expression = expression[joiner.end():]
    return values


def keys(raw, names):
    pattern = r"'((?:[^']|'')*)'"
    if len(names) > 1:
        pattern = ",".join(f"{name}={pattern}" for name in names)
    match = re.fullmatch(pattern, raw)
    if not match:
        raise HttpError(400, "엔티티 키 형식이 올바르지 않습니다.")
    return dict(zip(names, (value.replace("''", "'") for value in match.groups())))


def odata_route(method, rest):
    match = re.fullmatch(r"([^/]+)/([A-Za-z0-9_]+)(?:\((.*)\))?", rest)
    if not match:
        raise HttpError(404, "경로 없음")
    service, entity, raw_key = match.groups()
    route = ARRANGEMENTS.get(service, {}).get(entity)
    if not route or (method == "POST" and (entity not in WRITES or raw_key is not None)):
        raise HttpError(404, "경로 없음")
    if method == "GET" and (entity in COMMANDS or (entity == "A_RequestForQuotation" and raw_key is None)):
        raise HttpError(404, "경로 없음")
    if raw_key is not None and not route[2]:
        raise HttpError(404, "경로 없음")
    return entity, raw_key, route


def odata(req, route, headers):
    entity, raw_key, (upstream, allowed, key_fields) = route
    if set(req.query) - {"$filter", "$top"} or (req.query and (raw_key is not None or req.method != "GET")):
        raise HttpError(400, "지원하지 않는 OData 쿼리입니다.")
    top = req.query.get("$top")
    if top is not None:
        if not re.fullmatch(r"0*[1-9][0-9]*", top):
            raise HttpError(400, "$top은 양의 정수여야 합니다.")
        top = top.lstrip("0")
    query = filters(req.query.get("$filter", ""), allowed.split())
    if raw_key is not None:
        query = {"single": "1", **keys(raw_key, key_fields.split())}
        for field in {"PurchaseRequisition", "PurchaseRequisitionItem", "RequestForQuotation", "SupplierQuotation"} & query.keys():
            width = 5 if field == "PurchaseRequisitionItem" else 10
            if query[field].isdigit() and len(query[field]) != width:
                raise HttpError(400, "문서 또는 품목번호 길이가 올바르지 않습니다.")
    status, data = call(URLS[upstream], req.method, f"/internal/sap/{entity}?" + urlencode(query),
                        headers, req.json if req.method == "POST" else None)
    if status >= 400:
        return error_response(status, data["error"])
    if top is not None and isinstance(data, list) and len(top) <= len(str(len(data))):
        data = data[:int(top)]
    etag = data.pop("__etag", None) if isinstance(data, dict) else None
    payload = data if entity in COMMANDS else {"d": {"results": data} if isinstance(data, list) else data}
    return (status, payload, {"ETag": etag}) if etag else (status, payload)


def csrf(token, service):
    return hmac.digest(CSRF_KEY, f"csrf:{service}:{token}".encode(), "sha256").hex()


def external(req):
    path = "/" + req.params["rest"]
    rest = path.removeprefix(ODATA + "/")
    service, _, entity = rest.partition("/")
    mail_route = MAIL[req.method].fullmatch(path) if req.method in MAIL else None
    if mail_route or (req.method == "GET" and path == MAIL_ROOT):
        service, root = MAIL_SERVICE, not mail_route
    elif path.startswith(ODATA + "/") and service in ARRANGEMENTS and req.method in ("GET", "POST"):
        root = not entity and req.method == "GET"
    else:
        return error_response(404, {"message": "경로 없음"})
    try:
        route = odata_route(req.method, rest) if not (root or mail_route) else None
        login, token = verify(req)
        try:
            status, user = call(URLS["master"], "GET", "/internal/members?" + urlencode({"login": login}))
        except (HttpError, ValueError):  # 연결 실패(503)와 깨진 응답도 아래에서 502 로 알린다
            status = None
        if status == 404 or (status == 200 and user["locked"]):
            raise HttpError(403, "사용자가 없거나 잠겼습니다.")
        if status != 200:
            raise HttpError(502, "기준정보 서비스 응답 오류")
        if req.method != "GET" and (login == READER or user["role"] == "reader"):
            raise HttpError(403, "통신 사용자는 조회만 할 수 있습니다.")
        headers = {"X-Erp-User": "{company}/{plant}/{login}".format_map(user)}
        if root:
            reply = {"Cache-Control": "no-store"}
            if (req.header("X-CSRF-Token") or "").lower() == "fetch":
                reply["X-CSRF-Token"] = csrf(token, service)
            return 200, {"d": {"EntitySets": list(ARRANGEMENTS.get(service, {}))}}, reply
        if req.method == "POST" and not hmac.compare_digest(
            (req.header("X-CSRF-Token") or "").encode(), csrf(token, service).encode()
        ):
            return 403, "CSRF Token required", {"X-CSRF-Token": "Required"}
        if (match := req.header("If-Match")) is not None:
            headers["If-Match"] = match
        result = mail(req, mail_route[1], headers) if mail_route else odata(req, route, headers)
    except HttpError as exc:
        result = error_response(exc.status, {"message": exc.message, **exc.extra})
    return (*result, {"WWW-Authenticate": "Bearer"}) if result[0] == 401 else result


def mail(req, path, headers):
    from vdf.common import doc_id
    target = "/" + path if path.startswith("inbox") else "/internal/sap-mail/" + path
    query = dict(req.query)
    if path.startswith("inbox"):
        if set(query) - {"request_for_quotation", "link_state"}:
            raise HttpError(400, "지원하지 않는 수신함 조회 조건입니다.")
        if "request_for_quotation" in query:
            rfq = query["request_for_quotation"]
            if not re.fullmatch(r"[0-9]{10}", rfq):
                raise HttpError(400, "견적요청 번호는 10자리여야 합니다.")
            query["request_for_quotation"] = str(doc_id("RFQ", rfq))
    query = "?" + urlencode(query) if query else ""
    status, data = call(URLS["mail"], req.method, target + query, headers,
                        req.json if req.method == "POST" else None)
    if status >= 400:
        return error_response(status, data["error"])
    if path.startswith("inbox"):  # 사용자 권한 범위의 받은 메일 전부. RFQ 회신 선별은 Mail 어댑터가 한다(05-decisions 12/20 I3)
        data = [inbound_view(row) for row in data] if isinstance(data, list) else inbound_view(data)
    return status, data


def inbound_view(data):
    from vdf.common import doc_no
    rfq = data["request_for_quotation"]
    return {**{k: data[k] for k in ("id", "in_reply_to", "references", "message_id", "sender", "sender_name", "subject", "body",
                                    "received_at", "attachments", "link_state", "reply_to_template", "supplier")},
            "request_for_quotation": rfq and doc_no("RFQ", int(rfq))}


for method in ("GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"):
    app.route(method, "/{rest:path}")(external)
