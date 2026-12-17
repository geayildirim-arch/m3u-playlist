import urllib.request, urllib.parse, json, os, time
from concurrent.futures import ThreadPoolExecutor, as_completed

HEADERS = {'User-Agent': 'Mozilla/5.0'}

def resolve_url(url, base_resolve):
    try:
        req = urllib.request.Request(base_resolve + urllib.parse.quote(url, safe=''), headers=HEADERS)
        with urllib.request.urlopen(req, timeout=8) as res:
            data = json.loads(res.read().decode('utf-8'))
            if data.get('url'):
                return data.get('url').replace("/hls/", "/hls/index.m3u8?t=" + str(int(time.time())) + "&")
    except: return None
    return None

def get_group(name):
    n = name.lower()
    if any(x in n for x in ['bein', 'spor', 'smart', 's sport', 'dazn', 'tivibu', 'nba']): return 'TR: Spor'
    if any(x in n for x in ['sinema', 'movie', 'film', 'dizi', 'netflix', 'blutv']): return 'TR: Film & Dizi'
    if any(x in n for x in ['haber', 'ntv', 'trt haber', 'cnn', 'habertürk', 'global', 'sözcü', 'halk']): return 'TR: Haber'
    if any(x in n for x in ['trt 1', 'kanal d', 'atv', 'show', 'star', 'tv8', 'now']): return 'TR: Ulusal'
    if any(x in n for x in ['nat geo', 'discovery', 'history', 'belgesel']): return 'TR: Belgesel'
    if any(x in n for x in ['cartoon', 'nick', 'disney', 'cocuk', 'baby']): return 'TR: Çocuk'
    return 'TR: Diğer'

def main():
    final_content = '#EXTM3U refresh=1 cache=0\n'
    seen = set()
    
    # 1. Vavoo (Tüm arşivi tara, TR olanları al)
    try:
        url = 'https://vavoo.to/live/catalog/live/channels.json'
        with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=20) as res:
            items = json.loads(res.read().decode('utf-8')).get('items', [])
            tasks = [(i, 'https://vavoo.to/live/resolve?url=') for i in items]
            with ThreadPoolExecutor(max_workers=50) as ex:
                futures = {ex.submit(resolve_url, t[0].get('url'), t[1]): t[0] for t in tasks}
                for f in as_completed(futures):
                    stream = f.result()
                    ch = futures[f]
                    name = ch.get('name', 'Unknown')
                    if stream and name not in seen and 'turkey' in [t.lower() for t in ch.get('tags', [])]:
                        seen.add(name)
                        final_content += f'#EXTINF:-1 group-title="{get_group(name)}" tvg-logo="{ch.get("images", {}).get("logo", "")}",{name}\n{stream}\n'
    except: pass

    # 2. IPTV-Org (Garantili TR listesi)
    try:
        with urllib.request.urlopen('https://iptv-org.github.io/iptv/countries/tr.m3u', timeout=15) as res:
            lines = res.read().decode('utf-8').splitlines()
            for i in range(len(lines)):
                if lines[i].startswith('#EXTINF'):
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
