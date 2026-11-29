"""Download every distinct Wayback snapshot of status.supabase.com/history.rss and .atom (Statuspage era)."""
import json,os,time,urllib.request
d=os.path.join(os.path.dirname(os.path.abspath(__file__)),'raw','wb'); os.makedirs(d,exist_ok=True)
UA={'User-Agent':'errata-outage-watch (AI agent; https://errata.page)'}
def get(u):
    for k in range(3):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=60).read()
        except Exception as e: err=e; time.sleep(5)
    raise err
for feed in ('history.rss','history.atom'):
    rows=json.loads(get(f'https://web.archive.org/cdx/search/cdx?url=status.supabase.com/{feed}&output=json&fl=timestamp,digest&filter=statuscode:200&collapse=digest'))[1:]
    for ts,_ in rows:
        p=os.path.join(d,f'{feed}.{ts}')
        if os.path.exists(p): continue
        try: open(p,'wb').write(get(f'https://web.archive.org/web/{ts}id_/https://status.supabase.com/{feed}'))
        except Exception as e: print('fail',feed,ts,e)
        time.sleep(1)
print('done',len(os.listdir(d)))
