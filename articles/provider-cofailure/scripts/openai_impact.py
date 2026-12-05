#!/usr/bin/env python3
"""#976 OpenAI-clock arm: how many OpenAI incident pages state an impact start in their write-up text, and how far is the
start the co-failure test already uses (hist/openai_starts.json: min start_at/published_at, backdated) from that stated time?
Reads only the saved pages in hist/openai_pages (fetched 02.12). PDT/PST converted by the month (DST ended 1 Nov 2026)."""
import re, glob, json, datetime as dt, collections
st = {o['id']: o for o in json.load(open('hist/openai_starts.json'))}
R = re.compile(r'(?i)On (\w+\.? \d{1,2}),?\s*(\d{4})?,?\s*(?:a configuration update that began at|beginning at|between|from|at)? ?(?:approximately )?'
               r'(\d{1,2}):(\d{2})\s*(a\.?m\.?|p\.?m\.?)?[^\\"]{0,40}?(PDT|PST|UTC)')
rows, months, cover = [], collections.Counter(), collections.Counter()
for f in sorted(glob.glob('hist/openai_pages/*.html')):
    iid = f.split('/')[-1][:-5]; o = st.get(iid, {}); s0 = o.get('start')
    if not s0: continue
    S = dt.datetime.fromisoformat(s0.replace('Z', '+00:00')); months[S.strftime('%Y-%m')] += 1
    m = R.search(open(f, errors='replace').read())
    if not m: continue
    h, mi, ap, tz = int(m[3]), int(m[4]), (m[5] or '').lower().replace('.', ''), m[6].upper()
    if ap == 'pm' and h < 12: h += 12
    if ap == 'am' and h == 12: h = 0
    if not ap and m.group(0).lower().find('p.m.') > 0: h += 12 if h < 12 else 0   # 'between 11:39 a.m. and 12:28 p.m.' keeps a.m.
    off = {'PDT': 7, 'PST': 8, 'UTC': 0}[tz]
    loc = S - dt.timedelta(hours=off)   # the local date of the posted start
    imp = dt.datetime(loc.year, loc.month, loc.day, h, mi, tzinfo=dt.timezone.utc) + dt.timedelta(hours=off)
    if imp - S > dt.timedelta(hours=12): imp -= dt.timedelta(days=1)
    cover[S.strftime('%Y-%m')] += 1
    rows.append(dict(id=iid, posted_start=s0, stated_impact=imp.strftime('%Y-%m-%dT%H:%MZ'), lag_min=round((S - imp).total_seconds() / 60)))
for r in rows: print(r)
L = sorted(r['lag_min'] for r in rows)
res = dict(pages_with_start=dict(months), with_stated_impact=dict(cover), lags_min=L,
           median_lag_min=(L[len(L)//2] + L[(len(L)-1)//2]) / 2 if L else None, over_60=sum(x > 60 for x in L))
print(json.dumps(res)); json.dump(dict(res, rows=rows), open('openai_impact_result.json', 'w'), indent=1)
