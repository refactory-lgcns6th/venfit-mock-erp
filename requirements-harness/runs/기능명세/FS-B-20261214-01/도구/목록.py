"""입력 공개 목록(inputs-NN.tsv)을 만든다. 저장소 루트 기준 경로와 실제 바이트의 SHA-256을 적는다.

실행: python 도구/목록.py <번호> <경로> [<경로> ...]   (경로는 저장소 루트 기준, 슬래시)
이미 있는 번호의 목록은 덮어쓰지 않는다.
"""
import hashlib
import sys
from pathlib import Path

RUN = Path(__file__).resolve().parents[1]
ROOT = RUN.parents[2]


def main():
    number, paths = int(sys.argv[1]), sys.argv[2:]
    out = RUN / f"inputs-{number:02}.tsv"
    if out.exists():
        sys.exit(f"이미 있음: {out.name}")
    lines = ["relative_path\tsha256"]
    for p in paths:
        data = (ROOT / p).read_bytes()
        lines.append(f"{p}\t{hashlib.sha256(data).hexdigest()}")
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(out.name, len(paths), "건")


if __name__ == "__main__":
    main()
