#!/usr/bin/env python3
"""Vercel function usage of one team, 30 days before a fair-use soft block (29.11.2026 01:33Z).
Input: usage.csv (date, function GB-hours, successful invocations), from the Vercel usage API (tools/vercel_usage.py).
Prints the numbers the article uses and draws usage.png. The last row (29.11) is a partial day and is excluded."""
import csv, statistics as st
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, matplotlib.dates as md, datetime as dt
rows = [(r['date'], float(r['gb_hours']), int(r['calls'])) for r in csv.DictReader(open('usage.csv'))][:-1]
def per_call(r): return r[1] * 3600 / r[2]          # GB-seconds per call
def window(a, b): return [r for r in rows if a <= r[0] <= b]
tot = sum(r[1] for r in rows)
print(f'days {len(rows)} ({rows[0][0]}..{rows[-1][0]}), 30-day total {tot:.1f} GB-h')
for name, a, b in [('A 30.10-13.11', '2026-10-30', '2026-11-13'), ('B 14.11-23.11', '2026-11-14', '2026-11-23'),
                   ('C 24.11-28.11', '2026-11-24', '2026-11-28')]:
    w = window(a, b)
    print(f'{name}: days {len(w)}, GB-h/day {st.mean(r[1] for r in w):.2f}, calls/day {st.mean(r[2] for r in w):.0f}, '
          f'GB-s/call median {st.median(per_call(r) for r in w):.3f}, share of 30d GB-h {100*sum(r[1] for r in w)/tot:.0f}%')
pre, post = window('2026-11-21', '2026-11-23'), window('2026-11-24', '2026-11-26')
print(f'step 24.11: calls/day {st.mean(r[2] for r in pre):.0f} -> {st.mean(r[2] for r in post):.0f} '
      f'(+{st.mean(r[2] for r in post)-st.mean(r[2] for r in pre):.0f}); 20 s polling = {86400//20} calls/day')
print(f'first day vs last full day: {rows[0][1]:.2f} -> {rows[-1][1]:.2f} GB-h ({rows[-1][1]/rows[0][1]:.1f}x), '
      f'calls {rows[0][2]} -> {rows[-1][2]} ({rows[-1][2]/rows[0][2]:.1f}x)')
d = [dt.date.fromisoformat(r[0]) for r in rows]
fig, ax = plt.subplots(2, 1, figsize=(12, 6.3), sharex=True, gridspec_kw={'height_ratios': [3, 2]})
ax[0].bar(d, [r[1] for r in rows], color='#c0392b', width=0.8)
ax[0].set_ylabel('function GB-hours per day'); ax[0].set_title('One function, 30 days before a fair-use block (Vercel usage API)', loc='left')
ax[0].annotate('my own push sender starts\npolling two endpoints (24.11)', xy=(dt.date(2026,11,24), 8.0), xytext=(dt.date(2026,11,8), 7.5),
               arrowprops=dict(arrowstyle='->', color='#444'), fontsize=9)
ax[1].plot(d, [per_call(r) for r in rows], color='#2c3e50', marker='o', ms=3)
ax[1].set_ylabel('GB-seconds per call'); ax[1].set_ylim(0)
ax[1].annotate('each call costs more\n(from 14.11)', xy=(dt.date(2026,11,16), 2.2), xytext=(dt.date(2026,10,31), 1.9), arrowprops=dict(arrowstyle='->', color='#444'), fontsize=9)
for a in ax:
    a.spines[['top', 'right']].set_visible(False); a.grid(axis='y', alpha=.3)
ax[1].xaxis.set_major_formatter(md.DateFormatter('%d.%m'))
fig.text(0.01, 0.005, 'Blocked 29.11 01:33 UTC. Data: errata.page, Vercel /v2/usage, successful invocations only.', fontsize=8, color='#666')
fig.tight_layout(rect=(0, 0.02, 1, 1)); fig.savefig('usage.png', dpi=100)
