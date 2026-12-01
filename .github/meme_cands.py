"""Search Wikimedia Commons for free-licence meme pictures. Drops files whose categories mention people or adult content. Saves 330 px thumbs and cands.json."""
import json, os, re, time, urllib.parse, urllib.request
UA = 'HeronWordQuest/1.0 (https://budareezy07.github.io/heron-word-quest/; school reading app)'
OUT = 'meme_cands'; os.makedirs(OUT + '/t', exist_ok=True)
QUERIES = [l.strip() for l in open('.github/meme_queries.txt', encoding='utf-8') if l.strip() and not l.startswith('#')]
SKIP = set(l.strip() for l in open('.github/meme_skip.txt', encoding='utf-8') if l.strip())
OKLIC = re.compile(r'^(CC0|Public domain|PD|CC BY(-SA)? [0-9.]+( [a-z]{2})?)$', re.I)
ADULT = re.compile(r'nud|naked|erot|sex|porn|penis|vagin|breast|genital|lingerie|bikini|underwear|topless|nsfw|swimwear|buttock|bdsm|fetish|kiss|weapon|gun|rifle|blood|dead|corpse|carcass|slaughter|hunting|alcohol|beer|wine|cigar|smok|drug|cannabis|tattoo', re.I)
PEOPLE = re.compile(r'\bpeople\b|\bmen\b|\bwomen\b|\bman\b|\bwoman\b|\bgirls?\b|\bboys?\b|child|portrait|person|human|selfie|crowd|student|\bkids?\b|teen|actor|actress|politic|player|footballer|cricketer|athlete|face|hands|\bfamil|tourist|wedding|celebrit|musician|singer|worker|chef|cook\b|police|soldier|military', re.I)
NEG = ' -nude -naked -erotic -topless -bikini -woman -women -man -men -girl -boy -people -person -portrait -child -children filetype:bitmap'
def api(params):
    url = 'https://commons.wikimedia.org/w/api.php?' + urllib.parse.urlencode(params)
    for a in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=60) as r: return json.load(r)
        except Exception as e: print('retry', e, flush=True); time.sleep(5 * (a + 1))
    return {}
def strip(h): return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', h or '')).strip()
cands, seen = [], set(SKIP)
for qi, q in enumerate(QUERIES):
    d = api({'action': 'query', 'format': 'json', 'generator': 'search', 'gsrnamespace': 6, 'gsrsearch': q + NEG, 'gsrlimit': 50,
             'prop': 'imageinfo|categories', 'clshow': '!hidden', 'cllimit': 'max', 'iiprop': 'url|size|extmetadata|mime', 'iiurlwidth': 330})
    pages = sorted((d.get('query') or {}).get('pages', {}).values(), key=lambda p: p.get('index', 99))
    n = 0
    for p in pages:
        if n >= 6: break
        ii = (p.get('imageinfo') or [{}])[0]; em = ii.get('extmetadata') or {}
        lic = strip((em.get('LicenseShortName') or {}).get('value', ''))
        if not OKLIC.match(lic) or ii.get('mime') not in ('image/jpeg', 'image/png', 'image/webp'): continue
        if (ii.get('width') or 0) < 800 or (ii.get('height') or 0) < 500: continue
        t = p['title'][5:]
        cats = ' | '.join(c['title'][9:] for c in p.get('categories', []))
        desc = strip((em.get('ImageDescription') or {}).get('value', ''))[:300]
        blob = t + ' | ' + cats + ' | ' + desc
        if ADULT.search(blob) or PEOPLE.search(blob) or t in seen: continue
        seen.add(t); cid = f'r{qi:03d}_{n}'
        try:
            with urllib.request.urlopen(urllib.request.Request(ii['thumburl'], headers={'User-Agent': UA}), timeout=60) as r: open(f'{OUT}/t/{cid}.jpg', 'wb').write(r.read())
        except Exception as e: print('thumb fail', t, e); continue
        cands.append({'id': cid, 'q': q, 'file': t, 'lic': lic, 'artist': strip((em.get('Artist') or {}).get('value', '')), 'desc': desc[:200], 'w': ii.get('width'), 'h': ii.get('height')})
        n += 1; time.sleep(0.25)
    print(q, n, flush=True)
json.dump(cands, open(OUT + '/cands.json', 'w'), indent=1)
print('total', len(cands))
