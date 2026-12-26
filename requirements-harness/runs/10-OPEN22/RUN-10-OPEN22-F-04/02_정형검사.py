"""Read only the supplied policy, baseline and frozen copies. Emit structural evidence."""
import csv
import hashlib
import json
import re
from pathlib import Path

import openpyxl

root = Path(__file__).resolve().parent / "허용입력"
policy, original, frozen = [next(root.glob(f"{i}_*")) for i in (1, 2, 3)]


def table(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.reader(stream, delimiter="\t"))


def compare(suffix, key):
    old, new = [table(next(p.glob(f"*_{suffix}.tsv"))) for p in (original, frozen)]
    header = old[0]
    assert header == new[0] and len(old) == len(new)
    assert all(len(r) == len(header) for r in old + new)
    keys = [r[key] for r in new[1:]]
    assert keys == [r[key] for r in old[1:]] and len(set(keys)) == len(keys)
    changes = {r[key]: [h for h, a, b in zip(header, r, s) if a != b]
               for r, s in zip(old[1:], new[1:]) if r != s}
    return new, {"columns": len(header), "rows": len(keys), "changed": changes,
                 "unchanged_cells": len(header)*len(keys)-sum(map(len, changes.values()))}


req, a = compare("요구사항수정안", 0)
trace, b = compare("변경추적대응", 1)
wb = openpyxl.load_workbook(next(original.glob("*.xlsx")), read_only=True, data_only=True)
base = list(wb["요구사항 정의서"].values)
decisions = list(wb["설계 결정 사항"].values)
assert list(base[0][:6]) == req[0] and all(not any(r[6:]) for r in base)
assert all(not r[4] for r in req[1:])
assert {r[0] for r in req[1:]}.isdisjoint(r[0] for r in base[1:])
policy_rows = table(next(policy.glob("*.tsv")))[1:]
for tab, pos, *expected in policy_rows:
    assert tab == "설계 결정 사항"
    assert list(decisions[int(pos)-1][:5]) == expected
candidate_ids = {r[0] for r in req[1:]}
trace_refs = [re.findall(r"TMP-10-OPEN22-D-\d+", r[9]) for r in trace[1:]]
assert {v for rr in trace_refs for v in rr} == candidate_ids
assert all(rr or r[9] in {"신규 행 없음", "기존 ID 유지"} for r,rr in zip(trace[1:],trace_refs))
assert [r[1] for r in trace[1:]] == [f"TR-10-OPEN22-{i:03}" for i in range(1,75)]
assert trace[14][2] == "IC-10-OPEN22-14" and trace_refs[13] == ["TMP-10-OPEN22-D-02"]
assert req[2][0] == "TMP-10-OPEN22-D-02"
assert list(a["changed"]) == [req[2][0]] and list(b["changed"]) == [trace[14][1]]
assert any(r[0] == "PR-12" for r in base[1:])
assert any("COM-05" in str(r) for r in wb["요구사항 변경 추적"].values)
for glob, key, ref in (("RUN-11A*",1,"NF-05"), ("RUN-11B*",1,"OPS-07"), ("RUN-11C*",0,"DB-01")):
    assert any(r[key] == ref for r in table(next(original.glob(glob)))[1:])
related = {p.name:len(table(p))-1 for p in sorted(original.glob("RUN-11*.tsv"))}
hashes = {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest()
          for p in sorted(root.glob("*/*")) if p.is_file()}
print(json.dumps({"status":"PASS","requirements":a,"trace":b,"policy_rows_match":len(policy_rows),
                  "trace_refs_to_candidates":sum(map(len,trace_refs)), "source_sheet":base[0],
                  "source_data_rows":len(base)-1, "related_data_rows":related, "sha256":hashes},
                 ensure_ascii=False, indent=2))
