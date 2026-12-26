from pathlib import Path
import csv, json, collections, hashlib, sys
base=Path(__file__).resolve().parents[1]
def load(p):return json.loads(p.read_text('utf-8-sig'))
def save(p,s):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(s,encoding='utf-8')
def cell(s):return str(s).replace('|','\\|').replace('\n','<br>')
def table(rows):return '\n'.join('| '+' | '.join(map(cell,row))+' |' for row in [rows[0],['---']*len(rows[0]),*rows[1:]])
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
stage=sys.argv[1];fr=base/'admin'/stage
key=load(fr/'key.json');cards={}
for p in sorted((base/'blind'/stage).glob('*.json')):
    t=load(p);assert len({key[r['key']]['case'] for r in t})==len(t)
    for r in t:
        assert r['key'] not in cards
        cards[r['key']]=(r,p.stem)
assert set(cards)==set(key)
results={}
for p in sorted((base/'readings'/stage).glob('*.tsv')):
    with p.open(encoding='utf-8-sig',newline='') as f:rows=list(csv.reader(f,delimiter='\t'))
    if rows[0][0] not in key: rows=rows[1:]
    for row in rows:
        assert len(row)==11 and row[0] in key and row[0] not in results,(p.name, str(row)[:70])
        assert all(x.strip() for x in row),row[0]
        assert all(x in ('충분','부분','어려움') for x in row[-4:]),row[-4:]
        assert cards[row[0]][1]==p.stem,(p.name,row[0])
        results[row[0]]=row
assert set(results)==set(key),('missing evaluations',len(set(key)-set(results)))
for f,h in load(fr/'freeze.json')['sha256'].items():assert sha(base/f)==h,f
cases=load(base/'inputs'/stage/'cases.json')
arms=['기준',*sorted(load(fr/'version_key.json'))]
titles=['독립 이해','응집','기능 활용','검증 가능']
stats=[]
summary=[['원요구','방식','항목 수',*titles]]
detail=[];comps=['# 세 방식의 실제 문구와 익명 독해 결과' if len(arms)==3 else '# 실제 문구와 익명 독해 결과','각 사례에서 기준 원문과 개정 항목 전체를 읽을 수 있다. 클릭하면 익명 독해자의 실제 기능·테스트·질문을 볼 수 있다. 실험용 순번은 정식 ID와 별개다.']
for src in cases:
    case=src['id'];comps.extend(['','## '+case+' · '+src['title']])
    for arm in arms:
        members=sorted((k for k,m in key.items() if m['case']==case and m['arm']==arm),key=lambda k:key[k]['number'])
        counts=[collections.Counter(results[k][7+j] for k in members) for j in range(4)]
        summary.append([case,arm,len(members),*[' / '.join(str(c[s]) for s in ['충분','부분','어려움']) for c in counts]])
        stats.append({'case':case,'arm':arm,'n':len(members),'counts':counts})
        items=([{'title':src['title'],'body':src['body']+ ('\n'+src['condition'] if src['condition'] else '')}] if arm=='기준' else load(base/'write'/stage/arm/'items.json')[case])
        comps.extend(['','### '+('기준군' if arm=='기준' else '실험군 '+arm),''])
        for i,(k,it) in enumerate(zip(members,items),1):
            r=results[k]; comps.extend([f'**{i}. {it["title"]}**','',it['body'].replace('\n','\n\n'),'','<details><summary>익명 독해 '+k+'</summary>','',table([['확인 항목','판독 기록'],*list(zip(['목적과 책임','추출한 책임','추가 질문','기능 목록','테스트 조건','혼합·중복',*titles],r[1:]))]),'','</details>',''])
            detail.append([case,arm,i,k,*r[1:]])
comps.append('[전체 독해 비교표](독해_집계.md)')
out=base/'results'/stage
save(out/'원문_개정_독해.md','\n'.join(comps)+'\n')
save(out/'독해_집계.md','# 익명 독해 결과\n\n각 셀은 충분 / 부분 / 어려움 항목 수다. 사례마다 개정 항목 수가 다르므로 항목을 합산한 비율과 사례별 변화를 함께 읽는다.\n\n'+table(summary)+'\n')
save(out/'stats.json',json.dumps(stats,ensure_ascii=False,indent=2))
with (out/'독해_전체.tsv').open('w',encoding='utf-8',newline='') as f:csv.writer(f,delimiter='\t').writerows([['사례','방식','순번','익명키','목적과 책임','독립 책임','모호·질문','기능목록','테스트','혼합·중복',*titles],*detail])
print(stage,'cases',len(cases),'judged',len(results),'decks',len(set(x[1] for x in cards.values())),'freeze hashes OK')
