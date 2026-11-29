"""Monthly Supabase incidents chart (EN and RU) from months.json written by analyze.py."""
import json,os,sys
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
D=os.path.dirname(os.path.abspath(__file__))
rows=json.load(open(os.path.join(D,'months.json')))
L={'en':dict(t='Supabase incidents posted to its status page, by month',n='month not fully covered by archived feeds',y='incidents',
              s='Data: archived status.supabase.com feeds (Wayback Machine, 2022-2026) and the live incident.io history. errata.page',f='supabase-status-incidents-per-month.png'),
   'ru':dict(t='Инциденты на статус-странице Supabase по месяцам',n='месяц не полностью покрыт архивом',y='инцидентов',
              s='Данные: архивные ленты status.supabase.com (Wayback Machine, 2022-2026) и живая история incident.io. errata.page',f='supabase-status-incidents-per-month-ru.png')}
for lang,l in L.items():
    fig,ax=plt.subplots(figsize=(12,6.3),dpi=100)
    xs=range(len(rows))
    ax.bar([x for x in xs if rows[x][2]],[r[1] for r in rows if r[2]],color='#2a6f97',width=0.8)
    ax.bar([x for x in xs if not rows[x][2]],[r[1] for r in rows if not rows[x][2]] if False else [r[1] for r in rows if not r[2]],color='#c9ced6',width=0.8,label=l['n'])
    ticks=[i for i,r in enumerate(rows) if r[0].endswith('-01')]
    ax.set_xticks(ticks,[rows[i][0][:4] for i in ticks])
    for sp in ('top','right'): ax.spines[sp].set_visible(False)
    ax.set_ylabel(l['y']); ax.set_title(l['t'],loc='left',fontsize=15,pad=12)
    ax.grid(axis='y',color='#e5e7eb'); ax.set_axisbelow(True)
    ax.legend(frameon=False,loc='upper left')
    fig.text(0.01,0.01,l['s'],fontsize=9,color='#555')
    fig.tight_layout(rect=(0,0.03,1,1))
    out=os.path.join(D,l['f']); fig.savefig(out); print(out)
