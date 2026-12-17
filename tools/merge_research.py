import io, json, re, sys, urllib.request, concurrent.futures as cf
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8")
SITE = r'C:/Users/park won uk/Desktop/AI/앱/몬컬'
P = SITE + '/data/monsters.json'
d = json.load(open(P, encoding='utf-8'))
km = {m['id']: (m.get('name') or '').strip() for m in json.load(open('dl/kms.json'))}
out = {g: json.load(open(f'tips/{g}.out.json', encoding='utf-8')) for g in 'ABCD'}
sq = lambda x: re.sub(r'\s|★|\[|\]|<[^>]*>', '', x)
entries = lambda: d['list'] + d['extra'] + d['elites']
tips = {}
for o in out.values():
    tips.update(o.get('tips', {}))

# 트라코스 = 트라고스 오타
dup = [e for e in d['extra'] if e['id'] == 'r-트라고스']
for e in entries():
    if e['id'] == 'b24':
        e['name'] = '트라고스'
        for x in dup:
            for k in ('spot', 'gen', 'how', 'level', 'maps'):
                if x.get(k):
                    e.setdefault(k, x[k])
if dup:
    d['extra'].remove(dup[0])
    if 'r-트라고스' in tips:
        tips.setdefault('b24', tips.pop('r-트라고스'))

# 엘리트 사냥터
for e in d['elites']:
    m = tips.get(e['id'], {}).get('map')
    if m and not e.get('maps'):
        e['maps'] = [m]

have = {sq(e['name']) for e in entries()}
have |= {sq(re.sub(r'^.*?의 (?=\S)', '', e['name'])) for e in d['elites'] if False}
SKIP = re.compile('보물 ?상자|창세의 알|다시 피어난 평화')
REGION = {'스페셜': '스페셜 콘텐츠 보스', '확인 필요': '스페셜 콘텐츠 보스'}
added, skipped = [], []
for g in 'CBA':
    for x in out[g].get('missing', []):
        name = (x.get('name') or '').strip()
        if not name or sq(name) in have:
            continue
        if SKIP.search(name):
            skipped.append(name)
            continue
        have.add(sq(name))
        kind = 'elite' if x.get('kind') == 'elite' else 'boss'
        # 그란디스 지역의 수식어 붙은 몬스터는 엘리트
        if x.get('region') == '그란디스' and re.match('(회피|튼튼|석화|혼란|마법저항|멈추지|변신술사|검은 사슬|언데드|끈끈|포션)', name):
            kind = 'elite'
        e = {'id': 'n-' + sq(name), 'name': name, 'kind': kind}
        if kind == 'boss':
            e['region'] = REGION.get(x.get('region'), x.get('region') or '스페셜 콘텐츠 보스')
        d['elites' if kind == 'elite' else 'extra'].append(e)
        url = x.get('url') or ''
        if url.startswith('https://'):
            tips[e['id']] = {'tips': [x.get('how') or '컬렉션 등록 대상입니다.'], 'sources': [{'title': '확인한 글', 'url': url}]}
        added.append(e)


def visible(u):
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'collection-checklist'}), timeout=25) as r:
            b = r.read()
        im = Image.open(io.BytesIO(b)).convert('RGBA')
        box = im.split()[3].point(lambda a: 255 if a > 40 else 0).getbbox()
        return bool(box) and box[2] - box[0] > 12 and box[3] - box[1] > 12
    except Exception:
        return False


def find_image(e):
    s = sq(e['name'])
    ids = []
    for k in range(0, max(1, len(s) - 1)):
        ids = [i for i, n in sorted(km.items()) if sq(n) == s[k:]]
        if ids:
            break
    if not ids:
        ids = [i for i, n in sorted(km.items()) if s in sq(n)]
    if not ids:
        w = e['name'].split()[-1]
        if len(w) >= 2:
            ids = [i for i, n in sorted(km.items()) if w in n.split()]
    for i in ids[:25]:
        for u in (d['api'] + f'/mob/{i}/icon', d['api'] + f'/mob/{i}/render/stand'):
            if visible(u):
                return i, u, km[i]
    return None


with cf.ThreadPoolExecutor(5) as ex:
    for e, hit in zip(added, ex.map(find_image, added)):
        if hit:
            e['mob'], e['img'] = hit[0], hit[1]
        else:
            e['noicon'] = True
        print(f"  {e['kind']} {e['name']} <- {hit[2] if hit else '이미지 없음'}")

json.dump(d, open(P, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
ids = {e['id'] for e in entries()}
for v in tips.values():
    v.pop('map', None)
tips = {k: v for k, v in tips.items() if k in ids and v.get('tips')}
json.dump({'common': out['D'].get('common', []), 'tips': tips}, open(SITE + '/data/tips.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
done = json.load(open(SITE + '/data/progress-export.json', encoding='utf-8'))['done']
print('added', len(added), 'skipped', skipped)
print('total', len(ids), 'dup', len(entries()) - len(ids), 'elite', len(d['elites']), 'tips', len(tips), 'no image', sum(1 for e in entries() if e.get('noicon') and not e.get('img')), 'lost', [x for x in done if x not in ids])
