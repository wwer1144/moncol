exec(open('late.py', encoding='utf-8').read().split("want = {")[0])
import os

GMS = 'https://maplestory.io/api/GMS/270'
JMS = 'https://maplestory.io/api/JMS/444'
want = {
    '노말 불꽃늑대': 9101078, '골드 이터': 8881557, '오염된 자강': 9834635,
    '제이드 워로드': 9834549, '아주르 워로드': 9834552, '스칼렛 워로드': 9834555,
    '끈끈한 암흑의 사념': 8645471, '검은 사슬의 폭풍의 심판자': 8645462,
    '포션을 싫어하는 영원의 집행자': 8645463, '언데드 환영의 인도자': 8645465,
}
al = d['list'] + d['extra'] + d['elites']
shots = []
for e in al:
    i = want.get(e['name'])
    if not i:
        continue
    for u in (f'{GMS}/mob/{i}/icon', f'{GMS}/mob/{i}/render/stand', f'{JMS}/mob/{i}/icon', f'{JMS}/mob/{i}/render/stand',
              d['api'] + f'/mob/{i}/render/stand'):
        if visible(u):
            e['img'], e['mob'] = u, i
            e.pop('noicon', None)
            shots.append((e['name'], u))
            break

# 필드보스 분리: 젠 시간이 있거나 참고 사이트의 필드보스 표에 있는 것
ref = json.load(open('ref.json', encoding='utf-8'))
sq2 = lambda x: re.sub(r'\s|★|<[^>]*>|\(.*?\)', '', x)
fb = {sq2(n) for o in ref if o['page'] == 'fieldboss' for n in o['names']}
for e in d['list'] + d['extra']:
    if e.get('gen') or sq2(e['name']) in fb:
        e['field'] = True
json.dump(d, open(P, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('images', len(shots), [s[0] for s in shots])
print('still no image', [e['name'] for e in al if not e.get('img') and (e.get('noicon') or not e.get('mob'))])
print('field', sum(1 for e in al if e.get('field')))

font = ImageFont.truetype('C:/Windows/Fonts/malgun.ttf', 13)
sheet = Image.new('RGB', (5 * 190, ((len(shots) + 4) // 5) * 180 or 180), 'white')
dr = ImageDraw.Draw(sheet)
for k, (n, u) in enumerate(shots):
    b = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'collection-checklist'}), timeout=25).read()
    im = Image.open(io.BytesIO(b)).convert('RGBA')
    im.thumbnail((170, 145))
    x, y = (k % 5) * 190, (k // 5) * 180
    sheet.paste(im, (x + 8, y + 4), im)
    dr.text((x + 6, y + 158), n, fill='black', font=font)
sheet.save('last.png')

# 화면: 필드보스 / 보스 / 엘리트
os.chdir(SITE)


def rd(p):
    return open(p, encoding='utf-8').read().replace('\r\n', '\n')


def wr(p, s):
    open(p, 'w', encoding='utf-8', newline='\r\n').write(s)


def rep(s, a, b):
    assert a in s, a
    return s.replace(a, b, 1)


s = rd('app.js')
s = rep(s, 'const kindOf = (m) => (m.kind === "elite" || m.kind === "custom" ? m.kind : "boss");',
        'const kindOf = (m) => (m.kind === "elite" || m.kind === "custom" ? m.kind : m.field ? "field" : "boss");')
i = s.index('  // 지역별 보스, 그다음')
j = s.index('  function tileHTML(m) {')
s = s[:i] + '''  // 필드보스 → 보스(각각 지역별) → 엘리트 → 직접 추가
  const RANK = { field: 0, boss: 1, elite: 2, custom: 3 };
  function sections(list) {
    const secs = new Map();
    for (const m of [...list].sort((a, b) => RANK[kindOf(a)] - RANK[kindOf(b)])) {
      const k = kindOf(m);
      const region = m.region === "보스" ? "원정대·주간" : m.region || "그 밖";
      const title = k === "elite" ? "엘리트 몬스터" : k === "custom" ? "직접 추가"
        : `${k === "field" ? "필드보스" : "보스"} · ${region}`;
      if (!secs.has(title)) secs.set(title, []);
      secs.get(title).push(m);
    }
    return secs;
  }

''' + s[j:]
wr('app.js', s)
h = rd('index.html')
h = rep(h, 'data-cat="boss">보스</button>', 'data-cat="field">필드보스</button>\n          <button type="button" class="chip" data-cat="boss">보스</button>')
wr('index.html', h)
print('screen patched')
