from pathlib import Path
from hashlib import sha256
import json, csv
from openpyxl import load_workbook

base = Path(__file__).resolve().parents[1]
root = base.parents[1]
live = json.loads((base/'admin/live.json').read_text('utf-8'))
def save(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('x',encoding='utf-8') as f: json.dump(obj,f,ensure_ascii=False,indent=2)
def digest(p): return sha256(p.read_bytes()).hexdigest()
def read_rows(p):
    with p.open(encoding='utf-8-sig',newline='') as f: return list(csv.DictReader(f,delimiter='\t'))
def arr(n): return live['tabs'][n]['values']
def tsv(glob): return next(root.glob(glob))
paths={k:tsv(v) for k,v in {
'QTE-04':'runs/관리/DECISIONS-20261211-F01/요구사항_개정본.tsv','NFR-D04':'runs/11-A/*-F-05/P09_수정요구사항.tsv','OD-N02':'runs/11-B/*-F-05/P09_수정요구사항.tsv','UI-01':'runs/11-D/*-F-07/P09_수정요구사항.tsv','DB-08':'runs/11-C/*-F-03/P09_수정요구사항.tsv'}.items()}
cols={'QTE-04':('ID','기능명','기능설명',None),'NFR-D04':('로컬 초안키','요구사항명','요구사항 초안','적용 조건·근거·보류'),'OD-N02':('작업 행','이름','요구사항 초안','비고·지위'),'UI-01':('기존 ID·참조','기능명','기능설명','상태·예외·수용 조건'),'DB-08':('기존 ID','기능명','기능설명',None)}
main='COM-03 QTE-04 OD-N02 NFR-D04 DB-08 UI-01 DAT-07 RFQ-10'.split()
reserve='COM-09 PR-06 RFQ-08 BRF-02'.split()
extra={'COM-03':'토큰·현재 권한 조회·서비스 인증 계약 후속','BRF-02':'승인 대기 질의는 승인 권한이 있는 대상만 포함','PR-06':'등록 이후 변경·삭제는 별도 요구사항에서 정의','RFQ-08':'수정 견적 ERP 저장 시점은 후속 검토','QTE-04':'희망일 18일, 납품일 20일이면 2일 지연','DB-08':'수정 견적이 와도 이전 원본과 비교에 쓴 버전을 조회할 수 있음'}
repo_wb=next((root/'outputs').rglob('*.xlsx'))
summary_rows=list(load_workbook(repo_wb,data_only=True,read_only=True)['요구사항'].values)
sources=[]
for stage,ids in [('main',main),('reserve',reserve)]:
    packet=[]
    for k in ids:
        if k in cols:
            a,b,c,d=cols[k]; rows=read_rows(paths[k]); i,r=next((i,r) for i,r in enumerate(rows,2) if r[a]==k)
            title,body=r[b],r[c]; note=r[d] if d else extra.get(k,''); loc=f'{paths[k].relative_to(root).as_posix()}:{i}'; h=digest(paths[k])
            wi=next(j for j,z in enumerate(summary_rows,1) if len(z)>4 and z[3]==title and z[4]==body)
        else:
            i,r=next((j,r) for j,r in enumerate(arr('요구사항 정의서'),1) if r[0]==k)
            title,body=r[2:4];note=extra.get(k,'');loc=f'Google Sheets 요구사항 정의서!A{i}:F{i}';h=digest(base/'admin/live.json');wi=None
        packet.append(dict(id=k,title=title,body=body,condition=note))
        sources.append(dict(stage=stage,id=k,location=loc,sha256=h,review_workbook_row=wi,raw_row=r))
    save(base/'inputs'/stage/'cases.json',packet)
save(base/'admin/source_rows.json',sources)
policy={}
dec=set(range(19,27))|set(range(40,80))|set(range(94,140))
for name,ids in [('설계 결정 사항',dec),('미확정 사항',{3,15,21,22,26,28,31,34}),('추후 반영 사항',{45,49,50,53,54})]:
    policy[name]=[r for r in arr(name)[1:] if int(r[0].split('-')[-1]) in ids]
policy['우선순위']='아래 12월 11일 사용자 판단이 충돌하는 과거 기록을 이 실험에서 대체한다. 사용자 작업 기준과 팀 승인, 가상 ERP 설계 전제와 구현 여부를 구별한다. 해당 요구사항의 범위만 수정하고 인접 영역 정책을 전부 추가하지 않는다.'
policy['12월11일 사용자 판단']=(root/'state/POLICY_FOLLOWUP_20261211.md').read_text('utf-8').split('### RFQ')[0]
policy['QA 근거']= [r for r in read_rows(next(root.glob('runs/관리/POLICY-20261211-QA-02/QA_기대값.tsv'))) if 'OPEN-28' in r.values()]
policy['ERP']= (root/'runs/기능명세/FS-PRE-20261211-01/ERP_설계전제.md').read_text('utf-8')
save(base/'inputs/common/policy.json',policy)
for p in (root/'methodology').glob('*.md'):
    (base/'inputs/common'/p.name).write_bytes(p.read_bytes())
print('source workbook',digest(repo_wb),'cases',len(sources))
