"""도담푸드의 Ven:Fit 전용 외부 API. 회사 밖(Ven:Fit)은 이 주소 하나만 안다.

Ven:Fit 대응표(docs/venfit-integration.md)에 있는 경로만 연다. 발주 등록·승인·입고 처리 같은
ERP 내부 업무는 직원용 web 서비스로만 들어온다(입고 행은 조회만 연다).

인증: Zone → OAPILogin → SESSION_ID
"""
import os
import re
import secrets
import time
from threading import Lock

from dodam.common import COMPANY, URLS, master
from kit.web import HttpError, call, make_gateway

ZONE = "D1"  # mock 가정
IDLE_SECONDS = float(os.environ.get("DODAM_SESSION_IDLE_MIN", "30")) * 60  # mock 가정
# shortcut: 세션은 단일 프로세스에 저장, 복제본을 늘리면 공유 만료 저장소로 바꾼다.
sessions = {}
sessions_lock = Lock()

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
    session_id = req.query.pop("SESSION_ID", None)
    with sessions_lock:
        session = sessions.get(session_id)
        if not session or session[-1] <= time.monotonic():
            sessions.pop(session_id, None)
            raise HttpError(401, "OAPI 세션이 없거나 만료되었습니다.")
    emp, version, tag, _ = session
    status, user = master(f"/internal/employees/{emp}")
    if status not in (200, 401, 404):
        raise HttpError(502, "기준정보 서비스 응답 오류")
    with sessions_lock:
        now = time.monotonic()
        current = sessions.get(session_id)
        if (status != 200 or user["locked"] or user["api_key_version"] != version
                or user["password_tag"] != tag or not current or current[-1] <= now):  # 잠금·키 재발급·비밀번호 초기화면 끊는다
            sessions.pop(session_id, None)
            raise HttpError(401, "OAPI 세션이 없거나 만료되었습니다.")
        sessions[session_id] = (emp, version, tag, now + IDLE_SECONDS)
    return {"X-Emp-No": emp}


app = make_gateway("dodam-gateway", URLS, authorize)


@app.route("POST", "/OAPI/V2/Zone")
def zone(req):
    if req.json.get("COM_CODE") != COMPANY:
        return {"Status": "200", "Data": {"EMPTY_ZONE": True}}
    host = req.header("Host") or "127.0.0.1:8201"
    # 요청한 쪽이 보낸 Host를 그 요청에만 돌려줌
    # nosemgrep: tainted-url-host
    return {"Status": "200", "Data": {"ZONE": ZONE, "DOMAIN": "http://" + host,
                                     "COM_CODE": COMPANY}}


def login_error(name, message):
    # mock 가정: 오류 이름과 메시지
    return 500, {"Status": "500", "Data": {"name": name, "message": message}}


@app.route("POST", "/OAPI/V2/OAPILogin")
def login(req):
    try:
        form = req.json
    except HttpError as exc:
        return login_error("INVALID_LOGIN", exc.message)
    if form.get("COM_CODE") != COMPANY or form.get("ZONE") != ZONE or not all(
        isinstance(form.get(field), str) and form[field] for field in ("USER_ID", "API_CERT_KEY", "LAN_TYPE")
    ):
        return login_error("INVALID_LOGIN", "회사, 존, 언어 및 사용자 인증 정보를 확인하세요.")
    try:
        status, user = call(URLS["master"], "POST", "/internal/auth/api-key",
                            body={"user_id": form["USER_ID"], "api_cert_key": form["API_CERT_KEY"]})
    except HttpError:
        return login_error("UNAVAILABLE", "기준정보 서비스에 연결할 수 없습니다.")
    if status != 200:
        return login_error("INVALID_CREDENTIALS", "사용자 또는 API 인증키를 확인하세요.")
    session_id = secrets.token_urlsafe(32)
    with sessions_lock:
        now = time.monotonic()
        for expired in [key for key, (*_, end) in sessions.items() if end <= now]:
            del sessions[expired]
        sessions[session_id] = (user["emp_no"], user["version"], user["password_tag"], now + IDLE_SECONDS)
    return 200, {"Status": "200", "Data": {"Datas": {"SESSION_ID": session_id}}}, {"Cache-Control": "no-store"}
