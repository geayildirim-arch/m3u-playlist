import urllib.request, urllib.parse, json, os, time
from concurrent.futures import ThreadPoolExecutor, as_completed

HEADERS = {'User-Agent': 'Mozilla/5.0'}

def get_group(name):
    n = name.lower()
    if any(x in n for x in ['bein', 'spor', 'smart', 's sport', 'dazn', 'tivibu', 'nba']): return 'TR: Spor'
    if any(x in n for x in ['sinema', 'movie', 'film', 'dizi', 'netflix', 'blutv']): return 'TR: Film & Dizi'
    if any(x in n for x in ['haber', 'ntv', 'trt haber', 'cnn', 'habertürk', 'global', 'sözcü', 'halk']): return 'TR: Haber'
    if any(x in n for x in ['trt 1', 'kanal d', 'atv', 'show', 'star', 'tv8', 'now']): return 'TR: Ulusal'
    return 'TR: Diğer'

def fetch_mediahub():
    # MediaHub, tek bir çağrıda yüzlerce kanal döndürür
    url = 'http://131.123.43.89/live/catalog/live/channels.json'
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=20) as res:
            return json.loads(res.read().decode('utf-8')).get('items', [])
    except: return []

def main():
    final_content = '#EXTM3U refresh=1 cache=0\n'
    seen = set()
    
    # MediaHub'dan tüm listeyi çek
    items = fetch_mediahub()
    
    for ch in items:
        name = ch.get('name', 'Unknown')
        stream = ch.get('url', '')
        if name not in seen and stream:
            seen.add(name)
            # MediaHub linklerine zaman damgası ekleyerek tazeliyoruz
            stream += ("&" if "?" in stream else "?") + f"_t={int(time.time())}"
            group = get_group(name)
            final_content += f'#EXTINF:-1 group-title="{group}" tvg-logo="{ch.get("images", {}).get("logo", "")}",{name}\n{stream}\n'
    
    # IPTV-Org ile listeyi 1000'e tamamla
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

    # Gist Güncelleme
    token = os.environ.get('GIST_TOKEN')
    if token:
        payload = json.dumps({'files': {'playlist.m3u': {'content': final_content}}}).encode('utf-8')
        req = urllib.request.Request('https://api.github.com/gists/828a483b08a0fb434710fb36e122368f', data=payload, headers={'Authorization': f'Bearer {token}', 'Content-Type': 'application/json', 'User-Agent': 'Minis'}, method='PATCH')
        urllib.request.urlopen(req)

if __name__ == '__main__': main()
