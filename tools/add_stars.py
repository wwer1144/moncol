# 별 등급: maplestorywiki.net/w/Monster_Collection (GMS) 기준. 스크래치패드 mc/ 에서 실행.
import json,re,collections
F=r'C:\Users\park won uk\Desktop\AI\앱\몬컬\data\monsters.json'
gms={m['id']:m['name'] for m in json.load(open('star/names_GMS.json',encoding='utf-8')) if m.get('name')}
kms={m['id']:m['name'] for m in json.load(open('star/names_KMS.json',encoding='utf-8')) if m.get('name')}
d=json.load(open(F,encoding='utf-8'))
wiki=[r for r in json.load(open('star/wiki.json',encoding='utf-8')) if r['star']]
nm=lambda x:re.sub(r'[^a-z0-9]','',re.sub(r'\[.*?\]','',x).lower())
ko=lambda x:re.sub(r'\s|★|\(.*?\)|<[^>]*>','',x)
W={}
for r in wiki: W.setdefault(nm(r['name']),set()).add(r['star'])
kk={}
for i,n in kms.items(): kk.setdefault(ko(n),[]).append(i)
# 위키 표기가 다른 것
ALIAS={'더스크':'Giant Monster Gloom','듄켈':'Guard Captain Darknell','진 힐라':'Verus Hilla','창조의 아이온':'Aeonian Rise','파괴의 얄다바오트':'Tanadian Ruin',
 '힐라':'Silver-Haired Hilla','타락한 여제 (시그너스)':'Cygnus','발드릭스':'Baldrix','마력을 흡수하는 발드릭스':'Magic-assimilating Baldrix','완전무장 발드릭스':'Godslayer Baldrix',
 '휘긴':'Chaos Hugin','아리엘':'Chaos Ariel',
 '허약의 혼란의 검은기사 모카딘':'Befuddling Fragile Black Knight','회피하는 마법저항의 미친 마법사 카리아인':'Evasive Magic-Resistant Mad Mage',
 '변신술사 검은 사슬의 돌격형 CQ57':'Master of Disguise Black Chains Rampant Cyborg','재생하는 튼튼한 인간사냥꾼 줄라이':'Healer Beefy Vicious Hunter',
 '봉인의 언데드 싸움꾼 플레드':'Seal Master Undead Bad Brawler'}
# 위키에 없는 것: 등급 규칙(보스 4, 레이드 보스 5, 그란디스 엘리트 보스 4)으로 넣은 추정값
GUESS={'우르스':5,'데들리 얄타':4,'메탈 골렘':4,'킹크랑':4,'픽시맘':4,'요괴 지네':4,'화이트예티와 페페킹':4}
how=collections.Counter(); est=[]; elite_fallback=[]
for k in ('list','extra','elites'):
    for m in d[k]:
        name=m['name']; m.pop('starEst',None)
        ids=([m['mob']] if m.get('mob') else [])+kk.get(ko(name),[])
        cands=([m['en']] if m.get('en') else [])+[gms[i] for i in ids if i in gms]
        star=None
        if k=='elites':
            bases=[nm(c) for c in cands if nm(c)]
            hit={r['star'] for r in wiki if r['star']>=3 and any(nm(r['name']).endswith(b) and nm(r['name'])!=b for b in bases)}
            hit=hit or {s for c in cands for s in W.get(nm(c),()) if s>=3}
            if hit: star=min(hit); how['wiki']+=1
            else: star=3; how['rule']+=1; elite_fallback.append(name)
        elif name.startswith('트러블메이커'): star=4; how['rule']+=1
        elif '(엘리트)' in name: star=4; how['rule']+=1
        else:
            for c in ([ALIAS[name]] if name in ALIAS else cands):
                if nm(c) in W: star=max(W[nm(c)]); how['wiki']+=1; break
            if star is None:
                if name in GUESS: star=GUESS[name]; m['starEst']=True; est.append(name); how['guess']+=1
        if star: m['star']=star
        else: how['none']+=1; print('NONE',k,name)
json.dump(d,open(F,'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
print(how); print('추정',est); print('엘리트 규칙값',len(elite_fallback),elite_fallback)
print(collections.Counter(m.get('star') for k in ('list','extra','elites') for m in d[k]))
