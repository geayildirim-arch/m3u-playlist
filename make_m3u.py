import urllib.request, json, os

HEADERS = {'User-Agent': 'Mozilla/5.0'}

SOURCES = [
    'https://geil.to/live/catalog/live/channels.json',
    'http://131.123.43.89/live/catalog/live/channels.json'
]

def get_group(name):
    n = name.lower()
    if any(x in n for x in ['bein', 'spor', 'smart', 's sport', 'dazn', 'tivibu', 'nba']): return 'TR: Spor'
    if any(x in n for x in ['sinema', 'movie', 'film', 'dizi', 'netflix', 'blutv']): return 'TR: Film & Dizi'
    if any(x in n for x in ['haber', 'ntv', 'trt haber', 'cnn', 'habertürk', 'global']): return 'TR: Haber'
    if any(x in n for x in ['trt 1', 'kanal d', 'atv', 'show', 'star', 'tv8', 'now']): return 'TR: Ulusal'
    if any(x in n for x in ['nat geo', 'discovery', 'history', 'belgesel']): return 'TR: Belgesel'
    if any(x in n for x in ['cartoon', 'nick', 'disney', 'cocuk', 'baby']): return 'TR: Çocuk'
    return 'TR: Diğer'

def main():
    final_content = '#EXTM3U refresh=1 cache=0\n'
    seen = set()
    
    for url in SOURCES:
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=20) as res:
                items = json.loads(res.read().decode('utf-8')).get('items', [])
                for ch in items:
                    name = ch.get('name', '')
                    url_link = ch.get('url', '')
                    # Sadece Türkçe olanları al
                    if any(kw in name.lower() for kw in ['tr', 'türk', 'turkey', 'turkish']):
                        if name not in seen and url_link:
                            seen.add(name)
                            final_content += f'#EXTINF:-1 group-title="{get_group(name)}",{name}\n{url_link}\n'
        except: continue

    token = os.environ.get('GIST_TOKEN')
    if token:
        payload = json.dumps({'files': {'playlist.m3u': {'content': final_content}}}).encode('utf-8')
        req = urllib.request.Request('https://api.github.com/gists/828a483b08a0fb434710fb36e122368f', data=payload, headers={'Authorization': f'Bearer {token}', 'Content-Type': 'application/json', 'User-Agent': 'Minis'}, method='PATCH')
        urllib.request.urlopen(req)

if __name__ == '__main__': main()
