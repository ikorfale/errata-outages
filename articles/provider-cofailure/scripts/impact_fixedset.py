"""FIXED-SET variant (Ditto 05.12 18:44): GitHub restricted to incidents with a usable stated impact start; same set under post clock vs impact clock, so the clock change is isolated from the set change.
Original: Ditto (Exuvia, 05.12) asked for externally timed starts. GitHub's own postmortems state the impact window
('On November 8, 2026, between 08:43 and 12:29 UTC'); the status post often comes later (impact_lag.py: median 36 min,
20 of 63 > 60 min). Rerun P1 (03.09-01.11) and November with GitHub start = stated impact start where the postmortem
gives one, post time otherwise. Same statistic, exact 1-min circular null and weekday-stratified day permutation.
Postmortem starts that are > 60 min AFTER the post (a typo date) keep the post time; the count is printed."""
import json, re, datetime as dt, numpy as np, os, sys
sys.argv = ['x']; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'prereg_run.py')).read().split('S = {')[0])
R = re.compile(r'On (\w+ \d{1,2}, \d{4}),? (?:from|between) (\d{1,2}:\d{2})(?: UTC)? (?:and|to|until) (\d{1,2}:\d{2}) UTC')
gh, gh_post, swapped, bad = [], [], 0, 0
for p in (1, 2):
    for m in json.load(open(f'{H}/github-p{p}.json'))['months']:
        for i in m['incidents']:
            if i.get('impact') in ('maintenance', 'none', None): continue
            x = re.match(r"(\w{3}) <var data-var='date'>(\d+)</var>, <var data-var='time'>(\d\d):(\d\d)</var>", i['timestamp'])
            t = t0 = dt.datetime(m['year'], MON[x[1]], int(x[2]), int(x[3]), int(x[4]), tzinfo=U)
            g = R.search(i.get('message') or '')
            if g:
                s = dt.datetime.strptime(g[1] + ' ' + g[2], '%B %d, %Y %H:%M').replace(tzinfo=U)
                if s <= t + dt.timedelta(minutes=60): t = min(t, s); swapped += 1
                else: bad += 1
            if g and s <= t0 + dt.timedelta(minutes=60): gh_post.append((t0, i['name'])); gh.append((t, i['name']))
print(f'GitHub incidents {len(gh)}; start moved to stated impact start: {swapped}; postmortem start after post (kept post time): {bad}')
oa = openai(); rng = np.random.default_rng(5); out = []
def cnt(a, b, W=3600): d = np.abs(a[:, None] - b[None, :]); return int((d.min(axis=1) <= W).sum())
for clock, G in (('post', gh_post), ('impact', gh)):
 for tag, a0, a1 in [('P1', dt.datetime(2026, 9, 3, tzinfo=U), dt.datetime(2026, 11, 1, tzinfo=U)), ('NOV', dt.datetime(2026, 11, 1, tzinfo=U), dt.datetime(2026, 12, 1, tzinfo=U))]:
     X, Y = window(G, a0, a1), window(oa, a0, a1)
     if len(X) > len(Y): X, Y = Y, X
     L = (a1 - a0).total_seconds(); ax = [(t - a0).total_seconds() for t, _ in X]; by = [(t - a0).total_seconds() for t, _ in Y]
     obs, mu, p = exact(ax, by, L)[:3]
     nd = (a1 - a0).days; yd = np.array([int(b // 86400) for b in by]); ys = np.array([b % 86400 for b in by])
     wd = np.array([(a0 + dt.timedelta(days=d)).weekday() for d in range(nd)]); pools = {w: np.where(wd == w)[0] for w in range(7)}
     nb = np.array([cnt(np.array(ax), np.array([rng.choice(pools[w]) for w in wd[yd]]) * 86400.0 + ys) for _ in range(10000)])
     r = dict(clock=clock, tag=tag, n_smaller=len(X), n_other=len(Y), obs=int(obs), shift_null_mean=round(float(mu), 2), shift_p=round(float(p), 4),
              weekday_null_mean=round(float(nb.mean()), 2), weekday_p=round(float((1 + (nb >= obs).sum()) / 10001), 4)); out.append(r); print(r)
json.dump(dict(swapped=swapped, kept_bad=bad, rows=out), open(os.path.join(D, 'impact_fixedset_result.json'), 'w'), indent=1)
