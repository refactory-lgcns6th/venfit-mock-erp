from pathlib import Path
import csv, hashlib, json, re
from collections import Counter, defaultdict
from openpyxl import load_workbook

here = Path(__file__).resolve().parent
repo = here.parents[2]
def local_rows(name):
    with (here / name).open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f, delimiter='\t'))
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def rdfile(path):
    with path.open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f, delimiter='\t'))
req = next((repo/'sources').glob('*요구*.xlsx'))
fun = next((repo/'sources').glob('*기능*.xlsx'))
base = next((repo/'baseline').glob('*.xlsx'))
draft = here.parent/'RUN-11B-OPS-D-01'/'P07_요구사항초안.tsv'
source = load_workbook(req,read_only=True,data_only=True)
features = load_workbook(fun,read_only=True,data_only=True)
baseline = load_workbook(base,read_only=True,data_only=True)
def by_id(sheet):
    result = {}
    for i,row in enumerate(sheet.values,1):
        vals = [str(x or '') for x in row]
        if len(vals)>1 and re.fullmatch(r'[A-Z]{2,5}-\d+', vals[1]):
            result[vals[1]]=(i,vals)
    return result
rs = by_id(source['요구사항 정의서'])
qa = by_id(source['검증 항목'])
fs = by_id(features['기능 명세서'])
trace = by_id(features['요구사항 추적'])
ids = {k for k in rs if k.startswith('OPS-')}
draft_rows = rdfile(draft)
rows_by_key = {r['작업 행']:r for r in draft_rows}
req_map = local_rows('V07_원문조건.tsv')
cases = local_rows('사전후보.tsv')
checks = local_rows('사전후보_대조.tsv')
links = defaultdict(set)
for key in sorted(ids):
    line, rr = trace[key]
    for typ,cell in [('기능',rr[4]), ('검증',rr[5])]:
        for target in re.findall(r'[A-Z]{2,5}-\d+',cell):
            links[typ,target].add(key)
for kind,id_ in [('기능','OPS-07'),('기능','SYS-02'),('검증','QA-75'),('검증','QA-79'),('검증','QA-82')]:
    links[kind,id_].update({'OD-N02'} if id_=='SYS-02' else {'OD-N04','OD-N06'})
def consequence(typ,key):
    if key in ('SYS-02',):return '대체·회귀','기존 Cognito/사번 자체 신뢰를 직접 OIDC·구성요소별 검증으로 대체; 사용자 재인증과 서비스 기동 분리 (DEC-127~129).'
    if key in ('OPS-02','RFQ-02','RFQ-04','QA-23','QA-56','QA-68'):return '대체·회귀','ERP 메일 연결을 독립 메일 계약으로 대체. 승인한 수신처·첨부/원문, 키, 중복·부분 실패·연결 대기 등 유효 조건 유지 (DEC-108·113·128).'
    if key in ('HOF-03','HOF-04','QA-22','QA-40','QA-48','QA-53','QA-72'):return '대체·회귀','최신 견적 단일 묶음을 최초·최종·선정 유형으로 확장. 확인된 PR·품목행·업체·버전·승인 범위 대조와 부분 처리/재조회 조건 유지 (DEC-121·122·128).'
    if key in ('SUP-01','INT-05'):return '대체·회귀','PR 등록 직후 계약·거래 확인 우선, 적용·담당자 의사에 따른 분기. 확보 결과/식별 범위·오류 대기 유지 (DEC-098·100·103).'
    if key in ('QTE-02','QA-69','QA-71'):return '일부 보류','검증값·계산 보류·납기 증거 보존. 총액 기본순위와 비교 기준 전환은 OPEN-28, 미확인 비용을 0원으로 두지 않음.'
    if key in ('SUP-03',):return '대체·회귀','미확보 기본 및 추가 항목 포함, PR 총량·업체/업체×항목/탐색·동시 제한을 합산. 값·시점·범위·미확인 보존 (DEC-125·126).'
    if key in ('OPS-07','QA-82'):return '하위설계 비교','환경별 구분·검증 실패 배포중단 유지. v1.6 p.27 배포 절차와 구 하위설계 차이 B-X01. HA 테스트 범위 구별.'
    if key in ('QA-57','OPS-05','OPS-06','QA-79'):return '유지·측정 대기','평가 목표·비용·표본/버전 기준 보존, 실제 점수와 비용은 측정 필요. OPEN-34 집행 상한과 분리.'
    if key in ('QA-19','OPS-04'):return '유지·시연 대기','기존 DN30 로컬 fixture 승인과 QT 종료 및 이기종 ERP 별도 검증 유지. 운영 계약 확인과 구별.'
    if key=='QA-63':return '정책 범위 분리','1차 추천 최대 5와 최종 선정 순위(표시 5 제한 미적용)를 구분. 나머지 업체 미확인을 충족으로 처리하지 않음.'
    return '유효 조건 이관','연결된 운영행에서 논리 조건을 확인하고 세부 입력·예외·기댓값을 기능/11-F 회귀에 보존. 실제 시스템 실행 증거는 별도.'
def clean(x):
    return ' '.join(str(x).split())
out=here/'기능_QA_대조.tsv'
if not out.exists():
    with out.open('x',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f,delimiter='\t')
        writer.writerow(['구분','원문 위치','기준 ID','대응 운영행','원문 조건 위치','유효 조건·기대결과','처리','정책 및 회귀'])
        for (typ,key),targets in sorted(links.items()):
            i,r=(fs if typ=='기능' else qa)[key]
            fields=[('G',r[6]),('J',r[9]),('K',r[10]),('L',r[11])] if typ=='기능' else [('E',r[4]),('G',r[6])]
            for col,txt in fields:
                if not txt: continue
                for j,term in enumerate(re.split(r'\n(?=[A-Z]{2,5}-\d+-E\d+)',txt),1):
                    writer.writerow([typ,('기능 명세서' if typ=='기능' else '검증 항목')+f' {i}행',key,'|'.join(sorted(targets)),f'{col}{i}.{j}',clean(term),*consequence(typ,key)])
qa_ref=local_rows('기능_QA_대조.tsv')
proof={
'old_ids':len(ids),'draft_rows':len(draft_rows),'draft_duplicates':len(draft_rows)-len(rows_by_key),
'old_ids_missing':sorted(ids-set(rows_by_key)),'old_ids_outside_original':sorted(k for k in rows_by_key if k.startswith('OPS-') and k not in ids),
'new_provisional':sorted(set(rows_by_key)-ids),'blank_draft_fields':[(r['작업 행'],k) for r in draft_rows for k,v in r.items() if not v or not v.strip()],
'prior_conditions':len(req_map),'duplicate_condition_ids':len(req_map)-len({r['조건키'] for r in req_map}),
'unmapped_original':sorted(ids-{r['수정행'] for r in req_map}),'unknown_destinations':sorted({r['수정행'] for r in req_map}-rows_by_key.keys()),
'sealed_cases':len(cases),'sealed_sha_verified':sha(here/'사전후보.tsv')=='7db3350f6deaa20b807ecf9233950945ef7298de1600f3afa1130de8ecf22487',
'case_set_match':{r['사전사례'] for r in cases}=={r['사례'] for r in checks},'vertical_evidence_rows':len(qa_ref),
'linked_features':sum(typ=='기능' for typ,k in links),'linked_qa':sum(typ=='검증' for typ,k in links),
'vertical_reference_missing':[key for typ,key in links if key not in (fs if typ=='기능' else qa)],
'input_sha256':{str(p.relative_to(repo)):sha(p) for p in [req,fun,base,draft,next((repo/'sources').glob('*1.6.pdf')),next((repo/'sources').glob('*.md')),next((repo/'sources').glob('*.txt')),repo/'runs/관리/EXEC-20261211-02/검증_정책원문.tsv']}}
assert not any(proof[k] for k in ('draft_duplicates','old_ids_missing','old_ids_outside_original','blank_draft_fields','duplicate_condition_ids','unmapped_original','unknown_destinations','vertical_reference_missing'))
assert proof['sealed_sha_verified'] and proof['case_set_match'] and proof['old_ids']==13 and proof['draft_rows']==19
print(json.dumps(proof,ensure_ascii=False,indent=2))
