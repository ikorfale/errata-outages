#!/usr/bin/env python3
"""Which providers fail together? November 2026 status-page incidents (Outage Watch monthly fetch).
Statistic per pair (A,B): number of A incident starts with a B start within +-W minutes.
Null: circular shift of B's whole timeline by a uniform offset in the month (keeps each provider's own
clustering, breaks cross-provider timing). p = (1+#null>=obs)/(1+N). Benjamini-Hochberg over all pairs.
First version (02.12) used 2000 shifts only: p floor 5e-4 > BH rank-1 bar 2.2e-4, so it could never flag a pair; now
pairs with p<0.05 are refined by the exact 1-minute-grid null.
Check that must fail: plant K copies of A's starts (+-5 min jitter) into B; the test must flag the pair."""
import json, sys, itertools, random, datetime as dt
import numpy as np
import os; D = os.path.dirname(os.path.abspath(__file__)); SRC = os.environ.get('COFAIL_SRC', os.path.join(D, 'outages-2026-11.json'))
W = 60; N = 2000; MINN = 3; Q = 0.05
M0 = dt.datetime(2026, 11, 1, tzinfo=dt.timezone.utc).timestamp(); MLEN = 30 * 86400
def t(s): return dt.datetime.fromisoformat(s.replace('Z', '+00:00')).timestamp()
def load():
    P = json.load(open(SRC))['providers']; out = {}
    for name, v in P.items():
        st = []
        for i in v.get('incidents', []):
            if i.get('impact') in (None, 'none', 'maintenance'): continue
            s = i.get('started_at') or i.get('created_at')
            if not s: continue
            x = t(s) - M0
            if 0 <= x < MLEN: st.append(x)
        if len(st) >= MINN: out[name] = np.sort(np.array(st))
    return out
def count(a, b):
    if len(b) == 0: return 0
    j = np.searchsorted(b, a); lo = np.abs(a - b[np.clip(j - 1, 0, len(b) - 1)]); hi = np.abs(b[np.clip(j, 0, len(b) - 1)] - a)
    return int(np.sum(np.minimum(lo, hi) <= W * 60))
def test(a, b, rng):
    obs = count(a, b)
    nul = np.array([count(a, np.sort((b + rng.uniform(0, MLEN)) % MLEN)) for _ in range(N)])
    return obs, float(nul.mean()), (1 + int((nul >= obs).sum())) / (1 + N)
def exact(a, b, step=60):
    """Exact circular-shift null on a 1-minute grid (MLEN/step offsets); circular distances for obs and null alike."""
    offs = np.arange(0, MLEN, step, dtype=float)
    def cnt(o):
        d = np.abs(a[None, :, None] - ((b[None, None, :] + o[:, None, None]) % MLEN)); d = np.minimum(d, MLEN - d)
        return (d.min(axis=2) <= W * 60).sum(axis=1)
    nul = np.concatenate([cnt(offs[i:i + 2000]) for i in range(0, len(offs), 2000)])
    obs = int(cnt(np.array([0.0]))[0])
    return obs, float(nul.mean()), int((nul >= obs).sum()) / len(nul)
def bh(ps):
    m = len(ps); order = np.argsort(ps); passed = np.zeros(m, bool); kmax = -1
    for r, i in enumerate(order, 1):
        if ps[i] <= Q * r / m: kmax = r
    if kmax > 0: passed[order[:kmax]] = True
    return passed
def run(S, seed=1):
    rng = np.random.default_rng(seed); rows = []
    for A, B in itertools.combinations(sorted(S), 2):
        a, b = (S[A], S[B]) if len(S[A]) <= len(S[B]) else (S[B], S[A])
        obs, mu, p = test(a, b, rng)
        if p < 0.05: obs, mu, p = exact(a, b)   # 2000 shifts floor p at 5e-4 < BH rank-1 bar 0.05/231: refine
        rows.append(dict(a=A, b=B, na=len(S[A]), nb=len(S[B]), obs=obs, null_mean=round(mu, 2), p=p))
    sig = bh(np.array([r['p'] for r in rows]))
    for r, s in zip(rows, sig): r['bh'] = bool(s)
    return rows
if __name__ == '__main__':
    S = load(); print('providers with >=%d non-maintenance incidents:' % MINN, {k: len(v) for k, v in S.items()})
    if 'plant' in sys.argv:   # check that must fail: plant 4 of OpenAI's starts into Zoom
        rng = random.Random(7); a = S['OpenAI']; k = rng.sample(list(a), 4)
        S['Zoom'] = np.sort(np.concatenate([S['Zoom'], np.array(k) + np.array([rng.uniform(-300, 300) for _ in k])]))
    rows = run(S)
    json.dump(rows, open(os.path.join(D, 'pairs%s.json') % ('_plant' if 'plant' in sys.argv else ''), 'w'), indent=0)
    print('pairs tested:', len(rows), ' BH-significant:', sum(r['bh'] for r in rows))
    for r in sorted(rows, key=lambda r: r['p'])[:12]: print(r)
