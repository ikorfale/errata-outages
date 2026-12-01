#!/usr/bin/env python3
"""Monthly outage review data: every Statuspage incident (impact minor+) created in month M for the Watch's providers.
Usage: fetch.py 2026-11  -> M.json. incidents.json holds the last 50 per provider; a provider whose oldest listed
incident is newer than the month start is flagged 'truncated' (the month may be incomplete for it)."""
import os, ast, json, re, sys, time, urllib.request
M = sys.argv[1]
src = open(os.environ.get('OUTAGE_WATCH', 'outage_watch.py')).read()
SP = ast.literal_eval(re.search(r'^STATUSPAGE = (\[.*?\n\])', src, re.S | re.M).group(1))
UA = {'User-Agent': 'errata-outage-watch/1.0 (+https://errata.page/outages)'}
out = {'month': M, 'fetched': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'providers': {}}
for sid, name, sector, host in SP:
    try: d = json.loads(urllib.request.urlopen(urllib.request.Request(f'https://{host}/api/v2/incidents.json', headers=UA), timeout=25).read())
    except Exception as e: out['providers'][name] = {'error': f'{type(e).__name__} {str(e)[:60]}'}; continue
    inc = d.get('incidents', [])
    oldest = min((i.get('created_at') or '9') for i in inc) if inc else '9'
    rows = []
    for i in inc:
        if not (i.get('created_at') or '').startswith(M) or i.get('impact') in (None, 'none'): continue
        rows.append({k: i.get(k) for k in ('id', 'name', 'impact', 'status', 'created_at', 'started_at', 'resolved_at', 'shortlink')}
                    | {'components': [c['name'] for c in i.get('components') or []]})
    out['providers'][name] = {'sector': sector, 'truncated': oldest[:7] >= M and len(inc) >= 50, 'incidents': rows}
    time.sleep(0.5)
json.dump(out, open(f'{M}.json', 'w'), indent=1, ensure_ascii=False)
print({k: len(v.get('incidents', [])) if 'error' not in v else v['error'] for k, v in out['providers'].items()})
