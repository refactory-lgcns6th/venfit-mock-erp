"""두 mock 회사가 함께 쓰는 아주 작은 HTTP·DB 도구. 표준 라이브러리만 사용한다.

회사끼리 코드를 공유한다는 뜻이 아니라, 같은 오픈소스 프레임워크를 쓰는 것과 같은 위치다.
업무 규칙과 데이터는 회사 폴더(vdf/, dodam/) 안에만 있다.
"""
import hashlib
import json
import os
import re
import sqlite3
import sys
import threading
import traceback
import urllib.error
import urllib.parse
import urllib.request
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


class HttpError(Exception):
    def __init__(self, status: int, message: str, **extra):
        super().__init__(message)
        self.status, self.message, self.extra = status, message, extra


class Request:
    def __init__(self, method, path, query, headers, body, params):
        self.method, self.path, self.query, self.headers, self.params = method, path, query, headers, params
        self._body = body

    @property
    def json(self) -> dict:
        if not self._body:
            return {}
        try:
            data = json.loads(self._body)
        except ValueError:
            raise HttpError(400, "본문이 올바른 JSON이 아닙니다.")
        if not isinstance(data, dict):
            raise HttpError(400, "본문은 JSON 객체여야 합니다.")
        return data

    def header(self, name: str) -> str | None:
        return self.headers.get(name)

    def cookie(self, name: str) -> str | None:
        # SimpleCookie 는 규칙에 안 맞는 쿠키(같은 호스트의 다른 앱 것)를 만나면 뒤 쿠키를 버려서 직접 나눈다
        pairs = (part.strip().partition("=") for part in (self.header("Cookie") or "").split(";"))
        return next((value for key, _, value in pairs if key == name), None)

    @property
    def form(self) -> dict:
        if (self.header("Content-Type") or "").split(";")[0].strip().lower() != "application/x-www-form-urlencoded":
            raise HttpError(400, "폼 본문이 필요합니다.")
        fields = urllib.parse.parse_qs(self._body.decode(), keep_blank_values=True)
        if any(len(values) != 1 for values in fields.values()):
            raise HttpError(400, "중복된 폼 항목입니다.")
        return {key: values[0] for key, values in fields.items()}


class App:
    def __init__(self, name: str, *, extra_methods: bool = False, json_only: bool = False):
        self.name = name
        self.extra_methods = extra_methods
        self.json_only = json_only
        self.routes: list[tuple[str, re.Pattern, callable]] = []
        self.startup: list[callable] = []
        self.route("GET", "/health")(lambda req: {"service": name, "ok": True})

    def route(self, method: str, pattern: str):
        expr = re.sub(r"\{(\w+):path\}", r"(?P<\1>.*)", pattern)
        regex = re.compile("^" + re.sub(r"\{(\w+)\}", r"(?P<\1>[^/]+)", expr) + "$")

        def deco(fn):
            self.routes.append((method, regex, fn))
            return fn
        return deco

    def on_startup(self, fn):
        self.startup.append(fn)
        return fn

    def dispatch(self, method, raw_path, headers, body):
        parsed = urllib.parse.urlsplit(raw_path)
        path = parsed.path.rstrip("/") or "/"
        query = {k: v[-1] for k, v in urllib.parse.parse_qs(parsed.query).items()}
        allowed = False
        for m, regex, fn in self.routes:
            hit = regex.match(path)
            if not hit:
                continue
            allowed = True
            if m != method:
                continue
            # 세션 쿠키를 쓰는 화면용: 다른 사이트가 보낼 수 있는 단순 요청(text/plain 폼 등)으로는 바꾸지 못하게 한다
            if self.json_only and method in ("POST", "PUT", "DELETE") and \
                    (headers.get("Content-Type") or "").split(";")[0].strip().lower() != "application/json":
                return 415, {"error": {"status": 415, "message": "요청 본문은 Content-Type: application/json 이어야 합니다."}}
            params = {k: urllib.parse.unquote(v) for k, v in hit.groupdict().items()}
            try:
                out = fn(Request(method, path, query, headers, body, params))
            except HttpError as e:
                return e.status, {"error": {"status": e.status, "message": e.message, **e.extra}}
            except sqlite3.IntegrityError as e:
                return 409, {"error": {"status": 409, "message": constraint_message(e)}}
            except (ValueError, KeyError, TypeError, OverflowError) as e:
                # shortcut: 숫자가 아닌 값·빠진 키 같은 입력 오류를 400으로 받는다. 같은 예외인 서버 버그도 400이 되니 로그를 남긴다 → 운영이면 요청 스키마 검증으로 나눈다
                traceback.print_exc()
                return 400, {"error": {"status": 400, "message": f"요청 값이 올바르지 않습니다: {e}"}}
            except Exception:
                traceback.print_exc()
                return 500, {"error": {"status": 500, "message": "서버 오류가 났습니다. 다시 시도하고, 계속되면 관리자에게 알려 주세요."}}
            if isinstance(out, tuple):
                return out
            return 200, out
        if allowed:
            return 405, {"error": {"status": 405, "message": "허용되지 않은 메서드"}}
        return 404, {"error": {"status": 404, "message": "경로 없음"}}


def make_handler(app: App):
    class Handler(BaseHTTPRequestHandler):
        server_version = app.name

        def _go(self):
            length = int(self.headers.get("Content-Length") or 0)
            body = self.rfile.read(length) if length else b""
            status, payload, *reply_headers = app.dispatch(self.command, self.path, self.headers, body)
            if status == 204:
                data, ctype = b"", "application/json; charset=utf-8"
            elif isinstance(payload, (bytes, bytearray)):
                data, ctype = bytes(payload), "text/html; charset=utf-8"
            elif isinstance(payload, str):
                data, ctype = payload.encode(), "text/plain; charset=utf-8"
            else:
                data, ctype = json.dumps(payload, ensure_ascii=False).encode(), "application/json; charset=utf-8"
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            if reply_headers:
                for name, value in reply_headers[0].items():
                    self.send_header(name, value)
            self.end_headers()
            self.wfile.write(data)

        do_GET = do_POST = do_PUT = do_DELETE = _go

        if app.extra_methods:
            do_PATCH = do_OPTIONS = _go

        def log_message(self, fmt, *args):
            if os.environ.get("MOCK_ERP_LOG") == "1":
                sys.stderr.write(f"[{app.name}] {fmt % args}\n")

        def log_request(self, code="-", size="-"):
            # 쿼리에는 OAPI 세션 자격이 들어갈 수 있다.
            self.log_message('"%s %s %s" %s %s', self.command, self.path.partition("?")[0],
                             self.request_version, code, size)
    return Handler


def serve(app: App, host: str, port: int, background: bool = False):
    for fn in app.startup:
        fn()
    server = ThreadingHTTPServer((host, port), make_handler(app))
    server.daemon_threads = True
    if background:
        threading.Thread(target=server.serve_forever, name=app.name, daemon=True).start()
        return server
    print(f"{app.name} listening on http://{host}:{port}", flush=True)
    server.serve_forever()


def call(base_url: str, method: str, path: str, headers: dict | None = None, body: dict | None = None,
         timeout: float = 10) -> tuple[int, dict]:
    """다른 서비스 호출. 연결 실패는 503으로 바꾼다."""
    data = json.dumps(body, ensure_ascii=False).encode() if body is not None else None
    path = urllib.parse.quote(path, safe="/?&=%:+,;@()'$*!~")  # 풀린 경로 변수(공백 등)를 다시 인코딩한다
    req = urllib.request.Request(base_url + path, data=data, method=method, headers=dict(headers or {}))
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read()
            return r.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw)
        except ValueError:
            return e.code, {"error": {"status": e.code, "message": raw.decode(errors="replace")}}
    except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
        raise HttpError(503, f"{base_url} 서비스에 연결하지 못했습니다: {e.__class__.__name__}")


class Store:
    """서비스 하나가 소유하는 SQLite DB. 요청마다 연결을 연다."""

    def __init__(self, env_name: str, here: Path, default_file: str, seed_env: str):
        self.path = os.environ.get(env_name) or str(here / default_file)
        self.schema = (here / "schema.sql").read_text(encoding="utf-8")
        boot, seed = here / "bootstrap.sql", here / "seed.sql"
        self.bootstrap = boot.read_text(encoding="utf-8") if boot.exists() else ""  # 빈 ERP 에도 있어야 하는 행(회사, 관리자)
        self.seed = seed.read_text(encoding="utf-8") if seed.exists() else ""  # 시연 데이터
        self.seed_env = seed_env
        self.migrations = sorted((here / "migrations").glob("*.sql"))

    def connect(self) -> sqlite3.Connection:
        c = sqlite3.connect(self.path, isolation_level=None, timeout=10, check_same_thread=False)
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA foreign_keys=ON")
        c.execute("PRAGMA busy_timeout=5000")
        return c

    def init(self):
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        c = self.connect()
        try:
            c.execute("PRAGMA journal_mode=WAL")
            if c.execute("SELECT count(*) FROM sqlite_master WHERE type='table'").fetchone()[0] == 0:
                c.executescript(self.schema + self.bootstrap)
                if self.seed and os.environ.get(self.seed_env) == "1":
                    c.executescript(self.seed)
                # 번호는 migration 파일 개수에서 나온 정수
                # nosemgrep: sqlalchemy-execute-raw-query, formatted-sql-query
                c.execute(f"PRAGMA user_version={len(self.migrations)}")
            else:
                version = c.execute("PRAGMA user_version").fetchone()[0]
                for number, path in enumerate(self.migrations[version:], version + 1):
                    c.execute("PRAGMA foreign_keys=OFF")
                    try:
                        c.executescript("BEGIN IMMEDIATE;\n" + path.read_text(encoding="utf-8"))
                        if c.execute("PRAGMA foreign_key_check").fetchone():
                            raise sqlite3.IntegrityError(f"DB 갱신 후 외래 키 오류: {path.name}")
                        # 번호는 migration 파일 개수에서 나온 정수
                        # nosemgrep: sqlalchemy-execute-raw-query, formatted-sql-query
                        c.execute(f"PRAGMA user_version={number}")
                        c.commit()
                    except BaseException:
                        c.rollback()
                        raise
                    finally:
                        c.execute("PRAGMA foreign_keys=ON")
        finally:
            c.close()

    @contextmanager
    def read(self):
        c = self.connect()
        try:
            yield c
        finally:
            c.close()

    @contextmanager
    def write(self):
        c = self.connect()
        try:
            c.execute("BEGIN IMMEDIATE")
            yield c
            c.execute("COMMIT")
        except BaseException:
            c.execute("ROLLBACK")
            raise
        finally:
            c.close()


def rows(cur) -> list[dict]:
    return [dict(r) for r in cur.fetchall()]


def one(cur) -> dict | None:
    r = cur.fetchone()
    return dict(r) if r else None


def objs(data: dict, name: str) -> list[dict]:
    """객체 배열 항목을 꺼낸다. 형식이 다르면 400."""
    v = data.get(name) or []
    if not isinstance(v, list) or not all(isinstance(x, dict) for x in v):
        raise HttpError(400, f"{name}은(는) 객체 배열이어야 합니다.")
    return v


def scalars(data: dict, *names: str):
    """문자열·숫자여야 하는 항목에 배열·객체가 오면 400."""
    bad = [n for n in names if isinstance(data.get(n), (list, dict))]
    if bad:
        raise HttpError(400, f"값 하나여야 합니다: {', '.join(bad)}")


def need(data: dict, *names: str):
    missing = [n for n in names if data.get(n) in (None, "", []) or (isinstance(data.get(n), str) and not data[n].strip())]
    if missing:
        raise HttpError(400, f"필수 항목이 비어 있습니다: {', '.join(missing)}")
    return [data[n] for n in names]


def fingerprint(obj) -> str:
    """재전송 비교용: 같은 내용이면 같은 값(키 순서 무관)."""
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def constraint_message(e: sqlite3.IntegrityError) -> str:
    """SQLite 제약 위반을 원인과 다음 할 일이 보이는 문장으로."""
    m = str(e)
    if "FOREIGN KEY" in m:
        return "연결된 기준정보가 없습니다. 사업장·부서·사원·단위·품목·거래처 코드를 먼저 등록했는지 확인하세요."
    if "UNIQUE" in m:
        return "같은 키의 데이터가 이미 있습니다."
    if "NOT NULL" in m:
        return f"필수 값이 비어 있습니다: {m.rsplit('.', 1)[-1]}"
    return f"값이 허용 범위를 벗어났습니다: {m.split(': ', 1)[-1]}"


def save(c, table: str, pk: dict, values: dict, insert_only: bool = False):
    """기준정보 한 행을 넣는다. 키가 같은 행이 있으면 받은 값 열만 고친다(insert_only 면 409).
    열 이름은 호출하는 쪽의 고정 목록에서만 온다."""
    where = " AND ".join(f"{k}=?" for k in pk)
    if not insert_only and c.execute(f"SELECT 1 FROM {table} WHERE {where}", list(pk.values())).fetchone():
        if values:  # UPSERT 는 넣을 행의 NOT NULL 부터 검사해서, 일부 열만 고칠 때는 UPDATE 를 따로 쓴다
            c.execute(f"UPDATE {table} SET {', '.join(f'{k}=?' for k in values)} WHERE {where}", [*values.values(), *pk.values()])
        return
    cols = [*pk, *values]
    c.execute(f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})", [*pk.values(), *values.values()])


def qty(milli: int | None):
    """1/1000 단위 정수를 사람이 읽는 수량으로."""
    if milli is None:
        return None
    return milli // 1000 if milli % 1000 == 0 else milli / 1000


def make_gateway(name: str, upstreams: dict[str, str], authorize, json_only: bool = False) -> App:
    """prefix → 서비스 주소로 넘기는 회사별 게이트웨이. /internal 경로는 막는다."""
    app = App(name, json_only=json_only)

    def proxy(req: Request, svc: str):
        req.params["svc"] = svc
        headers = authorize(req)
        rest = "/" + req.params["rest"].lstrip("/")
        if rest.startswith("/internal"):
            raise HttpError(404, "경로 없음")
        qs = ("?" + urllib.parse.urlencode(req.query)) if req.query else ""
        body = req.json if req.method in ("POST", "PUT") else None
        return call(upstreams[svc], req.method, rest + qs, headers, body)

    for svc in upstreams:
        for method in ("GET", "POST", "PUT", "DELETE"):
            app.route(method, f"/{{prefix}}/{svc}/{{rest:path}}")(lambda req, svc=svc: proxy(req, svc))
    return app
