"""프로젝트 어디에서 실행해도 단계 2 제출판과 동결한 원천 표를 다시 대조한다."""
import csv
import hashlib
import json
import re
from pathlib import Path

from openpyxl import load_workbook

WORK = Path(__file__).resolve().parent
VERSION = WORK.parent
PILOT = VERSION.parent.parent


def tsv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        records = list(csv.reader(f, delimiter="\t"))
    assert records and all(len(r) == len(records[0]) for r in records), path
    return records


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    table = tsv(WORK / "명세.tsv")
    rows = [dict(zip(table[0], r)) for r in table[1:]]
    assert rows and len({r["실험 키"] or r["기존 ID"] for r in rows}) == len(rows)
    assert all(r["제목"] and r["본문"] and r["유효 수용 조건"] for r in rows)
    expected = tsv(PILOT / "stage1/v01/review/대상과정책.tsv")
    originals = {r[1]: r for r in expected if r[0] == "직접"}
    keys = {k for r in rows for k in re.findall(r"QTE-\d{2}", r["기존 ID"])}
    assert keys == set(originals)
    for r in rows:
        assert r["범위"] == "QTE 직접"
        if r["기존 ID"] in originals:
            assert r["우선순위"] == originals[r["기존 ID"]][12]
    compiled = load_workbook(VERSION / "review/QTE_개정명세.xlsx", data_only=False)
    assert compiled.sheetnames == ["요구사항"]
    sheet = compiled.active
    assert sheet.freeze_panes == "B2" and len(sheet.tables) == 1
    native = sheet.tables[next(iter(sheet.tables))]
    assert native.autoFilter and native.autoFilter.ref == f"A1:J{len(table)}"
    for i, cells in enumerate(sheet.values):
        assert [str(c) if c is not None else "" for c in cells] == table[i], i + 1
    assert sheet.max_row == len(table) and sheet.max_column == 10
    assert all(sheet.cell(i, 4).alignment.wrap_text for i in range(2, len(table) + 1))
    print(f"기존 QTE {len(keys)}키 전수 대응. 명세 TSV와 XLSX {len(rows)}행 × 10열의 값, 순서, 우선순위 일치.")
    print("요구사항 단일 시트, 필터 범위, 제목행·ID열 고정, 본문 줄바꿈 확인.")
    pack = VERSION / "private/author/배포"
    inputs = tsv(pack / "입력목록.tsv")[1:]
    assert all(digest(pack / r[0]).lower() == r[3].lower() for r in inputs)
    authored = tsv(pack / "반환/명세.tsv")
    author_rows = [dict(zip(authored[0], r)) for r in authored[1:]]
    assert len(rows) == len(author_rows)
    for source, target in zip(author_rows, rows):
        assert all(target[k] == value for k, value in source.items())
    compare_path = VERSION / "review/원문_개정_비교.tsv"
    assert compare_path.read_bytes() == (pack / "반환/전후비교.tsv").read_bytes()
    compare = tsv(compare_path)
    mapping = [dict(zip(compare[0], r)) for r in compare[1:]]
    draft = {r["실험 키"] or r["기존 ID"]:r for r in rows}
    assert {r["개정 키"] for r in mapping} == set(draft)
    assert set(originals) == {r["원 ID"] for r in mapping if r["원 판"] == "단계 1 채택본"}
    for r in mapping:
        new = draft[r["개정 키"]]
        for field in ("제목", "본문", "유효 수용 조건", "기존 ID", "실험 키", "우선순위", "적용 상태", "명시 참조", "영역"):
            assert r["개정 "+field] == new[field]
        if r["원 판"] == "단계 1 채택본":
            old = originals[r["원 ID"]]
            assert [r[field] for field in ("원 제목","원 본문","원 비고","원 유효 조건·접점","원 우선순위")] == [old[col] for col in (2,4,5,6,12)]
    for k, r in originals.items():
        assert any(k in cols and r[4] in cols for cols in compare[1:]), k
    for r in rows:
        assert any(r["본문"] in cols for cols in compare[1:]), r["제목"]
    assert (VERSION / "private/author/작성추적.tsv").read_bytes() == (pack / "반환/작성추적.tsv").read_bytes()
    print(f"단계 1의 원문 본문 전수 및 제출 본문 전수를 전후표에서 재조회. 작성자 입력 해시 {len(inputs)}개 일치.")
    manifest = VERSION / "manifest.tsv"
    if manifest.exists():
        files = tsv(manifest)[1:]
        assert all((VERSION / r[0]).stat().st_size == int(r[4]) and digest(VERSION / r[0]) == r[3] for r in files)
        print(f"제출 파일 {len(files)}개 해시·크기 일치.")


if __name__ == "__main__":
    main()

