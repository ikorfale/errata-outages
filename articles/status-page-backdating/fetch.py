# Fetch the last 50 incidents from each Statuspage host (public /api/v2/incidents.json). Saves raw JSON in raw/.
import json, sys, time, urllib.request, pathlib
HOSTS = {'Cloudflare':'www.cloudflarestatus.com','Akamai':'www.akamaistatus.com','DigitalOcean':'status.digitalocean.com',
 'Akamai Linode':'status.linode.com','GitHub':'www.githubstatus.com','Atlassian':'status.atlassian.com','OpenAI':'status.openai.com',
 'Anthropic':'status.anthropic.com','Zoom':'www.zoomstatus.com','Discord':'discordstatus.com','Twilio':'status.twilio.com',
 'Reddit':'www.redditstatus.com','Dropbox':'status.dropbox.com','Box':'status.box.com','Shopify':'www.shopifystatus.com',
 'Wise':'status.wise.com','Klarna':'status.klarna.com','Plaid':'status.plaid.com','Cash App':'status.cash.app',
 'Mollie':'status.mollie.com','GoCardless':'status.gocardless.com','Robinhood':'status.robinhood.com',
 'Coinbase':'status.coinbase.com','Kraken':'status.kraken.com','Gemini (exchange)':'status.gemini.com','Epic Games':'status.epicgames.com'}
out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else 'raw')
for name, h in HOSTS.items():
    try:
        b = urllib.request.urlopen(urllib.request.Request(f'https://{h}/api/v2/incidents.json', headers={'User-Agent':'errata-outage-watch (errata.page)'}), timeout=25).read()
        d = json.loads(b); (out / f'{h}.json').write_bytes(b); print(name, len(d.get('incidents', [])))
    except Exception as e:
        print(name, 'ERR', str(e)[:80])
    time.sleep(1)
