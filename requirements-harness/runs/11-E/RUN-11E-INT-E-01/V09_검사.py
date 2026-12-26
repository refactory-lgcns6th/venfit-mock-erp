from pathlib import Path
import csv, hashlib, json, re
from collections import Counter, defaultdict
from openpyxl import load_workbook
here=Path(__file__).resolve().parent
repo=here.parents[2]
area=here.parent
def read(p):
    with p.open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f,delimiter='\t'))
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def index(sheet):
    idx={}
    for i,row in enumerate(sheet.values,1):
        if len(row)>1 and re.fullmatch(r'[A-Z]+-\d+',str(row[1])):
            idx[row[1]]=i,row
    return idx
req=next((repo/'sources').glob('*요구*.xlsx'))
fun=next((repo/'sources').glob('*기능*.xlsx'))
base=next((repo/'baseline').glob('*.xlsx'))
w=load_workbook(req,read_only=True,data_only=True)
f=load_workbook(fun,read_only=True,data_only=True)
ridx=index(w['요구사항 정의서'])
fidx=index(f['기능 명세서'])
qidx=index(w['검증 항목'])
intidx=index(w['연동 검토'])
draftpath=area/'RUN-11E-INT-D-01/P07_요구사항초안.tsv'
draft=read(draftpath)
keys={r['로컬행키'] for r in draft}
sealed=read(here/'사전후보.tsv')
comp=read(here/'사전후보_대조.tsv')
m=read(here/'V07_연동원문조건.tsv')
groups=read(here/'요구_기능_QA_추적.tsv')
refs=set()
records=[]
for g in groups:
    for col,sheet,idx,cols in [
        ('직접 요구 원문','요구사항 정의서',ridx,[(4,'조건'),(6,'비고·기대')]),
        ('직접 기능 원문','기능 명세서',fidx,[(6,'기능 설명'),(9,'입력 조건'),(10,'처리 결과'),(11,'예외')]),
        ('직접 검증 원문','검증 항목',qidx,[(4,'입력·단계'),(6,'관련 ID·기대')])]:
        for key in g[col].split():
            i,vals=idx[key]
            refs.add((sheet,key))
            for n,meaning in cols:
                text=str(vals[n] or '').strip()
                if not text: continue
                clauses=re.split(r'(?<=[.。])\s+(?=\S)|\n(?=[A-Z]+-\d+-E\d+)',text)
                for j,t in enumerate(clauses,1):
                    records.append([g['수정행'],sheet,key,chr(65+n)+str(i),str(j),meaning,' '.join(t.split()),g['변경유형'],g['비교 근거와 회귀']])
evidence=here/'관련원문셀_대조.tsv'
if not evidence.exists():
    with evidence.open('x',encoding='utf-8-sig',newline='') as dest:
        wr=csv.writer(dest,delimiter='\t')
        wr.writerow(['검토행','원본 탭','원본 식별','원문 셀','셀내 조건 순서','셀 의미','원문 조건·근거','업무단위 처리','행 단위 대조·기능 이관'])
        wr.writerows(records)
assert len(read(evidence))==len(records)
assert {k.split('.')[0] for k in [x['조건키'] for x in m]}==set(intidx)|{'INT-11'}
assert 'INT-11' not in intidx and 'INT-11' in str(next(w['변경 내역'].iter_rows(min_row=298,max_row=298,values_only=True)))
assert not {y for x in m for y in x['대응 초안'].split('|')}-keys
assert all(re.split(r'\s+',x['원문 위치'])[-1]==str(intidx[x['조건키'].split('.')[0]][0])+'행' for x in m if not x['조건키'].startswith('INT-11.'))
assert len(keys)==len(draft)==22 and all(str(v or '').strip() for r in draft for v in r.values())
assert {r['사전사례'] for r in sealed}=={r['사례'] for r in comp} and len(sealed)==13
assert keys=={r['수정행'] for r in groups}
assert sha(here/'사전후보.tsv')=='99f87552d5c570a1de9221734211000e896ff734bde77896621fe5bba22e8995'
assert sha(draftpath)=='5f31677e234ee59630d5982daa7ccfda46bfc02ee19dc98a652f9dd2c7190711'
corig=read(area/'RUN-11E-INT-C-01/P05_원문조건.tsv')
dlinks=read(area/'RUN-11E-INT-D-01/P07_변경추적.tsv')
cids={r['원문조건키'] for r in corig}
assert cids=={r['원문조건키'] for r in dlinks} and {r['초안키'] for r in dlinks}==keys
summary={'draft':len(draft),'source_int_rows':len(intidx),'int_change_history':1,'int_clauses':len(m),'sealed_cases':len(sealed),'case_and_source_key_check':True,
'source_unique_ids':dict(Counter(k for k,v in refs)),'related_source_clause_links':len(records),'related_source_unique_clauses':len({tuple(x[1:5]) for x in records}),'missing_target_refs':0,
'author_comparison_after_independent_findings':{'source_unique_keys':len(cids),'D_links':len(dlinks),'dangling_source_or_target_refs':0},
'input_sha256':{str(p.relative_to(repo)):sha(p) for p in [req,fun,base,draftpath,here/'사전후보.tsv',repo/'runs/관리/EXEC-20261211-02/검증_정책원문.tsv',next((repo/'sources').glob('*1.6.pdf')),next((repo/'sources').glob('*.md')),next((repo/'sources').glob('*.txt'))]}}
print(json.dumps(summary,ensure_ascii=False,indent=2))
