"""Which status-page items are not outages (shared by outage_watch.py and outage_site_export.py).

Not outages: security advisories, deprecation notices, and exchange notes about one coin or one chain
("Kava (KAVA) Funding Delays", "Ink Network Funding Delays", "TRON deposits ... unavailable").
Kept: fiat rails (ACH, Interac, SEPA, cards, banks) and items that start with the action itself
("Deposits delayed"), which can be exchange-wide.
"""
import re
WAR_WORDS = re.compile(r'\b(war|military|missile|drone|strike|attack|russia|ukrain|israel|iran|gaza|sanction)'
                 r'|(войн|военн|ракет|беспилот|бпла|дрон|удар|атак|обстрел|сво\b|санкц|мобилиз)', re.I)   # RU words: Selectel (02.12)

ADVISORY = re.compile(r'security advisory|vulnerability|deprecation notice', re.I)  # 'deprecation notice': Kraken API naming change, 24.11
# Back-office items, not service outages (Scaleway, added 29.11): "[Support] Delays in ticket processing", "[BILLING] - No invoice update"
BACKOFFICE = re.compile(r'^\s*\[(support|billing|invoic\w*)\]', re.I)
MONEY = re.compile(r'fund|deposit|withdraw', re.I)
FIAT = re.compile(r'\b(ACH|Interac|SEPA|wire|bank|card|fiat|Apaylo|PayPal|Faster Payments|CAD|GBP|AUD|all|multiple|several)\b', re.I)
TICKER = re.compile(r'\((?!USD\)|EUR\))[A-Z0-9]{1,6}\)')
STARTS_WITH_ACTION = re.compile(r'^\s*(funding|deposits?|withdrawals?|withdrawing)\b', re.I)


NO_IMPACT = re.compile(r'no (customer|user|service) impact', re.I)


def posted_after(i):
    """A real outage the provider reported only once it was over. Statuspage gives such posts impact 'none', the same as an
    informational note; what tells them apart is that their FIRST update already says resolved. Until 22.12 they were all
    skipped (GitHub 10, 17 and 18 December among them). 'none' items that were open while live stay out: that was the provider's label."""
    u = i.get('incident_updates') or []
    return (i.get('impact') in (None, 'none') and bool(u) and all(x.get('status') in ('resolved', 'postmortem') for x in u)
            and not NO_IMPACT.search(i.get('name', '') + ' ' + ' '.join(x.get('body') or '' for x in u)))


def is_noise(title, sector=None):
    t = title or ''
    if ADVISORY.search(t) or BACKOFFICE.search(t):
        return True
    if sector != 'crypto' or not MONEY.search(t) or FIAT.search(t):
        return False
    return bool(TICKER.search(t)) or not STARTS_WITH_ACTION.search(t)
