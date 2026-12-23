"""After each deploy, tell Bing (and other IndexNow engines) which pages changed in the last 3 days."""
import json, re, time, urllib.request
from datetime import datetime, timedelta, timezone

SITE = 'https://arltv.pk'
KEY = '6d0d064a1225a2f2143ed2c2ae39e4f6'
time.sleep(30)  # give GitHub Pages a moment to serve the new build
xml = open('_site/sitemap.xml', encoding='utf8').read()  # built in this job, same as the live one
cut = datetime.now(timezone.utc) - timedelta(days=3)
urls = [u for u, d in re.findall(r'<loc>(.*?)</loc><lastmod>(.*?)</lastmod>', xml) if datetime.fromisoformat(d) >= cut]
if not urls:
    print('nothing new'); raise SystemExit
body = json.dumps({'host': 'arltv.pk', 'key': KEY, 'keyLocation': f'{SITE}/{KEY}.txt', 'urlList': urls[:1000]}).encode()
req = urllib.request.Request('https://api.indexnow.org/indexnow', data=body, headers={'Content-Type': 'application/json; charset=utf-8'})
try:
    print('IndexNow', urllib.request.urlopen(req, timeout=30).status, len(urls), 'urls')
except Exception as e:
    print('IndexNow failed (site is still live):', e)
