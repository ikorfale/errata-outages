"""November 2026 outage review: every Statuspage incident (impact minor+) created in Nov 2026 at the 34 providers of
Outage Watch. Inputs (from ../../outages/monthly/): 2026-11.json (fetch.py, last 50 incidents per provider),
twilio-history-p1.json (status.twilio.com/history.json, fills Twilio past the 50 cap). python3 review.py [--ru]"""
import json, sys, os, calendar, time, statistics as st, collections, re
H = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')
RU = '--ru' in sys.argv
d = json.load(open(os.path.join(H, '2026-11.json')))
ts = lambda s: calendar.timegm(time.strptime(s[:19], '%Y-%m-%dT%H:%M:%S')) if s else None
P = {p: v for p, v in d['providers'].items() if 'error' not in v}
print('fetched', d['fetched'], '| providers with data', len(P), '| errors', [p for p, v in d['providers'].items() if 'error' in v])
tw = json.load(open(os.path.join(H, 'twilio-history-p1.json')))
twn = [m for m in tw['months'] if m['name'] == 'November' and m['year'] == 2026][0]['incidents']
twc = collections.Counter(i['impact'] for i in twn)
print('Twilio history.json November:', dict(twc), '| capped list:', len(P['Twilio']['incidents']))
big, allinc = [], []
for p, v in P.items():
    for i in v['incidents']:
        a, b = ts(i['started_at'] or i['created_at']), ts(i['resolved_at'])
        i['h'] = (b - a) / 3600 if a and b else None; i['p'] = p; allinc.append(i)
        if i['impact'] in ('major', 'critical'): big.append(i)
n_total = len(allinc) - len(P['Twilio']['incidents']) + twc['minor'] + twc['major'] + twc['critical']
print('incidents total (Twilio from history):', n_total, '| major', sum(i['impact'] == 'major' for i in big), '| critical', sum(i['impact'] == 'critical' for i in big))
print('providers with >=1 major/critical:', len({i['p'] for i in big}), 'of', len(P))
cnt = collections.Counter(i['p'] for i in big); crit = collections.Counter(i['p'] for i in big if i['impact'] == 'critical')
for p, n in cnt.most_common(): print(f'  {p}: {n} (critical {crit[p]})')
hb = sorted(i['h'] for i in big if i['h'] is not None)
print('major/critical durations: n', len(hb), 'median %.1f h' % st.median(hb), '| under 2 h:', sum(h < 2 for h in hb), '| over 24 h:', sum(h > 24 for h in hb))
for i in sorted(big, key=lambda i: -(i['h'] or 0))[:6]: print('  long: %s %s %.1f h %s' % (i['p'], i['impact'], i['h'] or -1, i['name'][:70]))
open_ = [i for i in big if i['h'] is None]; print('major/critical still open at fetch:', len(open_), [(i['p'], i['name'][:50]) for i in open_])
wd = collections.Counter(time.gmtime(ts(i['started_at'] or i['created_at'])).tm_wday for i in big)
print('major/critical by weekday Mon..Sun:', [wd[k] for k in range(7)], '| weekend share', sum(wd[k] for k in (5, 6)), 'of', len(big))
hr = [time.gmtime(ts(i['started_at'] or i['created_at'])).tm_hour for i in big]
print('started 13-20 UTC:', sum(13 <= h <= 20 for h in hr), 'of', len(hr))
for i in big:
    if i['p'] in ('Anthropic', 'GitHub', 'Sentry', 'Cloudflare', 'OpenAI'): pass
print('critical list:'); [print('  %s %s %.1f h %s' % (i['created_at'][:16], i['p'], i['h'] or -1, i['name'][:80])) for i in sorted(big, key=lambda i: i['created_at']) if i['impact'] == 'critical']
an = [i for i in big if i['p'] == 'Anthropic']; print('Anthropic major names:'); [print('  %s %.1f h %s' % (i['created_at'][:16], i['h'] or -1, i['name'][:80])) for i in sorted(an, key=lambda i: i['created_at'])]
day = collections.Counter(int(i['created_at'][8:10]) for i in big); print('busiest days:', day.most_common(4))
# chart
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
rows = [p for p, _ in cnt.most_common()][::-1]
L = (lambda en, ru: ru if RU else en)
fig, ax = plt.subplots(figsize=(12, 6.3), dpi=100)
mj = [cnt[p] - crit[p] for p in rows]; cr = [crit[p] for p in rows]
ax.barh(rows, mj, color='#d9822b', label=L('major', 'крупный (major)'))
ax.barh(rows, cr, left=mj, color='#a4262c', label=L('critical', 'критический (critical)'))
for y, p in enumerate(rows):
    ax.text(cnt[p] + 0.15, y, str(cnt[p]) + (L('  (17-30 Nov only)', '  (только 17-30 ноября)') if p == 'Cloudflare' else ''), va='center', fontsize=10, color='#333')
ax.set_xlabel(L('incidents the provider itself labelled major or critical, created 1-30 Nov 2026', 'инциденты, которые сам провайдер пометил major или critical, 1-30 ноября 2026'))
ax.set_title(L(f'November 2026: {len(big)} major and critical status-page incidents at {len(cnt)} of {len(P)} providers',
               f'Ноябрь 2026: {len(big)} крупных и критических инцидентов у {len(cnt)} из {len(P)} провайдеров'), loc='left', fontsize=13)
for s in ('top', 'right'): ax.spines[s].set_visible(False)
ax.legend(frameon=False, loc='lower right'); ax.set_xlim(0, max(cnt.values()) + 3)
fig.text(0.01, 0.01, L('Source: official Statuspage incidents.json of each provider, fetched 1 Dec 2026 · errata.page/outages', 'Источник: официальные incidents.json статус-страниц, загружено 1 декабря 2026 · errata.page/ru/outages'), fontsize=8.5, color='#666')
fig.tight_layout(rect=(0, 0.03, 1, 1)); out = 'outages-november-2026' + ('-ru' if RU else '') + '.png'; fig.savefig(out); print('chart', out)
