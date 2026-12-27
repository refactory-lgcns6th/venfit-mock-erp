"""직원 세션과 계정 비밀값에 쓰는 공통 도구."""
import hashlib
import hmac
import secrets
import threading
from time import monotonic

from kit.web import HttpError

ITERATIONS = 600_000
# 없는 계정·비밀번호 없는 계정도 같은 시간 검증하게 쓰는 값. 어느 비밀번호와도 맞지 않는다.
DUMMY_HASH = f"pbkdf2_sha256${ITERATIONS}${'00' * 16}${'00' * 32}"


def hash_secret(value, salt=None, iterations=ITERATIONS):
    if not isinstance(value, str) or not value.strip():
        raise HttpError(400, "비밀번호를 입력하세요.")
    if salt is None:
        salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", value.encode(), salt, iterations)
    return f"pbkdf2_sha256${iterations}${salt.hex()}${digest.hex()}"


def verify_secret(value, stored):
    if not isinstance(value, str) or not stored:
        return False
    scheme, iterations, salt, digest = stored.split("$")
    if scheme != "pbkdf2_sha256":
        return False
    actual = hashlib.pbkdf2_hmac("sha256", value.encode(), bytes.fromhex(salt), int(iterations))
    return hmac.compare_digest(actual, bytes.fromhex(digest))


def secret_tag(stored):
    """저장된 비밀번호 해시의 지문. 초기화하면 바뀌어서 web·연동 세션이 비교해 끊는다. 해시는 내보내지 않는다."""
    return hashlib.sha256((stored or "").encode()).hexdigest()[:16]


class Sessions:
    def __init__(self, cookie_name):
        self.cookie_name = cookie_name
        # shortcut: 재시작하면 세션이 사라지고 web 을 여러 개 띄우면 공유 안 됨, 운영이면 세션 저장소
        self.entries = {}
        self.lock = threading.Lock()

    def response_headers(self, value, expiration=""):
        return {"Set-Cookie": f"{self.cookie_name}={value}; HttpOnly; SameSite=Lax; Path=/{expiration}",
                "Cache-Control": "no-store"}

    def start(self, req, user):
        sid = secrets.token_urlsafe(32)
        now = monotonic()
        with self.lock:
            self.entries.pop(req.cookie(self.cookie_name), None)
            self.entries = {k: entry for k, entry in self.entries.items() if entry[0] > now}
            self.entries[sid] = (now + 1800, user)
        return 200, {k: v for k, v in user.items() if k != "password_tag"}, self.response_headers(sid)

    def current(self, req):
        sid = req.cookie(self.cookie_name)
        now = monotonic()
        with self.lock:
            entry = self.entries.get(sid)
            if not entry or entry[0] <= now:
                self.entries.pop(sid, None)
                return None
            self.entries[sid] = (now + 1800, entry[1])
            return entry[1]

    def end(self, req):
        with self.lock:
            self.entries.pop(req.cookie(self.cookie_name), None)
        return 204, {}, self.response_headers("", "; Max-Age=0")
