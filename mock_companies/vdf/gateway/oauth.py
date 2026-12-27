"""VDF의 SAP형 직원 OAuth 및 통신 사용자 인증."""
import base64
import hmac
import json
import os
import secrets
import time
from datetime import datetime, timezone
from html import escape
from pathlib import Path
from threading import Lock
from urllib.parse import unquote_plus, urlencode, urlsplit

from kit.web import HttpError, call
from vdf.common import URLS

CLIENT_ID = os.environ.get("VDF_OAUTH_CLIENT_ID", "VENFIT")
CLIENT_SECRET = os.environ.get("VDF_OAUTH_CLIENT_SECRET", "venfit-demo-secret")
REDIRECT_URI = os.environ.get("VDF_OAUTH_REDIRECT_URI", "http://127.0.0.1:3000/erp/vdf/callback")
# mock 가정: 환경변수 미지정 시 시작할 때 서명 키를 생성한다.
SIGNING_KEY = (os.environ.get("VDF_OAUTH_SIGNING_KEY") or secrets.token_urlsafe(32)).encode()
OAUTH = "/sap/bc/sec/oauth2"
NO_STORE = {"Cache-Control": "no-store", "Pragma": "no-cache"}
BEARER = {"WWW-Authenticate": "Bearer"}
ACCESS_TTL = 3600
CONSENT = Path(__file__).with_name("consent.html").read_text(encoding="utf-8")

# shortcut: 인가 코드는 단일 프로세스 메모리에 저장, 복제본을 늘리면 공유 저장소의 원자적 소비로 바꾼다.
codes = {}
codes_lock = Lock()


def basic(req):
    scheme, _, value = (req.header("Authorization") or "").partition(" ")
    if scheme.lower() == "basic":
        try:
            login, separator, password = base64.b64decode(value, validate=True).decode().partition(":")
            if separator:
                return login, password
        except ValueError:
            pass
    return "", ""


def password_login(login, password):
    status, data = call(URLS["master"], "POST", "/internal/auth/password",
                        body={"login": login, "password": password})
    if status == 401:
        return None
    if status != 200:
        raise HttpError(502, "기준정보 서비스 응답 오류")
    return data


def redirect(values):
    uri = urlsplit(REDIRECT_URI)
    query = "&".join(filter(None, (uri.query, urlencode(values))))
    return 302, b"", {**NO_STORE, "Location": uri._replace(query=query).geturl()}


def oauth_error(error, status=400, headers=None):
    return status, {"error": error}, {**NO_STORE, **(headers or {})}


def consent(req, scopes):
    try:
        form = req.query if req.method == "GET" else req.form
    except (HttpError, UnicodeError):
        return oauth_error("invalid_request")
    if form.get("client_id") != CLIENT_ID or form.get("redirect_uri") != REDIRECT_URI:
        return oauth_error("invalid_request")
    if form.get("response_type") != "code":
        return oauth_error("unsupported_response_type")
    requested = form.get("scope", "").split()
    if not requested or set(requested) - scopes:
        return oauth_error("invalid_scope")
    scope = " ".join(dict.fromkeys(requested))
    state = {"state": form["state"]} if "state" in form else {}
    if req.method == "GET":
        fields = {"response_type": "code", "client_id": CLIENT_ID, "redirect_uri": REDIRECT_URI,
                  "scope": scope, **state}
        hidden = "".join(f'<input type="hidden" name="{key}" value="{escape(value)}">' for key, value in fields.items())
        items = "".join(f"<li>{escape(item)}</li>" for item in scope.split())
        page = CONSENT.replace("{{scopes}}", items).replace("{{fields}}", hidden)
        return 200, page.encode(), {**NO_STORE, "X-Frame-Options": "DENY",
                                    "Content-Security-Policy": "frame-ancestors 'none'"}
    if form.get("decision") == "deny":
        return redirect({"error": "access_denied", **state})
    if form.get("decision") != "allow":
        return oauth_error("invalid_request")
    user = password_login(form.get("login", ""), form.get("password", ""))
    if not user or user["role"] == "reader":
        return oauth_error("access_denied", 401 if not user else 403)
    status, grant = call(URLS["master"], "POST", "/internal/oauth/grants",
                         body={"login": user["login"], "client_id": CLIENT_ID, "scope": scope,
                               "password_tag": user["password_tag"]})
    if status == 401:
        return oauth_error("access_denied", 401)
    if status != 201:
        raise HttpError(502, "기준정보 서비스 응답 오류")
    code = secrets.token_urlsafe(32)
    with codes_lock:
        now = time.monotonic()
        for expired in [key for key, (_, end) in codes.items() if end <= now]:
            del codes[expired]
        codes[code] = (grant["grant_id"], now + 60)
    return redirect({"code": code, **state})


def signature(value):
    return hmac.digest(SIGNING_KEY, value.encode(), "sha256").hex()


def signed_token(kind, grant_id, scope, expiry):
    claims = {"kind": kind, "grant_id": grant_id, "scope": scope, "exp": expiry}
    payload = base64.urlsafe_b64encode(json.dumps(claims, separators=(",", ":")).encode()).decode().rstrip("=")
    return payload + "." + signature(payload)


def claims_for(value, kind):
    payload, dot, mac = value.partition(".")
    if not dot or not hmac.compare_digest(mac.encode(), signature(payload).encode()):
        return None
    claims = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
    if claims["kind"] == kind and claims["exp"] > time.time():
        return claims


def active_grant(grant_id):
    status, grant = call(URLS["master"], "GET", f"/internal/oauth/grants/{grant_id}")
    if status in (401, 404):
        return None, 0
    if status != 200:
        raise HttpError(502, "기준정보 서비스 응답 오류")
    if not grant["revoked"] and grant["client_id"] == CLIENT_ID:
        expiry = int(datetime.fromisoformat(grant["expires_at"]).replace(tzinfo=timezone.utc).timestamp())
        if expiry > time.time():
            return grant, expiry
    return None, 0


def token(req):
    login, secret = map(unquote_plus, basic(req))
    if login != CLIENT_ID or not hmac.compare_digest(secret.encode(), CLIENT_SECRET.encode()):
        return oauth_error("invalid_client", 401, {"WWW-Authenticate": 'Basic realm="VDF OAuth"'})
    try:
        form = req.form
    except (HttpError, UnicodeError):
        return oauth_error("invalid_request")
    kind = form.get("grant_type")
    if kind == "authorization_code":
        if form.get("redirect_uri") != REDIRECT_URI:
            return oauth_error("invalid_grant")
        with codes_lock:
            code = codes.pop(form.get("code"), None)
        if not code or code[1] <= time.monotonic():
            return oauth_error("invalid_grant")
        grant, expiry = active_grant(code[0])
        scope = grant["scope"] if grant else ""
    elif kind == "refresh_token":
        claims = claims_for(form.get("refresh_token", ""), "refresh")
        grant, expiry = active_grant(claims["grant_id"]) if claims else (None, 0)
        scope = claims["scope"] if claims else ""
    else:
        return oauth_error("unsupported_grant_type")
    if not grant:
        return oauth_error("invalid_grant")
    requested = form.get("scope", scope).split()
    if not requested or set(requested) - set(scope.split()) or set(requested) - set(grant["scope"].split()):
        return oauth_error("invalid_scope")
    access_scope = " ".join(dict.fromkeys(requested))
    now = int(time.time())
    access_expiry = min(now + ACCESS_TTL, expiry)
    if access_expiry <= now:
        return oauth_error("invalid_grant")
    return 200, {"access_token": signed_token("access", grant["grant_id"], access_scope, access_expiry),
                 "token_type": "Bearer", "expires_in": access_expiry - now, "scope": access_scope,
                 "refresh_token": signed_token("refresh", grant["grant_id"], scope, expiry)}, NO_STORE


def identity(req, service):
    login, password = basic(req)
    if login == "VENFIT_COMM":
        user = password_login(login, password)
        if user and user["role"] == "reader":
            if req.method != "GET":
                raise HttpError(403, "통신 사용자는 조회만 할 수 있습니다.")
            return user, "basic:" + user["login"]
    scheme, _, value = (req.header("Authorization") or "").partition(" ")
    claims = claims_for(value, "access") if scheme.lower() == "bearer" else None
    grant, _ = active_grant(claims["grant_id"]) if claims else (None, 0)
    if not grant:
        raise HttpError(401, "유효한 ERP 자격이 필요합니다.")
    if service not in claims["scope"].split() or service not in grant["scope"].split():
        raise HttpError(403, "토큰 scope에 없는 서비스입니다.")
    return grant, "bearer:" + value


def csrf(credential, service):
    # shortcut: 쿠키 없이 자격·서비스에 묶인 서명값, SAP 세션 연동이 필요하면 쿠키 기반 검증으로 바꾼다.
    return signature(f"csrf:{service}:{credential}")
