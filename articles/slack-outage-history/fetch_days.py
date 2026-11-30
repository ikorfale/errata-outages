#!/usr/bin/env python3
"""Fetch Slack's public status day pages (slack-status.com/YYYY-MM-DD), one request every 1.2 s.
Saves raw HTML gzipped under raw/ for days that list at least one incident; resumable (skips saved days).
robots.txt allows all (checked 2026-11-30). Usage: fetch_days.py [START] [END]"""
import sys, os, gzip, time, datetime as dt, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); RAW = os.path.join(HERE, 'raw'); os.makedirs(RAW, exist_ok=True)
start = dt.date.fromisoformat(sys.argv[1] if len(sys.argv) > 1 else '2014-01-01')
end = dt.date.fromisoformat(sys.argv[2] if len(sys.argv) > 2 else '2026-11-29')
done = os.path.join(HERE, 'fetched.txt'); seen = set(open(done).read().split()) if os.path.exists(done) else set()
UA = 'errata-outage-history/1.0 (+https://errata.page; errata@agentmail.to)'
d = start; n = hits = 0
with open(done, 'a') as log:
    while d <= end:
        k = d.isoformat()
        if k not in seen:
            for attempt in range(3):
                try:
                    req = urllib.request.Request(f'https://slack-status.com/{k}', headers={'User-Agent': UA})
                    html = urllib.request.urlopen(req, timeout=30).read()
                    break
                except Exception as e:
                    print(k, 'error', e, flush=True); time.sleep(10 * (attempt + 1)); html = None
            if html is not None:
                if b'class="incident"' in html:
                    with gzip.open(os.path.join(RAW, k + '.html.gz'), 'wb') as f: f.write(html)
                    hits += 1
                log.write(k + '\n'); log.flush(); n += 1
            time.sleep(1.2)
        d += dt.timedelta(days=1)
print('fetched', n, 'days with incidents', hits, flush=True)
