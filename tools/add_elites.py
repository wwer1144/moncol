import json, re, sys, urllib.request
from bs4 import BeautifulSoup

sys.stdout.reconfigure(encoding="utf-8")
P = r'C:/Users/park won uk/Desktop/AI/앱/몬컬/data/monsters.json'
d = json.load(open(P, encoding='utf-8'))
km = {m['id']: (m.get('name') or '').strip() for m in json.load(open('dl/kms.json'))}
sq = lambda x: re.sub(r'\s|★|<[^>]*>', '', x)
allk = {}
for i, n in sorted(km.items()):
    if n:
        allk.setdefault(sq(n), i)


def candidates(name):
    s = sq(name)
    for k in range(0, len(s) - 2):
        if s[k:] in allk:
            return [i for i, n in sorted(km.items()) if sq(n) == s[k:]]
    return []


def ok(u):
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'collection-checklist'}), timeout=25) as r:
            b = r.read()
            return len(b) > 200 and b[:4] in (b'\x89PNG', b'GIF8')
    except Exception:
        return False


soup = BeautifulSoup(open('ref/elite.html', encoding='utf-8').read(), 'html.parser')
have = {sq(e['name']) for e in d['elites']}
added = []
for im in soup.select('.elite-card img'):
    name = im['alt'].strip()
    if sq(name) in have:
        continue
    have.add(sq(name))
    e = {'id': 'r-e-' + sq(name), 'name': name, 'kind': 'elite'}
    for i in candidates(name)[:6]:
        u = d['api'] + f'/mob/{i}/icon'
        if ok(u):
            e['mob'] = i
            break
    if 'mob' not in e:
        e['img'] = 'https://presentkey.github.io' + im['src']
    d['elites'].append(e)
    added.append((name, km.get(e.get('mob'), 'ref image')))
json.dump(d, open(P, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(len(soup.select('.elite-card img')), 'on page, added', len(added))
for a in added:
    print(' ', a)
