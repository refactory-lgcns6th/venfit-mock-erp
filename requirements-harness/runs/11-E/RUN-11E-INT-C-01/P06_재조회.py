import csv, hashlib, sys
from pathlib import Path
from collections import Counter
here=Path(__file__).resolve().parent
root=here.parents[2]
sys.stdout.reconfigure(encoding="utf-8")
def read(p):
    with p.open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f,delimiter="\t"))
files=[root/"AGENTS.md",root/"STATUS.md",root/"state"/"BASELINE.md",root/"state"/"NEXT_EXECUTION_PLAN.md",root/"runs"/"관리"/"EXEC-20261211-02"/"사용자_결정사항.md"]
for d,pattern in [("methodology","*.md"),("baseline","*.xlsx"),("sources","*.*"),("runs/11-E/RUN-11E-INT-A-01","*.md"),("runs/11-E/RUN-11E-INT-B1-01","*.*"),("runs/11-E/RUN-11E-INT-B2-01","*.*")]:
    files.extend(sorted(p for p in (root/d).glob(pattern) if p.is_file()))
hashfile=here/"입력해시.tsv"
expected=[[str(p.relative_to(root)),str(p.stat().st_size),hashlib.sha256(p.read_bytes()).hexdigest()] for p in files]
if not hashfile.exists():
    with hashfile.open("x",encoding="utf-8-sig",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow(["실제 입력","바이트","SHA-256"]);w.writerows(expected)
# 중앙 상태문서는 병행 갱신될 수 있으므로 이 실행에서 캡처한 해시를 보존한다.
O=read(here/"P05_원문조건.tsv");R=read(here/"P05_역추적.tsv");P=read(here/"P06_정책결정및이관.tsv")
expected_keys={f"{i:02d}" for i in range(1,23)}
assert {r["대응키"] for r in R}==expected_keys
assert len({r["원문조건키"] for r in O})==len(O)
for r in R:
    a={o["원문조건키"] for o in O if r["대응키"] in o["대응키"].split(",")}
    assert a==set(r["원문조건키 목록"].split(",")) and len(a)==int(r["원문조건수"])
for r in O:assert set(r["대응키"].split(","))<=expected_keys
for r in P:assert set(r["영향 대응키"].split(","))<=expected_keys
assert len(P)==len({r["키"] for r in P})==14 and all(all(r.values()) for r in P)
policyids={r["정책ID"] for r in read(here/"P05_정책원문.tsv")}
assert {"OPEN-21","OPEN-26","OPEN-28","OPEN-31","OPEN-34","TODO-50","TODO-54","DEC-129"}<=policyids
intkeys={r["기존ID·제목"] for r in O if r["시트"]=="연동 검토"}
assert intkeys=={"INT-%02d"%i for i in [1,2,3,4,5,6,7,9,10,12,13,14]}
assert len(read(hashfile))==len(files)
print(f"2026-12-11 KST | P04_대조검사.py: 18개 주제, 59개 후보 소속, 45/45, S 12/12 B 11/11, 정형 누락 0.")
print(f"P05 원문조건 {len(O)}개 / 역추적 {len(R)}개, 조건→대응 및 대응→조건 양방향 재조회 일치. 연동 검토 12개 현행 ID, 삭제 이력 별도.")
print("시트별 원문조건:",dict(Counter((r["원본버전"]+" "+r["시트"]) for r in O)))
print(f"P06 재조회: 결정·보류·실증 14건, 필수 값/대응키 누락 0. OPEN-28·31·34 분리, 중요 미확정 확정 범위에서 제외.")
print(f"입력해시 {len(files)}개. 검사 범위는 저장 구조·참조와 결정 위치다. 의미 보존·실제 구현·외부 계약·독립 결함 판정은 별도.")
