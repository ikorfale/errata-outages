"""OpenAI incident starts for Sep-Oct 2026: RSS lists incidents (pubDate = last update), each incident page embeds
start_at / published_at (backdated). start = min over those in the page. Polite: 2 s between requests."""
import re, sys, time, json, subprocess, xml.etree.ElementTree as ET, datetime as dt, os
import os; H = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'hist'); UA = 'errata-outage-watch/0.1 (+https://errata.page)'
items = list(ET.parse(f'{H}/openai.rss').getroot().iter('item')); out = []
for it in items:
    link = it.findtext('link'); iid = link.rstrip('/').split('/')[-1]; f = f'{H}/openai_pages/{iid}.html'
    if not os.path.exists(f):
        subprocess.run(['curl', '-s', '-A', UA, '-m', '30', '-o', f, link.replace('.com//', '.com/')]); time.sleep(2)
    s = open(f, encoding='utf8', errors='replace').read()
    ts = re.findall(r'\\"(?:start_at|published_at)\\":\\"(20\d\d-\d\d-\d\dT\d\d:\d\d:\d\d)(?:\.\d+)?Z', s)
    out.append(dict(id=iid, title=it.findtext('title'), last=it.findtext('pubDate'), start=(min(ts) + 'Z') if ts else None, n_ts=len(ts)))
json.dump(out, open(f'{H}/openai_starts.json', 'w'), indent=0); print(len(out), 'items,', sum(1 for o in out if o['start']), 'with start')
