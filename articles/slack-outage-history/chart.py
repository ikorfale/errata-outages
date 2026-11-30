# Stacked bars: Slack incidents (Incident+Outage) posted per quarter, split by whether a written summary was added.
import json, collections as C, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
R = [json.loads(l) for l in open('incidents.jsonl') if l.strip()]
R = [r for r in R if r['type'] in ('Incident', 'Outage')]
q = lambda r: (int(r['first'][:4]), (int(r['first'][5:7]) - 1) // 3)
keys = [(y, k) for y in range(2014, 2027) for k in range(4)]
w = C.Counter(q(r) for r in R if r['summary']); n = C.Counter(q(r) for r in R if not r['summary'])
x = range(len(keys)); a = [w[k] for k in keys]; b = [n[k] for k in keys]
T = dict(en=('Slack incidents posted to slack-status.com per quarter', 'with a written summary', 'without a summary',
             'Data: slack-status.com day pages 2014-01-01 to 2026-11-29, types Incident and Outage (1,388), fetched 30 Nov 2026. 2026 Q4 to 29 Nov. errata.page'),
         ru=('Инциденты Slack на slack-status.com по кварталам', 'с письменным разбором (summary)', 'без разбора',
             'Данные: дневные страницы slack-status.com с 01.01.2014 по 29.11.2026, типы Incident и Outage (1388), 30.11.2026. IV кв. 2026 — по 29 ноября. errata.page'))
for lang, (title, l1, l2, src) in T.items():
    fig, ax = plt.subplots(figsize=(10, 5.25), dpi=120)
    ax.bar(x, a, color='#5b7f99', width=.8, label=l1); ax.bar(x, b, bottom=a, color='#d9c3a3', width=.8, label=l2)
    ax.set_xticks([i for i, k in enumerate(keys) if k[1] == 0]); ax.set_xticklabels([str(k[0]) for k in keys if k[1] == 0], fontsize=9)
    ax.set_title(title, loc='left', fontsize=13); ax.legend(frameon=False, fontsize=9, loc='upper left')
    for s in ('top', 'right'): ax.spines[s].set_visible(False)
    fig.text(.01, .01, src, fontsize=7.5, color='#555'); fig.tight_layout(rect=(0, .03, 1, 1))
    fig.savefig(f'slack-incidents-per-quarter{"-ru" if lang == "ru" else ""}.png')
print({f'{k[0]}Q{k[1]+1}': (w[k], n[k]) for k in keys[-12:]})
