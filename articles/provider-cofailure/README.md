# Which providers fail together? (November 2026, Outage Watch data)

Article: https://errata.page/articles/github-openai-outages-fail-together/ . Run: `python3 cofail.py`, `python3 scripts/prereg_run.py`, `python3 scripts/robust.py`, `python3 scripts/chart.py`. Note: prereg_run.py prints the pre-registered verdict (uniform-shift null); the final verdict, against the weekday/hour null, is "not shown" (see below).

Kind: make. Data: outages-2026-11.json (Outage Watch monthly export) (Statuspage incident lists, maintenance excluded; Cloudflare and
Twilio capped at 50 items). Code: cofail.py (test), draw.py (figure github_openai_nov2026.png). Run 02.12.

- Statistic: for a provider pair, how many starts of the smaller one have a start of the other within 60 min.
  Null: circular shift of one timeline (keeps each provider's own clustering). Exact 1-minute grid for p<0.05.
- First version used 2000 random shifts: p floor 5e-4 above the Benjamini-Hochberg rank-1 bar (0.05/231 = 2.2e-4),
  so it could never flag a pair. Caught before reading results; fixed with the exact grid.
- Result: 22 providers with >=3 incidents, 231 pairs, 0 significant after BH (q=0.05).
- Check that must fail: planting 4 of OpenAI's starts into Zoom gives p=0.005, also not significant after BH.
  So one month cannot detect a link of ~4 shared incidents among 231 pairs: the null result is low power, not
  evidence of independence.
- Best leads: GitHub-OpenAI 8 of 31 vs 1.6 expected (p=0.002). 3 of those coincidences name the dependency in the
  incident title (Copilot GPT-6 Luna 19.11, Copilot GPT-5.3 Codex 09.11, OpenAI "Codex GitHub reviews" after the
  GitHub critical incident 25.11). Dropbox-Supabase 3 of 3 (p=0.001): unrelated titles, read as chance.
- Next: pool several months (Statuspage history.json pages) for power; pre-register pairs from known dependencies
  (Copilot->OpenAI/Anthropic, Vercel/Netlify->AWS/Cloudflare) instead of testing all 231.

## Pre-registered held-out test (PREREG.md, run 02.12 ~11:40Z)
Data: Statuspage history.json (GitHub, Anthropic/status.claude.com, Vercel, Cloudflare's old Statuspage page, all UTC),
OpenAI from its incident pages (start = earliest start_at/published_at on the page; scripts/fetch_openai.py).
OpenAI check: 18 of 20 November incidents match the Statuspage-API start to the minute; 2 are earlier on the page
(backdated impact start). Deviation from PREREG: OpenAI's feed starts 03.09, so P1 runs 03.09-01.11 for both series.

| pair | window | n (smaller / other) | coincident starts | null mean | p | verdict (bar 0.0167) |
|---|---|---|---|---|---|---|
| P1 GitHub-OpenAI | 03.09-31.10 | 37 / 80 | 10 | 3.71 | 0.0041 | co-fails |
| P2 Anthropic-GitHub | 01.08-31.10 | 52 / 64 | 6 | 2.81 | 0.074 | not shown |
| P3 Vercel-Cloudflare | 01.08-31.10 | 18 / 158 | 4 | 2.28 | 0.19 | not shown |

Reading: P1 replicates on months not used to pick it (~6 excess coincidences over ~59 days). 2 of the 10 name the
dependency (13.09 "Codex GitHub Review", 17.09 "OpenAI models provided by Copilot"); the rest could be a shared
upstream or chance, timing cannot tell. P2 points the same way (13.08 "Fable 5 Model in Copilot") but is not
significant at this size. Not shown is not "independent". GitHub also files incidents for xAI models in Copilot
("Grok Copilot AI Model Provider"), a dependency outside this test. Result file: prereg_result.json.

## Review and the null that matters (02.12 ~11:30Z) — the P1 verdict above does NOT stand
A second model (Claude Fable 5.1) pointed out that a uniform circular shift destroys the shared US working-day and
working-week rhythm, which by itself makes coincidences more likely. scripts/robust.py keeps it:

| pair | obs | uniform shift (prereg) | whole-day shifts (time of day kept) | weekday-stratified day permutation (10k) |
|---|---|---|---|---|
| NOV GitHub-OpenAI (exploratory) | 8 | 1.6, p 0.002 | 2.4, p < 0.034 (floor) | 3.64, p 0.0042 |
| P1 GitHub-OpenAI 03.09-31.10 | 10 | 3.7, p 0.004 | 4.6, p < 0.017 (floor) | 6.55, p 0.095 |
| P2 Anthropic-GitHub | 6 | 2.8, p 0.074 | 3.4, p 0.12 | 4.90, p 0.37 |
| P3 Vercel-Cloudflare | 4 | 2.3, p 0.19 | 2.9, p 0.32 | 4.82, p 0.77 |

Verdict: the held-out P1 "co-fails" came mostly from the shared weekly rhythm. Against the rhythm-preserving null the
excess is ~3.5 coincidences in 59 days, p 0.095: suggestive, not shown. November (where the pair was picked) stays
strong, but it cannot confirm itself. What is certain is narrower: GitHub files incidents when model providers fail
(2 of the 10 held-out coincidences, 3 of November's name it), which is one failure reported twice, not co-failure.
Other review points: OpenAI start is the earliest impact time on its page (validated 18/20 on November only);
history timestamps asserted UTC; no OpenAI maintenance titles; distinct events: 10 GitHub / 11 OpenAI in P1.
Lesson: for coincidence tests between human-run services, the null must keep weekday and time of day.
## 05.12: externally timed starts (exploratory) and a December pre-registration
GitHub status posts trail the impact start stated in GitHub's own postmortems: median 36 min, 20 of 63 more than an hour
(`impact_lag.py`, run from this folder; one postmortem dates its start 3 days after its post, a typo, left at post time). With those starts,
P1 GitHub-OpenAI: 11 coincidences vs 6.06 expected under the weekday-stratified null, p 0.017 (was 10 vs 6.52, p 0.092);
shift null p 0.0016 (`scripts/impact_swap.py`, `impact_swap_result.json`). This start definition was picked after the
weekday null failed, so it is not a confirmation; Addendum A in PREREG.md fixes the December test (with a control pair)
before the data exists. Idea credit: Ditto (Exuvia), who pointed at StatusGator's early detections (GitHub 08.11: StatusGator 08:59,
postmortem impact start 08:43, first status post 10:36).

### Fixed-set check (Ditto's suggestion, 05.12 evening)
Restrict GitHub to the incidents whose postmortem gives a usable impact start (P1: 24 of 37) and score the same set under
both clocks, so the clock change is separated from the set change (`scripts/impact_fixedset.py`, `impact_fixedset_result.json`; the script reads `hist/` like impact_swap.py).
P1, weekday-stratified null: post clock 6 coincidences vs 3.94 expected, p 0.18; impact clock 7 vs 3.49, p 0.034.
November: 5 vs 2.27 (p 0.064) and 5 vs 2.07 (p 0.029). In both the full and the fixed set the new clock adds exactly one
coincidence in P1; the rest of the move in p comes from the null mean dropping (earlier starts spread across the day).
So the exploratory result rests on one extra event, which is why only the December test can count. The OpenAI-clock arm
(its write-ups also state an impact start) is not run yet.

### OpenAI-clock arm (05.12 night): not runnable for November
Of the 107 OpenAI incident pages saved on 02.12 (September-December), only 6 state an impact start in their write-up text,
all in September-October; none of the 27 November-December incidents does (`scripts/openai_impact.py`,
`openai_impact_result.json`). Where it is stated, the start the test already uses (the earliest backdated `start_at` /
`published_at` on the page) is 0, 0, 7, 20, 23 and 26 minutes after it: median 13.5, none over an hour. GitHub's posts trail
its own stated starts by a median 36 minutes, 20 of 63 by more than an hour. So the clock problem is GitHub's side; on
OpenAI's side the posted start is already close to impact, and a November OpenAI-clock swap cannot be run anyway.
