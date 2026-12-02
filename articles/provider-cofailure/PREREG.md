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
