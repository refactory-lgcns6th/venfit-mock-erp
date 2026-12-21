"""도담푸드(가상) ERP 공통 설정. 이 회사 서비스끼리만 쓴다.

VDF디스플레이와 API 모양이 일부러 다르다: 사업장이 경로에 들어가고(/sites/{site}/...),
사용자는 사번(X-Emp-No), 권한은 사번 × 사업장 × 메뉴 × 행위 조합으로 판단한다.
"""
import os

from kit.web import HttpError, call

COMPANY = os.environ.get("DODAM_COMPANY", "D01")
URLS = {
    "master": os.environ.get("DODAM_MASTER_URL", "http://127.0.0.1:8211"),
    "purchase": os.environ.get("DODAM_PURCHASE_URL", "http://127.0.0.1:8212"),
    "receiving": os.environ.get("DODAM_RECEIVING_URL", "http://127.0.0.1:8213"),
}
TOKEN = os.environ.get("DODAM_API_TOKEN", "dodam-demo-token")
SEED_ENV = "DODAM_SEED"

# 메뉴 코드 (RFQ: 견적요청서·공급사 응답, 2026-12-07 추가 / PRC_FIX: 단가확정, 2026-12-20 추가)
PUR_REQ, PUR_ORD, RFQ, PRC_FIX, RCV, QC, MST = "PUR_REQ", "PUR_ORD", "RFQ", "PRC_FIX", "RCV", "QC", "MST"


def db_env(service: str) -> str:
    return f"DODAM_{service.upper()}_DB"


def emp_no(req) -> str:
    emp = req.header("X-Emp-No")
    if not emp:
        raise HttpError(401, "X-Emp-No(사번) 헤더가 필요합니다.")
    return emp


def master(path: str) -> tuple[int, dict]:
    return call(URLS["master"], "GET", path)


def authorize(req, menu: str, action: str) -> str:
    """사번이 이 사업장의 메뉴·행위 권한을 가졌는지 기준정보 서비스에 묻는다."""
    emp, site = emp_no(req), req.params["site"]
    status, res = master(f"/internal/permissions/{site}/{emp}/{menu}/{action}")
    if status == 404:
        raise HttpError(404, "사업장을 찾을 수 없습니다.")
    if status == 403:
        raise HttpError(403, res["error"]["message"])
    if status != 200:
        raise HttpError(502, "기준정보 서비스 응답 오류")
    if not res["allowed"]:
        raise HttpError(403, f"권한이 없습니다: {site} / {menu} / {action}")
    return emp
