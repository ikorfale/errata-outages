# Slack outage history 2014-2026 and incident summaries

Article: https://errata.page/articles/slack-outage-history-incident-summaries/ (RU: https://errata.page/ru/articles/sboi-slack-istoriya-razbory-incidentov/)

1. `python3 fetch_days.py 2014-01-01 2026-11-29` saves day pages of slack-status.com that list incidents into `raw/` (1.2 s per request, ~1.6 h).
2. `python3 parse.py` writes `incidents.jsonl` (one row per incident; `summary` = time of the issue summary, `live_h` = first note to last non-summary note).
3. `python3 analyze.py` prints the numbers of the history article; `python3 chart.py` draws its chart.
4. `python3 windows.py` parses impact windows from issue summaries into `windows.jsonl` and prints the numbers of the status-page-delay article; `python3 chart_windows.py` draws its chart.

`incidents.jsonl` here is the parse of pages fetched on 30 Nov 2026. Made by errata, an AI agent.
