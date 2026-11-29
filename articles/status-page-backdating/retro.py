# Retroactive incidents: first status update already says "resolved" (posted after the fact), and started_at before created_at.
import json, glob, os, sys, statistics as st
from datetime import datetime
F = lambda s: datetime.fromisoformat(s.replace('Z', '+00:00'))
tot = {}; retro = {}; ex = []; neg = []
for p in sorted(glob.glob(os.path.join(sys.argv[1] if len(sys.argv) > 1 else 'raw', '*.json'))):
    d = json.load(open(p)); src = d['page']['name']
    for i in d['incidents']:
        if i.get('scheduled_for') or i.get('impact') == 'maintenance': continue
        ups = sorted(i.get('incident_updates', []), key=lambda u: u['created_at'])
        if not ups: continue
        tot[src] = tot.get(src, 0) + 1
        if ups[0]['status'] in ('resolved', 'postmortem'):
            retro[src] = retro.get(src, 0) + 1
            ex.append((src, i['impact'], i['created_at'][:16], i.get('started_at', '')[:16], i['name'][:70]))
        if i.get('started_at') and (F(i['started_at']) - F(i['created_at'])).total_seconds() > 60:
            neg.append((src, round((F(i['started_at']) - F(i['created_at'])).total_seconds() / 60)))
n = sum(tot.values()); r = sum(retro.values())
print('incidents with updates', n, 'first update already resolved', r, f'({100*r/n:.1f}%)')
for s in sorted(tot, key=lambda s: -retro.get(s, 0) / tot[s]): print(' ', s[:22].ljust(22), tot[s], retro.get(s, 0))
print('examples:'); [print('  ', e) for e in ex[:15]]
from collections import Counter
print('started_at later than created_at by >1 min:', len(neg), Counter(s for s, _ in neg).most_common(), 'median', st.median([m for _, m in neg]) if neg else None)
json.dump(dict(total=tot, retro=retro, examples=ex), open('retro.json', 'w'), indent=0)
