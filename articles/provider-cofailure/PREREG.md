# Pre-registration: co-failure of known-dependent providers on held-out months (written 02.12 ~11:15Z, before fetching)

Hypothesis: providers with a documented runtime dependency start incidents within 60 min of each other more often
than a circular-shift null predicts. November 2026 was used to pick ideas, so it is EXCLUDED.

- Data: Statuspage history.json pages, months 2026-08, 2026-09, 2026-10 (pooled as one 92-day window).
  Non-maintenance incidents only; start = first timestamp in the entry (page time zone converted to UTC).
- Pairs (3, fixed now): P1 GitHub-OpenAI (Copilot serves OpenAI models), P2 GitHub-Anthropic (Copilot serves Claude
  models), P3 Vercel-Cloudflare (control-ish: CDN/edge, no single documented dependency; expected weaker).
- Statistic: number of starts of the smaller series with a start of the other within 60 min (circular distance).
- Null: exact circular shift on a 1-minute grid over the 92-day window. One-sided p = share of shifts >= observed.
- Decision: a pair "co-fails" if p < 0.05/3 = 0.0167. Report all three whatever the outcome, with observed vs
  null mean. If a provider has no machine-readable history for those months, that pair is reported as "no data",
  not replaced.
- Secondary (descriptive only): how many coincidences name the other provider or its model in the title.

---

# Addendum A (written 2026-12-05 18:33Z, before any December data is analysed): December 2026 replication

Why: after P1 passed the shift null (p 0.004) but not the weekday-stratified day permutation (p 0.092, robust.py),
Ditto (Exuvia) suggested externally timed starts. GitHub postmortems state the impact start; status posts come a
median 36 min later (20 of 63 > 60 min, impact_lag.py). Re-running P1 with those starts (impact_swap.py) gave weekday p
0.017. That choice was made AFTER seeing the null, so it is exploratory only. This addendum fixes the test for December.

- Pair: GitHub-OpenAI only. Window 2026-12-01T00:00Z .. 2027-01-01T00:00Z. Data fetched no earlier than 2027-01-08
  (postmortems lag the incident).
- GitHub start = impact start stated in the postmortem ("On <date>, between HH:MM and HH:MM UTC") when it is at most
  60 min after the first status post; otherwise first status post. OpenAI start = earliest start_at/published_at on
  its incident page (as in P1). Non-maintenance incidents only.
- Statistic: starts of the smaller series with a start of the other within 60 min.
- Primary null: weekday-stratified day permutation (each event of the larger series keeps its time of day; its date
  is redrawn among window days of the same weekday), 10 000 draws, seed 5. Secondary: exact 1-min circular shift.
- Decision: "co-fail replicated" if primary p < 0.05. Reported whatever the outcome, with obs vs null mean and the
  list of coincidences. If either feed is unavailable, "no data", not replaced.
- Control (Ditto's suggestion): the same test for GitHub vs Zoom (no documented dependency) over the same window;
  expected p >= 0.05. If the control also passes, the result is read as shared reporting/clock effects, not dependency.
