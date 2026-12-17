import urllib.request, urllib.parse, json, os, time

HEADERS = {'User-Agent': 'Mozilla/5.0'}

def fetch_all():
    all_items = []
    cursor = None
    while True:
        url = 'http://131.123.43.89/live/catalog/live/channels.json'
        if cursor:
            url += f'?cursor={urllib.parse.quote(cursor)}'
        
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=20) as res:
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
    items = fetch_all()
    
    # Türkçe filtreleme anahtar kelimeleri
    keywords = ['tr', 'türk', 'turkey', 'turkish', 'turkiye', 'türkiye']
    
    for ch in items:
        name = ch.get('name', '')
        tags = [t.lower() for t in ch.get('tags', [])]
        
        # Filtre: İsimde veya etiketlerde Türkçe bir kelime varsa ekle
        if any(k in name.lower() or k in tags for k in keywords):
            stream = ch.get('url', '')
            # Zaman damgası ekle
            stream += ("&" if "?" in stream else "?") + f"_t={int(time.time())}"
            final_content += f'#EXTINF:-1 group-title="TR: Genel",tvg-logo="{ch.get("images", {}).get("logo", "")}",{name}\n{stream}\n'

    token = os.environ.get('GIST_TOKEN')
    if token:
        payload = json.dumps({'files': {'playlist.m3u': {'content': final_content}}}).encode('utf-8')
        req = urllib.request.Request('https://api.github.com/gists/828a483b08a0fb434710fb36e122368f', data=payload, headers={'Authorization': f'Bearer {token}', 'Content-Type': 'application/json', 'User-Agent': 'Minis'}, method='PATCH')
        urllib.request.urlopen(req)

if __name__ == '__main__': main()
