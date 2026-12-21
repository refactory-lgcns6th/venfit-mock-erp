"""VDF디스플레이(가상) ERP 공통 설정. 이 회사 서비스끼리만 쓴다."""
import os

from kit.web import HttpError, call

URLS = {
    "master": os.environ.get("VDF_MASTER_URL", "http://127.0.0.1:8111"),
    "purchase": os.environ.get("VDF_PURCHASE_URL", "http://127.0.0.1:8112"),
    "mail": os.environ.get("VDF_MAIL_URL", "http://127.0.0.1:8113"),
}
API_KEY = os.environ.get("VDF_API_KEY", "vdf-demo-key")
SEED_ENV = "VDF_SEED"


def db_env(service: str) -> str:
    return f"VDF_{service.upper()}_DB"


class User:
    def __init__(self, company, plant, login, role, dept, name=""):
        self.company, self.plant, self.login, self.role, self.dept, self.name = company, plant, login, role, dept, name

    @property
    def header(self) -> str:
        return f"{self.company}/{self.plant}/{self.login}"


def parse_user(value: str | None) -> tuple[str, str, str]:
    parts = (value or "").split("/")
    if len(parts) != 3 or not all(parts):
        raise HttpError(401, "X-Erp-User 헤더가 필요합니다. 형식: 회사/사업장/로그인 (예: C01/IC/park)")
    return parts[0], parts[1], parts[2]


def master(path: str) -> tuple[int, dict]:
    return call(URLS["master"], "GET", path)


def resolve_user(req) -> User:
    company, plant, login = parse_user(req.header("X-Erp-User"))
    status, m = master(f"/internal/members/{company}/{plant}/{login}")
    if status == 404:
        raise HttpError(401, "등록되지 않은 ERP 사용자입니다.")
    if status != 200:
        raise HttpError(502, "기준정보 서비스 응답 오류")
    if m["locked"]:
        raise HttpError(401, "잠긴 ERP 사용자입니다.")
    return User(company, plant, login, m["role"], m["dept_code"], m.get("name", ""))


def require_role(user: User, *roles: str):
    if user.role not in roles:
        raise HttpError(403, f"이 작업은 {', '.join(roles)} 역할만 할 수 있습니다. (현재 역할: {user.role})")
