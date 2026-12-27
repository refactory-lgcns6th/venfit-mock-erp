"""VDF디스플레이(가상) ERP 공통 설정. 이 회사 서비스끼리만 쓴다."""
import os

from kit.web import HttpError, call

URLS = {
    "master": os.environ.get("VDF_MASTER_URL", "http://127.0.0.1:8111"),
    "purchase": os.environ.get("VDF_PURCHASE_URL", "http://127.0.0.1:8112"),
    "mail": os.environ.get("VDF_MAIL_URL", "http://127.0.0.1:8113"),
}
SEED_ENV = "VDF_SEED"


def db_env(service: str) -> str:
    return f"VDF_{service.upper()}_DB"


class User:
    def __init__(self, company, plant, login, role, dept, name=""):
        self.company, self.plant, self.login, self.role, self.dept, self.name = company, plant, login, role, dept, name

    @property
    def header(self) -> str:
        return f"{self.company}/{self.plant}/{self.login}"

    @property
    def view_plant(self) -> str | None:
        """조회 SQL 의 사업장 값(plant_code=COALESCE(?, plant_code)). 연동 조회 계정(reader)은 회사 전체를 읽어 None."""
        return None if self.role == "reader" else self.plant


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


# mock 가정: SAP 기본 번호 범위 시작값은 공식 문서에서 찾지 못해 정한 값이다. 번호 = 시작값 + 내부 id, DB 에는 두지 않는다.
DOC_START = {"PR": 10_000_000, "RFQ": 7_000_000_000, "QTN": 8_000_000_000, "PO": 4_500_000_000}


def doc_no(kind: str, oid: int) -> str:
    return f"{DOC_START[kind] + oid:010d}"


def doc_id(kind: str, number) -> int:
    """10자리 문서번호 → 내부 id. 시작값 이하(범위 밖)면 0, 어느 문서도 아닌 id 라 호출부의 '없음' 처리로 간다."""
    # shortcut: 범위 끝은 보지 않는다(다른 종류 번호는 없는 큰 id 가 된다), 한 종류 문서가 다음 시작값까지 쌓일 수 있으면 끝값을 둔다
    return max(int(number) - DOC_START[kind], 0)
