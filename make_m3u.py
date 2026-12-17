import urllib.request, urllib.parse, json, os

HEADERS = {'User-Agent': 'Mozilla/5.0'}
BASE_URL = 'https://geil.to/live/catalog/live/channels.json'

def fetch_all():
    all_items = []
    cursor = None
    while True:
        url = BASE_URL + (f'?cursor={urllib.parse.quote(str(cursor))}' if cursor else '')
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=30) as res:
                data = json.loads(res.read().decode('utf-8'))
                batch = data.get('items', [])
                if not batch: break
                all_items.extend(batch)
                cursor = data.get('nextCursor')
                if not cursor: break
        except: break
    return all_items

def main():
    final_content = '#EXTM3U refresh=1 cache=0\n'
    seen = set()
    
    items = fetch_all()
    
    for ch in items:
        name = ch.get('name', 'Unknown')
        url_link = ch.get('url', '')
        
        if name not in seen and url_link:
            seen.add(name)
            logo = ch.get('images', {}).get('logo', '')
            final_content += f'#EXTINF:-1 tvg-logo="{logo}",{name}\n{url_link}\n'

    token = os.environ.get('GIST_TOKEN')
    if token:
        payload = json.dumps({'files': {'playlist.m3u': {'content': final_content}}}).encode('utf-8')
        req = urllib.request.Request('https://api.github.com/gists/828a483b08a0fb434710fb36e122368f', data=payload, headers={'Authorization': f'Bearer {token}', 'Content-Type': 'application/json', 'User-Agent': 'Minis'}, method='PATCH')
        urllib.request.urlopen(req)

if __name__ == '__main__': main()
