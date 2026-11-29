# Vercel status history (www.vercel-status.com/history.json pages 1-37, fetched 2026-11-29 ~05:10-05:20Z), Sep 2017 - Nov 2026.
# Question: how often does Vercel post an incident, and how much of it hits live sites (serving) vs builds, dashboard, data?
import json, re, glob, datetime as dt, collections as C, statistics as st
MON = {m: i + 1 for i, m in enumerate('Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split())}
def strip(s): return re.sub(r'<[^>]+>', '', s)
# order matters: first match wins. "serving" = what a visitor of a deployed site can feel.
AREAS = [('Builds/deploys', r'build|deploy|git(hub|lab)?\b|bitbucket|webhook|install|npm|cache.*build|preview|initializ|CLI'),
         ('Observability/logs', r'log|observab|analytics|speed insights|drain|monitor|metrics|trace|usage data|insights'),
         ('Dashboard/API/account', r'environment variable|usage|paused|community|unfreez|dashboard|api\b|rest api|login|sign|auth|account|billing|invoice|team|domain purchase|checkout|support|email|notification'),
         ('Domains/DNS/certs', r'dns|domain|certificate|ssl|tls|nameserver'),
         ('Storage/sandbox/AI', r'blob|kv\b|postgres|edge config|storage|sandbox|ai gateway|v0|vcr|container|queue|workflow|kms|connect|passport|marketplace|integration'),
         ('Serving (sites, functions, edge)', r'function|edge|serverless|cdn|load balancer|capacity|asset|html|reboot|upstream|request|traffic|5\d\d|error|latency|routing|middleware|cache|image|isr|static|availability|outage|unreachable|timeout|degrad|network|region|\(\w{3}\d\)')]
def area(n):
    for a, rx in AREAS:
        if re.search(rx, n, re.I): return a
    return 'Other'
R, NOEND = [], []
for f in sorted(glob.glob('raw/history-*.json'), key=lambda p: int(re.findall(r'\d+', p)[-1])):
    for m in json.load(open(f))['months']:
        for i in m['incidents']:
            ts = strip(i['timestamp'])
            g = re.match(r'(\w{3}) (\d+), (\d+):(\d+) - (?:(\w{3}) (\d+), )?(\d+):(\d+) (\w+)', ts)
            if i['impact'] == 'maintenance': continue
            if not g: NOEND.append(ts); continue
            mo, d, h, mi, mo2, d2, h2, mi2, tz = g.groups()
            s = dt.datetime(m['year'], MON[mo], int(d), int(h), int(mi))
            y2 = m['year'] + (1 if mo2 and MON[mo2] < MON[mo] else 0)
            e = dt.datetime(y2, MON[mo2 or mo], int(d2 or d), int(h2), int(mi2))
            if e < s and not mo2: e += dt.timedelta(days=1)
            R.append(dict(ym=f"{m['year']}-{MON[m['name'][:3]]:02d}", y=m['year'], name=i['name'], imp=i['impact'],
                          h=(e - s).total_seconds() / 3600, a=area(i['name']), tz=tz))
print('timezones:', C.Counter(r['tz'] for r in R))
print('entries without an end time (skipped):', len(NOEND))
print('incidents (no maintenance):', len(R), 'from', min(r['ym'] for r in R), 'to', max(r['ym'] for r in R), C.Counter(r['imp'] for r in R))
json.dump(R, open('rows.json', 'w'), indent=0)
months_in = lambda y: 11 if y == 2026 else 12   # Nov 2026 partial (to 29.11); 2019 from Aug
print('\nby year: n, per month, major+critical, median h, share>4h')
for y in sorted({r['y'] for r in R}):
    v = [r for r in R if r['y'] == y]; mons = len({r['ym'] for r in v}) if y == 2019 else months_in(y)
    big = sum(r['imp'] in ('major', 'critical') for r in v)
    print(f"  {y}: n={len(v):3}  /mo {len(v)/mons:4.1f}  major+crit {big:3} ({big/len(v):.0%})  median {st.median(r['h'] for r in v):.2f} h  >4h {sum(r['h']>4 for r in v)/len(v):.0%}")
L12 = [r for r in R if r['ym'] >= '2025-12']
print('\nlast 12 months 2025-12..2026-11:', len(L12), C.Counter(r['imp'] for r in L12))
for a, n in C.Counter(r['a'] for r in L12).most_common():
    v = [r for r in L12 if r['a'] == a]; h = sorted(r['h'] for r in v)
    print(f"   {a:34} n={n:3} ({n/len(L12):.0%})  major+crit {sum(r['imp'] in ('major','critical') for r in v):2}  median {st.median(h):.2f} h")
print('\nby area and period (share of incidents):')
P = lambda r: '2017-21' if r['y'] <= 2021 else ('2022-23' if r['y'] <= 2023 else ('2024-25' if r['y'] <= 2025 else '2026'))
for p in ['2017-21', '2022-23', '2024-25', '2026']:
    v = [r for r in R if P(r) == p]; c = C.Counter(r['a'] for r in v)
    print(f"  {p} n={len(v)}: " + ', '.join(f"{a.split(' ')[0]} {c[a]/len(v):.0%}" for a, _ in AREAS + [('Other', '')]))
print('\nOther names:', [r['name'][:60] for r in R if r['a'] == 'Other'][:25])
print('\ncritical incidents:'); [print('  ', r['ym'], f"{r['h']:.1f}h", r['name'][:90]) for r in R if r['imp'] == 'critical']
print('\nlongest serving incidents (major/critical):')
for r in sorted([r for r in R if r['a'].startswith('Serving') and r['imp'] in ('major', 'critical')], key=lambda r: -r['h'])[:8]:
    print('  ', r['ym'], r['imp'], f"{r['h']:.1f}h", r['name'][:90])
print('\nregion codes in names:', C.Counter(x for r in R for x in re.findall(r'\((\w{3}\d)\)', r['name'])).most_common(8))
print('serving major+crit per year:', dict(sorted(C.Counter(r['y'] for r in R if r['a'].startswith('Serving') and r['imp'] in ('major','critical')).items())))
print('2026 per month:', ' '.join(f"{k[5:]}:{n}" for k, n in sorted(C.Counter(r['ym'] for r in R if r['y'] == 2026).items())))
print('>24h:', [(r['ym'], round(r['h']), r['name'][:50]) for r in R if r['h'] > 24])
print('\nzero-duration entries (posted after the fact) by year:', {y: f"{sum(r['h']==0 for r in R if r['y']==y)}/{sum(1 for r in R if r['y']==y)}" for y in sorted({r['y'] for r in R})})
srv = [r for r in R if r['a'].startswith('Serving')]
print('serving incidents naming one region code, by period:', {p: f"{sum(bool(re.search(r'\b[a-z]{3}1\b', r['name'], re.I)) for r in srv if P(r)==p)}/{sum(1 for r in srv if P(r)==p)}" for p in ['2017-21','2022-23','2024-25','2026']})
print('serving incidents per month by year:', {y: round(sum(1 for r in srv if r['y']==y)/(11 if y==2026 else 12), 2) for y in range(2020, 2027)})
print('serving share by year:', {y: f"{sum(1 for r in srv if r['y']==y)/sum(1 for r in R if r['y']==y):.0%}" for y in range(2020, 2027)})
