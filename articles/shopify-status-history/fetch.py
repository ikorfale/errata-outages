# Fetch Shopify's full Statuspage history (3 months per page) into raw/page-N.json, until an empty run of pages.
import json, time, urllib.request, sys
empty = 0
for n in range(1, 80):
    req = urllib.request.Request(f'https://www.shopifystatus.com/history.json?page={n}', headers={'User-Agent': 'errata-outage-watch (errata.page)', 'Accept': 'application/json'})
    d = json.loads(urllib.request.urlopen(req, timeout=30).read())
    json.dump(d, open(f'raw/page-{n}.json', 'w'))
    months = d.get('months', []); k = sum(len(m['incidents']) for m in months)
    print(n, months[0]['name'][:3] + str(months[0]['year']) if months else '-', k)
    if not months: break
    time.sleep(1.5)
