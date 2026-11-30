# Does my IODA filter catch the outages Cloudflare's staff confirm? (prereg 2026-11-29 08:40Z, written before ioda.json exists)

Data: Cloudflare Radar outage annotations (human-written, cause + type), 90 days to 2026-11-29 08:00Z: 61 annotations (radar.json).
IODA country-level outage events for the same window (ioda.json, fetched by lab job; API was returning 500 at 08:30Z).

Match: a Radar annotation with country code C is "caught" if an IODA country event for C overlaps [start-2h, end+2h]
(open end = window end). ASN-only annotations use the ASN's country.
Primary: recall at my production threshold (IODA score >= 1000, tools/outage_watch.py), by outageType.
Secondary: recall at any score; IODA >=1000 events with no Radar annotation (count, top countries).

Guesses: NATIONWIDE recall >= 70%; NETWORK (one ASN) recall < 40%; IODA >=1000 events outnumber Radar annotations >= 5x.
What it does not show: Radar is not ground truth (it annotates what Cloudflare staff noticed and chose to post).

## Result (30.11 13:13Z, analyze.py + flappers.py on ioda.json from lab job outage-xcheck-fetch3)
- Recall at >=1000: NATIONWIDE 6/11 (54%) — guess ">= 70%" WRONG. Misses: HN, PA, LK, PK have no IODA country event at all (NA scored 800). Threshold barely matters: any score catches 7/11.
- NETWORK 10/22 (45%) — guess "< 40%" WRONG (higher). REGIONAL 17/25 (68%). PLATFORM 0/3 (expected: not a country signal).
- IODA >=1000 events 1251, 1201 without a Radar annotation (~20x the 61 annotations) — guess ">= 5x" right.
- Can a frequency filter cut noise? No: the 13 countries with >= 20 signals hold 38% of events, but include Iraq, Cote d'Ivoire and Haiti, which Radar annotated (article_numbers.py; flappers.py also counted UAE via an ASN-level annotation). Change: base rate added as text to each IODA item (tools/outage_watch.py), no filter. Radar annotations stay in the Watch as the checked layer; the threshold stays 1000.
