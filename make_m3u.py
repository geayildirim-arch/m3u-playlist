import urllib.request
import urllib.parse
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from collections import defaultdict

# Kaynaklar
BASE_CATALOG = 'https://vavoo.to/live/catalog/live/channels.json?region=TR&language=tr'
BASE_RESOLVE = 'https://vavoo.to/live/resolve?region=TR&language=tr&url='
HEADERS = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'}

def resolve_channel(ch):
    play_url = ch.get('url')
    if not play_url: return None
    try:
        req = urllib.request.Request(BASE_RESOLVE + urllib.parse.quote(play_url, safe=''), headers=HEADERS)
        with urllib.request.urlopen(req, timeout=10) as res:
            data = json.loads(res.read().decode('utf-8'))
            if data.get('url'):
                # Zaman damgasını linke gömerek Vavoo'nun 410 hatasını aşan dinamik link
                return (ch, data.get('url') + ("&" if "?" in data.get('url') else "?") + f"_t={int(time.time())}")
    except: return None
    return None

def fetch_channels():
    try:
        req = urllib.request.Request(BASE_CATALOG, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=15) as res:
            return json.loads(res.read().decode('utf-8')).get('items', [])
    except: return []

def main():
    print("Kanallar çekiliyor...")
    channels = fetch_channels()
    
    resolved = []
    print(f"{len(channels)} kanal çözülüyor...")
    with ThreadPoolExecutor(max_workers=20) as ex:
        futures = [ex.submit(resolve_channel, ch) for ch in channels if 'turkey' in [t.lower() for t in ch.get('tags', [])]]
        for f in as_completed(futures):
            res = f.result()
            if res: resolved.append(res)
    
    # M3U Dosyası Oluştur
    content = '#EXTM3U refresh=1 cache=0\n'
    for ch, stream_url in resolved:
        name = ch.get('name', 'Unknown')
        logo = ch.get('images', {}).get('logo', '')
        content += f'#EXTINF:-1 tvg-logo="{logo}",{name}\n{stream_url}\n'
    
    # Gist Güncelleme
    token = os.environ.get('GIST_TOKEN')
    gist_id = '828a483b08a0fb434710fb36e122368f'
    if token:
        payload = json.dumps({'files': {'playlist.m3u': {'content': content}}}).encode('utf-8')
        req = urllib.request.Request(
            f'https://api.github.com/gists/{gist_id}',
            data=payload,
            headers={'Authorization': f'Bearer {token}', 'Content-Type': 'application/json', 'User-Agent': 'Minis'},
            method='PATCH'
        )
        urllib.request.urlopen(req).read()
        print("Gist başarıyla mühürlendi!")

if __name__ == '__main__': main()
