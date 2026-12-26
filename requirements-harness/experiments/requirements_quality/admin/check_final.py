from pathlib import Path
import json,csv,re,hashlib
p=Path(__file__).resolve().parents[1]
def get(q):return json.loads(q.read_text('utf-8-sig'))
def sha(q):return hashlib.sha256(q.read_bytes()).hexdigest()
def anon(s):return re.sub(r'\b(?:COM|QTE|RFQ|ERP|PR|DB|UI|NFR|NF|OPEN|DEC|QA|TMP|OPS|DAT|BRF|SUP|OD)-[A-Z]?\d+(?:[·~～–-]\d+)*\b',lambda m:'참조 '+hashlib.sha256(m.group().encode()).hexdigest()[:6],s)
allcases=set();allids=set();n=0;links=0
for stage,sz in [('main',8),('reserve',4)]:
    c=get(p/'inputs'/stage/'cases.json');cd={r['id']:r for r in c}; assert len(cd)==sz and not allcases.intersection(cd);allcases.update(cd)
    source=get(p/'admin/source_rows.json')
    for r in c:
        o=next(j['raw_row'] for j in source if j['id']==r['id'])
        vals=o if isinstance(o,list) else list(o.values())
        assert r['body'] in vals and r['title'] in vals
        assert not r['condition'] or any(r['condition'] in v for v in vals if v is not None)
    ak=get(p/'admin'/stage/'version_key.json')
    vv=get(p/'semantic'/stage/'verdicts.json'); assert set(vv)==set(cd)
    assert all(set(v)=={'기준',*ak.values()} and set(v.values())<={'보존','경미한 차이','중요 결함'} for v in vv.values())
    key=get(p/'admin'/stage/'key.json'); emitted=set()
    arms={a:get(p/'write'/stage/a/'items.json') for a in ak}
    versions=get(p/'semantic'/stage/'versions.json')
    assert all(versions[k][v]==arms[a][k] for k in cd for a,v in ak.items())
    for deck in (p/'blind'/stage).glob('*.json'):
        cards=get(deck);assert len({key[j['key']]['case'] for j in cards})==len(cards)
        for r in cards:
            v=key[r['key']];k=v['case']
            o=cd[k] if v['arm']=='기준' else arms[v['arm']][k][v['number']-1]
            expected=o['body']+('\n'+o['condition'] if o.get('condition') else '')
            assert r=={'key':r['key'],'title':anon(o['title']),'text':anon(expected)}
            assert r['key'] not in emitted;emitted.add(r['key'])
    assert emitted==set(key)
    with (p/'results'/stage/'독해_전체.tsv').open(encoding='utf8',newline='') as f:rows=list(csv.DictReader(f,delimiter='\t'))
    assert len(rows)==len(emitted) and {r['익명키'] for r in rows}==emitted
    n+=len(emitted)
    for name,h in get(p/'admin'/stage/'freeze.json')['sha256'].items():assert sha(p/name)==h
    print(stage,len(cd),'cases',len(emitted),'cards',len(vv)*3,'semantic verdicts')
runs=get(p/'admin/실행세션.json')
assert len(runs)==44 and len({r['id'] for r in runs})==44
assert all(r['model']=='gpt-6.2-astra' and r['effort']=='xhigh' and r['duration_ms']>0 for r in runs)
assert sum(bool(re.fullmatch(r'/root/(read|hold)\d+',r['path'])) for r in runs)==37
docs=[*p.glob('*.md'),*(p/'results').rglob('*.md'),*(p/'history').glob('*.md'),p/'admin/검사결과.md']
for doc in docs:
    for match in re.finditer(r'\[[^\]\n]*\]\((<[^>\n]+>|[^)\n]+)\)',doc.read_text('utf-8-sig')):
        name=match.group(1).strip('<>')
        if name.startswith(('http:','https:','#')):continue
        assert (doc.parent/name.split('#')[0]).exists(),(doc,name)
        links+=1
assert n==114
print('44 independent worker sessions verified; 37 readers; local links verified',links)
