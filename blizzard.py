"""Adds fresher gear, empty sockets, weekly dungeons and boss kills from Blizzard's API.
Needs BLIZZARD_CLIENT_ID and BLIZZARD_CLIENT_SECRET in the environment; without them it does nothing."""
import base64, json, os, time, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

HOST = 'https://eu.api.blizzard.com'
SLOTS = {'HEAD': 'head', 'NECK': 'neck', 'SHOULDER': 'shoulder', 'BACK': 'back', 'CHEST': 'chest', 'WRIST': 'wrist',
         'HANDS': 'hands', 'WAIST': 'waist', 'LEGS': 'legs', 'FEET': 'feet', 'FINGER_1': 'finger1', 'FINGER_2': 'finger2',
         'TRINKET_1': 'trinket1', 'TRINKET_2': 'trinket2', 'MAIN_HAND': 'mainhand', 'OFF_HAND': 'offhand'}
QUALITY = {'POOR': 0, 'COMMON': 1, 'UNCOMMON': 2, 'RARE': 3, 'EPIC': 4, 'LEGENDARY': 5, 'ARTIFACT': 6, 'HEIRLOOM': 7}
RECENT_LOGIN = 60 * 86400
KEEP_KILLS = 14 * 86400

def iso(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat(timespec='seconds').replace('+00:00', '.000Z')

def login():
    cid, secret = os.environ.get('BLIZZARD_CLIENT_ID', '').strip(), os.environ.get('BLIZZARD_CLIENT_SECRET', '').strip()
    if not cid or not secret:
        print('Blizzard: no codes set, using Raider.IO only')
        return None
    req = urllib.request.Request('https://oauth.battle.net/token', data=b'grant_type=client_credentials', headers={
        'Authorization': 'Basic ' + base64.b64encode(f'{cid}:{secret}'.encode()).decode()})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)['access_token']
    except urllib.error.HTTPError as e:
        print(f'::warning::Blizzard refused the codes (error {e.code}); using Raider.IO only')
    except Exception as e:
        print(f'::warning::Blizzard sign-in failed ({type(e).__name__}); using Raider.IO only')

def fetch(token, path, ns='profile-eu'):
    url = f'{HOST}{path}?namespace={ns}&locale=en_GB'
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={'Authorization': 'Bearer ' + token})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (401, 403, 404): return None
        except Exception:
            pass
        time.sleep(2 * (attempt + 1))
    return None

def read_gear(eq, icons):
    out = {}
    for it in eq.get('equipped_items') or []:
        slot = SLOTS.get((it.get('slot') or {}).get('type'))
        if not slot: continue
        iid = it['item']['id']
        gems = [s for s in it.get('sockets') or []]
        kind = (it.get('inventory_type') or {}).get('type')
        out[slot] = {'id': iid, 'n': it.get('name') or '', 'l': (it.get('level') or {}).get('value') or 0,
                     'q': QUALITY.get((it.get('quality') or {}).get('type'), 4), 'i': icons.get(iid, ''),
                     't': 1 if it.get('set') else 0,
                     'g': [s.get('display_string') or s['item'].get('name') or 'Gem' for s in gems if s.get('item')],
                     'o': sum(1 for s in gems if not s.get('item')),
                     'e': [clean(e.get('display_string')) for e in it.get('enchantments') or []
                           if (e.get('enchantment_slot') or {}).get('type', 'PERMANENT') == 'PERMANENT']}
        if slot == 'offhand' and kind in ('SHIELD', 'HOLDABLE'): out[slot]['x'] = 1      # not a weapon
    return out

def clean(s):
    s = (s or 'Enchanted').split('|A:')[0].strip()
    return s[len('Enchanted: '):] if s.startswith('Enchanted: ') else s

def read_kills(enc, now):
    out = []
    for ex in enc.get('expansions') or []:
        for inst in ex.get('instances') or []:
            for mode in inst.get('modes') or []:
                for e in (mode.get('progress') or {}).get('encounters') or []:
                    t = e.get('last_kill_timestamp') or 0
                    if t / 1000 > now - KEEP_KILLS:
                        out.append({'r': inst['instance'].get('name', ''), 'b': e['encounter'].get('name', ''),
                                    'd': mode['difficulty']['type'], 't': iso(t)})
    seen, uniq = set(), []                                        # the newest expansion is listed twice
    for k in out:
        key = (k['r'], k['b'], k['d'])
        if key not in seen: seen.add(key); uniq.append(k)
    return uniq

def read_runs(mk):
    return [{'d': (r.get('dungeon') or {}).get('name', ''), 's': '', 'l': r['keystone_level'],
             'u': 1 if r.get('is_completed_within_time') else 0, 't': iso(r['completed_timestamp']), 'url': ''}
            for r in (mk.get('current_period') or {}).get('best_runs') or []]

def enrich(members, get=None):
    token = 'test' if get else login()
    if not token: return False
    get = get or (lambda path, ns='profile-eu': fetch(token, path, ns))
    icons = {g['id']: g['i'] for m in members for g in (m.get('gear') or {}).values() if g.get('i')}
    now = time.time()
    def one(m):
        slug = (m.get('url') or '').rstrip('/').split('/')[-2:-1]
        if not slug: return 0
        base = f"/profile/wow/character/{slug[0]}/{urllib.parse.quote(m['n'].lower())}"
        try:
            s = get(base)
            if not s: return 0
            m['login'] = iso(s['last_login_timestamp']) if s.get('last_login_timestamp') else None
            m['lvl'] = s.get('level')
            if now - (s.get('last_login_timestamp') or 0) / 1000 > RECENT_LOGIN: return 0
            eq, enc, mk = get(base + '/equipment'), get(base + '/encounters/raids'), get(base + '/mythic-keystone-profile')
            if eq:
                gear = read_gear(eq, icons)
                if gear:
                    m['gear'], m['ilvl'], m['gearAt'], m['bz'] = gear, s.get('equipped_item_level') or m.get('ilvl'), iso(now * 1000), 1
            if enc is not None: m['kills'] = read_kills(enc, now)
            if mk: m['blizzRuns'] = read_runs(mk)
            return 1
        except Exception as e:
            print(f"Blizzard: skipped {m['n']} ({type(e).__name__}: {e})")
            return 0
    with ThreadPoolExecutor(8) as pool:
        done = sum(pool.map(one, members))
    missing = {g['id'] for m in members for g in (m.get('gear') or {}).values() if not g.get('i')}
    def icon(i):
        a = ((get(f'/data/wow/media/item/{i}', 'static-eu') or {}).get('assets') or [{}])[0].get('value') or ''
        return i, a.rsplit('/', 1)[-1].rsplit('.', 1)[0]
    with ThreadPoolExecutor(8) as pool:
        found = dict(pool.map(icon, missing))
    for m in members:
        for g in (m.get('gear') or {}).values():
            if not g.get('i'): g['i'] = found.get(g['id'], '')
    print('Blizzard: updated', done, 'characters,', len(missing), 'icons looked up')
    return done > 0
