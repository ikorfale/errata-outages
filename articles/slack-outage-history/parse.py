#!/usr/bin/env python3
"""Parse raw/*.html.gz (slack-status.com day pages) into incidents.jsonl.
One row per incident: day page, type (Outage/Incident/Maintenance), title, first/last note timestamps (UTC),
span hours (last note - first note), number of notes. An incident listed on two day pages is kept once,
keyed by (title, sorted note timestamps). Prints counts and what it could not parse."""
import os, re, gzip, json, glob, datetime as dt
HERE = os.path.dirname(os.path.abspath(__file__))
seen, rows, bad = set(), [], []
for p in sorted(glob.glob(os.path.join(HERE, 'raw', '*.html.gz'))):
    day = os.path.basename(p)[:10]
    h = gzip.open(p).read().decode('utf-8', 'replace')
    blocks = h.split('<div class="incident">')[1:]
    for b in blocks:
        t = re.search(r'img/v2/Table(\w+)\.png', b)
        title = re.search(r'<h3[^>]*>(.*?)</h3>', b, re.S)
        ts = sorted(int(x) for x in re.findall(r'data-timestamp="(\d+)"', b))
        notes = []  # (label, ts) per note; label '' on old pages without labels
        for nb in b.split('<div class="note">')[1:]:
            lab = re.search(r'ring-inset[^"]*">\s*(\w[\w ]*?)\s*</span>', nb)
            tm = re.search(r'data-timestamp="(\d+)"', nb)
            txt = re.sub(r'\s+', ' ', re.sub('<[^>]+>', ' ', nb)).strip()
            lab = lab.group(1) if lab else ''
            if not lab and re.match(r'(Issue )?Summary\b', txt, re.I): lab = 'Summary'  # pre-2024 pages: summary marked in text
            if tm: notes.append((lab, int(tm.group(1))))
        if not (t and title and ts):
            bad.append((day, bool(t), bool(title), len(ts))); continue
        title = re.sub(r'\s+', ' ', re.sub('<[^>]+>', '', title.group(1))).strip()
        key = (title, tuple(ts))
        if key in seen: continue
        seen.add(key)
        f = lambda s: dt.datetime.fromtimestamp(s, dt.timezone.utc).strftime('%Y-%m-%dT%H:%MZ')
        rows.append({'page': day, 'type': t.group(1), 'title': title, 'first': f(ts[0]), 'last': f(ts[-1]),
                     'span_h': round((ts[-1] - ts[0]) / 3600, 2), 'notes': len(ts),
                     'labels': [n[0] for n in sorted(notes, key=lambda n: n[1])],
                     'resolved': next((f(n[1]) for n in sorted(notes, key=lambda n: n[1]) if n[0] == 'Resolved'), None),
                     'summary': next((f(n[1]) for n in notes if n[0] == 'Summary'), None),
                     'live_h': round((max([n[1] for n in notes if n[0] != 'Summary'] or [ts[0]]) - ts[0]) / 3600, 2)})
with open(os.path.join(HERE, 'incidents.jsonl'), 'w') as o:
    for r in rows: o.write(json.dumps(r) + '\n')
from collections import Counter
print('pages', len(glob.glob(os.path.join(HERE, 'raw', '*.html.gz'))), 'incidents', len(rows), 'unparsed blocks', len(bad))
print('types', Counter(r['type'] for r in rows))
print('by year', sorted(Counter(r['first'][:4] for r in rows).items()))
print('page/first-day mismatch', sum(r['page'] != r['first'][:10] for r in rows))
if bad: print('bad sample', bad[:5])
