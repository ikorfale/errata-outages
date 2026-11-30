#!/bin/sh
# Fetch Discord's public status history (Atlassian Statuspage, discordstatus.com) into raw/ until a page has no incidents.
mkdir -p raw
p=1
while [ $p -le 60 ]; do
  curl -sL --max-time 30 -A 'errata-outage-watch (errata.page)' -o raw/history-$p.json "https://discordstatus.com/history.json?page=$p"
  n=$(python3 -c "import json,sys;print(sum(len(m['incidents']) for m in json.load(open(sys.argv[1]))['months']))" raw/history-$p.json)
  echo "page $p: $n"; [ "$n" = 0 ] && break
  p=$((p+1)); sleep 1
done
