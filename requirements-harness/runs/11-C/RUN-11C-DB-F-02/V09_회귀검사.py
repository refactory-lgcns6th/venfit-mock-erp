"""이미 저장된 회귀표·기준본·수정 전후 TSV를 읽어 증거를 재현한다."""
from pathlib import Path
import csv
import hashlib
import json
from openpyxl import load_workbook

run = Path(__file__).resolve().parent
area = run.parent.name[-1]
root = run.parents[2]
latest = run.name.endswith("04")
prefix = run.name.rsplit("-F-", 1)[0]
def sibling(suffix, filename):
    return run.parent / (prefix + "-" + suffix) / filename

def table(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        records = list(reader)
        assert reader.fieldnames and len(set(reader.fieldnames)) == len(reader.fieldnames)
        assert all(None not in r and None not in r.values() for r in records), path
        return reader.fieldnames, records

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

p07 = sibling("D-01", "P07_요구사항초안.tsv")
p09 = sibling("F-03" if latest else "F-01", "P09_수정요구사항.tsv")
before = sibling("F-01", "P09_수정요구사항.tsv") if latest else p07
key_col, original = table(p07)
cols, b = table(before)
current_cols, a = table(p09)
assert key_col == cols == current_cols
key = cols[0]
keys = [r[key] for r in original]
assert len(keys) == len(set(keys)) and keys == [r[key] for r in b] == [r[key] for r in a]
expected = {
    "A": {"NFR-D05": ["요구사항 초안"]},
    "C": {"DB-08": ["기능설명"]},
    "D": {"TMP-11D-UI-D-05": ["기능설명"], "TMP-11D-UI-D-06": ["상태·예외·수용 조건"], "TMP-11D-UI-D-07": ["기능설명"]},
}[area]
if latest and area == "D":
    expected = {"TMP-11D-UI-D-05": ["기능설명"]}
actual = {}
for old, new in zip(b, a):
    diffs = [c for c in cols if old[c] != new[c]]
    if diffs:
        actual[new[key]] = diffs
assert actual == expected, actual
matches = {r[key]: "\t".join(r.values()) for r in a}

orig_file = next((root / "sources").glob("*v0.5*공유용.xlsx"))
func_file = next((root / "sources").glob("*v0.4*공유용.xlsx"))
base_file = next((root / "baseline").glob("*.xlsx"))
books = {tag:load_workbook(path, data_only=True, read_only=True) for tag,path in [("요구",orig_file),("기능",func_file),("기준",base_file)]}
# 캐시해 셀 조회가 시트 전체를 매번 순회하지 않도록 한다.
sheets = {}
def value(tag, sheet, cell):
    from openpyxl.utils.cell import coordinate_to_tuple
    k = tag, sheet
    if k not in sheets:
        sheets[k] = list(books[tag][sheet].values)
    row, col = coordinate_to_tuple(cell)
    return str(sheets[k][row-1][col-1])
v07_path = sibling("E-01", "V07_원문조건.tsv")
refs = table(v07_path)[1]
needs_read = []
for r in refs:
    sheet, cell = r["v0.5 원문 셀"].rsplit("!",1)
    assert r["기존 조건 발췌"] in value("요구",sheet, cell)
    if r["직접 대조한 대응 문구"] not in matches[r["초안 키"]]:
        needs_read.append([r["초안 키"],cell,r["직접 대조한 대응 문구"]])
cross_path = sibling("E-01", "V05_06_기능QA대조.tsv")
cross = table(cross_path)[1]
for r in cross:
    sheet, cell = r["원문 셀"].rsplit("!",1)
    source = value("기능" if sheet=="기능 명세서" else "요구",sheet,cell)
    assert " ".join(r["원문 조건"].split()) in " ".join(source.split())
result_path = run/"V10_독립회귀.tsv"
human = table(result_path)[1]
defects = sibling("E-01","결함_최종판정.tsv")
assert {r["결함키"] for r in table(defects)[1]} <= {r["관련 결함"] for r in human}
for r in human:
    assert all(r.values())
    for item in r["검증한 셀"].split("|"):
        tag,sheet,cell = item.split("/")
        assert value(tag,sheet,cell) not in ("","None"), item
for book in books.values():
    book.close()
sources = [p07,before,p09,defects,v07_path,cross_path,orig_file,func_file,base_file,*sorted((root/"methodology").glob("*.md")),next((root/"sources").glob("12-10*.txt")),result_path,run/"실행_인계.md"]
if latest:
    sources.append(sibling("F-02","V10_독립회귀.tsv"))
print(run.name)
print("열·행 순서와 고유키 동일. 이전판/수정판",len(b),len(a),"행,",len(cols),"열")
print("변경 필드:", json.dumps(actual, ensure_ascii=False))
print("전 필드가 동일한 행:",", ".join(k for k in keys if k not in actual))
print("변경되지 않은 필드 수:",len(a)*len(cols)-sum(len(v) for v in actual.values()))
print("V07 원문 셀 구절",len(refs),"개 재조회. 수정본 대응 문구가 그대로 존재하는 조건",len(refs)-len(needs_read),"개")
print("문구 재대조 대상(키/원문셀/이전 앵커):",json.dumps(needs_read,ensure_ascii=False))
print("기능·QA 원문 재조회:",len(cross),"조건. 독립회귀표 재조회:",len(human),"건, 종전 결함키 전수 포함")
print("V-09 구조·참조 검사 PASS. 문구 수정의 의미는 V10_독립회귀.tsv에서 판정했다.")
for path in dict.fromkeys(sources):
    print(digest(path),path.relative_to(root))
