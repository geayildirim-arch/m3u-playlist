import urllib.request, urllib.parse, json, os, time
from concurrent.futures import ThreadPoolExecutor, as_completed

HEADERS = {'User-Agent': 'Mozilla/5.0'}
BASE_CATALOG = 'https://geil.to/live/catalog/live/channels.json'
BASE_RESOLVE = 'https://geil.to/live/resolve?url='

def resolve_channel(ch):
    play_url = ch.get('url')
    if not play_url: return None
    resolve_url_target = BASE_RESOLVE + urllib.parse.quote(play_url, safe='')
    try:
        req = urllib.request.Request(resolve_url_target, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=8) as res:
            data = json.loads(res.read().decode('utf-8'))
            stream_url = data.get('url')
            if stream_url:
                # Canlı bilet (zaman damgası) ekleyerek tazeliyoruz
                sep = "&" if "?" in stream_url else "?"
                final_stream = stream_url + sep + f"_t={int(time.time())}"
                return (ch, final_stream)
    except: pass
    return None

def fetch_all_meta():
    all_items = []
    cursor = None
    while True:
        url = BASE_CATALOG + (f'?cursor={urllib.parse.quote(str(cursor))}' if cursor else '')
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
    print("1. Tüm kanal listesi (meta) çekiliyor...")
    items = fetch_all_meta()
    print(f"Toplam {len(items)} kanal meta verisi alındı. Canlı yayın linkleri çözülüyor (Resolve)...")
    
    resolved = []
    # 50 iş parçacığı (threads) ile şimşek hızında bilet çözme işlemi
    with ThreadPoolExecutor(max_workers=50) as ex:
        futures = {ex.submit(resolve_channel, ch): ch for ch in items}
        for f in as_completed(futures):
            res = f.result()
            if res: resolved.append(res)
            
    print(f"Başarıyla çözülen kanal sayısı: {len(resolved)}")
    
    final_content = '#EXTM3U refresh=1 cache=0\n'
    seen = set()
    
    for ch, stream_url in resolved:
        name = ch.get('name', 'Unknown')
        if name not in seen:
            seen.add(name)
            logo = ch.get('images', {}).get('logo', '')
            final_content += f'#EXTINF:-1 tvg-logo="{logo}",{name}\n{stream_url}\n'

    token = os.environ.get('GIST_TOKEN')
    gist_id = '828a483b08a0fb434710fb36e122368f'
    if token:
        payload = json.dumps({'files': {'playlist.m3u': {'content': final_content}}}).encode('utf-8')
        req = urllib.request.Request(
            f'https://api.github.com/gists/{gist_id}',
            data=payload,
            headers={'Authorization': f'Bearer {token}', 'Content-Type': 'application/json', 'User-Agent': 'Minis'},
            method='PATCH'
        )
        urllib.request.urlopen(req)
        print("Gist başarıyla mühürlendi ve canlı linklerle güncellendi!")

if __name__ == '__main__': main()
