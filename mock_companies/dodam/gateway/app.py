"""도담푸드의 Ven:Fit 전용 외부 API. 회사 밖(Ven:Fit)은 이 주소 하나만 안다.

Ven:Fit 대응표(docs/venfit-integration.md)에 있는 경로만 연다. 발주 등록·승인·입고 처리 같은
ERP 내부 업무는 직원용 web 서비스로만 들어온다(입고 행은 조회만 연다).

인증: Keycloak ERP용 access token(Bearer, aud=erp-dodam).
"""
import re
from urllib.parse import quote

from dodam.common import URLS, master
from kit.oidc import TokenVerifier
from kit.web import HttpError, make_gateway

verify = TokenVerifier("erp-dodam")
READER = "E0900"  # 연동 조회 전용 계정. 관리자가 쓰기 권한을 줘도 연동으로는 조회만 한다

VENFIT_ROUTES = [(m, re.compile(p)) for m, p in (
    ("GET", r"/master/sites/[^/]+/(items|me|vendors|prices)"),
    ("GET", r"/purchase/sites/[^/]+/purchase-history"),
    ("GET", r"/purchase/sites/[^/]+/approval-requests(/[^/]+)?"),
    ("POST", r"/purchase/sites/[^/]+/approval-requests"),  # 상신은 등록 때 submit=true 로만 한다(별도 /submit 은 직원용)
    ("POST", r"/purchase/sites/[^/]+/approval-requests/[^/]+/quotes"),
    ("POST", r"/purchase/sites/[^/]+/approval-requests/[^/]+/selections"),
    ("POST", r"/purchase/sites/[^/]+/approval-requests/[^/]+/selections/[^/]+/corrections"),
    ("GET", r"/purchase/sites/[^/]+/integration-documents/(quote|selection)/[A-Za-z0-9_-]{1,64}"),
    ("GET", r"/purchase/sites/[^/]+/purchase-orders"),
    ("GET", r"/receiving/sites/[^/]+/receipts"),
)]


def authorize(req):
    if req.params.get("prefix") != "erp":
        raise HttpError(404, "경로 없음")
    path = f"/{req.params['svc']}/{req.params.get('rest', '')}".rstrip("/")
    if not any(m == req.method and p.fullmatch(path) for m, p in VENFIT_ROUTES):
        raise HttpError(404, "경로 없음")
    emp, _ = verify(req)
    if emp == READER and req.method != "GET":
        raise HttpError(403, "조회 전용 계정은 조회만 할 수 있습니다.")
    try:
        status, user = master(f"/internal/employees/{quote(emp, safe='')}")
    except (HttpError, ValueError):  # 연결 실패(503)와 깨진 응답도 아래에서 502 로 알린다
        status = None
    if status == 404 or (status == 200 and user["locked"]):
        raise HttpError(403, "사용할 수 없는 사번입니다.")
    if status != 200:
        raise HttpError(502, "기준정보 서비스 응답 오류")
    return {"X-Emp-No": emp}


app = make_gateway("dodam-gateway", URLS, authorize)
