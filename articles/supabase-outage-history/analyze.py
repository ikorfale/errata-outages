"""Supabase incident history: Wayback snapshots of history.rss/.atom (Statuspage era, from 2022) + live incident.io
history (Aug-Nov 2026). Prints every number used in the article; writes incidents_all.csv and chart.png."""
import os,re,glob,json,html,csv,collections,statistics as st
from datetime import datetime,timezone
import xml.etree.ElementTree as ET
D=os.path.dirname(os.path.abspath(__file__))
MAINT={'Scheduled','In progress','Verifying','Completed'}
upd_re=re.compile(r"<small>\s*(\w{3})\s*<var data-var='date'>\s*(\d+)\s*</var>(?:,\s*<var data-var='year'>\s*(\d{4})\s*</var>)?,\s*<var data-var='time'>\s*(\d\d:\d\d)\s*</var>\s*UTC\s*</small>\s*<br>\s*<strong>([^<]+)</strong>")
def parse_item(title,desc,pub,link):
    d=html.unescape(desc).replace('&apos;',"'").replace('"',"'")
    ups=upd_re.findall(d)
    if not ups: return None
    py=pub.year
    times=[];states=[]
    for mon,day,yr,hm,state in ups:
        y=int(yr) if yr else py
        t=datetime.strptime(f'{y} {mon} {day} {hm}','%Y %b %d %H:%M').replace(tzinfo=timezone.utc)
        if t>pub.replace(second=59)+__import__('datetime').timedelta(days=1): t=t.replace(year=y-1)  # Dec->Jan rollover
        times.append(t);states.append(state.strip())
    kind='maintenance' if set(states)&MAINT and not set(states)&{'Investigating','Identified','Resolved'} else 'incident'
    return dict(id=link.rstrip('/').split('/')[-1],title=title.strip(),start=min(times),end=max(times),
                resolved='Resolved' in states or 'Completed' in states,kind=kind,n_updates=len(ups),src='statuspage')
inc={};snaps=[];BAD=0
for f in sorted(glob.glob(os.path.join(D,'raw','wb','history.*'))):
    ts=f.rsplit('.',1)[1]; raw=open(f,'rb').read()
    if raw[:2]==b'\x1f\x8b': raw=__import__('gzip').decompress(raw)
    try: root=ET.fromstring(raw)
    except ET.ParseError: BAD+=1; continue
    items=[]
    if root.tag=='rss':
        for it in root.iter('item'):
            pub=datetime.strptime(it.findtext('pubDate'),'%a, %d %b %Y %H:%M:%S %z')
            items.append(parse_item(it.findtext('title'),it.findtext('description') or '',pub,it.findtext('link') or it.findtext('guid')))
    else:
        ns={'a':'http://www.w3.org/2005/Atom'}
        for e in root.findall('a:entry',ns):
            pub=datetime.fromisoformat(e.findtext('a:published',namespaces=ns) or e.findtext('a:updated',namespaces=ns))
            link=e.find('a:link',ns).get('href') if e.find('a:link',ns) is not None else e.findtext('a:id',namespaces=ns)
            items.append(parse_item(e.findtext('a:title',namespaces=ns),e.findtext('a:content',namespaces=ns) or '',pub,link))
    items=[i for i in items if i]
    if not items: print('no parsable items',os.path.basename(f)); continue
    for i in items:
        if i['id'] not in inc or (i['resolved'],i['n_updates'])>(inc[i['id']]['resolved'],inc[i['id']]['n_updates']): inc[i['id']]=i  # keep the most complete copy
    snaps.append((ts,min(i['start'] for i in items),max(i['start'] for i in items),len(items)))
# coverage: a snapshot covers [oldest item start, snapshot time]; holes between consecutive coverages are gaps
snaps.sort(key=lambda s:s[0]); gaps=[];cov_end=None
for ts,lo,hi,n in snaps:
    t=datetime.strptime(ts,'%Y%m%d%H%M%S').replace(tzinfo=timezone.utc)
    if cov_end and (lo-cov_end).total_seconds()>86400: gaps.append((cov_end,lo))
    cov_end=max(cov_end or t,t)
print('snapshots parsed',len(snaps),'first',snaps[0][0],'last',snaps[-1][0])
print('coverage starts',snaps[0][1].date(),'gaps (no snapshot saw this span):')
for a,b in gaps: print('  gap',a.date(),'->',b.date(),round((b-a).days),'days')
# incident.io era
for x in json.load(open(os.path.join(D,'incidents.json'))):
    ss=x['status_summaries']
    if not ss: continue
    start=min(datetime.fromisoformat(s['start_at'].replace('Z','+00:00')) for s in ss)
    end=max(datetime.fromisoformat(s['end_at'].replace('Z','+00:00')) for s in ss if s['end_at'] not in (None,'$undefined'))
    sev=['under_maintenance','operational','degraded_performance','partial_outage','full_outage']
    worst=max((s['worst_component_status'] for s in ss),key=sev.index)
    inc[x['id']]=dict(id=x['id'],title=x['name'],start=start,end=end,resolved=x['status']=='resolved',
                      kind=x['type'],n_updates=len(x.get('updates',[])),src='incident.io',worst=worst)
def norm(t): return re.sub(r'[^a-z0-9]+',' ',t.lower()).strip()
SP=[i for i in inc.values() if i['src']=='statuspage']; dup=0; dup_dt=[]
for k,i in list(inc.items()):
    if i['src']!='incident.io': continue
    m=[j for j in SP if norm(j['title'])==norm(i['title']) and abs((j['start']-i['start']).total_seconds())<12*3600]
    if m: dup+=1; dup_dt.append(round((i['start']-m[0]['start']).total_seconds()/60)); m[0]['worst']=i['worst']; m[0]['also_incidentio']=k; del inc[k]  # keep the Statuspage copy: same timing method as earlier years
print('incidents in both sources (same title, start within 12h):',dup,'start offset min (io - statuspage) median',st.median(dup_dt) if dup_dt else None)
io_only=[i for i in inc.values() if i['src']=='incident.io']
print('incident.io-only items',len(io_only),'earliest',min(i['start'] for i in io_only).date() if io_only else None)
sp_last=max(i['start'] for i in inc.values() if i['src']=='statuspage'); print('last statuspage-only item',sp_last)
A=sorted(inc.values(),key=lambda i:i['start'])
I=[i for i in A if i['kind']=='incident']
print('total items',len(A),'incidents',len(I),'maintenance',len(A)-len(I))
by_src=collections.Counter(i['src'] for i in I); print('incidents by source',dict(by_src))
sp=[i for i in I if i['src']=='statuspage']; io=[i for i in I if i['src']=='incident.io']
print('statuspage era first',sp[0]['start'].date(),'last',sp[-1]['start'].date())
print('incident.io era first',io[0]['start'].date(),'last',io[-1]['start'].date())
def mins(i): return (i['end']-i['start']).total_seconds()/60
for name,L in (('statuspage',sp),('incident.io',io)):
    m=sorted(mins(i) for i in L if i['resolved'])
    print(name,'resolved',len(m),'median min',round(st.median(m)),'p75',round(m[int(.75*len(m))]),'p90',round(m[int(.9*len(m))]),'share>24h',round(sum(x>1440 for x in m)/len(m)*100,1))
io_sev=collections.Counter(i['worst'] for i in inc.values() if 'worst' in i and i['kind']=='incident'); print('incident.io worst status',dict(io_sev))
# per month (only months fully covered by snapshots)
T0=snaps[0][1]; T1=datetime.strptime(snaps[-1][0],'%Y%m%d%H%M%S').replace(tzinfo=timezone.utc)
IO0=io[0]['start']; IO1=datetime(2026,11,29,tzinfo=timezone.utc)
print('statuspage coverage',T0.date(),'->',T1.date(),'; incident.io coverage',IO0.date(),'->',IO1.date())
def covered(m0,m1):
    if T0<=m0 and m1<=T1 and not any(a<m1 and b>m0 for a,b in gaps): return True
    return IO0<=m0 and m1<=IO1
months=collections.Counter(i['start'].strftime('%Y-%m') for i in I)
rows=[]
for y in range(2021,2027):
    for mo in range(1,13):
        k=f'{y}-{mo:02d}'
        m0=datetime(y,mo,1,tzinfo=timezone.utc); m1=datetime(y+(mo==12),mo%12+1,1,tzinfo=timezone.utc)
        if m1<=T0 or m0>=IO1: continue
        rows.append((k,months.get(k,0),covered(m0,m1)))
cov=[r for r in rows if r[2]]
print('months fully covered',len(cov),'of',len(rows))
for y in ('2021','2022','2023','2024','2025','2026'):
    c=[n for k,n,ok in cov if k.startswith(y)]
    if c: print('year',y,'covered months',len(c),'incidents',sum(c),'per month',round(sum(c)/len(c),1))
print('top months',sorted(cov,key=lambda r:-r[1])[:5])
words=collections.Counter()
for i in I:
    for w in ('auth','storage','realtime','dashboard','database','api','edge function','pooler','supavisor','branch','backup','dns','billing','management api','project creation','logs','connectivity','region'):
        if w in i['title'].lower(): words[w]+=1
print('title words',words.most_common(12))
with open(os.path.join(D,'incidents_all.csv'),'w',newline='') as f:
    w=csv.writer(f); w.writerow(['id','source','kind','start_utc','end_utc','minutes','resolved','title'])
    for i in A: w.writerow([i['id'],i['src'],i['kind'],i['start'].isoformat(),i['end'].isoformat(),round(mins(i)),i['resolved'],i['title']])
json.dump(rows,open(os.path.join(D,'months.json'),'w'))

# by year: region-scoped titles, product words, median duration (statuspage method only, consistent across years)
REG=re.compile(r'\b(us|eu|ap|sa|ca|me|af)-(east|west|central|south|north|southeast|northeast)-\d\b|region|\b(frankfurt|london|singapore|sydney|mumbai|tokyo|seoul|virginia|oregon|ireland|paris|zurich|stockholm|sao paulo|canada|myanmar)\b',re.I)
for y in ('2022','2023','2024','2025','2026'):
    L=[i for i in I if i['start'].strftime('%Y')==y and i['start']<datetime(2026,11,1,tzinfo=timezone.utc)]
    reg=sum(bool(REG.search(i['title'])) for i in L)
    m=[mins(i) for i in L if i['resolved'] and i['src']=='statuspage']
    print('year',y,'n',len(L),'region-scoped',reg,f'({round(reg/len(L)*100)}%)','statuspage median min',round(st.median(m)) if m else None,'n_dur',len(m))
print('monthly',[(k,n) for k,n,ok in rows if k>='2025-01'])
for y in ('2022','2023','2024','2025','2026'):
    L=[i for i in I if i['start'].strftime('%Y')==y and i['resolved'] and i['start']<datetime(2026,11,1,tzinfo=timezone.utc)]
    print('year',y,'resolved',len(L),'>=4h',sum(mins(i)>=240 for i in L),'>=24h',sum(mins(i)>=1440 for i in L),'<1h',sum(mins(i)<60 for i in L))
print('bad snapshots (unreadable compression, skipped)',BAD)
