# Discord status history (discordstatus.com/history.json pages 1-45, fetched 2026-11-30 ~04:45Z), Jul 2015 - Nov 2026.
# Question: how often does Discord post an incident, how long do they last, what breaks, and is it getting better or worse?
import json, re, glob, datetime as dt, collections as C, statistics as st
MON = {m: i + 1 for i, m in enumerate('Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split())}
def strip(s): return re.sub(r'<[^>]+>', '', s)
# first match wins; areas from incident titles
AREAS = [('Voice/video', r'voice|video|stream|go live|rtc|call|stage'),
         ('Payments/Nitro', r'payment|paypal|venmo|google pay|apple|nitro|billing|purchase|subscription|gift|store|shop|boost'),
         ('Login/accounts', r'log ?in|login|sign|auth|account|registration|verification|2fa|password|captcha'),
         ('Messages/media', r'message|attachment|upload|image|media|embed|unfurl|emoji|sticker|avatar|notification|push|search|react|dm\b|direct message|invite|webhook|cdn|file|gif'),
         ('API latency/errors', r'api|latency|error rate|errors|slow'),
         ('Servers/connectivity', r'connect|guild|server|outage|unavailable|offline|gateway|session|presence|member|datacenter|isp|packet|region|us[- ]|europe|asia|brazil|south america|cloudflare|google|degraded|load|app|client|down')]
def area(n):
    for a, rx in AREAS:
        if re.search(rx, n, re.I): return a
    return 'Other'
R, NOEND = [], []
for f in sorted(glob.glob('raw/history-*.json'), key=lambda p: int(re.findall(r'\d+', p)[-1])):
    for m in json.load(open(f))['months']:
        for i in m['incidents']:
            if i['impact'] == 'maintenance' or re.search(r'scheduled|maintenance', i['name'], re.I): continue
            ts = strip(i['timestamp'])
            g = re.match(r'(\w{3}) (\d+), (\d+):(\d+) - (?:(\w{3}) (\d+), )?(\d+):(\d+) (\w+)', ts)
            if not g: NOEND.append(ts); continue
            mo, d, h, mi, mo2, d2, h2, mi2, tz = g.groups()
            s = dt.datetime(m['year'], MON[mo], int(d), int(h), int(mi))
            y2 = m['year'] + (1 if mo2 and MON[mo2] < MON[mo] else 0)
            e = dt.datetime(y2, MON[mo2 or mo], int(d2 or d), int(h2), int(mi2))
            if e < s and not mo2: e += dt.timedelta(days=1)
            utc = s + dt.timedelta(hours=7 if tz == 'PDT' else 8)   # page shows Pacific time
            R.append(dict(ym=f"{m['year']}-{MON[m['name'][:3]]:02d}", y=m['year'], name=i['name'], imp=i['impact'],
                          h=(e - s).total_seconds() / 3600, a=area(i['name']), tz=tz, uh=utc.hour, wd=utc.weekday()))
print('timezones:', C.Counter(r['tz'] for r in R))
print('entries without an end time (skipped):', len(NOEND), NOEND[:3])
print('incidents (no maintenance):', len(R), 'from', min(r['ym'] for r in R), 'to', max(r['ym'] for r in R), C.Counter(r['imp'] for r in R))
json.dump(R, open('rows.json', 'w'), indent=0)
def mons(y):
    if y == 2026: return 11      # to 29-30 Nov
    if y == 2015: return len({r['ym'] for r in R if r['y'] == 2015})
    return 12
print('\nby year: n, per month, major+critical, impact none, median h, share>4h')
for y in sorted({r['y'] for r in R}):
    v = [r for r in R if r['y'] == y]; big = sum(r['imp'] in ('major', 'critical') for r in v)
    print(f"  {y}: n={len(v):3}  /mo {len(v)/mons(y):4.1f}  major+crit {big:3} ({big/len(v):.0%})  none {sum(r['imp']=='none' for r in v)/len(v):.0%}  median {st.median(r['h'] for r in v):.2f} h  >4h {sum(r['h']>4 for r in v)/len(v):.0%}")
L12 = [r for r in R if r['ym'] >= '2025-12']
print('\nlast 12 months 2025-12..2026-11:', len(L12), C.Counter(r['imp'] for r in L12))
for P, lo, hi in [('2016-2020', 2016, 2020), ('2021-2026', 2021, 2026), ('last 12 mo', 0, 0)]:
    v = L12 if P == 'last 12 mo' else [r for r in R if lo <= r['y'] <= hi]; c = C.Counter(r['a'] for r in v)
    print(f"  {P} n={len(v)}: " + ', '.join(f"{a} {c[a]/len(v):.0%}" for a, _ in AREAS + [('Other', '')]))
print('\nmedian hours by area (2021-2026):')
for a, _ in AREAS + [('Other', '')]:
    v = [r['h'] for r in R if r['y'] >= 2021 and r['a'] == a]
    if v: print(f"   {a:22} n={len(v):3} median {st.median(v):.2f} h  major+crit {sum(r['imp'] in ('major','critical') for r in R if r['y']>=2021 and r['a']==a)}")
print('\nOther names:', [r['name'][:50] for r in R if r['a'] == 'Other'][:30])
print('\ncritical incidents since 2021:'); [print('  ', r['ym'], f"{r['h']:.1f}h", r['name'][:80]) for r in R if r['imp'] == 'critical' and r['y'] >= 2021]
print('\n2026 per month:', ' '.join(f"{k[5:]}:{n}" for k, n in sorted(C.Counter(r['ym'] for r in R if r['y'] == 2026).items())))
print('2026 incidents major/critical:'); [print('  ', r['ym'], r['imp'], f"{r['h']:.1f}h", r['name'][:80]) for r in R if r['y'] == 2026 and r['imp'] in ('major','critical')]
print('>24h:', [(r['ym'], round(r['h']), r['name'][:50]) for r in R if r['h'] > 24])
v = [r for r in R if r['y'] >= 2021]
print('\nstart hour UTC 2021-2026 (n=%d):' % len(v), ' '.join(f"{h}:{n}" for h, n in sorted(C.Counter(r['uh'] for r in v).items())))
b = C.Counter('14-22 UTC' if 14 <= r['uh'] < 22 else 'other' for r in v); print('  share starting 14-22 UTC (8 of 24 h):', f"{b['14-22 UTC']/len(v):.0%}")
print('weekday UTC (Mon=0):', ' '.join(f"{d}:{n}" for d, n in sorted(C.Counter(r['wd'] for r in v).items())))
print('\n--- numbers used in the article text ---')
for y in (2025, 2026): print(y, 'impact', dict(C.Counter(r['imp'] for r in R if r['y'] == y)))
print('2026 major+crit by area:', dict(C.Counter(r['a'] for r in R if r['y'] == 2026 and r['imp'] in ('major', 'critical'))))
print('14-22 UTC since 2021:', sum(14 <= r['uh'] < 22 for r in v), 'of', len(v))
print('Tue-Fri:', sum(1 <= r['wd'] <= 4 for r in v), 'Sat+Sun:', sum(r['wd'] >= 5 for r in v))
print('critical since 2021:', sum(r['imp'] == 'critical' for r in v))
print('voice last 12 mo:', sum(r['a'] == 'Voice/video' for r in L12), 'of', len(L12))
raw = sum(len(m['incidents']) for f in glob.glob('raw/history-*.json') for m in json.load(open(f))['months'])
print('raw entries', raw, 'excluded as maintenance', raw - len(R))
