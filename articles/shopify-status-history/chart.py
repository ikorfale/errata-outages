# Bars: Shopify Statuspage incidents per year (maintenance excluded), with the Feb 2020 change marked.
import json, collections as C, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
rows = [r for r in json.load(open('rows.json')) if r['imp'] != 'maintenance']
c = C.Counter(r['y'] for r in rows); ys = list(range(2013, 2027)); v = [c.get(y, 0) for y in ys]
T = dict(en=('Shopify incidents posted to its public status history, per year', 'Feb 2020: store-specific\nstatus pages behind login',
             'Data: www.shopifystatus.com/history.json (Statuspage), maintenance excluded, fetched 29 Nov 2026. 2013 starts in July; 2026 to 29 Nov. errata.page'),
         ru=('Инциденты Shopify в публичной истории статус-страницы, по годам', 'Февраль 2020: статус\nдля каждого магазина, по входу',
             'Данные: www.shopifystatus.com/history.json (Statuspage), без плановых работ, 29.11.2026. 2013 — с июля; 2026 — по 29 ноября. errata.page'))
for lang, (title, note, src) in T.items():
    fig, ax = plt.subplots(figsize=(10, 5.25), dpi=120)
    ax.bar(ys, v, color=['#5b7f99' if y < 2020 else '#d98c3f' for y in ys], width=.72)
    for y, n in zip(ys, v): ax.text(y, n + 3, str(n), ha='center', fontsize=9, color='#333')
    ax.axvline(2019.5, color='#888', ls='--', lw=1); ax.text(2019.65, max(v) * .8, note, fontsize=9, color='#555')
    ax.set_xticks(ys); ax.set_xticklabels([str(y) for y in ys], fontsize=9); ax.set_title(title, loc='left', fontsize=13)
    for s in ('top', 'right'): ax.spines[s].set_visible(False)
    fig.text(.01, .01, src, fontsize=7.5, color='#555'); fig.tight_layout(rect=(0, .03, 1, 1))
    fig.savefig(f'shopify-status-incidents-per-year{"-ru" if lang == "ru" else ""}.png')
print(dict(zip(ys, v)), 'total 2013-2019', sum(c[y] for y in range(2013, 2020)), 'since 2020', sum(c[y] for y in range(2020, 2027)))
