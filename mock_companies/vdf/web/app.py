"""VDF디스플레이 직원용 세션과 업무 게이트웨이."""
from pathlib import Path
from urllib.parse import quote, urlencode

from kit.auth import Sessions
from kit.web import HttpError, call, make_gateway
from vdf.common import URLS

sessions = Sessions("SAP_SESSIONID_VDF_100")
HERE = Path(__file__).parent
INDEX = (HERE / "index.html").read_bytes()
LOGIN = (HERE / "login.html").read_bytes()


def current(req):
    user = sessions.current(req)
    if user:
        path = "/".join(quote(user[k], safe="") for k in ("company", "plant", "login"))
        status, member = call(URLS["master"], "GET", "/internal/members/" + path)
        # 비밀번호를 초기화하면 지문이 바뀌어 기존 세션을 끊는다
        if status == 200 and not member["locked"] and member["role"] != "reader" and member["password_tag"] == user["password_tag"]:
            return {**{k: user[k] for k in ("company", "plant", "login")}, "role": member["role"], "name": member["name"]}
        if status not in (200, 404):
            raise HttpError(502, "기준정보 서비스 응답 오류")
        sessions.end(req)
    raise HttpError(401, "로그온이 필요합니다.")


def authorize(req):
    if req.params["prefix"] != "api":
        raise HttpError(404, "경로 없음")
    user = current(req)
    return {"X-Erp-User": "{company}/{plant}/{login}".format(**user)}


app = make_gateway("vdf-web", URLS, authorize, json_only=True)


@app.route("GET", "/")
def home(req):
    try:
        current(req)
    except HttpError as e:
        if e.status != 401:
            raise
        return 200, LOGIN, {"Cache-Control": "no-store"}
    return 200, INDEX, {"Cache-Control": "no-store"}


@app.route("POST", "/api/session")
def login(req):
    d = req.json
    status, user = call(URLS["master"], "POST", "/internal/auth/password",
                        body={"login": d.get("user"), "password": d.get("password")})
    if status == 200 and user["role"] == "reader":
        raise HttpError(401, "로그인 정보가 올바르지 않습니다.")
    return sessions.start(req, user) if status == 200 else (status, user)


@app.route("GET", "/api/session")
def get_session(req):
    return 200, current(req), {"Cache-Control": "no-store"}


app.route("DELETE", "/api/session")(sessions.end)


@app.route("GET", "/api/session/grants")
def grants(req):
    query = urlencode({"login": current(req)["login"]})
    return call(URLS["master"], "GET", "/internal/oauth/grants?" + query)


@app.route("DELETE", "/api/session/grants/{grant_id}")
def revoke_grant(req):
    query = urlencode({"login": current(req)["login"]})
    grant = quote(req.params["grant_id"], safe="")
    return call(URLS["master"], "DELETE", f"/internal/oauth/grants/{grant}?{query}")
