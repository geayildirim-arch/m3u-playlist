import urllib.request, urllib.parse, json, os, time

HEADERS = {'User-Agent': 'Mozilla/5.0'}
BASE_URL = 'http://131.123.43.89/live/catalog/live/channels.json'

def fetch_all():
    all_items = []
    cursor = None
    while True:
        # Cursor varsa ekle, yoksa başlangıç
        url = BASE_URL + (f'?cursor={urllib.parse.quote(cursor)}' if cursor else '')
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
    
    # 1. Tüm kanalları çek
    items = fetch_all()
    
    # 2. Hiçbir filtreleme yapmadan hepsini ekle
    for ch in items:
        name = ch.get('name', 'Unknown')
        stream = ch.get('url', '')
        # Linkleri tazelemek için zaman damgası ekle
        stream += ("&" if "?" in stream else "?") + f"_t={int(time.time())}"
        
        # Logo ve isim
        logo = ch.get('images', {}).get('logo', '')
        final_content += f'#EXTINF:-1 tvg-logo="{logo}",{name}\n{stream}\n'
    
    # 3. Gist'e gönder
    token = os.environ.get('GIST_TOKEN')
    if token:
        payload = json.dumps({'files': {'playlist.m3u': {'content': final_content}}}).encode('utf-8')
        req = urllib.request.Request('https://api.github.com/gists/828a483b08a0fb434710fb36e122368f', data=payload, headers={'Authorization': f'Bearer {token}', 'Content-Type': 'application/json', 'User-Agent': 'Minis'}, method='PATCH')
        urllib.request.urlopen(req)

if __name__ == '__main__': main()
