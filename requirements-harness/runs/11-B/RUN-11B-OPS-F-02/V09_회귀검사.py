from pathlib import Path
import csv, hashlib, json
here=Path(__file__).resolve().parent
area=here.parent
def read(path):
    with path.open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f,delimiter='\t'))
def hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
a=area/'RUN-11B-OPS-D-01/P07_요구사항초안.tsv'
b=area/'RUN-11B-OPS-F-01/P09_수정요구사항.tsv'
old,new=read(a),read(b)
m={r['작업 행']:r for r in old}
n={r['작업 행']:r for r in new}
field='요구사항 초안'
diffs={k:[c for c in m[k] if m[k][c]!=n[k].get(c)] for k in m}
touched={k:v for k,v in diffs.items() if v}
assert len(old)==len(m)==len(new)==len(n)==19 and m.keys()==n.keys()
assert all(list(x)==list(y) for x,y in zip(old,new))
assert set(touched)=={'OPS-07','OPS-11','OPS-13','OD-N02','OD-N04','OD-N06'} and all(v==[field] for v in touched.values())
punct={'OPS-07':('반환함 현재','반환한다. 현재'),'OPS-11':('반환함 총구매금액','반환한다. 총구매금액'),'OPS-13':('조정함 이 수치는','조정한다. 이 수치는')}
assert all(m[k][field].replace(*p)==n[k][field] for k,p in punct.items())
assert all(v is not None and str(v).strip() for rec in new for v in rec.values())
cases=read(here/'V10_독립회귀.tsv')
assert len({r['사례'] for r in cases})==len(cases)
print(json.dumps({'D_sha256':hash(a),'F01_sha256':hash(b),'draft_rows':len(new),'changed_fields':touched,'unchanged_rows':len(m)-len(touched),'old_ids_identical':True,'punctuation_only':list(punct),'V10_cases':len(cases),'all_fields_nonblank':True,'evidence':'문서 스키마와 본문 차이 검사. 구현 시험 없음.'},ensure_ascii=False,indent=2))
