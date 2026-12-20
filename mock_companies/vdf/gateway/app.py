"""VDF디스플레이의 Ven:Fit 전용 외부 API. 회사 밖(Ven:Fit)은 이 주소 하나만 안다.

Ven:Fit 대응표(docs/venfit-integration.md)에 있는 경로만 연다. 발주 확정·검토·승인 같은
ERP 내부 업무는 직원용 web 서비스로만 들어온다.

인증: X-Api-Key (회사가 Ven:Fit에 발급한 키) + X-Erp-User (회사/사업장/로그인)
"""
import hmac
import re

from vdf.common import API_KEY, URLS
from kit.web import HttpError, call, make_gateway

PO_MAIL = "Ven:Fit은 견적요청(RFQ) 메일만 다룰 수 있습니다. 발주서 메일은 ERP 구매 담당자가 보냅니다."

VENFIT_ROUTES = [(m, re.compile(p)) for m, p in (
    ("GET", r"/master/(items|me|suppliers|prices)"),
    ("GET", r"/purchase/purchase-history"),
    ("GET", r"/purchase/purchase-requests(/[^/]+)?"),
    ("POST", r"/purchase/purchase-requests"),
    ("GET", r"/purchase/purchase-requests/[^/]+/offers"),
    ("POST", r"/purchase/purchase-requests/[^/]+/quotes"),
    ("GET", r"/purchase/integration-documents/quote/[A-Za-z0-9_-]{1,64}"),
    ("GET", r"/purchase/quote-handoffs"),
    ("POST", r"/purchase/quote-handoffs"),
    ("POST", r"/mail/documents"),
    ("GET", r"/mail/documents/\d+"),
    ("GET", r"/mail/inbox(/\d+)?"),
    ("POST", r"/mail/documents/\d+/(approve|dispatch)"),
)]


def authorize(req):
    if req.params.get("prefix") != "api":
        raise HttpError(404, "경로 없음")
    if not hmac.compare_digest(req.header("X-Api-Key") or "", API_KEY):
        raise HttpError(401, "X-Api-Key 가 없거나 틀렸습니다.")
    path = f"/{req.params['svc']}/{req.params.get('rest', '')}".rstrip("/")
    if not any(m == req.method and p.fullmatch(path) for m, p in VENFIT_ROUTES):
        raise HttpError(404, "경로 없음")
    if path == "/mail/documents" and req.json.get("template", "RFQ") != "RFQ":
        raise HttpError(403, PO_MAIL)
    if m := re.fullmatch(r"/mail/documents/(\d+)/(approve|dispatch)", path):  # 직원이 만든 발주서 메일을 승인·발송하는 것도 막는다
        st, doc = call(URLS["mail"], "GET", f"/documents/{m[1]}", {"X-Erp-User": req.header("X-Erp-User") or ""})
        if st == 200 and doc["template"] != "RFQ":
            raise HttpError(403, PO_MAIL)


app = make_gateway("vdf-gateway", URLS, authorize, ("X-Erp-User",))
