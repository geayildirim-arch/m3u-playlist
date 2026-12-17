import urllib.request, urllib.parse, json, os, time

HEADERS = {'User-Agent': 'Mozilla/5.0'}

def get_group(name):
    n = name.lower()
    if any(x in n for x in ['bein', 'spor', 'smart', 's sport', 'dazn', 'tivibu', 'nba']): return 'TR: Spor'
    if any(x in n for x in ['sinema', 'movie', 'film', 'dizi', 'netflix', 'blutv']): return 'TR: Film & Dizi'
    if any(x in n for x in ['haber', 'ntv', 'trt haber', 'cnn', 'habertürk', 'global', 'sözcü', 'halk']): return 'TR: Haber'
    if any(x in n for x in ['trt 1', 'kanal d', 'atv', 'show', 'star', 'tv8', 'now', 'fox']): return 'TR: Ulusal'
    if any(x in n for x in ['nat geo', 'discovery', 'history', 'belgesel']): return 'TR: Belgesel'
    if any(x in n for x in ['cartoon', 'nick', 'disney', 'cocuk', 'baby', 'minika']): return 'TR: Çocuk'
    return 'TR: Diğer'

def fetch_all_pages(cat_url):
    all_items = []
    cursor = None
    while True:
        # Cursor varsa ekle, yoksa başlangıç
        url = cat_url + (f'?cursor={urllib.parse.quote(str(cursor))}' if cursor else '?')
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=20) as res:
                data = json.loads(res.read().decode('utf-8'))
                batch = data.get('items', [])
                if not batch: break
                all_items.extend(batch)
                cursor = data.get('nextCursor')
                if not cursor: break # Sayfalama bitti
        except: break
    return all_items

def main():
    final_content = '#EXTM3U refresh=1 cache=0\n'
    seen = set()
    
    # 1. Kaynaklar (Vavoo + MediaHub) - Sayfalama destekli
    sources = [
        'https://vavoo.to/live/catalog/live/channels.json', 
        'http://131.123.43.89/live/catalog/live/channels.json'
    ]
    
    for url in sources:
        items = fetch_all_pages(url)
        for ch in items:
            name = ch.get('name', 'Unknown')
            # Hem Vavoo hem MediaHub için Türkçe filtreleme
            if name not in seen and any(kw in name.lower() for kw in ['tr', 'türk', 'turkey', 'turkish']):
                seen.add(name)
                stream = ch.get('url', '') + ("&" if "?" in ch.get('url', '') else "?") + f"_t={int(time.time())}"
                group = get_group(name)
                final_content += f'#EXTINF:-1 group-title="{group}" tvg-logo="{ch.get("images", {}).get("logo", "")}",{name}\n{stream}\n'

    # 2. Kaynak (IPTV-Org Türkiye)
    try:
        with urllib.request.urlopen('https://iptv-org.github.io/iptv/countries/tr.m3u', timeout=15) as res:
            lines = res.read().decode('utf-8').splitlines()
            for i in range(len(lines)):
                if lines[i].startswith('#EXTINF') and i+1 < len(lines):
                    name = lines[i].split(',')[-1]
                    if name not in seen:
                        seen.add(name)
                        final_content += f'{lines[i].replace("#EXTINF:-1", "#EXTINF:-1 group-title=\""+get_group(name)+"\"")}\n{lines[i+1]}\n'
    except: pass

    token = os.environ.get('GIST_TOKEN')
    if token:
        payload = json.dumps({'files': {'playlist.m3u': {'content': final_content}}}).encode('utf-8')
        req = urllib.request.Request('https://api.github.com/gists/828a483b08a0fb434710fb36e122368f', data=payload, headers={'Authorization': f'Bearer {token}', 'Content-Type': 'application/json', 'User-Agent': 'Minis'}, method='PATCH')
        urllib.request.urlopen(req)

if __name__ == '__main__': main()
