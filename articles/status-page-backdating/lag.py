# First-post lag on Statuspage: the real time of the first update (incident_updates[].created_at, not editable)
# minus the start the provider itself shows (earliest of incident created_at, started_at, any update display_at).
import json, glob, os, sys, statistics as st
from datetime import datetime
F = lambda s: datetime.fromisoformat(s.replace('Z', '+00:00'))
rows = []
for p in sorted(glob.glob(os.path.join(sys.argv[1] if len(sys.argv) > 1 else 'raw', '*.json'))):
    d = json.load(open(p)); src = d['page']['name']
    for i in d['incidents']:
        if i.get('scheduled_for') or i.get('impact') == 'maintenance': continue
        ups = i.get('incident_updates') or []
        if not ups: continue
        post = min(F(u['created_at']) for u in ups)
        first = min(ups, key=lambda u: u['created_at'])
        shown = [F(i['created_at'])] + ([F(i['started_at'])] if i.get('started_at') else []) + [F(u['display_at']) for u in ups if u.get('display_at')]
        claim = min(shown)
        res = F(i['resolved_at']) if i.get('resolved_at') else None
        rows.append(dict(src=src, impact=i['impact'], name=i['name'][:80], post=post.isoformat()[:16], claim=claim.isoformat()[:16],
                         lag=(post - claim).total_seconds() / 60, first_status=first['status'],
                         dur=(res - claim).total_seconds() / 60 if res else None))
json.dump(rows, open('lag_rows.json', 'w'), indent=0)
q = lambda xs, p: sorted(xs)[min(len(xs) - 1, int(p * len(xs)))]
L = [r['lag'] for r in rows]; n = len(L)
print('incidents', n, 'providers', len({r['src'] for r in rows}), 'posted', min(r['post'] for r in rows)[:10], '..', max(r['post'] for r in rows)[:10])
for t in (5, 15, 60, 240, 1440): k = sum(x > t for x in L); print(f'first post > {t:4} min after shown start: {k:4} ({100*k/n:.1f}%)')
neg = sum(x < -5 for x in L); print('first post >5 min BEFORE shown start:', neg)
bd = [x for x in L if x > 5]; print('among lag>5: median', round(st.median(bd)), 'p75', round(q(bd, .75)), 'p90', round(q(bd, .9)))
R = [r for r in rows if r['first_status'] in ('resolved', 'postmortem')]
print('first update already "resolved" (posted after the fact):', len(R), f'({100*len(R)/n:.1f}%); median lag of those', round(st.median([r['lag'] for r in R])), 'min')
print('\nby impact: n, lag>15 %, retro %')
for imp in ('none', 'minor', 'major', 'critical'):
    rs = [r for r in rows if r['impact'] == imp]
    if rs: print(f' {imp:8} {len(rs):4} {100*sum(r["lag"]>15 for r in rs)/len(rs):5.1f}% {100*sum(r["first_status"] in ("resolved","postmortem") for r in rs)/len(rs):5.1f}%')
print('\nby provider: n, lag>15, retro, median lag of lag>15, oldest post')
per = {}
for r in rows: per.setdefault(r['src'], []).append(r)
tab = []
for s, rs in per.items():
    b = [r['lag'] for r in rs if r['lag'] > 15]
    tab.append(dict(src=s, n=len(rs), late=len(b), retro=sum(r['first_status'] in ('resolved', 'postmortem') for r in rs),
                    med=round(st.median(b)) if b else None, since=min(r['post'] for r in rs)[:10]))
tab.sort(key=lambda t: -t['late'] / t['n'])
for t in tab: print(f"  {t['src'][:22]:22} {t['n']:3} {t['late']:3} {t['retro']:3} {t['med']} {t['since']}")
json.dump(tab, open('lag_providers.json', 'w'), indent=0)
print('\nlongest 8:'); [print('  ', r['src'], r['impact'], r['claim'], '->', r['post'], round(r['lag']), r['first_status'], r['name'][:50]) for r in sorted(rows, key=lambda r: -r['lag'])[:8]]
