import json,openpyxl,re,collections,sys,os,time,urllib.request,concurrent.futures as cf,statistics
sys.stdout.reconfigure(encoding="utf-8")
SITE=r"C:/Users/park won uk/Desktop/AI/앱/몬컬"
API="https://maplestory.io/api/KMS/389"
ws=openpyxl.load_workbook('dl/sheet.xlsx',read_only=True,data_only=True)['Monster Collection']
rows=[r for r in ws.iter_rows(values_only=True) if r[0]][1:]
g=json.load(open('dl/gms.json'))+json.load(open('dl/gms_old.json'))
km={m['id']:m for m in json.load(open('dl/kms.json'))}
kname={i:(m.get('name') or '').strip() for i,m in km.items()}
norm=lambda s:re.sub(r'[^a-z0-9]','',str(s).lower())
idx=collections.defaultdict(dict)
for m in g:
    if kname.get(m['id']): idx[norm(m.get('name'))][m['id']]=m
FIX={'Weirdo Horned Mushroom':'Weirdo Horny Mushroom','White Yeti and Pepe':'White Yeti and King Pepe','Forest Specter Shieldbearer':'Specter Shieldbearer'}
PRE=re.compile(r'^(Enhanced|Potent|Elite|Enraged|Advanced|Dark|Angry|Corrupted) ')
KPRE={'Enhanced':'강화','Potent':'강화','Elite':'엘리트','Enraged':'격노','Advanced':'상급','Dark':'어둠','Angry':'성난','Corrupted':'타락'}
def lookup(n):
    n=FIX.get(n,n)
    for q in (n, n.replace('Erdas','Erda')):
        if idx.get(norm(q)): return idx[norm(q)],None
    m=PRE.match(n)
    if m:
        base=n[m.end():]
        for q in (base, base.replace('Erdas','Erda')):
            if idx.get(norm(q)): return idx[norm(q)],KPRE[m.group(1)]
    return {},None
cache=json.load(open('dl/cache.json',encoding='utf-8')) if os.path.exists('dl/cache.json') else {}
def get(path):
    for t in range(2):
        try:
            with urllib.request.urlopen(urllib.request.Request(API+path,headers={'User-Agent':'collection-checklist'}),timeout=20) as r: return r.status,r.read()
        except urllib.error.HTTPError as ex: return ex.code,b''
        except Exception: time.sleep(1)
    return 0,b''
def mob(i):
    s,b=get(f'/mob/{i}'); d=json.loads(b) if s==200 else {}
    si,_=get(f'/mob/{i}/icon')
    return {'level':(d.get('meta') or {}).get('level'),'found':d.get('foundAt') or [],'icon':si==200,'ok':s==200}
cache.setdefault('mob',{});cache.setdefault('map',{})
def cached(i):
    d=cache['mob'].get(str(i))
    if d is None: d=cache['mob'][str(i)]=mob(i)
    return d
found=[lookup(r[0]) for r in rows]
want=sorted({i for c,_ in found if len(c)>1 for i in c if str(i) not in cache['mob']})
print('candidates',len(want),flush=True)
with cf.ThreadPoolExecutor(8) as ex:
    for i,d in zip(want,ex.map(mob,want)): cache['mob'][str(i)]=d
json.dump(cache,open('dl/cache.json','w',encoding='utf-8'),ensure_ascii=False)
anchor=collections.defaultdict(list)
for r,(c,v) in zip(rows,found):
    if len(c)==1 and not v: anchor[r[1]].append(next(iter(c)))
def pick(c,region):
    mid=statistics.median(anchor[region]) if anchor[region] else 0
    boss=region=='Boss'
    if len(c)==1: return next(iter(c))
    d={i:cached(i) for i in c}
    return min(c,key=lambda i:(not d[i]['icon'],not d[i]['found'],bool(c[i].get('isBoss'))!=boss,abs(i-mid)))
REG={'Victoria Island':'빅토리아 아일랜드','Edelstein':'에델슈타인','El Nath Mountains':'엘나스 산맥','Ludus Lake':'루더스 호수','Nihal Desert':'니할 사막','Mu Lung Garden':'무릉도원','Minar Forest':'미나르 숲','Temple of Time':'시간의 신전','Ellin Forest':'엘린 숲','Gate to the Future':'미래의 문','Dead Mine':'폐광','Yum Yum Island':'얌얌 아일랜드','Reverse City':'리버스 시티','Vanishing Journey':'소멸의 여로','Chu Chu Island':'츄츄 아일랜드','Lachelein':'레헬른','Arcana':'아르카나','Morass':'모라스','Esfera':'에스페라','Sellas':'셀라스','Grandis':'그란디스 1','Grandis 2':'그란디스 2','Boss':'보스'}
TYPE={'Common':'일반','Rare':'희귀','Fortituous':'행운','NA':''}
list_=[];count=collections.Counter()
for r,(c,v) in zip(rows,found):
    name,region,typ,group,star=r[:5]
    e={'en':name,'region':REG.get(region,region),'group':int(group) if isinstance(group,(int,float)) else None,'type':TYPE.get(typ,''),'star':int(star) if isinstance(star,(int,float)) else None}
    if c:
        i=pick(c,region); e['mob']=i; e['name']=kname[i]+(f' ({v})' if v else '')
        if v: e['variant']=True
    else: e['name']=name
    key=f"m{e.get('mob') or norm(name)}"+('v' if v else '')
    count[key]+=1
    e['id']=key if count[key]==1 else f"{key}-{count[key]}"
    list_.append(e)

old=json.load(open(SITE+'/data/monsters.original.json',encoding='utf-8'))
squash=lambda s:re.sub(r'\s|★|<[^>]*>','',s)
byk={}
for e in list_:
    if not e.get('variant'): byk.setdefault(squash(e['name']),e)
allk={}
for i,n in sorted(kname.items()):
    if n: allk.setdefault(squash(n),i)
def suffix(n):
    s=squash(n)
    if s in allk: return allk[s]
    for k in range(1,len(s)-1):
        if s[k:] in allk: return allk[s[k:]]
extra=[];merged=0
for b in old['bosses']:
    note=b.get('note') or ''; tag=b.get('tag') or ''
    hit=byk.get(squash(b['name']))
    if hit and not hit['id'].startswith('b'):
        hit['id']=b['id']; hit['tag']=tag; hit['note']=note; merged+=1; continue
    base=re.sub(r'\s*[①②③④⑤⑥]$','',b['name'])
    extra.append({'id':b['id'],'name':b['name'],'region':b.get('region'),'tag':tag,'note':note,'mob':suffix(base),'kind':'boss'})
elites=[{'id':x['id'],'name':x['name'],'maps':[x['map']],'mob':suffix(x['name']),'kind':'elite'} for x in old['elites']]


PAGE={'victoria-island':'빅토리아 아일랜드','victoria-isles':'빅토리아 인근 섬','elnath':'엘나스 산맥','ludus-lake':'루더스 호수','aqua-road':'아쿠아로드','nihal-desert':'니할 사막','mu-lung':'무릉도원','minar-forest':'미나르 숲','temple-of-time':'시간의 신전','edlstein':'에델슈타인','arcane-river':'아케인 리버','grandis':'그란디스','friends':'프렌즈 월드','fieldboss':'필드 보스','crosshunter':'크로스 헌터','job':'직업 전용'}
ref=json.load(open('ref.json',encoding='utf-8'))
ref.sort(key=lambda o:(o['page'] in ('fieldboss','crosshunter','job'),o['page']))
have=collections.defaultdict(list)
for e in list_+extra+elites: have[squash(e['name'])].append(e)
added=0
for o in ref:
    for n in o['names']:
        q=squash(n)
        if q not in have:
            e={'id':'r-'+q,'name':n.strip(),'region':PAGE[o['page']],'kind':'boss','mob':suffix(n)}
            extra.append(e); have[q].append(e); added+=1
        for e in have[q]:
            if o['loc'] and not e.get('spot'): e['spot']=o['loc'][:4]
            if o['time'].isdigit() and not e.get('gen'): e['gen']=int(o['time'])
            how=[re.sub(r'\s+',' ',x).strip() for x in o['extra'] if x.strip()]
            if how and not e.get('how'): e['how']=how[:3]
print('ref added',added,'max gen',max((o for o in [int(x['time']) for x in ref if x['time'].isdigit()]),default=0),flush=True)
ids=sorted({e['mob'] for e in list_+extra+elites if e.get('mob')})
need=[i for i in ids if str(i) not in cache['mob']]
print('mobs to fetch',len(need),flush=True)
with cf.ThreadPoolExecutor(6) as ex:
    for i,d in zip(need,ex.map(mob,need)): cache['mob'][str(i)]=d
def pickmaps(found):
    out=[]
    # 100000 미만은 옛 메이플 아일랜드·이벤트 맵인 경우가 많아 뒤로
    for m in sorted(dict.fromkeys(found),key=lambda m:(m<100000000 or m>=900000000, 180000000<=m<200000000, m)):
        out.append(m)
    return out[:12]
maps=sorted({m for i in ids for m in pickmaps(cache['mob'][str(i)]['found'])} - {int(k) for k in cache['map']})
def mapname(m):
    s,b=get(f'/map/{m}/name'); return json.loads(b) if s==200 else {}
with cf.ThreadPoolExecutor(6) as ex:
    for m,d in zip(maps,ex.map(mapname,maps)): cache['map'][str(m)]=d
json.dump(cache,open('dl/cache.json','w',encoding='utf-8'),ensure_ascii=False)
for e in list_+extra+elites:
    i=e.get('mob')
    if not i: continue
    c=cache['mob'][str(i)]
    if c['level']: e['level']=c['level']
    if not c['icon']: e['noicon']=True
    if e.get('kind')=='elite': continue
    names=[]
    for m in pickmaps(c['found']):
        n=cache['map'].get(str(m)) or {}
        if n.get('name') and squash(n['name']) not in map(squash,names): names.append(n['name'])
    if names and not e.get('variant'): e['maps']=names[:3]
out={'version':2,'api':API,'list':list_,'extra':extra,'elites':elites}
json.dump(out,open(SITE+'/data/monsters.json','w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
al=list_+extra+elites
ids_=[e['id'] for e in al]
done=json.load(open(SITE+'/data/progress-export.json',encoding='utf-8'))['done']
print('total',len(al),'list',len(list_),'extra',len(extra),'elite',len(elites),'merged',merged)
print('dup ids',[k for k,v in collections.Counter(ids_).items() if v>1],'lost progress',[d for d in done if d not in ids_])
print('no mob',len([e for e in al if not e.get('mob')]),'no icon',len([e for e in al if e.get('noicon') or not e.get('mob')]),'with maps',len([e for e in al if e.get('maps')]))
print([e['name'] for e in al if not e.get('mob')])
print('elite sample',[(e['name'],kname.get(e['mob'])) for e in elites if e.get('mob')][:12])
print('sample',json.dumps([list_[0],list_[3],list_[40],extra[0]],ensure_ascii=False))
