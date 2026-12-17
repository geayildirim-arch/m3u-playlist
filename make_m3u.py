import urllib.request, urllib.parse, json, os, time
from concurrent.futures import ThreadPoolExecutor, as_completed

HEADERS = {'User-Agent': 'Mozilla/5.0'}

# İki kaynağı da zorla çekecek hale getirdik
SOURCES = [
    ('https://vavoo.to/live/catalog/live/channels.json?region=TR&language=tr', 'https://vavoo.to/live/resolve?region=TR&language=tr&url='),
    ('http://131.123.43.89/live/catalog/live/channels.json?region=TR&language=tr', 'http://131.123.43.89/live/resolve?region=TR&language=tr&url=')
]

def resolve_url(url, base_resolve):
    try:
        req = urllib.request.Request(base_resolve + urllib.parse.quote(url, safe=''), headers=HEADERS)
        with urllib.request.urlopen(req, timeout=10) as res:
            data = json.loads(res.read().decode('utf-8'))
            if data.get('url'):
                return data.get('url').replace("/hls/", "/hls/index.m3u8?t=" + str(int(time.time())) + "&")
    except: return None
    return None

def main():
    final_content = '#EXTM3U refresh=1 cache=0\n'
    seen_names = set() # Kanal tekrarını önlemek için

    for cat_url, res_url in SOURCES:
        try:
            with urllib.request.urlopen(urllib.request.Request(cat_url, headers=HEADERS), timeout=15) as res:
                items = json.loads(res.read().decode('utf-8')).get('items', [])
                for ch in items:
                    name = ch.get('name', 'Unknown')
                    if name in seen_names: continue
                    
                    if 'turkey' in [t.lower() for t in ch.get('tags', [])]:
                        stream = resolve_url(ch.get('url'), res_url)
                        if stream:
                            seen_names.add(name)
                            final_content += f'#EXTINF:-1 tvg-logo="{ch.get("images", {}).get("logo", "")}",{name}\n{stream}\n'
        except: continue

    token = os.environ.get('GIST_TOKEN')
    if token:
        payload = json.dumps({'files': {'playlist.m3u': {'content': final_content}}}).encode('utf-8')
        req = urllib.request.Request('https://api.github.com/gists/828a483b08a0fb434710fb36e122368f', data=payload, headers={'Authorization': f'Bearer {token}', 'Content-Type': 'application/json', 'User-Agent': 'Minis'}, method='PATCH')
        urllib.request.urlopen(req)

if __name__ == '__main__': main()
