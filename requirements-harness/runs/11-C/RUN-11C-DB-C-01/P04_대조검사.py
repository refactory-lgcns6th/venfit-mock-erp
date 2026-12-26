"""프로젝트 루트에서 실행. 기존 도출 표와 통합 후보를 재조회한다."""
from pathlib import Path
import csv
import re
from collections import defaultdict

folder = Path(__file__).resolve().parent
area = folder.parent

def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as fp:
        return list(csv.DictReader(fp, delimiter="\t"))

def save(name, header, data):
    path = folder / name
    if path.exists():
        assert rows(path) == [dict(zip(header, r, strict=True)) for r in data]
        return
    with path.open("x", encoding="utf-8-sig", newline="") as fp:
        wr = csv.writer(fp, delimiter="\t", lineterminator="\n")
        wr.writerow(header)
        wr.writerows(data)

sc = rows(next(area.glob("*B1*/*.tsv")))
br = rows(next(area.glob("*B2*/*.tsv")))
ic = rows(folder / "P04_통합후보.tsv")
origin = defaultdict(list)
words, status = {}, {}
for row in sc:
    for col, target in [("후보 문구", words), ("후보별 정책 상태 및 근거", status)]:
        for part in row[col].split(" || "):
            key, val = part.split(": ", 1)
            assert target.setdefault(key, val) == val
    for candidate in row["임시 후보 ID"].split("; "):
        origin[candidate].append(row["시나리오 ID"])
for row in br:
    key = row["임시_후보_ID"]
    if key:
        origin[key].append(row["분해_ID"])
        words[key] = row["후보_문구"]
        status[key] = row["정책_상태"] + " / " + row["정책_근거"]
target = defaultdict(list)
for row in ic:
    for key in (row["시나리오 후보"] + " " + row["분해 후보"]).split():
        target[key].append(row["작업키"])
assert set(origin) == set(target) == set(words) == set(status)
assert len({r["작업키"] for r in ic}) == len(ic)
save("P04_원후보역추적.tsv", ["원후보","시나리오 또는 분해행","원 후보 문구","도출자가 기록한 상태·근거","통합 작업키"], [(k," ".join(origin[k]),words[k],status[k]," ".join(target[k])) for k in sorted(origin)])
reverse = rows(folder / "P04_원후보역추적.tsv")
assert len(reverse) == len(origin)
assert {(r["원후보"], t) for r in reverse for t in r["통합 작업키"].split()} == {(k, r["작업키"]) for r in ic for k in (r["시나리오 후보"]+" "+r["분해 후보"]).split()}
sset = set(re.findall(r"S-\d+", " ".join(r["S 관점"] for r in sc)))
bset = set(re.findall(r"B-\d+", " ".join(r["B_관점"] for r in br)))
assert sset == {f"S-{n:02}" for n in range(1,13)}
assert bset == {f"B-{n:02}" for n in range(1,12)}
assert len(sc)==47 and len(br)==49
assert sum(len(v) for k,v in origin.items() if "-B1-" in k)==340
assert [sum(("-"+t+"-") in k for k in target) for t in ("B1","B2")]==[86,41]
print(f"S {len(sc)}/12관점·340연결, B {len(br)}/11관점, 원후보 {len(target)}, 통합 {len(ic)}, 대응 {sum(map(len,target.values()))}, 불명·누락 0. 양측 {sum(bool(r['시나리오 후보'] and r['분해 후보']) for r in ic)} / S단독 {sum(not r['분해 후보'] for r in ic)}")

