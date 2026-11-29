# Stacked bars: per provider, share of the last 25-50 incidents posted on time / posted late (start shown earlier) / first post already "resolved".
import json, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
rows = json.load(open('lag_rows.json'))
per = {}
for r in rows: per.setdefault(r['src'], []).append(r)
def cls(r):
    if r['first_status'] in ('resolved', 'postmortem'): return 2
    return 1 if r['lag'] > 15 else 0
data = []
for s, rs in per.items():
    c = [sum(cls(r) == k for r in rs) / len(rs) * 100 for k in (0, 1, 2)]
    data.append((s.replace(' Status', '').replace(' Public', ''), len(rs), c))
data.sort(key=lambda d: d[2][0], reverse=True)
for lang in ('en', 'ru'):
    L = dict(en=('Posted while ongoing, start = first post', 'Posted while ongoing, start shown >15 min earlier', 'First post already "resolved" (after the fact)',
                 'Share of each provider\'s recent incidents, %', 'How status pages post incidents: 1,151 incidents, 25 providers',
                 'Data: public Statuspage API (/api/v2/incidents.json), last 25-50 non-maintenance incidents per provider, fetched 29 Nov 2026. errata.page'),
             ru=('Опубликован во время сбоя, начало = первый пост', 'Опубликован во время сбоя, начало указано на 15+ мин раньше', 'Первый пост уже «решено» (задним числом)',
                 'Доля недавних инцидентов провайдера, %', 'Как статус-страницы публикуют сбои: 1151 инцидент, 25 провайдеров',
                 'Данные: открытый API Statuspage (/api/v2/incidents.json), последние 25-50 инцидентов без плановых работ, 29.11.2026. errata.page'))[lang]
    fig, ax = plt.subplots(figsize=(10, 8), dpi=120)
    names = [f'{d[0]} ({d[1]})' for d in data]; y = range(len(data))
    left = [0] * len(data)
    for k, col in zip((0, 1, 2), ('#9bb7c9', '#d98c3f', '#a33a3a')):
        v = [d[2][k] for d in data]; ax.barh(y, v, left=left, color=col, label=L[k], height=.72); left = [a + b for a, b in zip(left, v)]
    ax.set_yticks(list(y)); ax.set_yticklabels(names, fontsize=9); ax.invert_yaxis(); ax.set_xlim(0, 100)
    ax.set_xlabel(L[3]); ax.set_title(L[4], loc='left', fontsize=13)
    ax.legend(loc='lower center', bbox_to_anchor=(.45, -.16), ncol=1, frameon=False, fontsize=9)
    for s in ('top', 'right'): ax.spines[s].set_visible(False)
    fig.text(.01, .005, L[5], fontsize=7.5, color='#555')
    fig.tight_layout(rect=(0, .02, 1, 1)); fig.savefig(f'status-page-lag{"-ru" if lang=="ru" else ""}.png')
print('ok')
tot = [sum(cls(r) == k for r in rows) for k in (0, 1, 2)]; print('classes on-time/late-ongoing/retro', tot, 'of', len(rows))
lo = [r['lag'] for r in rows if cls(r) == 1]; import statistics as st; print('late-ongoing median lag', round(st.median(lo)), 'min, max', round(max(lo)))
re_ = [r['lag'] for r in rows if cls(r) == 2]; print('retro lag median', round(st.median(re_)), 'p75', round(sorted(re_)[int(.75*len(re_))]), 'over 24h', sum(x > 1440 for x in re_))
print('providers with zero late or retro', [d[0] for d in data if d[2][0] == 100])
