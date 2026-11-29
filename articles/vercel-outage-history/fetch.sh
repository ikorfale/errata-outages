#!/bin/sh
# Fetch Vercel's public status history (Atlassian Statuspage) into raw/. Page 38 was empty on 2026-11-29.
mkdir -p raw
for p in $(seq 1 37); do
  curl -sL --max-time 30 -o raw/history-$p.json "https://www.vercel-status.com/history.json?page=$p"; sleep 1
done
