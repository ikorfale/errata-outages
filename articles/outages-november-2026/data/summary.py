#!/usr/bin/env python3
"""Summarise M.json: per provider counts by impact, total and longest hours, top incidents. Prints a table to paste/verify."""
import json, sys, calendar, time
M = sys.argv[1]; d = json.load(open(f'{M}.json'))
ts = lambda s: calendar.timegm(time.strptime(s[:19], '%Y-%m-%dT%H:%M:%S')) if s else None
rows = []; big = []
for p, v in d['providers'].items():
    if 'error' in v: print('ERROR', p, v['error']); continue
    inc = v['incidents']; hrs = []
    for i in inc:
        a, b = ts(i['started_at'] or i['created_at']), ts(i['resolved_at'])
        h = (b - a) / 3600 if a and b else None; i['hours'] = h
        if h is not None: hrs.append(h)
        if i['impact'] in ('major', 'critical'): big.append((p, i))
    rows.append((p, len(inc), sum(i['impact'] == 'minor' for i in inc), sum(i['impact'] == 'major' for i in inc),
                 sum(i['impact'] == 'critical' for i in inc), round(sum(hrs), 1), round(max(hrs, default=0), 1), v['truncated']))
rows.sort(key=lambda r: -r[1])
print('provider | n | minor | major | critical | hours total | longest h | truncated')
for r in rows: print(' | '.join(map(str, r)))
print('total', sum(r[1] for r in rows), 'major', sum(r[3] for r in rows), 'critical', sum(r[4] for r in rows))
print('\nmajor/critical:')
for p, i in sorted(big, key=lambda x: x[1]['created_at']):
    print(i['created_at'][:16], p, i['impact'], f"{i['hours']:.1f}h" if i['hours'] else '?', i['name'][:90], i['shortlink'])
