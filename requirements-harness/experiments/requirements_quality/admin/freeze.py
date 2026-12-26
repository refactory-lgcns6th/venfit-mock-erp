from pathlib import Path
import hashlib, json, random, re, sys, datetime
base=Path(__file__).resolve().parents[1]
stage=sys.argv[1]
arms=sys.argv[2:]
def get(p):return json.loads(p.read_text('utf-8-sig'))
def save(p,a):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('x',encoding='utf-8') as f: json.dump(a,f,ensure_ascii=False,indent=2)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def mask(t):
    # Business standards such as OIDC, and protocol numbers such as HTTP 429, are semantic.
    return re.sub(r'\b(?:COM|QTE|RFQ|ERP|PR|DB|UI|NFR|NF|OPEN|DEC|QA|TMP|OPS|DAT|BRF|SUP|OD)-[A-Z]?\d+(?:[·~～–-]\d+)*\b', lambda m: '참조 '+hashlib.sha256(m.group().encode()).hexdigest()[:6], t)
casefile=base/'inputs'/stage/'cases.json'
cases=get(casefile)
control={r['id']:[{'title':r['title'],'body':r['body'],'condition':r['condition']}] for r in cases}
items={'기준':control}
freeze={str(casefile.relative_to(base)):sha(casefile)}
for f in (base/'inputs/common').iterdir():freeze[str(f.relative_to(base))]=sha(f)
for arm in arms:
    f=base/'write'/stage/arm/'items.json'
    items[arm]=get(f)
    for p in (f,f.with_name('trace.md'),base/'protocol'/f'{arm}.md'):
        freeze[str(p.relative_to(base))]=sha(p)
    assert set(items[arm])==set(control)
    assert all(all(isinstance(x,dict) and x.get('title','').strip() and x.get('body','').strip() for x in v) and v for v in items[arm].values())
froot=base/'admin'/stage
save(froot/'freeze.json',{'time':datetime.datetime.now(datetime.timezone.utc).isoformat(),'sha256':freeze})
rng=random.Random(819623 if stage=='main' else 670819)
decks=[]
lookup={}
bycase={}
used=set()
def code():
    while True:
        k=f'{rng.randrange(16**6):06X}'
        if k not in used:used.add(k);return k
for key in control:
    cards=[]
    for arm,groups in items.items():
        for i,r in enumerate(groups[key],1):
            k=code()
            body=r['body']
            if r.get('condition'):body+='\n'+r['condition']
            cards.append({'key':k,'title':mask(r['title']),'text':mask(body)})
            lookup[k]={'arm':arm,'case':key,'number':i}
    rng.shuffle(cards);bycase[key]=cards
# Each fresh session reads at most one card from any source case, including its siblings and alternatives.
n=max(map(len,bycase.values()))
decks=[[] for _ in range(n)]
for key, cards in sorted(bycase.items(),key=lambda p:-len(p[1])):
    pick=list(range(n));rng.shuffle(pick);pick.sort(key=lambda i:len(decks[i]))
    for i,c in zip(pick,cards):decks[i].append(c)
rng.shuffle(decks)
for i,deck in enumerate(decks,1):
    rng.shuffle(deck)
    assert len(set(lookup[c['key']]['case'] for c in deck))==len(deck)
    save(base/'blind'/stage/f'{i:02}.json',deck)
save(froot/'key.json',lookup)
names=sorted(arms);rng.shuffle(names);aliases={arm:code()[:4] for arm in names}
bundle={}
for k in control:
    order=list(aliases);rng.shuffle(order)
    bundle[k]={aliases[a]:items[a][k] for a in order}
save(base/'semantic'/stage/'versions.json',bundle)
save(froot/'version_key.json',aliases)
print('cases',len(cases),'cards',len(lookup),'isolated decks',n,'sizes',[len(d) for d in decks],'arms',[(a,sum(map(len,it.values()))) for a,it in items.items()])
