#!/usr/bin/env python3
"""Stats for the Slack outage-history article from incidents.jsonl (parse.py output)."""
import json, os, statistics as st, datetime as dt
from collections import Counter, defaultdict
HERE = os.path.dirname(os.path.abspath(__file__))
R = [json.loads(l) for l in open(os.path.join(HERE, 'incidents.jsonl'))]
inc = [r for r in R if r['type'] in ('Incident', 'Outage')]
print('range', min(r['first'] for r in R), max(r['first'] for r in R))
print('all', len(R), 'incident+outage', len(inc))
by = defaultdict(Counter)
for r in R: by[r['first'][:4]][r['type']] += 1
for y in sorted(by): print(y, dict(by[y]))
print('\nmedian span h by year (incident+outage)')
for y in sorted(by):
    s = [r['span_h'] for r in inc if r['first'][:4] == y]
    print(y, len(s), round(st.median(s), 2), 'p90', round(sorted(s)[int(.9*len(s))-1], 1), 'share>=4h', round(sum(x >= 4 for x in s)/len(s), 2))
print('\noutages per year', sorted(Counter(r['first'][:4] for r in R if r['type']=='Outage').items()))
print('\nlongest outages (type Outage)')
for r in sorted([r for r in R if r['type']=='Outage'], key=lambda r: -r['span_h'])[:12]: print(r['first'], r['span_h'], r['title'][:80])
print('\nrecent outages 2020+')
for r in [r for r in R if r['type']=='Outage' and r['first']>='2020']: print(r['first'], r['span_h'], r['notes'], r['title'][:90])
wd = Counter(); hr = Counter()
for r in inc:
    t = dt.datetime.strptime(r['first'], '%Y-%m-%dT%H:%MZ')
    wd[t.strftime('%a')] += 1; hr[t.hour] += 1
print('\nweekday UTC', [(d, wd[d]) for d in 'Mon Tue Wed Thu Fri Sat Sun'.split()])
print('hour UTC', [hr[h] for h in range(24)])
mon = Counter(r['first'][5:7] for r in inc); print('month', sorted(mon.items()))
tw = Counter(w.lower() for r in inc for w in r['title'].replace(',', ' ').split())
print('\nshort spans <0.25h', sum(r['span_h'] < .25 for r in inc), 'single-note', sum(r['notes']==1 for r in inc))
print('top title words', [w for w in tw.most_common(60) if len(w[0])>4][:30])

# --- summaries: share of incidents with one, and lag from the last live note (end of live updates) to the summary
P = lambda s: dt.datetime.strptime(s, '%Y-%m-%dT%H:%MZ')
print('\nsummaries by year: n, with summary, within 24h of last live note, median lag h')
for y in sorted({r['first'][:4] for r in inc}):
    s = [r for r in inc if r['first'][:4] == y]; sm = [r for r in s if r['summary']]
    lag = sorted((P(r['summary']) - P(r['first'])).total_seconds() / 3600 - r['live_h'] for r in sm)
    print(y, len(s), len(sm), sum(l <= 24 for l in lag), round(st.median(lag), 1) if lag else '-')
feb = [r for r in inc if r['first'] >= '2026-02']
print('since 2026-02-01:', len(feb), 'incidents,', sum(bool(r['summary']) for r in feb), 'with summary')
last = max((r for r in inc if r['summary']), key=lambda r: r['summary']); print('last summary posted', last['summary'], last['title'])
print('\nlive duration median h by year: see live_h; 2025 vs 2026 jan-nov counts',
      sum(r['first'][:4]=='2025' and r['first'][5:7]<='11' for r in inc), sum(r['first'][:4]=='2026' for r in inc))
print('Outage label last', max(r['first'] for r in R if r['type']=='Outage'))
