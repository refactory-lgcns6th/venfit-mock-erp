from pathlib import Path
import json,csv
base=Path(__file__).resolve().parents[1]
def get(p):return json.loads((base/p).read_text('utf8'))
case={r['id']:r for r in get('inputs/main/cases.json')}
a=get('write/main/A/items.json')
b=get('write/main/B/items.json')
with (base/'results/main/독해_전체.tsv').open(encoding='utf8',newline='') as f:
    readers=list(csv.DictReader(f,delimiter='\t'))
def read(k,arm,i):
    return next(r for r in readers if r['사례']==k and r['방식']==arm and int(r['순번'])==i)
def quote(v):return '> '+v.replace('\n','\n> ')
def excerpt(k,arm,i):
    r=read(k,arm,i);item=({'A':a,'B':b}[arm][k][i-1] if arm!='기준' else case[k])
    return f"**{arm} · {item['title']}**\n\n"+quote(item['body'])+f"\n\n독자가 도출한 테스트({r['익명키']}) — {r['테스트']}"
blocks=['# 팀 비교용 수정 전·후 사례','각 인용은 동결한 제목·본문이다. 일부만 인용한 사례에는 해당 위치를 표시했다. 각 방식의 전체 항목·조건과 85건의 판독은 [전체 비교](results/main/원문_개정_독해.md)에서 열 수 있다.']
blocks+=['## QTE-04 · 담당자가 가격 기준을 바꾸면 어느 결과가 바뀌는가?',quote(case['QTE-04']['body']),f"**A의 기능 경계** — "+' / '.join(t['title'] for t in a['QTE-04']),f"**B의 기능 경계** — "+' / '.join(t['title'] for t in b['QTE-04']),excerpt('QTE-04','B',2),'가격을 바꾸는 권한, 다시 계산할 PR, 유지할 다른 PR의 상태가 한 항목에 모인다. 납기 계산의 기준일과 달력은 별도 항목에서 검토할 수 있다.']
blocks+=['## COM-03 · 로그인과 ERP 호출 허가를 각각 시험할 수 있는가?',quote(case['COM-03']['body']),excerpt('COM-03','A',1),excerpt('COM-03','B',2),'가상 고객사의 Keycloak 구성과 ERP용 토큰 교환은 서로 다른 접점이다. 전자만 성공해도 후자는 실패할 수 있다. 권한 검증의 주체와 승인 조건은 별도로 추적해야 한다.']
blocks+=['## OD-N02 · 짧아진 문장에서 의무가 약해진 경우','원문의 해당 조건',quote('요청·이벤트·메시지 중복은 기존 결과나 실행 대기를 재사용한다. 반복·통제 위반은 신규 처리를 제한하고 확인된 결과를 보존한다.'),excerpt('OD-N02','A',4),'‘제한하더라도’는 이미 처리 제한을 선택했을 때의 결과만 정한다. 중복 키가 다른 통제 위반 요청이 계속 들어와도 신규 처리를 제한해야 한다는 원문의 의무가 사라졌다.']
blocks+=['## DB-08 · 재현에 필요한 값과 그 위치가 갈라진 경우','원문의 해당 조건',quote('품목행·업체·견적 버전별로 원본 또는 참조, 항목별 추출값·원문 위치·확인 상태를 보존한다.'),excerpt('DB-08','B',1),'버전과 원본 위치를 저장해도 과거에 추출했던 값 자체가 남는다는 보장은 없다. 추출기가 바뀌었을 때 당시의 값을 조회할 수 있는지가 원문 대조에서 드러난 검증 조건이다.']
blocks+=['## RFQ-10 · 회신·실패·미회신을 한 항목에 남긴 경우',excerpt('RFQ-10','기준',1),'A와 B 모두 한 항목을 유지했다. 세 가지 결과는 같은 업체에 독촉을 보낼지를 정하는 분기이므로 함께 읽을 이유가 있다.', '[기준군·A·B 전체 문구와 익명 독해](results/main/원문_개정_독해.md) · [원문 및 정책의 독립 대조](semantic/main/판정.md)']
(base/'대표_사례.md').write_text('\n\n'.join(blocks)+'\n',encoding='utf8')
