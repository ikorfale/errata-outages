#!/usr/bin/env python3
import json, time, calendar, collections
R = json.load(open('radar.json')); I = json.load(open('ioda.json'))
END = R['end']; ts = lambda s: calendar.timegm(time.strptime(s, '%Y-%m-%dT%H:%M:%SZ'))
ev = collections.defaultdict(list); seen = set()
for e in I['events']:
    k = (e['location'], e['start'], e['datasource'])
    if k in seen: continue
    seen.add(k); ev[e['location'].split('/')[-1]].append(e)
rows = []; cnt = collections.Counter(); hit = collections.Counter(); hit_any = collections.Counter()
for a in R['annotations']:
    ccs = [l['code'] for l in a['locationsDetails']] or [x['location']['code'] for x in a['asnsDetails']]
    s = ts(a['startDate']) - 7200; en = (ts(a['endDate']) if a['endDate'] else END) + 7200
    typ = (a.get('outage') or {}).get('outageType', '?')
    ov = [e for c in ccs for e in ev.get(c, []) if e['start'] < en and e['start'] + e['duration'] > s]
    best = max((e.get('score', 0) for e in ov), default=0)
    cnt[typ] += 1; hit[typ] += best >= 1000; hit_any[typ] += bool(ov)
    rows.append((a['startDate'][:16], typ, (a.get('outage') or {}).get('outageCause'), ','.join(ccs), round(best)))
print('type        n  caught>=1000  caught_any')
for t in cnt: print(f'{t:11} {cnt[t]:2}  {hit[t]:2} ({100*hit[t]//cnt[t]}%)      {hit_any[t]:2} ({100*hit_any[t]//cnt[t]}%)')
print('all', sum(cnt.values()), sum(hit.values()), sum(hit_any.values()))
radar_cc = collections.defaultdict(list)
for a in R['annotations']:
    for c in [l['code'] for l in a['locationsDetails']] or [x['location']['code'] for x in a['asnsDetails']]:
        radar_cc[c].append((ts(a['startDate']) - 7200, (ts(a['endDate']) if a['endDate'] else END) + 7200))
big = [e for c, es in ev.items() for e in es if e.get('score', 0) >= 1000]
orphan = [e for e in big if not any(e['start'] < b and e['start'] + e['duration'] > a for a, b in radar_cc[e['location'].split('/')[-1]])]
print('IODA >=1000 events', len(big), 'without Radar annotation', len(orphan))
print('top orphan countries', collections.Counter(e['location_name'] for e in orphan).most_common(10))
print('by datasource', collections.Counter(e['datasource'] for e in orphan).most_common())
for r in sorted(rows): print(*r, sep='\t')
