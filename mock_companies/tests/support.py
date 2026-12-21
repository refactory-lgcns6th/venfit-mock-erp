"""테스트용: 서비스 10개를 빈 포트와 임시 DB로 이 프로세스 안에서 띄운다.

모듈이 import 될 때 서비스 주소를 읽으므로, 환경변수를 먼저 정한 뒤 import 한다.
"""
import json
import os
import socket
import sys
import tempfile
import time
import urllib.error
import urllib.request
from datetime import date, timedelta
from http.cookiejar import CookieJar
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

_started = None


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def start() -> dict:
    global _started
    if _started:
        return _started
    data = Path(tempfile.mkdtemp(prefix="mock-erp-test-"))
    os.environ["VDF_SEED"] = os.environ["DODAM_SEED"] = "1"  # 인수인계서 시나리오는 시연 데이터 위에서 돈다
    ports = {}
    from run import SERVICES
    for name in SERVICES:
        company, svc = name.split(".")
        ports[name] = _free_port()
        os.environ[f"{company.upper()}_{svc.upper()}_URL"] = f"http://127.0.0.1:{ports[name]}"
        if svc not in ("gateway", "web"):
            os.environ[f"{company.upper()}_{svc.upper()}_DB"] = str(data / f"{name}.sqlite3")
    import importlib
    from kit.web import serve
    for name, (module, _) in SERVICES.items():
        serve(importlib.import_module(module).app, "127.0.0.1", ports[name], background=True)
    # vdf/dodam = Ven:Fit 이 붙는 외부 API, *_web = 회사 직원용 진입점
    _started = {"vdf": f"http://127.0.0.1:{ports['vdf.gateway']}/api",
                "dodam": f"http://127.0.0.1:{ports['dodam.gateway']}/erp",
                "vdf_web": f"http://127.0.0.1:{ports['vdf.web']}/api",
                "dodam_web": f"http://127.0.0.1:{ports['dodam.web']}/erp", "data": data}
    return _started


def later(days: int = 21) -> str:
    """오늘부터 며칠 뒤. 희망 입고일은 요청일(오늘) 이후여야 해서 날짜를 고정하지 않는다."""
    return (date.today() + timedelta(days=days)).isoformat()


def eventually(check, timeout: float = 5.0):
    """이벤트는 비동기로 반영되므로, check() 가 참을 돌려줄 때까지 잠깐 기다린다."""
    end = time.time() + timeout
    while not (result := check()):
        if time.time() > end:
            raise AssertionError("시간 안에 이벤트가 반영되지 않았습니다")
        time.sleep(0.05)
    return result


class Client:
    def __init__(self, base: str, headers: dict):
        self.base, self.headers = base, headers
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))

    def open(self, method, path, body=None, **headers):
        data = json.dumps(body).encode() if body is not None else None
        h = {**self.headers, **{k.replace("_", "-"): v for k, v in headers.items()}}
        if data is not None:
            h["Content-Type"] = "application/json"
        req = urllib.request.Request(self.base + path, data=data, method=method, headers=h)
        return self.opener.open(req, timeout=10)

    def __call__(self, method: str, path: str, body: dict | None = None, **headers) -> tuple[int, dict]:
        try:
            with self.open(method, path, body, **headers) as r:
                return r.status, json.loads(r.read() or b"{}")
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"{}")


DEMO_PASSWORD = "Demo!2026"


def login_data(base, user, password=DEMO_PASSWORD):
    if base.endswith("/api"):
        return {"user": user, "password": password}
    return {"com_code": "D01", "emp_no": user, "password": password}


def staff_client(base, user, password=DEMO_PASSWORD):
    client = Client(base, {})
    status, info = client("POST", "/session", login_data(base, user, password))
    if status != 200:
        raise AssertionError(f"{user} 로그인 실패: {status} {info}")
    return client


class StaffClients:
    """같은 직원의 테스트 요청에는 같은 세션을 사용한다."""

    def __init__(self, base):
        self.base = base
        self.clients = {}

    def __getitem__(self, user):
        if user not in self.clients:
            self.clients[user] = staff_client(self.base, user)
        return self.clients[user]
