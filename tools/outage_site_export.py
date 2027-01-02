#!/usr/bin/env python3
"""outage_site_export.py — public Outage Watch data for errata.page/outages (EN) and /ru/outages (RU).

Writes data/outages.json. Rules:
- only official status-page incidents of commercial providers (clouds, payments, comms, dev, AI, crypto, consumer);
- IODA country-level internet signals are NOT published (they include shutdowns in war zones and causes are unknown);
- monitor leads are never published (a lead is not a fact);
- no causation claims: we quote the provider's own last status text, nothing else;
- any incident whose title/text mentions war-related words is dropped.
End time = the provider's last 'resolved' post (tools/outage_ends.py, end_source 'provider'); where its record cannot be read,
the first 15-min check at which the incident had left the open list (end_source 'check': an inference, late by up to 15 min)."""
import ast, json, os, re, datetime as dt
from zoneinfo import ZoneInfo
from outage_noise import is_noise, WAR_WORDS as WAR

W = os.environ.get('OUTAGES_DIR', 'outages')   # the collector's log: events.jsonl, open.json, posted.json, ends.json
OUT = os.environ.get('OUTAGES_OUT', 'data/outages.json')
KEEP = ('source', 'sector', 'title', 'impact', 'status', 'started', 'url', 'text', 'posted_after', 'posted', 'updated', 'war_tied')

SINCE = '2026-11-17'   # first day of the log


_CLOCK = r'(\d{1,2}):(\d{2})'
WINDOW = re.compile(r'\b(?:between|from)\s+(?:approximately\s+)?' + _CLOCK + r'\s*(?:UTC)?\s*(?:and|to|until|-|–)\s*' + _CLOCK + r'\s*\(?UTC\b', re.I)


# 2.1.2027: providers also write local time (Twilio 17.11 'between 15:20 PST and 15:21 PST', AWS, Box, Klarna). CST, IST, BST mean two places each: left out.
_CLOCK12 = r'(\d{1,2})[:.h](\d{2})\s*([ap]\.?m\b\.?)?'
_ZONES = {**dict.fromkeys(('PST', 'PDT', 'PT'), 'America/Los_Angeles'), **dict.fromkeys(('EST', 'EDT', 'ET'), 'America/New_York'), **dict.fromkeys(('CET', 'CEST', 'CE_T'), 'Europe/Paris')}
_Z = '(' + '|'.join(sorted(_ZONES, key=len, reverse=True)) + r'|(?:US )?(?:Pacific|Eastern) Time)\b'
LOCAL = re.compile(r'\b(?:between|from)\s+(?:approximately\s+)?' + _CLOCK12 + r'\s*\(?(?:' + _Z + r'\)?)?\s*(?:and|to|until|-|–)\s*' + _CLOCK12 + r'\s*\(?' + _Z, re.I)


def _h24(h, half):
    """Hour on the 24 h clock; None if 'am/pm' and the hour do not go together."""
    if not half: return h
    return h % 12 + (12 if half[0].lower() == 'p' else 0) if 1 <= h <= 12 else None


def window(text):
    """(h, m, h, m, zone label) of the one quoted window, 'UTC' or a local zone; None if none, several, or not certain."""
    found = {tuple(map(int, x)) + ('UTC',) for x in WINDOW.findall(text or '')}
    for a, b, p, z1, c, d, q, z2 in LOCAL.findall(text or ''):
        z1, z = (re.sub(r'(?:US )?([PE])\w+ TIME', r'\1T', x.upper()) for x in (z1, z2)); a, b, c, d = int(a), int(b), int(c), int(d)
        if z1 and z1 != z: return None
        if p and not q: return None
        if q and not p:                                     # 'between 4:50 and 6:10pm': the half belongs to both, unless that runs backwards
            p = q
            if (a % 12, b) > (c % 12, d): return None
        if not q and z[0] in 'PE' and not (a > 12 or c > 12 or 0 in (a, c)): return None   # '9:00 to 10:00 PST': morning or evening?
        found.add((_h24(a, p), b, _h24(c, q), d, z))
    if len(found) != 1: return None
    a, b, c, d, z = w = found.pop()
    if a is None or c is None or a > 23 or c > 23 or b > 59 or d > 59 or (a, b) == (c, d): return None
    return w


# Scaleway types CET and CEST without regard to the season; the clock is Paris local (its status page is set to Europe/Paris). Raised by Miyuki
# Kazuya 2.1.2027. The literal reading is impossible in three incidents: 10.7.2026 'from 07:30 CET' posted 07:57 CEST; 25.5.2026 'to 11:00 CET'
# posted 11:37 CEST; 3.12.2026 'stabilizing at 5:30 p.m. CEST', 28 min before the first post called it ongoing. Only this provider was checked.
PARIS_CLOCK = ('Scaleway',)
WRONG_SEASON = 'the provider labels this window %s; read as Paris local time, because its CET and CEST labels do not follow the season'


def clock_text(source, text):
    return re.sub(r'\bCES?T\b', 'CE_T', text) if source in PARIS_CLOCK else text


def zone(label): return dt.timezone.utc if label == 'UTC' else ZoneInfo(_ZONES[label])


def in_season(label, t):
    """A label of the other half of the year ('CEST' in December, Scaleway 3.12) leaves the hour unknown."""
    return label in ('UTC', 'PT', 'ET', 'CE_T') or t.tzname() == label


def stated_hours(text):
    """Length of the one 'from HH:MM to HH:MM UTC' (or PST, ET, CET...) window in the provider's text; None if there is none, more
    than one, dates between the times (may span days), or impossible clock values."""
    if not (w := window(text)): return None
    a, b, c, d, _ = w
    return round(((c * 60 + d - a * 60 - b) % 1440) / 60, 2)


def start_clash(text, start, end):
    """The provider's text and its record agree on the end but not on the start (Cloudflare R2, 19.12: record 00:34, text
    'from 12:34 to 19:01'): one interval, two starts, so no duration is printed. A text window that ends elsewhere measures
    something else (when errors happened, not how long the incident stayed open) and is left alone."""
    if not (w := window(text)): return False
    a, b, c, d, z = w
    start, end = start.astimezone(zone(z)), end.astimezone(zone(z))
    off = lambda h, mi, t: abs((h * 60 + mi - t.hour * 60 - t.minute + 720) % 1440 - 720)
    return in_season(z, end) and off(c, d, end) <= 1 and off(a, b, start) > 15


_MON = 'jan feb mar apr may jun jul aug sep oct nov dec'.split()
DATE = re.compile(r'\b\d{4}-(\d{2})-(\d{2})\b|\b(' + '|'.join(_MON) + r')[a-z]*\.? (\d{1,2})\b|\b(\d{1,2})(?:st|nd|rd|th)? (' + '|'.join(_MON) + r')', re.I)


US_DATE = re.compile(r'\b(\d{1,2})/(\d{1,2})/(?:20)?\d\d\b')   # Twilio: 'on Tuesday, 11/17/26'


def named_days(text):
    """{(month, day)} the text names."""
    return {(int(m[0]), int(m[1])) if m[0] else (_MON.index(m[2].lower()) + 1, int(m[3])) if m[2] else (_MON.index(m[5].lower()) + 1, int(m[4])) for m in DATE.findall(text)}


def dated_window(text, written, start=None, end=None):
    """(start, end) of the one quoted window. First guess: the last time the clock read its end before the text was written. If the text
    names days and the guess is none of them, the text wins (Scaleway 18.12: 'On 2026-12-17, between 14:55 and 15:15', 26 h before its
    record; GitHub 10.12, edited on the 15th; Miyuki Kazuya 2.1.2027). Several other days, or one day and a window over midnight: None."""
    if not (w := window(text)) or written is None: return None
    a, b, c, d, z = w
    written = written.astimezone(zone(z))   # the days and hours in the text are the provider's own
    span = dt.timedelta(minutes=(c * 60 + d - a * 60 - b) % 1440)
    e = written.replace(hour=c, minute=d, second=0, microsecond=0)
    if e > written: e -= dt.timedelta(days=1)
    named = named_days(text) | ({(int(m), int(x)) for m, x in US_DATE.findall(text)} if z[0] in 'PE' else set())
    if named and not named & {(t.month, t.day) for t in (e - span, e)}:
        if len(named) > 1 or (a, b) > (c, d): return None
        try: e = e.replace(month=min(named)[0], day=min(named)[1])
        except ValueError: return None
        if e > written: e = e.replace(year=e.year - 1)   # text about December edited in January
    if not named and start and end and written - end > dt.timedelta(days=1):
        # no day in the text, and it was edited long after (Box 25.11, edited 16.12: the window landed in December): the day nearest the record
        s = start.astimezone(zone(z)).replace(hour=a, minute=b, second=0, microsecond=0)
        s = min((s + dt.timedelta(days=k) for k in (-1, 0, 1)), key=lambda t: abs(t - start))
        if abs(s - start) > dt.timedelta(hours=6): return None
        e = s + span
    if not in_season(z, e): return None
    return tuple(t.astimezone(dt.timezone.utc) for t in (e - span, e))


DATED = re.compile(r'(\d{4}-\d\d-\d\d)[ T](\d\d:\d\d)\s*(?:UTC)?\s*(?:and|to|until|-|–)\s*(\d{4}-\d\d-\d\d)[ T](\d\d:\d\d)', re.I)


def window_backwards(text):
    """The text gives two full dates and the second is earlier (Scaleway 29.12: 'between 2026-12-29 14:10 UTC and 2026-12-19 17:40 UTC')."""
    return any((c, d) < (a, b) for a, b, c, d in DATED.findall(text or ''))


def window_before(text, start, written):
    """The quoted window was over before the record starts (Scaleway 17.12: text 10:40-10:47, record 11:21 to 31.12): start to
    end is then the life of the ticket, not of the outage. 12 h or more before = probably an announced future window, left alone."""
    w = dated_window(text, written)
    return bool(w) and dt.timedelta(minutes=1) < start - w[1] < dt.timedelta(hours=12)


def window_text(text, written, start=None, end=None):
    """'2026-12-23T02:22Z/2026-12-23T03:04Z', so a reader can check stated_hours and the note (asked for by Miyuki Kazuya 2.1.2027)."""
    w = dated_window(text, written, start, end)
    return '/'.join(t.strftime('%Y-%m-%dT%H:%MZ') for t in w) if w else None


def iso(s):
    d = dt.datetime.fromisoformat(s.replace('Z', '+00:00'))
    return d.astimezone(dt.timezone.utc)


def watched():
    """Every provider the collector polls (not only those that had incidents): STATUSPAGE list + GCP, AWS, Azure."""
    tree = ast.parse(open(os.environ.get('COLLECTOR', 'outage_watch.py')).read()); names = []
    for n in tree.body:
        if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') in ('STATUSPAGE', 'STATUSPAL'):
            names += [t[1] for t in ast.literal_eval(n.value)]
    return sorted(names + ['Google Cloud', 'AWS', 'Microsoft Azure'])


def main():
    inc = {}
    old = json.load(open(f'{W}/posted.json'))   # posting times of incidents logged before 30.12, when the collector began to store them
    ends = json.load(open(f'{W}/ends.json')) if os.path.exists(f'{W}/ends.json') else {}
    for line in open(f'{W}/events.jsonl'):
        e = json.loads(line)
        if e.get('kind') != 'official' or e['source'].startswith('IODA'):
            continue
        if e['key'].startswith('aws:https://'): continue   # RSS era: one row per update, four rows for one incident (28.12); the same incident is in the log under its ARN
        if e['change'] == 'backfilled' and e['started'] < SINCE: continue   # a wide backfill reaches before the log began (22.12)
        h = inc.setdefault(e['key'], {'key': e['key'], 'first_seen': e['first_seen']})
        first = h.get('started')
        h.update({k: e[k] for k in KEEP if e.get(k) is not None})
        if first and e['source'] == 'Microsoft Azure': h['started'] = min(first, h['started'], key=iso)   # its RSS moves pubDate with every update (DNS 14.12: 14:33 became 15:46)
        if e['change'] == 'gone':
            x = ends.get(e['key']) or {}
            known = x.get('closed') if x.get('gone') == e['ts'] else None
            h['ended'] = known or e['ts']; h['end_source'] = 'provider' if known else 'check'
        elif e['change'] == 'backfilled':  # seen only after it was resolved: the provider's own resolved_at
            h['ended'] = e.get('resolved_at') or e['ts']; h['_backfilled'] = True
            h['end_source'] = 'provider' if e.get('resolved_at') else 'check'
        else:
            h.pop('ended', None); h.pop('end_source', None)  # reopened
    rows, dropped, noise = [], 0, 0
    for h in inc.values():
        if is_noise(h.get('title', ''), h.get('sector')):
            noise += 1
            continue
        if h.pop('war_tied', None) or WAR.search(h.get('title', '') + ' ' + h.get('text', '')):
            dropped += 1
            continue
        s = iso(h['started'])
        said = clock_text(h['source'], h['title'] + ' . ' + (h.get('text') or ''))
        written = iso(u) if (u := h.pop('updated', None)) else None   # when the provider last edited the text
        h['started'] = s.strftime('%Y-%m-%dT%H:%MZ')
        if p := h.pop('posted', None) or old.get(h['key']):   # status-page record's own created_at; absent = unknown, not "live"
            p = iso(p); h['posted'] = p.strftime('%Y-%m-%dT%H:%MZ')
            if (late := round((p - s).total_seconds() / 60)) > 5: h['start_backdated_min'] = late
        if 'ended' in h:
            en = iso(h['ended'])
            h['ended'] = en.strftime('%Y-%m-%dT%H:%MZ')
            if h.get('posted_after'):   # backdated stamps: GitHub 17.12 has start = resolve = 16:00, its text says 15:58-16:06
                h['time_conflict'] = 'posted after the fact: the real times are in the provider text'
            elif h.pop('_backfilled', None) and abs((en - s).total_seconds()) < 60:
                # one stamp for both ends = posted afterwards, not a 0.0 h outage (10 rows, reported by Miyuki Kazuya 30.12)
                h['time_conflict'] = 'provider gives one timestamp for start and resolve: the real times are in the provider text'
            elif en < s:   # the provider's own start is after its own resolve time (OpenAI 30.11): no duration, say so
                h['time_conflict'] = 'provider start time is after its resolve time'
            elif start_clash(said, s, en):
                h['time_conflict'] = 'the start in the provider record contradicts the start in its text; the end is the same'
            elif window_before(said, s, written):   # 7 rows, 5 of them reported by Miyuki Kazuya 2.1.2027
                h['time_conflict'] = 'the outage window in the provider text ends before the record starts: start and end here are the life of the status post'
            else:
                h['hours'] = round((en - s).total_seconds() / 3600, 1)
        h.pop('_backfilled', None)
        if 'time_conflict' in h and window_backwards(h.get('text')):   # Miyuki Kazuya 2.1.2027: the general note said 'the real times are in the text'
            h['time_conflict'] = 'provider gives one timestamp for start and resolve, and the window in its text ends before it starts: no usable times' \
                if h.get('started') == h.get('ended') else 'the window in the provider text ends before it starts'
        if 'time_conflict' in h and (w := window(said)):
            x = window_text(said, written, s, iso(h['ended']))
            if x or w[4] == 'UTC': h['stated_hours'] = stated_hours(said)   # the provider's own window; shown, never counted in medians
            if x: h['stated_window'] = x
            if x and w[4] == 'CE_T':
                label = re.search(r'\bCES?T\b', h['text'])
                if label and label[0] != dated_window(said, written, s, iso(h['ended']))[0].astimezone(zone('CE_T')).tzname(): h['stated_note'] = WRONG_SEASON % label[0]
        h['text'] = (h.get('text') or '')[:400]
        rows.append(h)
    rows.sort(key=lambda r: r['started'], reverse=True)
    o = json.load(open(f'{W}/open.json'))
    d = {'checked': o['checked'][:16] + 'Z', 'since': min(r['first_seen'] for r in rows)[:10],
         'sources': watched(), 'with_incidents': sorted({r['source'] for r in rows}), 'incidents': rows, 'dropped_war_words': dropped, 'dropped_noise': noise}
    tmp = OUT + '.tmp'
    json.dump(d, open(tmp, 'w'), ensure_ascii=False, indent=1)
    os.replace(tmp, OUT)
    print(f'outage site export: {len(rows)} incidents ({sum("ended" not in r for r in rows)} open), {dropped} dropped by war-word rule, {noise} as one-coin/advisory noise; {sum(r.get("end_source") == "check" for r in rows)} ends inferred')


if __name__ == '__main__':
    main()
