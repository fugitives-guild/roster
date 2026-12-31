"""Collects what the Home, Raids and News pages need (guild.js): first kills, Blizzard news, weekly affixes.
Kills never change, so ones already published are reused."""
import json, os, re, time
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from datetime import datetime, timezone
import urllib.request

EXPANSIONS = (11, 12, 13)  # later ones are picked up once Raider.IO adds them
NEWS = 'https://worldofwarcraft.blizzard.com/en-gb'
OTHER_GAMES = re.compile(r'forever|classic|season of discovery|hardcore|\bbcca?\b|sunwell|anniversary|pandaria', re.I)
SALES = {'On Sale', 'Shop Now'}

def web(url, as_json=False):
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'guild-roster/1.0'}), timeout=30) as r:
                t = r.read().decode('utf-8', 'replace')
                return json.loads(t) if as_json else t
        except Exception:
            time.sleep(2 * (attempt + 1))
    return None

class Sections(HTMLParser):
    """Reads only the headings of a hotfix article: dates, and the areas changed on each date."""
    def __init__(self):
        super().__init__(); self.depth = 0; self.strong = 0; self.buf = ''; self.days = []
    def handle_starttag(self, tag, a):
        if tag == 'ul': self.depth += 1
        if tag in ('strong', 'h3', 'h4') and not self.strong: self.strong = 1; self.buf = ''; self.at = self.depth
    def handle_endtag(self, tag):
        if tag == 'ul': self.depth = max(0, self.depth - 1)
        if tag in ('strong', 'h3', 'h4') and self.strong:
            self.strong = 0; t = ' '.join(self.buf.split())
            if re.fullmatch(r'[A-Z][a-z]+ \d{1,2}, \d{4}', t): self.days.append([t, []])
            elif self.days and self.at <= 1 and t and len(t) < 40 and t not in self.days[-1][1]: self.days[-1][1].append(t)
    def handle_data(self, d):
        if self.strong: self.buf += d

def news(old):
    pages = [web('https://news.blizzard.com/en-gb/api/feed/world-of-warcraft?offset=%d' % o, True) or {} for o in (0, 15)]
    items = {n['id']: n for n in old.get('news') or [] if not OTHER_GAMES.search(n['t'])}
    for i in [i for f in pages for i in f.get('contentItems') or []]:
        p = i['properties']; title = p['title'].replace('®', '')
        if p.get('category') in SALES or (OTHER_GAMES.search(title)): continue
        img = (p.get('staticAsset') or {}).get('imageUrl') or ''
        items[p['newsId']] = {'id': p['newsId'], 't': title, 'd': p['lastUpdated'], 's': ' '.join((p.get('summary') or '').split())[:140],
                              'img': 'https:' + img if img.startswith('//') else img, 'url': p['newsUrl'],
                              'k': 'fix' if title.lower().startswith('hotfixes') else 'news'}
    out = sorted(items.values(), key=lambda n: n['d'], reverse=True)[:18]
    fix = next((n for n in out if n['k'] == 'fix'), None)
    if fix:
        page = web(f"{NEWS}/news/{fix['id']}")
        if page:
            s = Sections(); s.feed(page)
            if s.days: fix['days'] = [d for d in s.days[:5] if d[1]]
    return out

def patch(old, items):
    note = next((n for n in items if 'update notes' in n['t'].lower()), None)
    listed = listed_patch(old)
    if note and int(note['id']) > (listed or {}).get('id', 0):
        return {'id': int(note['id']), 't': note['t'], 'url': note['url'], 'img': note['img']}
    return listed

def listed_patch(old):
    page = web(NEWS + '/content-update-notes') or ''
    found = {int(i): s for i, s in re.findall(r'/news/(\d+)/([a-z0-9-]*update-notes)', page)}
    if not found: return old.get('patch')
    pid = max(found)
    if (old.get('patch') or {}).get('id') == pid: return old['patch']
    art = web(f'{NEWS}/news/{pid}') or ''
    m = re.search(r'<h1[^>]*>(.*?)</h1>', art, re.S)
    title = re.sub('<[^>]+>', '', m[1]).strip() if m else found[pid].replace('-', ' ').capitalize()
    img = re.search(r'property="og:image" content="([^"]+)"', art)
    return {'id': pid, 't': title, 'url': f'{NEWS}/news/{pid}/{found[pid]}', 'img': img[1] if img and img[1].startswith('https') else ''}

def kills(get, raids, old, guild):
    done = {(k['r'], k['b'], k['d']): k for k in old.get('kills') or []}
    prog = guild['raid_progression']; todo = []
    for r in raids:
        p = prog.get(r['slug']) or {}
        for diff in ('mythic', 'heroic', 'normal'):
            have = sum(1 for k in done if k[0] == r['slug'] and k[2] == diff)
            if (p.get(diff + '_bosses_killed') or 0) > have:
                todo += [(r['slug'], e['slug'], diff) for e in r['encounters'] if (r['slug'], e['slug'], diff) not in done]
    def one(x):
        d = get('guilds/boss-kill', region='eu', realm='kazzak', guild='Fugitives', raid=x[0], boss=x[1], difficulty=x[2])
        time.sleep(.3)
        k = (d or {}).get('kill')
        if not k: return None
        return {'r': x[0], 'b': x[1], 'd': x[2], 't': k['defeatedAt'], 'ms': k['durationMs'], 'il': round(k['itemLevelEquippedAvg'] or 0),
                'who': [[c['character']['name'], c['character']['class']['name'], (c['character']['spec'] or {}).get('role', '')]
                        for c in d.get('roster') or [] if not re.search(r'-\d{5,}$', c['character']['name'])], 'n': len(d.get('roster') or [])}
    with ThreadPoolExecutor(3) as pool:
        for k in pool.map(one, todo):
            if k: done[(k['r'], k['b'], k['d'])] = k
    return list(done.values())

def collect(get, guild, here):
    path = os.path.join(here, 'guild.js'); old = {}
    if os.path.exists(path):
        t = open(path, encoding='utf-8').read(); old = json.loads(t[t.index('{'):t.rindex('}') + 1])
    found = []
    for x in EXPANSIONS:
        try:
            with urllib.request.urlopen(urllib.request.Request(f'https://raider.io/api/v1/raiding/static-data?expansion_id={x}', headers={'User-Agent': 'guild-roster/1.0'}), timeout=30) as r:
                found += json.load(r).get('raids') or []
        except Exception:
            break
    raids = [{'slug': r['slug'], 'name': r['name'], 'start': r['starts'].get('eu'), 'end': r['ends'].get('eu'),
              'encounters': [{'slug': e['slug'], 'name': e['name']} for e in r['encounters']]} for r in found] or old.get('raids') or []
    aff = get('mythic-plus/affixes', region='eu', locale='en')
    items = news(old)
    data = {'at': datetime.now(timezone.utc).isoformat(timespec='seconds'), 'raids': raids, 'ranks': {k: {d: v[d]['realm'] for d in v} for k, v in (guild.get('raid_rankings') or {}).items()}, 'kills': kills(get, raids, old, guild),
            'news': items, 'patch': patch(old, items),
            'affixes': [{'n': a['name'], 'd': a['description'], 'i': a['icon_url'], 'url': a['wowhead_url']} for a in (aff or {}).get('affix_details') or []] or old.get('affixes') or []}
    with open(path + '.tmp', 'w', encoding='utf-8') as f:
        f.write('window.GUILD=' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';\n')
    os.replace(path + '.tmp', path)
    print('Site data:', len(data['kills']), 'kills,', len(data['news']), 'news items,', len(data['affixes']), 'affixes', os.path.getsize(path) // 1024, 'KB')
