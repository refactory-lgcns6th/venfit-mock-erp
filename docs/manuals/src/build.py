"""매뉴얼 원본(HTML)을 Chrome으로 PDF로 만든다. 사용: python -B docs/manuals/src/build.py [이름...]
Chrome 경로가 다르면 CHROME 환경변수로 준다. 표준 라이브러리만 쓴다."""
import os
import subprocess
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent
OUT = SRC.parent
MANUALS = {"mock-erp": "mock-erp-manual.pdf"}
CHROME = os.environ.get("CHROME", r"C:\Program Files\Google\Chrome\Application\chrome.exe")

for name in sys.argv[1:] or MANUALS:
    pdf = OUT / MANUALS[name]
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={pdf}", (SRC / f"{name}.html").as_uri()], check=True, capture_output=True)
    print(f"{pdf.relative_to(OUT.parent.parent)}  {pdf.stat().st_size // 1024} KB")
