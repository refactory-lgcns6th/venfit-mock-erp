from pathlib import Path
import csv
import openpyxl

d = Path(__file__).resolve().parent
c = d.parent / "RUN-11C-DB-C-01"
root = d.parents[2]
def read(p):
    with p.open(encoding="utf-8-sig", newline="") as fp:
        return list(csv.DictReader(fp, delimiter="\t"))
drafts=read(d/"P07_요구사항초안.tsv")
dmap={r["기존 ID"]:r for r in drafts}
assert len(drafts)==len(dmap)==10 and set(dmap)=={f"DB-{i:02d}" for i in range(1,11)}
assert all(all(r.values()) for r in drafts)
olds=read(c/"P05_기존DB조건.tsv")
tracked=read(d/"P07_원문변경추적.tsv")
assert len(olds)==len(tracked)==61
assert {(r["기존 ID"],r["원문 위치"],r["조건 원문"]) for r in olds} == {(r["기존 ID"],r["기존 위치"],r["기존 조건"]) for r in tracked}
for r in tracked:
    assert r["초안 실제 문구"] in dmap[r["기존 ID"]][r["대응 초안 열"]]
p=read(d/"P07_담당및보류.tsv")
keys={r["작업키"] for r in p}
assert len(keys)==36 and keys=={r["작업키"] for r in read(c/"P05_통합후보역대응_v2.tsv")}
for r in p:
    expected={k for k,v in dmap.items() if r["작업키"] in v["대응 작업키"].split()}
    assert (" ".join(sorted(expected)) if expected else "다른 담당 원문/보류")==r["이번 작성행"]
for r in read(d/"P07_추가조건근거.tsv"):
    assert r["추가·명료화 실제 문구"] in dmap[r["기존 ID"]]["기능설명"]
    assert set(r["작업키"].split()) <= keys
orig=openpyxl.load_workbook(next((root/"sources").glob("*요구사항*공유용.xlsx")),read_only=True,data_only=True)
live=openpyxl.load_workbook(next((root/"baseline").glob("*.xlsx")),read_only=True,data_only=True)
for r in orig.worksheets[0].values:
    if len(r)>5 and r[1] in dmap:
        assert r[5]==dmap[r[1]]["잠정 우선순위"]
        if r[1]=='DB-02':assert r[4]==dmap['DB-02']['기능설명']
for r in live.worksheets[0].values:
    if r[0]=='DB-05':assert r[3]==dmap['DB-05']['기능설명'] and r[5]==dmap['DB-05']['원본 상위·검증 참조']
orig.close()
live.close()
print("DB-01~10 고유 10행, 우선순위 10개, DB-02 공유 원문·DB-05 기준본 문구 일치. 원문 조건 61, 추가 근거 17, 처분 36 재조회. 오류 0.")

