"""mock 회사 ERP 실행기. 먼저 pip install -r requirements.txt 를 한 번 실행한다.

  python -B run.py                       두 회사 서비스 10개를 각자 포트로 한 번에 실행
  python -B run.py vdf                 VDF디스플레이만 (Ven:Fit API 8101, 직원용 8100)
  python -B run.py dodam                 도담푸드만 (Ven:Fit API 8201, 직원용 8200)
  python -B run.py vdf.purchase        서비스 하나만 (컨테이너에서 쓰는 방식, 환경변수 MOCK_ERP_SERVICE 로도 지정)
  python -B run.py --reset               DB를 지우고 빈 ERP(회사 + 관리자 계정 admin·E0001, 비밀번호 Demo!2026)부터 다시
  python -B run.py --reset --demo        DB를 지우고 시연 데이터(VDF 구매요청 10001042 등, Ven:Fit E2E용)를 넣어 시작

옵션: --host 127.0.0.1  --data <DB 폴더, 기본 ./data>  --port <서비스 하나만 띄울 때>
"""
import argparse
import importlib
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

# 이름: (모듈, 기본 포트)
SERVICES = {
    "vdf.web": ("vdf.web.app", 8100),
    "vdf.gateway": ("vdf.gateway.app", 8101),
    "vdf.master": ("vdf.master.app", 8111),
    "vdf.purchase": ("vdf.purchase.app", 8112),
    "vdf.mail": ("vdf.mail.app", 8113),
    "dodam.web": ("dodam.web.app", 8200),
    "dodam.gateway": ("dodam.gateway.app", 8201),
    "dodam.master": ("dodam.master.app", 8211),
    "dodam.purchase": ("dodam.purchase.app", 8212),
    "dodam.receiving": ("dodam.receiving.app", 8213),
}


def prepare_env(data: Path, host: str):
    """서비스 주소와 DB 경로 기본값. 이미 지정된 환경변수는 그대로 둔다."""
    data.mkdir(parents=True, exist_ok=True)
    for name, (_, port) in SERVICES.items():
        company, svc = name.split(".")
        os.environ.setdefault(f"{company.upper()}_{svc.upper()}_URL", f"http://{host}:{port}")
        if svc not in ("gateway", "web"):
            os.environ.setdefault(f"{company.upper()}_{svc.upper()}_DB", str(data / f"{company}-{svc}.sqlite3"))


def main():
    ap = argparse.ArgumentParser(description="mock 회사 ERP 실행기")
    ap.add_argument("target", nargs="?", default=os.environ.get("MOCK_ERP_SERVICE", "all"), help="all | vdf | dodam | <회사.서비스>")
    ap.add_argument("--host", default=os.environ.get("MOCK_ERP_HOST", "127.0.0.1"))
    ap.add_argument("--port", type=int)
    ap.add_argument("--data", default=os.environ.get("MOCK_ERP_DATA", str(HERE / "data")))
    ap.add_argument("--reset", action="store_true", help="대상 서비스의 DB를 지우고 시작")
    ap.add_argument("--demo", action="store_true", help="새로 만드는 DB에 시연 데이터를 넣는다 (VDF_SEED=1, DODAM_SEED=1 과 같음)")
    args = ap.parse_args()

    if args.demo:
        os.environ["VDF_SEED"] = os.environ["DODAM_SEED"] = "1"
    data = Path(args.data)
    prepare_env(data, "127.0.0.1" if args.host in ("0.0.0.0", "") else args.host)
    if args.target == "all":
        names = list(SERVICES)
    elif args.target in ("vdf", "dodam"):
        names = [n for n in SERVICES if n.startswith(args.target + ".")]
    elif args.target in SERVICES:
        names = [args.target]
    else:
        ap.error(f"알 수 없는 대상: {args.target}")

    if args.reset:
        for n in names:
            company, svc = n.split(".")
            db = os.environ.get(f"{company.upper()}_{svc.upper()}_DB")
            for suffix in ("", "-wal", "-shm"):
                if db and Path(db + suffix).exists():
                    Path(db + suffix).unlink()

    from kit.web import serve
    if len(names) == 1:
        module, port = SERVICES[names[0]]
        serve(importlib.import_module(module).app, args.host, args.port or port)
        return
    # 기준정보 → 업무 서비스 → 게이트웨이 순으로 띄운다
    order = sorted(names, key=lambda n: (n.endswith("gateway"), not n.endswith("master")))
    for n in order:
        module, port = SERVICES[n]
        serve(importlib.import_module(module).app, args.host, port, background=True)
        print(f"  {n:<16} http://{args.host}:{port}", flush=True)
    print("실행 중. Ctrl+C 로 종료합니다.", flush=True)
    try:
        while True:
            time.sleep(3600)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
