#!/usr/bin/env python3
"""Parse the impact window Slack states in its issue summaries (2019-2026) and compare it with the live posts.
Writes windows.jsonl: first post, last live post, stated start/end (UTC), and prints lags and coverage."""
import os, re, gzip, json, glob, datetime as dt, statistics as st
HERE = os.path.dirname(os.path.abspath(__file__))
MON = {m: i + 1 for i, m in enumerate('january february march april may june july august september october november december'.split())}
TZ = {'PST': -8, 'PDT': -7, 'UTC': 0, 'GMT': 0}
_D = r'(?P<{0}m>[A-Z][a-z]+)\.? (?P<{0}d>\d{{1,2}}),? (?P<{0}y>20\d\d)'
_T = r'(?P<{0}h>\d{{1,2}})(?:[:.](?P<{0}mi>\d\d))? ?(?P<{0}ap>[ap])\.? ?m\.?'
def mk(g, p, dp, day=None):
    mo = MON.get((g.get(dp + 'm') or '').lower()); d, y = g.get(dp + 'd'), g.get(dp + 'y')
    if mo and d and y: day = dt.date(int(y), mo, int(d))
    if day is None: return None, None
    h = int(g[p + 'h']) % 12 + (12 if g[p + 'ap'] == 'p' else 0); mi = int(g.get(p + 'mi') or 0)
    return dt.datetime(day.year, day.month, day.day, h, mi), day
TOK = re.compile(r'(?P<date>(?:January|February|March|April|May|June|July|August|September|October|November|December)\.? \d{1,2}(?:st|nd|rd|th)?(?:,? (?:20\d\d))?)'
                 r'|(?P<time>\b\d{1,2}(?:[:.]\d\d)? ?[AaPp]\.? ?[Mm]\b\.?)|(?P<tz>\b(?:P[SD]T|UTC|GMT)\b)')
def first_sentence(txt):
    txt = re.sub(r'^(Issue )?Summary:?\s*', '', txt, flags=re.I)
    m = re.search(r'(?<![ap]\.m)(?<![AP]M)\.\s+[A-Z]', txt)  # first sentence end that is not "a.m. X"
    return txt[:m.start() + 1] if m else txt[:300]
def window(txt, year):
    s = first_sentence(txt)
    if not re.search(r'\b(from|between|until|to|through)\b', s, re.I): return None
    toks = [(m.lastgroup, m.group(), m.start()) for m in TOK.finditer(s)]
    times = [t for t in toks if t[0] == 'time']; tzs = [t for t in toks if t[0] == 'tz']; dates = [t for t in toks if t[0] == 'date']
    if len(times) < 2 or not tzs or not dates: return None
    def day(dtok):
        mm = re.match(r'(\w+)\.? (\d{1,2})(?:st|nd|rd|th)?(?:,? (20\d\d))?', dtok[1])
        return dt.date(int(mm.group(3) or year), MON[mm.group(1).lower()], int(mm.group(2)))
    def at(t):  # date: nearest preceding date, else first date after; tz: first tz after the time, else last before
        pre = [d for d in dates if d[2] < t[2]]
        nxt = [d for d in dates if t[2] < d[2] <= t[2] + len(t[1]) + 14 and re.search(r'\bon\s+(?:\w+day,?\s+)?$', s[:d[2]])]
        d = day(nxt[0] if nxt else (pre[-1] if pre else dates[0]))  # "5:24 p.m. PDT on April 6" binds forward
        post = [z for z in tzs if z[2] > t[2]]; z = (post[0] if post else tzs[-1])[1]
        mm = re.match(r'(\d{1,2})(?:[:.](\d\d))? ?([AaPp])', t[1])
        h = int(mm.group(1)) % 12 + (12 if mm.group(3).lower() == 'p' else 0)
        return dt.datetime(d.year, d.month, d.day, h, int(mm.group(2) or 0)) - dt.timedelta(hours=TZ[z]), d
    (st_, d1), (en, d2) = at(times[0]), at(times[1])
    if en < st_ and d1 == d2: en += dt.timedelta(days=1)  # "11 p.m. to 1 a.m. on DATE"
    if en < st_ or en - st_ > dt.timedelta(days=60): return None
    return st_, en, 0
rows, miss = [], 0
for p in sorted(glob.glob(os.path.join(HERE, 'raw', '*.html.gz'))):
    h = gzip.open(p).read().decode('utf-8', 'replace')
    for b in h.split('<div class="incident">')[1:]:
        t = re.search(r'img/v2/Table(\w+)\.png', b)
        if not t or t.group(1) not in ('Incident', 'Outage'): continue
        title = re.sub(r'\s+', ' ', re.sub('<[^>]+>', '', re.search(r'<h3[^>]*>(.*?)</h3>', b, re.S).group(1))).strip()
        notes = []
        for nb in b.split('<div class="note">')[1:]:
            tm = re.search(r'data-timestamp="(\d+)"', nb)
            txt = re.sub(r'\s+', ' ', re.sub('<[^>]+>', ' ', nb)).replace('&nbsp;', ' ').strip()
            lab = re.search(r'ring-inset[^"]*">\s*(\w[\w ]*?)\s*</span>', nb)
            summ = (lab and lab.group(1) == 'Summary') or re.match(r'(Issue )?Summary\b', txt, re.I)
            if tm: notes.append((int(tm.group(1)), bool(summ), txt))
        S = [n for n in notes if n[1]]; L = sorted(n[0] for n in notes if not n[1])
        if not S or not L: continue
        w = window(S[0][2], dt.datetime.fromtimestamp(L[0], dt.timezone.utc).year)
        if not w: miss += 1; continue
        f = lambda x: dt.datetime.fromtimestamp(x, dt.timezone.utc).replace(tzinfo=None, second=0)  # minute precision, as stored
        key = (title, L[0])
        if any(r['key'] == key for r in rows[-20:]): continue
        rows.append({'key': key, 'title': title, 'type': t.group(1), 'first_post': f(L[0]), 'last_live': f(L[-1]), 'start': w[0], 'end': w[1], 'pat': w[2]})
ser = lambda r: {k: (v.strftime('%Y-%m-%dT%H:%MZ') if isinstance(v, dt.datetime) else v) for k, v in r.items() if k != 'key'}
with open(os.path.join(HERE, 'windows.jsonl'), 'w') as o:
    for r in rows: o.write(json.dumps(ser(r)) + '\n')
print('summaries with a parsed window', len(rows), 'not parsed', miss)
H = lambda a, b: (a - b).total_seconds() / 60
lag = sorted(H(r['first_post'], r['start']) for r in rows)            # minutes from stated start to first post
tail = sorted(H(r['last_live'], r['end']) for r in rows)             # minutes from stated end to last live post
dur = sorted(H(r['end'], r['start']) for r in rows)
q = lambda a, x: a[int(x * (len(a) - 1))]
print('stated duration min: median', q(dur, .5), 'p25', q(dur, .25), 'p75', q(dur, .75), 'p90', q(dur, .9))
print('first post after stated start (min): median', q(lag, .5), 'p25', q(lag, .25), 'p75', q(lag, .75), 'p90', q(lag, .9))
print('  share first post >30 min after start', round(sum(x > 30 for x in lag) / len(lag), 3), '>60', round(sum(x > 60 for x in lag) / len(lag), 3), 'before start', round(sum(x < 0 for x in lag) / len(lag), 3))
print('  share posted after the stated END', round(sum(H(r['first_post'], r['end']) > 0 for r in rows) / len(rows), 3), sum(H(r['first_post'], r['end']) > 0 for r in rows))
print('last live post after stated end (min): median', q(tail, .5), 'p25', q(tail, .25), 'p75', q(tail, .75))
for y in sorted({r['start'].year for r in rows}):
    s = sorted(H(r['first_post'], r['start']) for r in rows if r['start'].year == y)
    print(y, len(s), 'median lag', q(s, .5), '>60 share', round(sum(x > 60 for x in s) / len(s), 2), 'after end', sum(H(r['first_post'], r['end']) > 0 for r in rows if r['start'].year == y))

print()
for lo, hi in ((0, 60), (60, 240), (240, 1440), (1440, 10 ** 9)):
    s = [r for r in rows if lo <= H(r['end'], r['start']) < hi]
    l = sorted(H(r['first_post'], r['start']) for r in s)
    print(f'stated duration {lo}-{hi} min: n', len(s), 'median first-post lag', round(q(l, .5)), 'posted after end', sum(H(r['first_post'], r['end']) > 0 for r in s))
o = [r for r in rows if r['type'] == 'Outage']; l = sorted(H(r['first_post'], r['start']) for r in o)
print('Outage-labelled: n', len(o), 'median lag', round(q(l, .5)) if l else '-', [(r['start'], round(H(r['first_post'], r['start']))) for r in o])
print('first post within 15 min of stated start', sum(H(r['first_post'], r['start']) <= 15 for r in rows))
late = [r for r in rows if H(r['end'], r['start']) > 0 and H(r['first_post'], r['start']) >= 0.9 * H(r['end'], r['start'])]
print('first post in the last 10% of the stated window or later:', len(late), 'of', len(rows))
half = [r for r in rows if H(r['end'], r['start']) > 0 and H(r['first_post'], r['start']) >= 0.5 * H(r['end'], r['start'])]
print('first post after the stated midpoint or later:', len(half), 'of', len(rows))
