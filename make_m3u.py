import urllib.request, urllib.parse, json, os, time
from concurrent.futures import ThreadPoolExecutor, as_completed

HEADERS = {'User-Agent': 'Mozilla/5.0'}

def resolve_url(url, base_resolve):
    try:
        req = urllib.request.Request(base_resolve + urllib.parse.quote(url, safe=''), headers=HEADERS)
        with urllib.request.urlopen(req, timeout=10) as res:
            data = json.loads(res.read().decode('utf-8'))
            if data.get('url'):
                return data.get('url').replace("/hls/", "/hls/index.m3u8?t=" + str(int(time.time())) + "&")
    except: return None
    return None

def get_group(name):
    n = name.lower()
    if any(x in n for x in ['bein', 'spor', 'smart', 's sport', 'dazn', 'tivibu', 'nba']): return 'TR: Spor'
    if any(x in n for x in ['sinema', 'movie', 'film', 'dizi', 'netflix', 'blutv']): return 'TR: Film & Dizi'
    if any(x in n for x in ['haber', 'ntv', 'trt haber', 'cnn', 'habertürk', 'global']): return 'TR: Haber'
    if any(x in n for x in ['trt 1', 'kanal d', 'atv', 'show', 'star', 'tv8', 'now']): return 'TR: Ulusal'
    if any(x in n for x in ['nat geo', 'discovery', 'history', 'belgesel']): return 'TR: Belgesel'
    if any(x in n for x in ['cartoon', 'nick', 'disney', 'cocuk', 'baby']): return 'TR: Çocuk'
    return 'TR: Diğer'

def fetch_all(cat_url, res_url):
    items = []
    cursor = None
    while True:
        url = cat_url + (f'&cursor={urllib.parse.quote(str(cursor))}' if cursor else '')
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=15) as res:
                data = json.loads(res.read().decode('utf-8'))
                batch = data.get('items', [])
                if not batch: break
                items.extend(batch)
                cursor = data.get('nextCursor')
                if not cursor or len(items) > 1500: break
        except: break
    return [(i, res_url) for i in items if 'turkey' in [t.lower() for t in i.get('tags', [])]]

def main():
    final_content = '#EXTM3U refresh=1 cache=0\n'
    seen = set()
    sources = [
        ('https://vavoo.to/live/catalog/live/channels.json?region=TR&language=tr', 'https://vavoo.to/live/resolve?region=TR&language=tr&url='),
        ('http://131.123.43.89/live/catalog/live/channels.json?region=TR&language=tr', 'http://131.123.43.89/live/resolve?region=TR&language=tr&url=')
    ]
    
    tasks = []
    for cat, res in sources: tasks.extend(fetch_all(cat, res))
        
    with ThreadPoolExecutor(max_workers=30) as ex:
        futures = {ex.submit(resolve_url, t[0].get('url'), t[1]): t[0] for t in tasks}
        for f in as_completed(futures):
            stream = f.result()
            ch = futures[f]
            name = ch.get('name', 'Unknown')
            if stream and name not in seen:
                seen.add(name)
                group = get_group(name)
                final_content += f'#EXTINF:-1 group-title="{group}" tvg-logo="{ch.get("images", {}).get("logo", "")}",{name}\n{stream}\n'

    token = os.environ.get('GIST_TOKEN')
    if token:
        payload = json.dumps({'files': {'playlist.m3u': {'content': final_content}}}).encode('utf-8')
        req = urllib.request.Request('https://api.github.com/gists/828a483b08a0fb434710fb36e122368f', data=payload, headers={'Authorization': f'Bearer {token}', 'Content-Type': 'application/json', 'User-Agent': 'Minis'}, method='PATCH')
        urllib.request.urlopen(req)

if __name__ == '__main__': main()
