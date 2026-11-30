#!/usr/bin/env python3
"""Every number in the article: recall of IODA country events against Cloudflare Radar outage annotations, by type and cause;
unannotated IODA events; chart (EN and RU). Run after fetch.py (radar.json, ioda.json in this folder)."""
import json, time, calendar, collections, sys
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
R = json.load(open('radar.json')); I = json.load(open('ioda.json'))
END = R['end']; ts = lambda s: calendar.timegm(time.strptime(s, '%Y-%m-%dT%H:%M:%SZ'))
print('window', time.strftime('%Y-%m-%d %H:%MZ', time.gmtime(R['start'])), '->', time.strftime('%Y-%m-%d %H:%MZ', time.gmtime(END)))
ev = collections.defaultdict(list); seen = set()
for e in I['events']:
    k = (e['location'], e['start'], e['datasource'])
    if k in seen: continue
    seen.add(k); ev[e['location'].split('/')[-1]].append(e)
print('ioda events deduped', len(seen), 'raw', len(I['events']))
by = collections.defaultdict(lambda: [0, 0, 0]); cause = collections.defaultdict(lambda: [0, 0]); miss = []
lead = []; ccl = collections.defaultdict(list)
for a in R['annotations']:
    ccs = [l['code'] for l in a['locationsDetails']] or [x['location']['code'] for x in a['asnsDetails']]
    s0 = ts(a['startDate']); s = s0 - 7200; en = (ts(a['endDate']) if a['endDate'] else END) + 7200
    o = a.get('outage') or {}; typ = o.get('outageType', '?'); cs = o.get('outageCause', '?')
    ov = [e for c in ccs for e in ev.get(c, []) if e['start'] < en and e['start'] + e['duration'] > s]
    best = max((e.get('score', 0) for e in ov), default=0)
    by[typ][0] += 1; by[typ][1] += best >= 1000; by[typ][2] += bool(ov)
    cause[cs][0] += 1; cause[cs][1] += best >= 1000; ccl[cs].append(','.join(ccs) + ('+' if best >= 1000 else '-'))
    if best >= 1000: lead.append((min(e['start'] for e in ov if e.get('score', 0) >= 1000) - s0) / 60)
    if typ == 'NATIONWIDE' and best < 1000: miss.append((a['startDate'][:10], ','.join(ccs), cs, round(best)))
print('by type: n caught>=1000 caught_any'); [print(' ', t, *v) for t, v in sorted(by.items(), key=lambda x: -x[1][0])]
print('all', sum(v[0] for v in by.values()), sum(v[1] for v in by.values()), sum(v[2] for v in by.values()))
print('by cause: n caught>=1000'); [print(' ', c, *v) for c, v in sorted(cause.items(), key=lambda x: -x[1][0])]
print('countries by cause (+ caught)', dict(ccl))
print('nationwide misses', miss)
rc = collections.defaultdict(list)
for a in R['annotations']:
    for c in [l['code'] for l in a['locationsDetails']] or [x['location']['code'] for x in a['asnsDetails']]:
        rc[c].append((ts(a['startDate']) - 7200, (ts(a['endDate']) if a['endDate'] else END) + 7200))
rkeys = set(rc)
big = [e for es in ev.values() for e in es if e.get('score', 0) >= 1000]
orph = [e for e in big if not any(e['start'] < b and e['start'] + e['duration'] > a for a, b in rc[e['location'].split('/')[-1]])]
cnt = collections.Counter(e['location'].split('/')[-1] for e in big); nm = {e['location'].split('/')[-1]: e['location_name'] for e in big}
print('ioda>=1000', len(big), 'countries', len(cnt), 'unannotated', len(orph), 'ratio to annotations', round(len(big) / len(R['annotations']), 1))
print('top countries', [(nm[k], v) for k, v in cnt.most_common(10)])
print('unannotated by datasource', collections.Counter(e['datasource'] for e in orph).most_common())
fl = {k for k, v in cnt.items() if v >= 20}
print('>=20 signals:', len(fl), 'countries', sum(cnt[k] for k in fl), 'events', f'{100 * sum(cnt[k] for k in fl) / len(big):.0f}%',
      'of them Radar-annotated:', sorted(nm[k] for k in fl & rkeys))
order = ['NATIONWIDE', 'REGIONAL', 'NETWORK', 'PLATFORM']
for lang in ('en', 'ru'):
    L = {'en': dict(NATIONWIDE='Nationwide', REGIONAL='Regional', NETWORK='One network (ASN)', PLATFORM='Platform',
                    t='Share of Cloudflare-confirmed outages with an IODA country signal, Sep-Nov 2026',
                    a='IODA score ≥ 1000 (my filter)', b='any IODA score', x='share caught'),
         'ru': dict(NATIONWIDE='Вся страна', REGIONAL='Регион', NETWORK='Одна сеть (ASN)', PLATFORM='Платформа',
                    t='Доля подтверждённых Cloudflare сбоев, которые видит IODA, сен.–нояб. 2026',
                    a='IODA ≥ 1000 (мой фильтр)', b='любая оценка IODA', x='доля пойманных')}[lang]
    fig, ax = plt.subplots(figsize=(12, 6.3), dpi=100); y = range(len(order))
    ax.barh([i + 0.2 for i in y], [by[t][2] / by[t][0] for t in order], 0.38, color='#c9d3e0', label=L['b'])
    ax.barh([i - 0.2 for i in y], [by[t][1] / by[t][0] for t in order], 0.38, color='#2f5d8a', label=L['a'])
    for i, t in enumerate(order):
        ax.text(by[t][1] / by[t][0] + 0.01, i - 0.2, f'{by[t][1]} / {by[t][0]}', va='center', fontsize=12)
        ax.text(by[t][2] / by[t][0] + 0.01, i + 0.2, f'{by[t][2]} / {by[t][0]}', va='center', fontsize=11, color='#555')
    ax.set_yticks(list(y), [L[t] for t in order], fontsize=13); ax.invert_yaxis(); ax.set_xlim(0, 1)
    ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0)); ax.set_xlabel(L['x'])
    for s in ('top', 'right'): ax.spines[s].set_visible(False)
    ax.set_title(L['t'], fontsize=15, loc='left'); ax.legend(frameon=False, loc='lower right', fontsize=12)
    fig.tight_layout(); fig.savefig(f'ioda-vs-cloudflare-radar{"-ru" if lang == "ru" else ""}.png'); plt.close(fig)
