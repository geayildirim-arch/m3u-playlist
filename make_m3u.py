import urllib.request, urllib.parse, json, os, time

HEADERS = {'User-Agent': 'Mozilla/5.0'}

def get_group(name):
    n = name.lower()
    if any(x in n for x in ['bein', 'spor', 'smart', 's sport', 'dazn', 'tivibu', 'nba', 'trt spor']): return 'TR: Spor'
    if any(x in n for x in ['sinema', 'movie', 'film', 'dizi', 'netflix', 'blutv']): return 'TR: Film & Dizi'
    if any(x in n for x in ['haber', 'ntv', 'trt haber', 'cnn', 'habertürk', 'global', 'sözcü', 'halk']): return 'TR: Haber'
    if any(x in n for x in ['trt 1', 'kanal d', 'atv', 'show', 'star', 'tv8', 'now', 'fox', 'kanal 7']): return 'TR: Ulusal'
    if any(x in n for x in ['nat geo', 'discovery', 'history', 'belgesel']): return 'TR: Belgesel'
    if any(x in n for x in ['cartoon', 'nick', 'disney', 'cocuk', 'baby', 'minika']): return 'TR: Çocuk'
    return 'TR: Diğer'

def main():
    final_content = '#EXTM3U refresh=1 cache=0\n'
    seen = set()
    
    # 1. MediaHub (Sadece TR Etiketliler)
    try:
        url = 'http://131.123.43.89/live/catalog/live/channels.json'
        with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=20) as res:
            items = json.loads(res.read().decode('utf-8')).get('items', [])
            for ch in items:
                tags = [t.lower() for t in ch.get('tags', [])]
                if 'turkey' in tags or 'tr' in tags:
                    name = ch.get('name', 'Unknown')
                    if name not in seen:
                        seen.add(name)
                        stream = ch.get('url', '') + ("&" if "?" in ch.get('url', '') else "?") + f"_t={int(time.time())}"
                        final_content += f'#EXTINF:-1 group-title="{get_group(name)}" tvg-logo="{ch.get("images", {}).get("logo", "")}",{name}\n{stream}\n'
    except: pass

    # 2. IPTV-Org (Sadece TR listesi)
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
