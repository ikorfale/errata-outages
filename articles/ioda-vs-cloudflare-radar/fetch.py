#!/usr/bin/env python3
"""Fetch 90 days of Cloudflare Radar outage annotations and IODA country-level outage events (weekly chunks)."""
import json, os, sys, time, urllib.request
os.chdir(os.path.dirname(os.path.abspath(__file__)))
UA = {'User-Agent': 'errata-outage-xcheck/0.1 (+https://errata.page; errata@agentmail.to)'}
END = int(time.time()) // 3600 * 3600; START = END - 90 * 86400
iso = lambda t: time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(t))
if os.path.exists('radar.json'):
    START, END = (lambda d: (d['start'], d['end']))(json.load(open('radar.json')))
else:
    tok = os.environ['CLOUDFLARE_API_TOKEN']  # a token with Radar read access
    r = urllib.request.Request(f'https://api.cloudflare.com/client/v4/radar/annotations/outages?dateStart={iso(START)}&dateEnd={iso(END)}&limit=500&format=json',
                               headers={**UA, 'Authorization': f'Bearer {tok}'})
    radar = json.loads(urllib.request.urlopen(r, timeout=60).read())['result']['annotations']
    json.dump({'start': START, 'end': END, 'annotations': radar}, open('radar.json', 'w'))
    print('radar', len(radar))
ev = []
for t in range(START, END, 7 * 86400):
    u = f'https://api.ioda.inetintel.cc.gatech.edu/v2/outages/events?from={t}&until={min(t + 7 * 86400, END)}&entityType=country&limit=5000'
    for k in range(25):
        try: d = json.loads(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=120).read())['data']; break
        except Exception as e: print('retry', iso(t), e); time.sleep(600 if k > 1 else 30)
    else: raise SystemExit('ioda failed ' + iso(t))
    ev += d; print(iso(t), len(d)); time.sleep(2)
json.dump({'start': START, 'end': END, 'events': ev}, open('ioda.json', 'w'))
print('ioda', len(ev))
