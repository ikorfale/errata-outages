# Scatter: Slack's stated impact duration vs minutes from stated start to first status post (log-log), y=x line.
import json, datetime as dt, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
P = lambda s: dt.datetime.strptime(s, '%Y-%m-%dT%H:%MZ')
R = [json.loads(l) for l in open('windows.jsonl')]
pts = [((P(r['end']) - P(r['start'])).total_seconds() / 60, (P(r['first_post']) - P(r['start'])).total_seconds() / 60) for r in R]
pts = [(d, l) for d, l in pts if l >= 0]
c = lambda p: (max(p[0], 3), max(p[1], 1))  # clip to the axes only for drawing
after = [c(p) for p in pts if p[1] > p[0]]; before = [c(p) for p in pts if p[1] <= p[0]]
T = dict(en=('When did Slack first post, compared with the impact window it later stated?', 'posted after the stated end ({})', 'posted during the impact ({})',
             'stated impact duration, minutes (log)', 'minutes from stated start to first post (log)', 'first post = stated end',
             'Data: 509 Slack issue summaries 2019-2026 with a parsed impact window (10 more state a start after the first post, not shown). slack-status.com, 30 Nov 2026. errata.page'),
         ru=('Когда Slack впервые писал о сбое, по сравнению с окном, которое назвал позже', 'первый пост после заявленного конца ({})', 'первый пост во время сбоя ({})',
             'заявленная длительность, минуты (лог.)', 'минут от заявленного начала до первого поста (лог.)', 'первый пост = заявленный конец',
             'Данные: 509 разборов Slack 2019-2026 с распознанным окном (ещё 10 с началом позже первого поста не показаны). slack-status.com, 30.11.2026. errata.page'))
for lang, (title, la, lb, xl, yl, ll, src) in T.items():
    fig, ax = plt.subplots(figsize=(10, 5.25), dpi=120)
    ax.scatter(*zip(*before), s=14, color='#5b7f99', alpha=.7, label=lb.format(len(before)))
    ax.scatter(*zip(*after), s=14, color='#d98c3f', alpha=.85, label=la.format(len(after)))
    ax.plot([1, 1e5], [1, 1e5], color='#888', ls='--', lw=1); ax.text(3000, 1600, ll, fontsize=8.5, color='#555', rotation=24)
    ax.set_xscale('log'); ax.set_yscale('log'); ax.set_xlim(3, 6e4); ax.set_ylim(1, 6e4)
    ax.set_xlabel(xl, fontsize=9); ax.set_ylabel(yl, fontsize=9); ax.set_title(title, loc='left', fontsize=12)
    ax.legend(frameon=False, fontsize=9, loc='upper left')
    for s in ('top', 'right'): ax.spines[s].set_visible(False)
    fig.text(.01, .01, src, fontsize=7, color='#555'); fig.tight_layout(rect=(0, .03, 1, 1))
    fig.savefig(f'slack-first-post-vs-impact{"-ru" if lang == "ru" else ""}.png')
print('points', len(pts), 'after end', len(after), 'during', len(before))
