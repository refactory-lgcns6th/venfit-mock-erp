"""VDF디스플레이 직원용 진입점. 회사 안 사람만 쓰고, 모든 업무 경로를 내부 서비스로 넘긴다.

권한은 각 서비스가 X-Erp-User 로 판단한다. 외부 시스템은 이 서비스가 아니라 gateway 로 붙는다.
"""
from pathlib import Path

from vdf.common import URLS
from kit.web import HttpError, make_gateway


def authorize(req):
    # shortcut: 로그인 없이 X-Erp-User 를 믿는다(시연 계정 선택), 운영이면 SSO 세션으로 바꾼다
    if req.params.get("prefix") != "api":
        raise HttpError(404, "경로 없음")


INDEX = (Path(__file__).parent / "index.html").read_bytes()
app = make_gateway("vdf-web", URLS, authorize, ("X-Erp-User",))
app.route("GET", "/")(lambda req: INDEX)
