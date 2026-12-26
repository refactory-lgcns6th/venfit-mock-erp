"""단계 1 제출물의 키, 원문 좌표, 해시, 상호 참조를 읽기 전용으로 검사한다."""
import csv
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

from openpyxl import load_workbook

work = Path(__file__).resolve().parent
stage = work.parent
pilot = stage.parent.parent
root = pilot.parent.parent


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.reader(stream, delimiter="\t"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def excel(path, sheet):
    wb = load_workbook(path, read_only=True, data_only=True)
    ws = wb[sheet]
    ws.reset_dimensions()
    result = [["" if v is None else str(v) for v in row] for row in ws.values]
    wb.close()
    return result


def by_key(table, column):
    return {r[column]: r for r in table if len(r) > column and re.fullmatch(r"QTE-\d+", r[column])}


def linkcheck(path):
    for ref in re.findall(r"\[[^\]]*\]\(([^)]+)\)", path.read_text(encoding="utf-8-sig")):
        if not ref.startswith("https://"):
            assert (path.parent / ref.strip("<>")).is_file(), (path, ref)


def main():
    for r in rows(pilot / "stage0/records/제출본.tsv")[1:]:
        path = root / r[2]
        assert path.stat().st_size == int(r[3]) and sha(path) == r[4], path
    inputs = rows(work / "입력목록.tsv")[1:]
    assert all(sha(root / r[0]) == r[2] for r in inputs)
    print(f"단계 0 제출 파일 15개 및 단계 1 입력 목록 {len(inputs)}행 해시 일치")

    src = next((root / "sources").glob("*v0.5*.xlsx"))
    snap = next((root / "baseline").glob("*.xlsx"))
    result = next((root / "outputs").rglob("*검토결과*.xlsx"))
    core = root / "runs/관리/DECISIONS-20261211-F01/요구사항_개정본.tsv"
    livepath = work / "공유셀/요구사항 정의서.json"
    live = json.loads(livepath.read_text(encoding="utf-8"))["values"]
    originals = excel(src, "요구사항 정의서")
    compiled = by_key(excel(result, "요구사항"), 2)
    union = set().union(by_key(originals, 1), by_key(excel(snap, "요구사항 정의서"), 0),
                        by_key(live, 0), by_key(rows(core), 0), compiled)
    ledger = rows(stage / "review/대상과정책.tsv")
    direct = [r for r in ledger if r[0] == "직접"]
    compare = [r for r in ledger if r[0] == "대조"]
    policies = [r for r in ledger if r[0] == "정책"]
    assert union == {r[1] for r in direct} and len(union) == len(direct) == 10
    assert Counter(r[3] for r in direct) == {"핵심 F01": 3, "공유 현행": 4, "v0.5 유지": 3}
    assert len(compare) == len({r[1] for r in compare}) == 84
    assert len(policies) == len({r[1] for r in policies}) == 12
    for r in direct + compare:
        where, address = r[13].split(" · ", 1)
        path = root / where
        assert sha(path) == r[14]
        i = int(re.search(r"\d+", address).group()) - 1
        if path == src:
            raw = originals[i][1:7]
        elif path == livepath:
            raw = live[i]
        else:
            raw = rows(path)[i]
        if r in direct:
            assert [raw[j] for j in (0, 2, 3, 4, 5)] == [r[j] for j in (1, 2, 4, 12, 5)]
        else:
            assert r[2] in raw and r[4] in raw, r[1]
    for r in direct:
        if r[1] in compiled:
            assert compiled[r[1]][3:5] == r[2:3] + r[4:5]
    assert set(compiled) == {"QTE-01", "QTE-04", "QTE-05"}
    print("직접 대상 10키의 5개 판 합집합·채택 원문·우선순위·비고 일치. 접점 84키의 출처·제목·본문 일치")

    links = rows(work / "관계후보.tsv")[1:]
    qlinks = {k for r in links for k in r[1].split()}
    clinks = {k for r in links for k in r[2].split()}
    assert qlinks == union and clinks == {r[1] for r in compare} and len(links) == 13
    policyrows = rows(work / "정책원문.tsv")[1:]
    for r in policies:
        resolved = {t[2] for t in policyrows if t[0] == r[1]}
        assert resolved == set(r[7].split()) and set(r[10].split()) <= union
    for t in policyrows:
        source, area = t[3].split(" · ", 1)
        path = root / source
        rr = json.loads(path.read_text(encoding="utf-8"))["values"]
        i = int(re.search(r"![A-Z]+(\d+)", area).group(1)) - 1
        assert sha(path) == t[4] and rr[i][0] == t[2]
        assert dict(zip(rr[0], rr[i])) == json.loads(t[5])
    prior = rows(work / "1차사례대조.tsv")[1:]
    assert len(prior) == 12 and all(r[5] == "원천 행 전체 일치" for r in prior)
    assert all(k in {r[0] for r in rows(work / "수용조건.tsv")[1:]} for k in union)
    assert {r[0] for r in rows(work / "QTE_판본대조.tsv")[1:]} == union
    print(f"관계 13개 양방향 범위 일치. 12개 정책 주제의 원천 참조 {len(policyrows)}건 및 선례 12건 일치")
    reuse = rows(work / "선행재사용.tsv")[1:]
    for domain in {r[0] for r in reuse}:
        assert {r[1] for r in reuse if r[0] == domain} == {f"P-{i:02d}" for i in range(1, 7)}
    assert all((root / r[3]).is_file() for r in reuse if r[0].startswith("11-"))
    assert len(reuse) == 42
    print("선행 대조 7개 범위 × P-01~06, 11-A~E 실물 경로 30개 확인")
    diff = rows(work / "공유판차이.tsv")[1:]
    assert diff == [["요구사항 정의서", "B61", "12/11 10:35 XLSX", "공통", "COM-08"]]
    for p in stage.rglob("*.tsv"):
        records = rows(p)
        assert records and all(len(r) == len(records[0]) for r in records), p
    for p in stage.rglob("*.md"):
        linkcheck(p)
    manifest = stage / "manifest.tsv"
    if manifest.exists():
        files = rows(manifest)[1:]
        assert {r[0] for r in files} == {p.relative_to(stage).as_posix() for p in stage.rglob("*") if p.is_file() and p != manifest}
        assert all(sha(stage / r[0]) == r[3] for r in files)
        print(f"제출 manifest {len(files)}개 파일 목록·해시 재조회 일치")
    print("TSV 열 수와 검토 문서의 로컬 링크 검사 통과")


if __name__ == "__main__":
    main()

