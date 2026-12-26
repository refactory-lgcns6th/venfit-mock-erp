"""지정된 입력만 읽어서 버전, 차이, 행 참조 및 기존 QA 연결을 검사한다."""
import csv
import hashlib
import re
import sys
from collections import Counter
from pathlib import Path

import openpyxl

sys.stdout.reconfigure(encoding="utf-8")
root = Path(__file__).resolve().parent / "허용입력"


def tsv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def unique(rows, key):
    keys = [row[key] for row in rows]
    assert all(keys) and all(n == 1 for n in Counter(keys).values()), key
    return {row[key]: row for row in rows}


base = root / "2_원문"
frozen = root / "3_동결"
old = unique(tsv(base / "11-E_영역명세.tsv"), "로컬행키")
new = unique(tsv(frozen / "P09_수정요구사항.tsv"), "로컬행키")
qa = unique(tsv(frozen / "ERP_QA_기대값.tsv"), "검증명")
assert list(old) == list(new) and len(new) == 22
assert list(next(iter(old.values()))) == list(next(iter(new.values())))
changed = {k for k in old if old[k] != new[k]}
print("변경", sorted(changed), "완전 일치", len(new) - len(changed))
assert changed == {"검토-03", "검토-11", "검토-12", "검토-13", "검토-19"}
for key in sorted(changed):
    print(key, "변경 열", ", ".join(c for c in new[key] if old[key][c] != new[key][c]))
    assert new[key]["요구사항 초안"].startswith(old[key]["요구사항 초안"]), key

w = openpyxl.load_workbook(base / "요구사항_v0.5.xlsx", read_only=True, data_only=True)
qa_source = {row[1]: (n, row[3]) for n, row in enumerate(w["검증 항목"].values, 1)
             if re.fullmatch(r"QA-\d+", str(row[1]))}
assert len(qa) == 15 and len(qa_source) == 82
covered = set()
referenced = set()
erp_counts = Counter()
for name, row in qa.items():
    assert all(v is not None and v.strip() for v in row.values())
    keys = row["11-E 행"].split()
    refs = row["기존 QA"].split()
    assert len(keys) == len(set(keys)) and len(refs) == len(set(refs)), name
    assert all(k in new for k in keys) and all(q in qa_source for q in refs), name
    covered.update(keys)
    referenced.update(refs)
    erp_counts[row["ERP"]] += 1
    print(name, "|", ", ".join(keys), "|", ", ".join(f"{q}(행{qa_source[q][0]})" for q in refs))
assert changed <= covered
print("고유 QA 참조", len(referenced), "개 / 참조 해소, 동결 사례", dict(erp_counts))
print("행/참조/변경범위 검사 PASS. ERP 통신·동작 시험 수 0.")
print("입력 SHA-256")
for p in sorted(root.rglob("*")):
    if p.is_file():
        print(hashlib.sha256(p.read_bytes()).hexdigest(), p.relative_to(root))
