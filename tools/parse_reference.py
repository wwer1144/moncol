import json,glob,os,re,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
from bs4 import BeautifulSoup
out=[];other=collections.Counter()
for f in sorted(glob.glob('ref/*.html')):
    page=os.path.basename(f)[:-5]
    s=BeautifulSoup(open(f,encoding='utf-8').read(),'html.parser')
    for w in s.select('.content-wrapper'):
        names=[n.get_text(strip=True) for n in w.select('.monster-card-name')]
        if not names: continue
        loc=[x.get_text(' ',strip=True) for x in w.select('.main-location, .sub-location')]
        t=w.select_one('.alarm-info .time')
        reg=w.select_one('.register')
        extra=[]
        if reg:
            for el in reg.select(':scope > *'):
                c=' '.join(el.get('class',[]))
                if 'location-info' not in c and 'alarm-info' not in c: extra.append(el.get_text(' ',strip=True))
        art=w.find_parent('article'); h=art.select_one('.title') if art else None
        out.append({'page':page,'area':h.get_text(strip=True) if h else '','names':names,'loc':loc,'time':t.get_text(strip=True) if t else '','extra':extra})
json.dump(out,open('ref.json','w',encoding='utf-8'),ensure_ascii=False,indent=0)
print('groups',len(out),'names',sum(len(o['names']) for o in out),'with loc',sum(bool(o['loc']) for o in out),'with time',sum(bool(o['time']) for o in out))
sq=lambda x:re.sub(r'\s|★|<[^>]*>|\(.*?\)','',x)
d=json.load(open(r'C:/Users/park won uk/Desktop/AI/앱/몬컬/data/monsters.json',encoding='utf-8'))
have={sq(e['name']) for k in ('list','extra','elites') for e in d[k]}
miss=[(o['page'],n) for o in out for n in o['names'] if sq(n) not in have]
print('not in ours',len(miss), miss[:80])
for o in [x for x in out if x['extra']][:6]: print(o)
print(out[3]); print(collections.Counter(o['page'] for o in out))
