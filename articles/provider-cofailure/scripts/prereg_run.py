"""Run PREREG.md. Statuspage history.json (UTC pages) for GitHub, Anthropic, Vercel, Cloudflare (old page);
OpenAI from incident pages (openai_starts.json). Window 2026-08-01..2026-11-01 (92 d).
Deviation (stated in README): OpenAI's feed starts 03.09, so P1 uses 2026-09-03..2026-11-01 for BOTH series."""
import json, re, sys, datetime as dt, numpy as np
import os; D = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); H = os.path.join(D, 'hist'); MON = {m: i for i, m in enumerate('Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(), 1)}
U = dt.timezone.utc
def hist(name):
    out = []
    for p in (1, 2):
        for m in json.load(open(f'{H}/{name}-p{p}.json'))['months']:
            for i in m['incidents']:
                if i.get('impact') in ('maintenance', 'none', None): continue
                x = re.match(r"(\w{3}) <var data-var='date'>(\d+)</var>, <var data-var='time'>(\d\d):(\d\d)</var>", i['timestamp'])
                if not x: print('unparsed', name, i['timestamp'][:60], file=sys.stderr); continue
                out.append((dt.datetime(m['year'], MON[x[1]], int(x[2]), int(x[3]), int(x[4]), tzinfo=U), i['name']))
    return out
def openai():
    return [(dt.datetime.fromisoformat(o['start'].replace('Z', '+00:00')), o['title']) for o in json.load(open(f'{H}/openai_starts.json')) if o['start']]
def window(ev, a, b): return sorted([(t, n) for t, n in ev if a <= t < b])
def exact(a, b, L, W=3600, step=60):
    a = np.array(a, float); b = np.array(b, float); offs = np.arange(0, L, step, dtype=float)
    def cnt(o):
        d = np.abs(a[None, :, None] - ((b[None, None, :] + o[:, None, None]) % L)); d = np.minimum(d, L - d)
        return (d.min(axis=2) <= W).sum(axis=1)
    nul = np.concatenate([cnt(offs[i:i + 1000]) for i in range(0, len(offs), 1000)])
    obs = int(cnt(np.array([0.0]))[0]); return obs, float(nul.mean()), float((nul >= obs).mean())
S = {'GitHub': hist('github'), 'Anthropic': hist('anthropic'), 'Vercel': hist('vercel'), 'Cloudflare': hist('cloudflare'), 'OpenAI': openai()}
A0, A1 = dt.datetime(2026, 8, 1, tzinfo=U), dt.datetime(2026, 11, 1, tzinfo=U); O0 = dt.datetime(2026, 9, 3, tzinfo=U)
res = []
for tag, x, y, a, b in [('P1', 'GitHub', 'OpenAI', O0, A1), ('P2', 'GitHub', 'Anthropic', A0, A1), ('P3', 'Vercel', 'Cloudflare', A0, A1)]:
    X, Y = window(S[x], a, b), window(S[y], a, b)
    if len(X) > len(Y): X, Y, x, y = Y, X, y, x
    L = (b - a).total_seconds(); f = lambda ev: [(t - a).total_seconds() for t, _ in ev]
    obs, mu, p = exact(f(X), f(Y), L)
    pairs = [(tx.strftime('%Y-%m-%d %H:%M'), nx[:70], ty.strftime('%H:%M'), ny[:70]) for tx, nx in X for ty, ny in Y if abs((tx - ty).total_seconds()) <= 3600]
    r = dict(tag=tag, smaller=x, other=y, window=f'{a:%Y-%m-%d}..{b:%Y-%m-%d}', n_smaller=len(X), n_other=len(Y), obs=obs,
             null_mean=round(mu, 2), p=round(p, 5), cofail=p < 0.05 / 3, coincidences=pairs); res.append(r)
    print(tag, x, len(X), y, len(Y), 'obs', obs, 'null', round(mu, 2), 'p', round(p, 5), 'CO-FAIL' if r['cofail'] else 'no')
json.dump(res, open(os.path.join(D, 'prereg_result.json'), 'w'), indent=1, ensure_ascii=False)
