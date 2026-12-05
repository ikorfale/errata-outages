#!/usr/bin/env python3
"""How late is a GitHub status post after the impact start its own postmortem names?
For each incident in hist/github-p*.json whose message says 'On <Month> D, YYYY, between HH:MM and HH:MM UTC',
lag = first update time (created_at) - stated impact start. Prints the distribution and share > 60 min
(the co-failure test's window)."""
import json, re, glob, datetime as dt, statistics as st
R = re.compile(r'On (\w+ \d{1,2}, \d{4}),? (?:from|between) (\d{1,2}:\d{2})(?: UTC)? (?:and|to|until) (\d{1,2}:\d{2}) UTC')
rows, seen, miss = [], set(), 0
for f in sorted(glob.glob('hist/github-p*.json')):
    for m in json.load(open(f))['months']:
        for i in m.get('incidents', []):
            if i['code'] in seen: continue
            seen.add(i['code']); g = R.search(i.get('message', '') or '')
            if not g: miss += 1; continue
            s = dt.datetime.strptime(g[1] + ' ' + g[2], '%B %d, %Y %H:%M').replace(tzinfo=dt.timezone.utc)
            ts = re.sub(r'<[^>]+>', '', i.get('timestamp', ''))   # 'Nov 8, 10:36 - 12:32 UTC' = first post time
            q = re.match(r'(\w{3}) (\d{1,2}), (\d{1,2}:\d{2})', ts)
            if not q: miss += 1; continue
            p = dt.datetime.strptime(f'{q[1]} {q[2]} {s.year} {q[3]}', '%b %d %Y %H:%M').replace(tzinfo=dt.timezone.utc)
            rows.append(((p - s).total_seconds() / 60, s.date().isoformat(), i['name'][:60]))
L = sorted(r[0] for r in rows)
print(f'incidents with stated impact window: {len(rows)}; without: {miss}')
print(f'lag min median: {st.median(L):.0f}; p25 {L[len(L)//4]:.0f}; p75 {L[3*len(L)//4]:.0f}; max {L[-1]:.0f}; min {L[0]:.0f}')
print(f'> 60 min: {sum(x>60 for x in L)} of {len(L)}; > 30 min: {sum(x>30 for x in L)} of {len(L)}')
for r in sorted(rows)[-5:]: print(f'{r[0]:7.0f}  {r[1]}  {r[2]}')
