import json
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
R = json.load(open('rows.json')); Y = list(range(2016, 2027))
MONS = {y: (11 if y == 2026 else 12) for y in Y}   # 2026 = Jan to 30 Nov
I = ['critical', 'major', 'minor', 'none']; COL = ['#7b1e1e', '#c0392b', '#e6a15a', '#c9d3de']
T = dict(en=dict(t='Discord posts as many incidents as ever; in 2026 two thirds of them are labelled major or critical',
                 l=['critical', 'major', 'minor', 'no impact label'], y='status incidents per month',
                 s='Data: discordstatus.com history, 680 incidents 2016-2026 (maintenance excluded; 2026 = Jan-Nov). Impact as labelled by Discord. errata.page'),
         ru=dict(t='Discord публикует столько же инцидентов, что и раньше, но в 2026 две трети помечены как major или critical',
                 l=['critical', 'major', 'minor', 'без метки влияния'], y='инцидентов в месяц',
                 s='Данные: история discordstatus.com, 680 инцидентов 2016-2026 (без плановых работ; 2026 = янв-ноя). Влияние по метке Discord. errata.page'))
for lang, L in T.items():
    fig, ax = plt.subplots(figsize=(10, 5.25), dpi=120); b = [0] * len(Y)
    for imp, col, lab in zip(I, COL, L['l']):
        v = [sum(1 for r in R if r['y'] == y and r['imp'] == imp) / MONS[y] for y in Y]
        ax.bar(Y, v, bottom=b, color=col, label=lab, width=.7, edgecolor='white', linewidth=.6); b = [x + y for x, y in zip(b, v)]
    for y, t in zip(Y, b): ax.text(y, t + .1, f'{t:.1f}', ha='center', fontsize=8, color='#333')
    ax.set_xticks(Y); ax.set_ylabel(L['y']); ax.legend(frameon=False, fontsize=8, loc='upper left', ncol=4)
    ax.spines[['top', 'right']].set_visible(False); ax.grid(axis='y', alpha=.3); ax.set_axisbelow(True); ax.set_ylim(0, 8.5)
    ax.set_title(L['t'], loc='left', fontsize=10.5)
    fig.text(.01, .01, L['s'], fontsize=7, color='#555'); fig.tight_layout(rect=(0, .04, 1, 1)); fig.savefig(f'discord-incidents-{lang}.png')
print('2016-2026 n =', sum(1 for r in R if r['y'] >= 2016))
