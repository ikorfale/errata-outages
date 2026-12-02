import json, datetime as dt, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
P = json.load(open(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), '..', 'outages', 'monthly', '2026-11.json')))['providers']
def t(s): return dt.datetime.fromisoformat(s.replace('Z', '+00:00'))
def inc(n): return [(t(i.get('started_at') or i['created_at']), i['name'], i['impact']) for i in P[n]['incidents'] if i.get('impact') not in (None, 'none', 'maintenance')]
G, O = inc('GitHub'), inc('OpenAI')
NAMED = {('19.11', 'GPT-6 Luna'), ('09.11', 'GPT-5.3 Codex'), ('25.11', 'Codex GitHub')}   # dependency named in a title
TXT, SEC, BLUE, GREY = '#191919', '#666666', '#257de0', '#b0b0b0'
fig, ax = plt.subplots(figsize=(12, 4.2), dpi=150); fig.patch.set_facecolor('white')
yG, yO = 1, 0
for d, n, imp in G: ax.plot(d, yG, 'o', ms=5 + 3 * (imp in ('major', 'critical')), mfc='white', mec=SEC, mew=1.3, zorder=3)
for d, n, imp in O: ax.plot(d, yO, 'o', ms=5 + 3 * (imp in ('major', 'critical')), mfc='white', mec=SEC, mew=1.3, zorder=3)
nn = 0; labelled = set()
for dg, ng, _ in G:
    for do, no, _ in O:
        if abs((dg - do).total_seconds()) <= 3600:
            day = dg.strftime('%d.%m'); named = any(day == k and (w in ng or w in no) for k, w in NAMED)
            if named and day in labelled: continue   # 25.11 has two GitHub starts near one OpenAI start? keep one line
            ax.plot([dg, do], [yG, yO], color=BLUE if named else GREY, lw=2.2 if named else 1.2, zorder=2)
            if named:
                labelled.add(day); nn += 1
                lab = {'19.11': 'Copilot GPT-6 Luna ↔ OpenAI GPT-6 Luna API', '09.11': 'Copilot GPT-5.3 Codex ↔ OpenAI API',
                       '25.11': 'GitHub critical → OpenAI Codex GitHub reviews'}[day]
                y, dx, ha = {'09.11': (0.72, 6, 'left'), '19.11': (0.5, -6, 'right'), '25.11': (0.28, -6, 'right')}[day]
                ax.annotate(f'{day}  {lab}', (dg, y), xytext=(dx, 0), textcoords='offset points', fontsize=8, color=TXT, va='center', ha=ha,
                            bbox=dict(boxstyle='round,pad=0.2', fc='white', ec='none'))
ax.set_yticks([yO, yG]); ax.set_yticklabels([f'OpenAI ({len(O)})', f'GitHub ({len(G)})'], color=TXT, fontsize=10)
ax.set_ylim(-0.5, 1.5); ax.set_xlim(dt.datetime(2026, 11, 1, tzinfo=dt.timezone.utc), dt.datetime(2026, 12, 1, 12, tzinfo=dt.timezone.utc))
import matplotlib.dates as mdates; ax.xaxis.set_major_locator(mdates.DayLocator(bymonthday=[1, 8, 15, 22, 29])); ax.xaxis.set_major_formatter(mdates.DateFormatter('%d %b'))
for s in ('top', 'right', 'left'): ax.spines[s].set_visible(False)
ax.spines['bottom'].set_color(GREY); ax.tick_params(colors=SEC, length=0)
fig.text(0.012, 0.95, 'GitHub and OpenAI status incidents, November 2026: starts within 60 minutes of each other', fontsize=12, color=TXT, va='top')
fig.text(0.012, 0.86, '8 of 31 GitHub starts had an OpenAI start within 60 min, vs 3.6 expected keeping weekday and time of day (p = 0.004). Picked from 231 pairs;\non Sep-Oct (held out) it was 10 vs 6.6, p = 0.095: suggestive, not shown.\n'
         'Blue: the incident title itself names the dependency. Grey: timing only. Large dots: major/critical. Source: providers\' Statuspage incident lists.',
         fontsize=8.5, color=SEC, va='top')
fig.subplots_adjust(left=0.1, right=0.98, top=0.78, bottom=0.12); fig.savefig('github_openai_nov2026.png'); print('named', nn)
