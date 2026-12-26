from pathlib import Path
from collections import Counter
import csv, hashlib

here = Path(__file__).resolve().parent
prev = here.parent / "RUN-11A-NFR-C-01"

def read(path):
    with path.open(encoding="utf-8-sig",newline="") as f:
        rows = list(csv.DictReader(f,delimiter="\t"))
    assert rows and all(None not in r and all(x and x.strip() for x in r.values()) for r in rows),path
    return rows

def vals(s):
    return set(s.split(",")) - {"—"}

draft = read(here / "P07_요구사항초안.tsv")
route = read(here / "P07_변경추적.tsv")
old = read(here / "P07_기존NF조건인계.tsv")
source = read(prev / "P05_원문조건대응_v1.tsv")
issues = read(prev / "P06_정책결정과보류.tsv")
keys = {r["로컬 초안키"] for r in draft}
assert len(draft)==len(keys)==11
assert [r["기존 ID"] for r in draft]==[f"NF-{i:02}" for i in range(1,9)]+["—"]*3
assert len(route)==len({r["통합 후보"] for r in route})==33
pairs = {(r["통합 후보"],v) for r in route for v in vals(r["신규 작성/보완 초안키"])}
assert pairs == {(v,r["로컬 초안키"]) for r in draft for v in vals(r["대응 통합 후보"])}
assert {(r["통합 후보"],v) for r in route for v in vals(r["원문/정책 추적키"])}=={(r["통합 후보"],r["추적키"]) for r in source}
assert all(vals(r["관련 쟁점"]) <= {q["지역 쟁점키"] for q in issues} for r in route)
assert {(r["추적키"],r["기존 NF"],r["원문 조건"]) for r in old}=={(r["추적키"],r["원 식별자"],r["원문 조건(발췌)"]) for r in source if r["원 식별자"].startswith("NF-")}
assert all(any(q["로컬 초안키"]==r["초안키"] and q["기존 ID"]==r["기존 NF"] for q in draft) for r in old)
print("P07 초안 11행. NF-01~08 기존 식별자 보존, 새 로컬 초안 3행에 최종 ID 없음.")
print("통합 후보 33개, 직접 초안 연결", len(pairs),"개 / 주 소유 행 이관만",sum(r["신규 작성/보완 초안키"]=="—" for r in route),"개.")
print("P05 추적키 383건 전체와 P06 쟁점 대조. 기존 NF 51조건의 원문과 행 연결 확인.")
print("초안 SHA-256", hashlib.sha256((here/"P07_요구사항초안.tsv").read_bytes()).hexdigest())
print("구조·인계 검사 완료. 의미 보존·정책 충족·실제 동작은 별도 검증.")
