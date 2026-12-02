"""Robustness for P1/P2/P3 after review (02.12): (a) whole-day circular shifts (time of day kept);
(b) weekday-stratified day permutation: each event of the OTHER series keeps its time of day, its date is drawn
among window days with the same weekday (10k draws). Also: distinct events on each side, UTC suffix assert."""
import json, re, datetime as dt, numpy as np, sys
sys.argv = ['x']; src = open(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), 'prereg_run.py')).read().split('S = {')[0]; exec(src)
for n in ['github', 'anthropic', 'vercel', 'cloudflare']:
    for p in (1, 2):
        for m in json.load(open(f'{H}/{n}-p{p}.json'))['months']:
            for i in m['incidents']: assert i['timestamp'].rstrip().endswith('UTC'), (n, i['timestamp'])
S = {'GitHub': hist('github'), 'Anthropic': hist('anthropic'), 'Vercel': hist('vercel'), 'Cloudflare': hist('cloudflare'), 'OpenAI': openai()}
mt = [n for t, n in S['OpenAI'] if re.search(r'maint|scheduled', n, re.I)]; print('OpenAI maintenance-like titles:', mt)
A0, A1 = dt.datetime(2026, 8, 1, tzinfo=U), dt.datetime(2026, 11, 1, tzinfo=U); O0 = dt.datetime(2026, 9, 3, tzinfo=U)
rng = np.random.default_rng(11); OUT = []
def cnt(a, b, W=3600):
    d = np.abs(a[:, None] - b[None, :]); return int((d.min(axis=1) <= W).sum())
for tag, x, y, a, b in [('NOV', 'GitHub', 'OpenAI', A1, dt.datetime(2026, 12, 1, tzinfo=U)), ('P1', 'GitHub', 'OpenAI', O0, A1), ('P2', 'GitHub', 'Anthropic', A0, A1), ('P3', 'Vercel', 'Cloudflare', A0, A1)]:
    X, Y = window(S[x], a, b), window(S[y], a, b)
    if len(X) > len(Y): X, Y = Y, X
    ndays = (b - a).days; ax = np.array([(t - a).total_seconds() for t, _ in X])
    yd = np.array([(t - a).days for t, _ in Y]); ys = np.array([(t - a).total_seconds() % 86400 for t, _ in Y])
    def build(days): return days * 86400.0 + ys
    obs = cnt(ax, build(yd))
    # (a) whole-day circular shifts (non-circular in time of day; wrap days)
    na = [cnt(ax, build((yd + k) % ndays)) for k in range(1, ndays)]
    # (b) weekday-stratified permutation of day indices
    wd = np.array([((a + dt.timedelta(days=int(d))).weekday()) for d in range(ndays)]); pools = {w: np.where(wd == w)[0] for w in range(7)}
    ywd = wd[yd]; nb = np.array([cnt(ax, build(np.array([rng.choice(pools[w]) for w in ywd]))) for _ in range(10000)])
    OUT.append(dict(tag=tag, obs=obs, dayshift_mean=round(float(np.mean(na)), 2), dayshift_p=round(float(np.mean(np.array(na) >= obs)), 4), dayshift_floor=round(1 / len(na), 4), weekday_mean=round(float(nb.mean()), 2), weekday_p=round(float((1 + (nb >= obs).sum()) / 10001), 4)))
    hits = [(tx, ty) for tx, _ in X for ty, _ in Y if abs((tx - ty).total_seconds()) <= 3600]
    print(f'{tag} obs {obs} | day-shift null mean {np.mean(na):.2f} p {np.mean(np.array(na) >= obs):.3f} (floor {1/len(na):.3f}) | '
          f'weekday-perm null mean {nb.mean():.2f} p {(1 + (nb >= obs).sum()) / 10001:.4f} | distinct: smaller {len({h[0] for h in hits})}, other {len({h[1] for h in hits})}')

import os; json.dump(OUT, open(os.path.join(D, 'robust_result.json'), 'w'), indent=1)
