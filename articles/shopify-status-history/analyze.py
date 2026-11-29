# Shopify status page: incidents per year by impact (maintenance excluded), and incidents in Black Friday-Cyber Monday weeks.
import json, glob, re, collections as C, datetime as dt
MON = {m: i + 1 for i, m in enumerate('Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split())}
seen, rows = set(), []
for n in range(1, 80):
    try: d = json.load(open(f'raw/page-{n}.json'))
    except FileNotFoundError: break
    for m in d.get('months', []):
        for i in m['incidents']:
            if i['code'] in seen: continue
            seen.add(i['code'])
            ts = re.sub(r'<[^>]+>', '', i['timestamp']).strip()
            mo, day = ts.split()[0], int(re.match(r'\w{3} (\d+)', ts).group(1))
            y = m['year'] - (1 if MON[mo] > MON[m['name'][:3]] + 1 else 0)
            rows.append(dict(y=y, date=dt.date(y, MON[mo], day).isoformat(), imp=i['impact'], name=i['name']))
json.dump(rows, open('rows.json', 'w'), indent=0)
by = C.defaultdict(C.Counter)
for r in rows: by[r['y']][r['imp']] += 1
print('year  total(no maint)  critical major minor none | maintenance')
for y in sorted(by):
    c = by[y]; t = sum(v for k, v in c.items() if k != 'maintenance')
    print(y, f'{t:5}', f"{c['critical']:5} {c['major']:5} {c['minor']:5} {c['none']:5} | {c['maintenance']}")
# Thanksgiving = 4th Thursday of November; BFCM = Black Friday .. Cyber Monday
def bf(y):
    d = dt.date(y, 11, 1); th = d + dt.timedelta(days=(3 - d.weekday()) % 7 + 21); return th + dt.timedelta(1)
print('\nBlack Friday-Cyber Monday incidents (maintenance excluded):')
for y in sorted(by):
    a = bf(y); b = a + dt.timedelta(3)
    hits = [r for r in rows if r['imp'] != 'maintenance' and a.isoformat() <= r['date'] <= b.isoformat()]
    print(y, a, '..', b, len(hits), [(h['date'], h['imp'], h['name'][:60]) for h in hits])
last = [r for r in rows if r['imp'] != 'maintenance' and r['y'] >= 2020]
print('\nall non-maintenance since 2020:', len(last)); [print(' ', r['date'], r['imp'], r['name'][:80]) for r in sorted(last, key=lambda r: r['date'])]
