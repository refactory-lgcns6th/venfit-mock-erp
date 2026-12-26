from pathlib import Path
from collections import Counter
import csv
import hashlib
import openpyxl

C = Path(__file__).resolve().parent
root = C.parents[2]
def read(path):
    with path.open(encoding="utf-8-sig", newline="") as fp:
        return list(csv.DictReader(fp, delimiter="\t"))

sheets = {
    "요구 v0.5": next((root / "sources").glob("*요구사항*공유용.xlsx")),
    "기능 v0.4": next((root / "sources").glob("*기능*공유용.xlsx")),
    "기준": next((root / "baseline").glob("*.xlsx"))
}
values = {}
for prefix, path in sheets.items():
    book = openpyxl.load_workbook(path, read_only=True, data_only=True)
    for sheet in book:
        if sheet.title not in ("요구사항 정의서", "설계 결정 사항", "미확정 사항", "기능 명세서", "논리 데이터 모델", "검증 항목"):
            continue
        for row in sheet:
            for cell in row:
                if cell.value is not None:
                    values[f"{prefix}/{sheet.title}!{cell.coordinate}"] = str(cell.value)
    book.close()
for prefix, path in [("12-10 회의 txt", next((root / "sources").glob("*.txt"))), ("DB v4.4", next((root / "sources").glob("*.md")))]:
    for i, text in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        values[f"{prefix} L{i}"] = text

ic = {r["작업키"] for r in read(C / "P04_통합후보.tsv")} | {"원문보완01","원문보완02"}
owners = read(C / "P05_통합후보역대응_v2.tsv")
assert len(owners) == len(ic) and {r["작업키"] for r in owners} == ic
files = [
    ("P05_기존DB조건.tsv","원문 위치","조건 원문","기존 DB 원문"),
    ("P05_기능모델QA대응.tsv","원문 위치","조건 원문","하위 원문"),
    ("P05_정책원문대응_v2.tsv","위치","원문 조건","정책·근거"),
    ("P05_연결요구조건.tsv","위치","조건 원문","연결 요구 위치"),
]
for name, pos, clause, revfield in files:
    rows = read(C/name)
    for row in rows:
        assert row[clause] in values[row[pos]], (name, row[pos], row[clause])
        assert set(row["대응 작업키"].split()) <= ic
    for r in owners:
        k = r["작업키"]
        expected = {s[pos] + (" "+s["연결 요구"] if revfield == "연결 요구 위치" else "") for s in rows if k in s["대응 작업키"].split()}
        if expected:
            assert expected == set(r[revfield].split("; ")), (revfield,k)
    print(f"{name}: {len(rows)} 원문 위치·문구 및 정/역 참조 확인")
primary = read(C / files[0][0])
assert {r["기존 ID"] for r in primary} == {f"DB-{n:02d}" for n in range(1,11)}
functions = read(C / files[1][0])
for loc, count in [("기능 명세서!",23), ("검증 항목!",24), ("논리 데이터 모델!",38)]:
    assert len({r["기능·모델·QA"] for r in functions if loc in r["원문 위치"]}) == count
q = read(C / "P06_결정및이관.tsv")
assert len(q) == 11 and all(all(r.values()) and set(r["작업키"].split()) <= ic for r in q)
assert all(any(key in r["기존 의제 또는 논점"] for r in q) for key in ["OPEN-28","OPEN-31","OPEN-34"])
for r in read(C/'입력버전.tsv'):
    b=(root/r["상대경로"]).read_bytes()
    assert hashlib.sha256(b).hexdigest()==r["sha256"] and len(b)==int(r["bytes"])
print(f"입력 15 해시 동일. 원문 DB 10, 기능 23·논리모델 38·QA 24, 대응 작업키 {len(ic)}, 판단·이관 {len(q)}. 오류 0.")

