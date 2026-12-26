from pathlib import Path
from collections import Counter
import csv,json
p=Path(__file__).resolve().parents[1]
def load(path):return json.loads(path.read_text('utf-8-sig'))
def pct(x):return f'{100*x:.1f}%'
rows=[]
for stage in ['main','reserve']:
    stat=load(p/'results'/stage/'stats.json');ver=load(p/'semantic'/stage/'verdicts.json');aliases=load(p/'admin'/stage/'version_key.json')
    run=load(p/'admin'/stage/'author_runs.json');runs={a['path'].split('_')[-1].upper():a for a in run}
    for arm in ['기준',*sorted(aliases)]:
        ss=[r for r in stat if r['arm']==arm]
        ok=[sum(r['counts'][j].get('충분',0)/r['n'] for r in ss)/len(ss) for j in range(4)]
        qual=Counter(v[aliases.get(arm,arm)] for v in ver.values())
        trace=p/'write'/stage/arm/'trace.md';t=trace.read_text('utf-8-sig') if arm!='기준' else ''
        cases=load(p/'inputs'/stage/'cases.json')
        if arm=='기준': chars=sum(len(c['body'])+len(c['condition']) for c in cases)
        else:chars=sum(len(i['body']) for g in load(p/'write'/stage/arm/'items.json').values() for i in g)
        rows.append([stage,arm,len(ss),sum(r['n'] for r in ss),*[pct(s) for s in ok],*[qual[x] for x in ['보존','경미한 차이','중요 결함']],chars,len(t.splitlines()),round(runs[arm]['duration_ms']/1000) if arm in runs else '—'])
text='# 방식별 비교 수치\n\n독립 이해·응집·기능 활용·검증 가능 열은 각 원요구 안에서 ‘충분’으로 판정된 개정 항목 비율을 구한 뒤, 원요구에 같은 가중치를 주어 평균한 값이다. 표본마다 항목 수가 다르며 이 비율은 통계적 유의성이나 실제 개발 시간 단축을 뜻하지 않는다. 보존·경미·중요는 의미 검증자가 원요구 묶음별로 판정한 건수다. 기준군의 경미는 원문과 최신 정책 간 차이를 포함한다.\n\n'
header=['회차','방식','원요구','문구','독립 이해','응집','기능 활용','검증 가능','보존','경미','중요','본문 글자','작성 이력 행','작성 실행(초)']
for r in [header,['---']*len(header),*rows]:text+='| '+' | '.join(map(str,r))+' |\n'
text+='\nmain은 본실험, reserve는 사전에 유보한 추가 검증이다. 글자 수는 제목 제외, 부속 수용 조건 포함이며 이력 행은 Markdown 텍스트 줄 수다. 실행 시간은 같은 설정의 개별 작성 세션 턴 시간(초 반올림)이며 병렬 실행 시간의 단순 합이나 실제 청구 비용이 아니다. 토큰·요금 및 사람 개발자 투입 시간은 계측하지 않았다.\n'
(p/'방식별_수치.md').write_text(text,encoding='utf8')
print(text)
