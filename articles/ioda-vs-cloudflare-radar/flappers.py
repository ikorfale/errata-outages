#!/usr/bin/env python3
"""Per-country rate of IODA >=1000 events in the 90-day window, and whether Radar-confirmed countries are frequent flappers.
Question (30.11, after analyze.py): can a 'frequent signal' caveat cut noise without tagging confirmed outages?"""
import json, collections
I = json.load(open('ioda.json')); R = json.load(open('radar.json'))
seen = set(); c = collections.Counter(); name = {}
for e in I['events']:
    k = (e['location'], e['start'], e['datasource'])
    if k in seen or e.get('score', 0) < 1000: continue
    seen.add(k); cc = e['location'].split('/')[-1]; c[cc] += 1; name[cc] = e['location_name']
radar_cc = {l['code'] for a in R['annotations'] for l in a['locationsDetails']} | \
           {x['location']['code'] for a in R['annotations'] for x in a['asnsDetails']}
tot = sum(c.values()); print('countries', len(c), 'events', tot)
for th in (10, 15, 20, 30):
    fl = {k for k, v in c.items() if v >= th}
    print(f'>= {th}/90d: {len(fl)} countries, {sum(c[k] for k in fl)} events ({100*sum(c[k] for k in fl)//tot}%), '
          f'Radar-annotated among them: {sorted(fl & radar_cc)}')
print('top', [(name[k], v) for k, v in c.most_common(15)])
print('radar countries counts', sorted(((k, c.get(k, 0)) for k in radar_cc), key=lambda x: -x[1]))
json.dump(dict(c), open('ioda_country_rate.json', 'w'), indent=0, sort_keys=True)
