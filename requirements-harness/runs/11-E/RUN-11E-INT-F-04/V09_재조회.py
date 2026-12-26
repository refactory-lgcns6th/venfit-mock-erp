from pathlib import Path
import csv
import hashlib
import json
import re
from openpyxl import load_workbook

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BASE = ROOT / "runs/관리/DECISIONS-20261211-F04/허용입력/동결본"


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as src:
        return list(csv.reader(src, delimiter="\t", strict=True))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    before = rows(BASE / "11-E_영역명세.tsv")
    after = rows(HERE / "P09_수정요구사항.tsv")
    qa = rows(HERE / "ERP_QA_기대값.tsv")
    change = rows(HERE / "변경_영향추적.tsv")
    expected_changes = {"검토-03", "검토-11", "검토-12", "검토-13", "검토-19"}
    assert sha(BASE / "11-E_영역명세.tsv") == sha(HERE.parent / "RUN-11E-INT-F-03/P09_수정요구사항.tsv")
    assert len(after) == len(before) == 23 and before[0] == after[0]
    assert [r[0] for r in after[1:]] == [f"검토-{n:02d}" for n in range(1, 23)]
    assert [r[0] for r in after] == [r[0] for r in before]
    edited = {r[0] for r, s in zip(after, before) if r != s}
    assert edited == expected_changes == {r[0] for r in change[1:]}
    for table in (after, qa, change):
        assert all(len(row) == len(table[0]) and all(cell.strip() for cell in row) for row in table)
        assert len(set(r[0] for r in table[1:])) == len(table) - 1
    assert {r[1] for r in qa[1:]} == {"도담", "VDF", "양쪽 각각"}
    known_rows = {r[0] for r in after[1:]}
    used_rows = {k for r in qa[1:] for k in r[2].split()}
    assert expected_changes <= used_rows <= known_rows
    original = load_workbook(next((ROOT / "sources").glob("*요구사항*v0.5*.xlsx")), read_only=True, data_only=True)
    qa_ids = {str(r[1]) for r in original["검증 항목"].values}
    qa_refs = {k for r in qa[1:] for k in r[3].split()}
    assert all(re.fullmatch(r"QA-\d+", k) for k in qa_refs)
    assert qa_refs <= qa_ids
    assert any(r[1] == "계약 선정 인계의 권한과 결과" for r in rows(BASE / "QA_기대값.tsv")[1:])
    dirs = {key: [r[0:2] for r in rows(BASE / f"11-{key}_영역명세.tsv")[1:]] for key in "BCD"}
    for area, refs in {"B": ["OPS-01", "OPS-06", "OPS-10"], "C": ["DB-04", "DB-08", "DB-09", "DB-10"], "D": ["UI-03", "UI-07"]}.items():
        assert all(any(ref in record for record in dirs[area]) for ref in refs)
    for filename, base in (("동결목록.tsv", HERE), ("입력목록.tsv", ROOT)):
        for relpath, digest in rows(HERE / filename)[1:]:
            assert sha(base / relpath) == digest, relpath
    print(json.dumps({"판정":"정형 검사 통과", "요구사항행":len(after)-1, "변경행":sorted(edited),
                      "보존행":len(after)-1-len(edited), "QA사례":len(qa)-1, "기존QA참조":sorted(qa_refs),
                      "동결파일":len(rows(HERE / "동결목록.tsv"))-1, "입력파일":len(rows(HERE / "입력목록.tsv"))-1,
                      "범위":"저장본 구조·참조·해시. 의미 회귀·실제 ERP 시험 제외."},ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
