"""Collects the Fugitives roster from Raider.IO and writes data.js for index.html.
Standard library only. Run: python update.py"""
import json, os, sys, time, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blizzard
import site_data

REGION, REALM, GUILD = 'eu', 'kazzak', 'Fugitives'
HERE = os.path.dirname(os.path.abspath(__file__))
API = 'https://raider.io/api/v1/'
FIELDS = ','.join(['gear', 'raid_progression', 'mythic_plus_scores_by_season:current',
                   'mythic_plus_weekly_highest_level_runs',
                   'mythic_plus_previous_weekly_highest_level_runs', 'mythic_plus_recent_runs'])

def get(path, **q):
    url = API + path + '?' + urllib.parse.urlencode(q)
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'guild-roster/1.0'})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (400, 404): return None          # character no longer exists
            time.sleep(20 if e.code == 429 else 3 * (attempt + 1))
        except Exception:
            time.sleep(3 * (attempt + 1))
    return False                                          # temporary failure

def run(r):
    return {'d': r['dungeon'], 's': r['short_name'], 'l': r['mythic_level'],
            'u': r['num_keystone_upgrades'], 't': r['completed_at'], 'url': r['url']}

def slim(m, c):
    b = m['character']
    o = {'n': b['name'], 'realm': b['realm'], 'rank': m['rank'], 'cls': b['class'], 'race': b['race'],
         'spec': b['active_spec_name'], 'role': b['active_spec_role'], 'url': b['profile_url'],
         'seen': b['last_crawled_at']}
    if not c: return o
    g = c.get('gear') or {}
    o.update(spec=c.get('active_spec_name') or o['spec'], role=c.get('active_spec_role') or o['role'],
             img=c.get('thumbnail_url'), seen=c.get('last_crawled_at') or o['seen'],
             ilvl=g.get('item_level_equipped') or 0, gearAt=g.get('updated_at'))
    o['gear'] = {s: {'id': i['item_id'], 'n': i['name'], 'l': i['item_level'], 'q': i['item_quality'],
                     'i': i['icon'], 't': 1 if i.get('tier') else 0,
                     'g': [x['name'] for x in i.get('gems_detail') or []],
                     'e': [x['name'] for x in i.get('enchants_detail') or []] or (['Enchanted'] if i.get('enchants') else [])}
                 for s, i in (g.get('items') or {}).items() if i and s not in ('shirt', 'tabard')}
    sc = c.get('mythic_plus_scores_by_season') or []
    o['score'] = round(sc[0]['scores']['all']) if sc else 0
    o['week'] = [run(r) for r in c.get('mythic_plus_weekly_highest_level_runs') or []]
    o['prev'] = [run(r) for r in c.get('mythic_plus_previous_weekly_highest_level_runs') or []]
    o['recent'] = [run(r) for r in c.get('mythic_plus_recent_runs') or []]
    o['raid'] = {k: [v['total_bosses'], v['normal_bosses_killed'], v['heroic_bosses_killed'], v['mythic_bosses_killed']]
                 for k, v in (c.get('raid_progression') or {}).items()}
    return o

def main():
    guild = get('guilds/profile', region=REGION, realm=REALM, name=GUILD, fields='members,raid_progression,raid_rankings')
    if not guild or not guild.get('members'):
        sys.exit('Could not read the guild roster; keeping the previous data.')
    old, path = {}, os.path.join(HERE, 'data.js')
    if os.path.exists(path):
        t = open(path, encoding='utf-8').read()
        old = {(p['n'], p['realm']): p for p in json.loads(t[t.index('{'):t.rindex('}') + 1])['members']}
    try:
        site_data.collect(get, guild, HERE)
    except Exception as e:
        print(f'::warning::News and kills were not updated ({type(e).__name__}: {e})')
    failed = []
    def one(m):
        b = m['character']; t0 = time.time()
        c = get('characters/profile', region=REGION, realm=b['realm'], name=b['name'], fields=FIELDS)
        time.sleep(max(0, 1 - (time.time() - t0)))        # polite: about 3 requests a second
        if c is False:
            failed.append(b['name'])
            prev = old.get((b['name'], b['realm']))
            if prev: return {**prev, 'rank': m['rank']}
        return slim(m, c)
    with ThreadPoolExecutor(3) as pool:
        members = list(pool.map(one, guild['members']))
    if len(failed) > len(members) / 2:
        sys.exit('Raider.IO is not answering; keeping the previous data.')
    blizz = blizzard.enrich(members)
    data = {'blizz': blizz, 'at': datetime.now(timezone.utc).isoformat(timespec='seconds'), 'raids': guild['raid_progression'],
            'ranks': guild['raid_rankings'], 'members': members}
    with open(path + '.tmp', 'w', encoding='utf-8') as f:
        f.write('window.ROSTER=' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';\n')
    os.replace(path + '.tmp', path)
    print(len(members), 'characters,', len(failed), 'failed', failed[:10], os.path.getsize(path) // 1024, 'KB')

if __name__ == '__main__':
    main()
