"""영역별 독립 검증 결과와 실제 기준본을 대조한다. 공유 자료는 읽기만 한다."""
import csv
import hashlib
import re
from pathlib import Path

from openpyxl import load_workbook

run = Path(__file__).resolve().parent
root = run.parents[2]
area = run.parent.name[-1]
prefix, original_count, draft_count, seal = {
    "A": ("NF", 8, 11, "6D70C91538751047698ABE823DC03255854EF7079BFDC80825CF8B9231AA4F4B"),
    "C": ("DB", 10, 10, "84AA03AB9BF16B776A526081D0DBFC03C0ABAF76668238BAD1165FC9C16762AE"),
    "D": ("UI", 7, 9, "EDA06BCE0902A657D57788EFBD3D0D29E539FD751E5166D3C8A10EF49A92A632"),
}[area]


def read_tsv(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle, delimiter="\t"))
    assert rows and all(None not in row and None not in row.values() for row in rows), path
    return rows


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def norm(text):
    return " ".join(str(text).split())


draft_path = run.parent / run.name.replace("-E-", "-D-") / "P07_요구사항초안.tsv"
drafts = read_tsv(draft_path)
draft_keys = [next(iter(row.values())) for row in drafts]
assert len(set(draft_keys)) == len(drafts) == draft_count
pre = run / "사전후보.tsv"
assert digest(pre) == seal
candidates = [r["검증후보"] for r in read_tsv(pre)]
assert len(set(candidates)) == len(candidates) == 15
assert candidates == [r["독립후보"] for r in read_tsv(run / "V02_사전후보대조.tsv")]
assert draft_keys == [r["초안 키"] for r in read_tsv(run / "V01_개별요구.tsv")]

req_path = next((root / "sources").glob("*v0.5*.xlsx"))
func_path = next((root / "sources").glob("*v0.4*.xlsx"))
req_book = load_workbook(req_path, read_only=True, data_only=True)
func_book = load_workbook(func_path, read_only=True, data_only=True)
req = {s: list(req_book[s].values) for s in ["요구사항 정의서", "검증 항목"]}
func = {s: list(func_book[s].values) for s in ["기능 명세서", "요구사항 추적"]}
v07 = read_tsv(run / "V07_원문조건.tsv")
expected = {f"{prefix}-{i:02}" for i in range(1, original_count + 1)}
assert {r["기존 ID"] for r in v07} == expected
for row in v07:
    sheet, addr = row["v0.5 원문 셀"].split("!")
    col, num = re.fullmatch(r"([EG])(\d+)", addr).groups()
    original = req[sheet][int(num) - 1][ord(col) - ord("A")]
    assert row["기존 조건 발췌"] in original, (addr, row["기존 조건 발췌"])
    index = draft_keys.index(row["초안 키"])
    assert row["직접 대조한 대응 문구"] in "\t".join(drafts[index].values()), row
trace = [r for r in func["요구사항 추적"] if r[1] in expected]
expected_functions = {i for r in trace for i in r[4].split(", ")}
expected_qa = {i for r in trace for i in r[5].split(", ")}
cross = read_tsv(run / "V05_06_기능QA대조.tsv")
assert {r["원문 ID"] for r in cross} == expected_functions | expected_qa
for row in cross:
    sheet, addr = row["원문 셀"].split("!")
    col, num = re.fullmatch(r"([EGKL])(\d+)", addr).groups()
    book = func if sheet == "기능 명세서" else req
    original = book[sheet][int(num) - 1][ord(col) - ord("A")]
    assert norm(row["원문 조건"]) in norm(original), (addr, row["원문 ID"], row["원문 조건"])
findings = read_tsv(run / "독립판단_결함.tsv")
final = read_tsv(run / "결함_최종판정.tsv")
assert {r["결함키"] for r in findings} == {r["결함키"] for r in final}
gates = read_tsv(run / "V01_10_게이트.tsv")
assert [r["검증"] for r in gates] == [f"V-{i:02}" for i in range(1, 11)] + ["CP-04"]
assert gates[-1]["범위"] == "보류"
scenarios = read_tsv(run / "V03_04_시나리오상태.tsv")
assert all(r["사건·조건"] and r["기대 전이와 결과"] and r["대조 초안·정책"] for r in scenarios)
print(f"{run.name} | V-09 정형 검사 PASS")
print(f"기존 ID {original_count} · 초안키 {draft_count} · 독립 후보 15 · V07 원문/초안 발췌 {len(v07)} · 시나리오 {len(scenarios)}")
print(f"기능 ID {len(expected_functions)} · QA ID {len(expected_qa)} · 기능/QA 원문셀 조건 {len(cross)} · V-01~10 및 CP-04 확인")
print("최종 결함 처리: " + ", ".join(r["결함키"] + " " + r["상태"] for r in final))
print("문서 구조와 출처 발췌 검사. 외부 실행·의미상 완전성·생산 환경 성능은 이 검사 범위 밖.")
for p in [pre, draft_path, req_path, func_path, *sorted((root / "baseline").glob("*.xlsx")), root / "runs/관리/EXEC-20261211-02/검증_정책원문.tsv", *sorted((run / "초기입력").glob("*")), *sorted(run.glob("V*.tsv")), run / "독립판단_결함.tsv", run / "결함_최종판정.tsv", run / "실행_인계.md"]:
    print(digest(p), p.relative_to(root))
