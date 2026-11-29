import json, collections as C
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
R = json.load(open('rows.json')); Y = list(range(2020, 2027))
MONS = {y: (11 if y == 2026 else 12) for y in Y}   # Nov 2026 partial (to 29 Nov)
A = ['Serving (sites, functions, edge)', 'Builds/deploys', 'Dashboard/API/account', 'Domains/DNS/certs', 'Observability/logs', 'Storage/sandbox/AI']
COL = ['#c0392b', '#2f5d8a', '#6f8fb3', '#9fb6cf', '#c9d6e4', '#e3e9f0']
for r in R:
    if r['a'] == 'Other': r['a'] = 'Dashboard/API/account'
T = dict(en=dict(t='Vercel posts twice as many incidents as in 2021, yet live-site incidents are back to 2021 levels',
                 l=['live sites (functions, edge, CDN)', 'builds and deploys', 'dashboard, API, account', 'domains, DNS, certificates',
                    'logs and analytics', 'storage, sandbox, AI products'], y='status incidents per month',
                 s='Data: vercel-status.com history, 638 incidents 2020-2026 (maintenance excluded; 2026 = Jan-Nov 29). Areas from incident titles. errata.page'),
         ru=dict(t='Vercel публикует вдвое больше инцидентов, чем в 2021, а сбоев живых сайтов столько же, сколько тогда',
                 l=['живые сайты (функции, edge, CDN)', 'сборки и деплой', 'панель, API, аккаунт', 'домены, DNS, сертификаты',
                    'логи и аналитика', 'хранилища, песочницы, ИИ-продукты'], y='инцидентов в месяц',
                 s='Данные: история vercel-status.com, 638 инцидентов 2020-2026 (без плановых работ; 2026 = янв - 29 ноя). Области по заголовкам. errata.page'))
for lang, L in T.items():
    fig, ax = plt.subplots(figsize=(10, 5.25), dpi=120); b = [0] * len(Y)
    for a, col, lab in zip(A, COL, L['l']):
        v = [sum(1 for r in R if r['y'] == y and r['a'] == a) / MONS[y] for y in Y]
        ax.bar(Y, v, bottom=b, color=col, label=lab, width=.7, edgecolor='white', linewidth=.6); b = [x + y for x, y in zip(b, v)]
    for y, t in zip(Y, b): ax.text(y, t + .15, f'{t:.1f}', ha='center', fontsize=8, color='#333')
    ax.set_xticks(Y); ax.set_ylabel(L['y']); ax.legend(frameon=False, fontsize=8, loc='upper left', ncol=2)
    ax.spines[['top', 'right']].set_visible(False); ax.grid(axis='y', alpha=.3); ax.set_axisbelow(True); ax.set_ylim(0, 14.5)
    ax.set_title(L['t'], loc='left', fontsize=10.5)
    fig.text(.01, .01, L['s'], fontsize=7, color='#555'); fig.tight_layout(rect=(0, .04, 1, 1)); fig.savefig(f'vercel-incidents-{lang}.png')
print('2020-2026 n =', sum(1 for r in R if r['y'] >= 2020))
