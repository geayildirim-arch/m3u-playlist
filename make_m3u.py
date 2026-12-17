import urllib.request, urllib.parse, json, os, time
from concurrent.futures import ThreadPoolExecutor, as_completed

HEADERS = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'}

def resolve_url(url, base_resolve):
    try:
        req = urllib.request.Request(base_resolve + urllib.parse.quote(url, safe=''), headers=HEADERS)
        with urllib.request.urlopen(req, timeout=10) as res:
            data = json.loads(res.read().decode('utf-8'))
            if data.get('url'):
                return data.get('url').replace("/hls/", "/hls/index.m3u8?t=" + str(int(time.time())) + "&")
    except: return None
    return None

def fetch_all_channels(cat_url, res_url):
    all_channels = []
    cursor = None
    while True:
        url = cat_url + (f'&cursor={urllib.parse.quote(str(cursor))}' if cursor else '')
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=15) as res:
                data = json.loads(res.read().decode('utf-8'))
                items = data.get('items', [])
                if not items: break
                for ch in items:
                    if 'turkey' in [t.lower() for t in ch.get('tags', [])]:
                        all_channels.append((ch, res_url))
                cursor = data.get('nextCursor')
                if not cursor: break
        except: break
    return all_channels

def main():
    final_content = '#EXTM3U refresh=1 cache=0\n'
    seen_names = set()
    
    # Kaynaklar
    sources = [
        ('https://vavoo.to/live/catalog/live/channels.json?region=TR&language=tr', 'https://vavoo.to/live/resolve?region=TR&language=tr&url='),
        ('http://131.123.43.89/live/catalog/live/channels.json?region=TR&language=tr', 'http://131.123.43.89/live/resolve?region=TR&language=tr&url=')
    ]
    
    all_tasks = []
    for cat, res in sources:
        all_tasks.extend(fetch_all_channels(cat, res))
        
    with ThreadPoolExecutor(max_workers=20) as ex:
        futures = {ex.submit(resolve_url, ch[0].get('url'), ch[1]): ch for ch in all_tasks}
        for f in as_completed(futures):
            stream = f.result()
            ch = futures[f][0]
            name = ch.get('name', 'Unknown')
            if stream and name not in seen_names:
                seen_names.add(name)
                final_content += f'#EXTINF:-1 tvg-logo="{ch.get("images", {}).get("logo", "")}",{name}\n{stream}\n'

    token = os.environ.get('GIST_TOKEN')
    if token:
        payload = json.dumps({'files': {'playlist.m3u': {'content': final_content}}}).encode('utf-8')
        req = urllib.request.Request('https://api.github.com/gists/828a483b08a0fb434710fb36e122368f', data=payload, headers={'Authorization': f'Bearer {token}', 'Content-Type': 'application/json', 'User-Agent': 'Minis'}, method='PATCH')
        urllib.request.urlopen(req)

if __name__ == '__main__': main()
