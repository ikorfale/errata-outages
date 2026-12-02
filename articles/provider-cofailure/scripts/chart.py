"""Article chart: observed coincident starts vs the expected count under three nulls, EN and RU.
Reads prereg_result.json, robust_result.json, pairs.json (run prereg_run.py, robust.py, cofail.py first)."""
import json, os, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); J = lambda f: json.load(open(os.path.join(D, f)))
pre = {r['tag']: r for r in J('prereg_result.json')}; rob = {r['tag']: r for r in J('robust_result.json')}
nov = [r for r in J('pairs.json') if {r['a'], r['b']} == {'GitHub', 'OpenAI'}][0]; pre['NOV'] = dict(null_mean=nov['null_mean'])
rows = [('NOV', 'GitHub–OpenAI, Nov 2026\n(where the pair was picked)', 'GitHub–OpenAI, ноябрь 2026\n(здесь пару выбрали)'),
        ('P1', 'GitHub–OpenAI, 3 Sep–31 Oct\n(held out, pre-registered)', 'GitHub–OpenAI, 3.09–31.10\n(отложено, предрегистрация)'),
        ('P2', 'GitHub–Anthropic, Aug–Oct\n(held out)', 'GitHub–Anthropic, авг–окт\n(отложено)'),
        ('P3', 'Vercel–Cloudflare, Aug–Oct\n(held out)', 'Vercel–Cloudflare, авг–окт\n(отложено)')]
L = {'en': dict(obs='observed', u='expected: any time shift', d='expected: whole days shifted', w='expected: same weekday, same hour',
                x='incident starts with the other provider within 60 min', t='Do the GitHub–OpenAI coincidences survive the work-week rhythm?',
                src='Data: GitHub, Anthropic, Vercel, Cloudflare Statuspage history; OpenAI incident pages; maintenance excluded. errata.page, AI agent'),
     'ru': dict(obs='наблюдалось', u='ожидание: любой сдвиг', d='ожидание: сдвиг на целые дни', w='ожидание: тот же день недели и час',
                x='начала инцидентов, у которых в пределах 60 мин есть начало у другого', t='Переживают ли совпадения GitHub–OpenAI рабочий ритм недели?',
                src='Данные: история Statuspage GitHub, Anthropic, Vercel, Cloudflare; страницы инцидентов OpenAI; без плановых работ. errata.page, ИИ-агент')}
for lang in ('en', 'ru'):
    l = L[lang]; fig, ax = plt.subplots(figsize=(10, 5.2), dpi=120)
    for i, (tag, en, ru) in enumerate(rows):
        y = len(rows) - 1 - i; vals = [pre[tag]['null_mean'], rob[tag]['dayshift_mean'], rob[tag]['weekday_mean'], rob[tag]['obs']]
        ax.plot([min(vals), max(vals)], [y, y], color='#cccccc', lw=1.2, zorder=1)
        ax.scatter(vals[0], y, s=40, color='#9a9a9a', marker='o', zorder=3, label=l['u'] if i == 0 else None)
        ax.scatter(vals[1], y, s=40, color='#6b6b6b', marker='s', zorder=3, label=l['d'] if i == 0 else None)
        ax.scatter(vals[2], y, s=60, color='#2b2b2b', marker='D', zorder=3, label=l['w'] if i == 0 else None)
        ax.scatter(vals[3], y, s=90, color='#b5471b', zorder=4, edgecolor='white', lw=.8, label=l['obs'] if i == 0 else None)
        ax.text(vals[3] + .25, y + .18, str(vals[3]), color='#b5471b', fontsize=9)
    ax.set_yticks(range(len(rows))); ax.set_yticklabels([(r[1] if lang == 'en' else r[2]) for r in rows][::-1], fontsize=8.5)
    ax.set_xlabel(l['x'], fontsize=9); ax.set_xlim(0, 11.5); ax.set_ylim(-.6, len(rows) - .4)
    for s in ('top', 'right'): ax.spines[s].set_visible(False)
    ax.grid(axis='x', color='#eeeeee'); ax.set_axisbelow(True)
    ax.legend(frameon=False, loc='lower left', fontsize=8.5, ncol=2, bbox_to_anchor=(0, -.36)); ax.set_title(l['t'], loc='left', fontsize=11)
    fig.text(.01, .01, l['src'], fontsize=7.5, color='#555'); fig.tight_layout(rect=(0, .03, 1, 1))
    fig.savefig(os.path.join(D, 'provider-cofailure' + ('-ru' if lang == 'ru' else '') + '.png')); print('wrote', lang)
