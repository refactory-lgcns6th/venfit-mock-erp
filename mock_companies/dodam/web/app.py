"""도담푸드 직원용 세션과 업무 게이트웨이."""
import re
from pathlib import Path
from urllib.parse import quote

from dodam.common import COMPANY, URLS
from kit.auth import Sessions
from kit.web import HttpError, call, make_gateway

sessions = Sessions("DODAM_SID")
HERE = Path(__file__).parent
INDEX = (HERE / "index.html").read_bytes()
LOGIN = (HERE / "login.html").read_bytes()
# 연동 gateway 전용: 외부 견적·선정 접수와 접수 결과 조회. 직원은 견적요청 응답과 price-fixes 로 처리한다
INTEGRATION_ONLY = re.compile(r"/*sites/[^/]+/(approval-requests/[^/]+/(quotes|selections(/[^/]+/corrections)?)|integration-documents(/.*)?)/*")


def current(req):
    user = sessions.current(req)
    if user:
        emp = quote(user["emp_no"], safe="")
        status, member = call(URLS["master"], "GET", f"/internal/employees/{emp}")
        # 비밀번호를 초기화하면 지문이 바뀌어 기존 세션을 끊는다
        if status == 200 and not member["locked"] and member["password_tag"] == user["password_tag"]:
            return {k: member[k] for k in ("emp_no", "name", "dept")}
        if status not in (200, 404):
            raise HttpError(502, "기준정보 서비스 응답 오류")
        sessions.end(req)
    raise HttpError(401, "로그인이 필요합니다.")


def authorize(req):
    if req.params["prefix"] != "erp":
        raise HttpError(404, "경로 없음")
    if req.params["svc"] == "purchase" and INTEGRATION_ONLY.fullmatch(req.params["rest"]):
        raise HttpError(404, "경로 없음")
    return {"X-Emp-No": current(req)["emp_no"]}


app = make_gateway("dodam-web", URLS, authorize, json_only=True)


@app.route("GET", "/")
def home(req):
    try:
        current(req)
    except HttpError as e:
        if e.status != 401:
            raise
        return 200, LOGIN, {"Cache-Control": "no-store"}
    return 200, INDEX, {"Cache-Control": "no-store"}


@app.route("POST", "/erp/session")
def login(req):
    d = req.json
    if d.get("com_code") != COMPANY:
        raise HttpError(401, "로그인 정보가 올바르지 않습니다.")
    status, user = call(URLS["master"], "POST", "/internal/auth/password",
                        body={"emp_no": d.get("emp_no"), "password": d.get("password")})
    return sessions.start(req, user) if status == 200 else (status, user)


@app.route("GET", "/erp/session")
def get_session(req):
    return 200, current(req), {"Cache-Control": "no-store"}


app.route("DELETE", "/erp/session")(sessions.end)


@app.route("POST", "/erp/session/api-key")
def issue_key(req):
    emp = quote(current(req)["emp_no"], safe="")
    status, body = call(URLS["master"], "POST", f"/internal/auth/api-key/{emp}")
    return status, body, {"Cache-Control": "no-store"}
