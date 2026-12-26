from __future__ import annotations

import csv
import hashlib
import sys
from collections import Counter
from pathlib import Path
from datetime import datetime, timezone, timedelta

import openpyxl

here = Path(__file__).resolve().parent
root = here.parents[2]


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, delimiter="\t")
        rows = list(reader)
    assert len(reader.fieldnames) == len(set(reader.fieldnames)), path
    assert all(None not in row and all(v and v.strip() for v in row.values()) for row in rows), path
    return rows


def unique(rows, col):
    keys = [r[col] for r in rows]
    assert len(keys) == len(set(keys))
    return set(keys)


def part(value):
    return set(value.split(",")) - {"—"}


def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def normalized(value):
    return " ".join(str(value).split())


def run():
    one = read(next((here.parent / "RUN-11A-NFR-B1-01").glob("*.tsv")))
    two = read(next((here.parent / "RUN-11A-NFR-B2-01").glob("*.tsv")))
    a = {r["후보ID"]: r["비기능요구후보"] for r in one}
    b = {r["임시 후보 ID"]: r["후보 문구"] for r in two if r["임시 후보 ID"].startswith("BC-")}
    group = read(here / "P04_상호대조와통합후보.tsv")
    original = read(here / "P04_원후보역참조.tsv")
    assert (len(a), len(b), len(group)) == (29,35,30)
    assert unique(original,"원후보") == set(a)|set(b)
    assert unique(group, "임시 통합 ID") == {f"NFR-C{i:02}" for i in range(1,31)}
    associations = {(r["임시 통합 ID"],k) for r in group for k in part(r["시나리오 후보"])|part(r["분해 후보"])}
    assert associations == {(k,r["원후보"]) for r in original for k in part(r["통합 후보"])}
    assert all(r["원문 후보"] == {**a,**b}[r["원후보"]] for r in original)
    front = read(here / "P05_원문조건대응_v1.tsv")
    back = read(here / "P05_통합후보역대응_v1.tsv")
    trace_ids = unique(front,"추적키")
    groups = unique(back,"통합 후보")
    assert groups == {f"NFR-C{i:02}" for i in range(1,34)}
    assert {(r["통합 후보"],r["추적키"]) for r in front} == {(r["통합 후보"],k) for r in back for k in part(r["원문 조건 추적키"])}
    assert trace_ids == {f"T{i:03}" for i in range(1, len(front)+1)}
    books = {key:openpyxl.load_workbook(next(root.glob(glob)),data_only=True,read_only=False)
             for key,glob in [("요구 v0.5","sources/*요구*.xlsx"),("기능 v0.4","sources/*기능*.xlsx"),("기준 스냅샷","baseline/*.xlsx")]}
    actual = Counter()
    for row in front:
        key = row["출처"]
        if key not in books:
            continue
        sheet, cell = row["원문 위치"].split("!")
        ws = books[key][sheet]
        val = ws[cell]
        rid = ws.cell(val.row, 1 if key=="기준 스냅샷" else 2).value
        assert rid == row["원 식별자"], (row["추적키"], rid)
        assert normalized(row["원문 조건(발췌)"]) in normalized(val.value), (row["추적키"],cell)
        actual[key] += 1
    current = read(here / "P05_현행요구행근거.tsv")
    for r in current:
        title,cell = r["기준본 셀"].split("!")
        assert normalized(books["기준 스냅샷"][title][cell].value) == normalized(r["스냅샷 본문"])
        assert r["통합 후보"] in groups
    issue = read(here / "P06_정책결정과보류.tsv")
    unique(issue,"지역 쟁점키")
    assert all(part(r["통합 후보"]) <= groups for r in issue)
    for k in ("OPEN-28","OPEN-31","OPEN-34"):
        assert sum(k in r["기존 근거"] for r in issue)==1
    print("P04 원문 일치 B1 29, B2 35, 통합 30, 양방향 관계",len(associations))
    print("P05 추적",len(front),"통합",len(groups),"고아·누락·역참조 불일치 0")
    print("엑셀 원문 ID·셀·조건 일치",dict(actual),"현행 요구행-후보 대조",len(current))
    nf = [r for r in front if r["원 식별자"].startswith("NF-")]
    print("NF-01~08 원문 조건",len(nf),dict(Counter(r["원 식별자"] for r in nf)))
    print("P06",len(issue),"개 쟁점. OPEN-28/31/34 별도. 의미·외부 계약·구현 검증 제외.")
    if (here / "입력해시.tsv").exists():
        inputs = read(here / "입력해시.tsv")
        for row in inputs:
            assert file_hash(root/row["입력 경로"])==row["SHA-256"]
        print("입력 SHA-256 대조", len(inputs))


if __name__ == "__main__":
    run()
