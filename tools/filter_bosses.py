exec(open('img2.py',encoding='utf-8').read().split('def first')[0])
import concurrent.futures as cf
res=json.load(open('imgfix.json'))
def visible(u):
    b=ok(u)
    if not b: return False
    im=Image.open(io.BytesIO(b)).convert('RGBA'); box=im.split()[3].point(lambda a:255 if a>40 else 0).getbbox()
    return bool(box) and (box[2]-box[0])>12 and (box[3]-box[1])>12
url=lambda e: res.get(e['id']) or (d['api']+f"/mob/{e['mob']}/icon" if e.get('mob') else None)
uniq={e['id']:e for e in kept}
with cf.ThreadPoolExecutor(6) as ex:
    bad=[e for e,v in zip(uniq.values(),ex.map(lambda e:bool(url(e)) and visible(url(e)),uniq.values())) if not v]
print('blank',[e['name'] for e in bad])
for e in bad:
    base=re.sub(r'\s*[①-⑥]$|\s*\(.*\)$','',e['name'])
    words=[base]+([base.split()[-1]] if ' ' in base else [])
    cand=[i for w in words for i,n in sorted(kn.items()) if sq(w) in sq(n)]
    hit=None
    for i in list(dict.fromkeys(cand))[:40]:
        for u in (d['api']+f'/mob/{i}/render/stand', d['api']+f'/mob/{i}/icon', d['api']+f'/mob/{i}/render/fly'):
            if visible(u): hit=(u,kn[i]); break
        if hit: break
    if hit: res[e['id']]=hit[0]
    print(e['name'],'<-',hit[1] if hit else None)
json.dump(res,open('imgfix.json','w'),ensure_ascii=False)

# 일반 몬스터 빼고 저장
ids={e['id'] for e in kept}
p=r'C:/Users/park won uk/Desktop/AI/앱/몬컬/data/monsters.json'
for k in ('list','extra','elites'):
    d[k]=[e for e in d[k] if e['id'] in ids]
    for e in d[k]:
        if e['id'] in res: e['img']=res[e['id']]; e.pop('noicon',None)
        if e['id']=='mcorruptedempresscygnus': e['name']='타락한 여제 (시그너스)'
json.dump(d,open(p,'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
al=d['list']+d['extra']+d['elites']
done=json.load(open(p.replace('monsters.json','progress-export.json'),encoding='utf-8'))['done']
print('left',len(al),'list',len(d['list']),'extra',len(d['extra']),'elite',len(d['elites']))
print('no image',[e['name'] for e in al if not e.get('img') and (not e.get('mob') or e.get('noicon'))],'lost progress',[x for x in done if x not in {e['id'] for e in al}])
