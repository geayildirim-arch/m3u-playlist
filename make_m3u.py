import urllib.request
import urllib.parse
import json
import os
from concurrent.futures import ThreadPoolExecutor, as_completed

BASE_CATALOG = 'http://131.123.43.89/live/catalog/live/channels.json?region=TR&language=tr&sort=trending'
BASE_RESOLVE = 'http://131.123.43.89/live/resolve?region=TR&language=tr&url='
HEADERS = {'User-Agent': 'Mozilla/5.0'}

def fetch_tr_channels(max_pages=40):
    cursor = None
    tr_channels = []
    seen_ids = set()
    pages = 0
    while True:
        url = BASE_CATALOG + (f'&cursor={urllib.parse.quote(str(cursor))}' if cursor else '')
        req = urllib.request.Request(url, headers=HEADERS)
        data = json.loads(urllib.request.urlopen(req, timeout=10).read().decode('utf-8'))
        items = data.get('items', [])
        for it in items:
            cid = it.get('id')
            if cid in seen_ids:
                continue
            seen_ids.add(cid)
            tags = [t.lower() for t in it.get('tags', [])]
            if 'turkey' in tags or 'türkiye' in tags or 'tr' in tags:
                tr_channels.append(it)
        pages += 1
        cursor = data.get('nextCursor')
        if not cursor or not items or pages >= max_pages:
            break
    return tr_channels

def resolve_channel(ch):
    play_url = ch.get('url')
    if not play_url:
        return None
    req_url = BASE_RESOLVE + urllib.parse.quote(play_url, safe='')
    try:
        req = urllib.request.Request(req_url, headers=HEADERS)
        res = urllib.request.urlopen(req, timeout=8)
        data = json.loads(res.read().decode('utf-8'))
        stream_url = data.get('url')
        if stream_url:
            return (ch, stream_url)
    except Exception:
        pass
    return None

def main():
    print("Türkiye kanalları çekiliyor...")
    channels = fetch_tr_channels(max_pages=40)
    print(f"Toplam {len(channels)} Türkiye kanalı bulundu. Yayın linkleri çözülüyor...")
    
    resolved = []
    with ThreadPoolExecutor(max_workers=20) as ex:
        futures = [ex.submit(resolve_channel, ch) for ch in channels]
        for f in as_completed(futures):
            res = f.result()
            if res:
                resolved.append(res)
    
    order = {ch['id']: i for i, ch in enumerate(channels)}
    resolved.sort(key=lambda x: order.get(x[0]['id'], 999999))
    
    out_path = 'turkiye_kanallari.m3u'
    with open(out_path, 'w', encoding='utf-8') as f:
        epg_urls = [
            "https://iptv-org.github.io/epg/guides/tr/digiturk.com.tr.xml",
            "https://iptv-org.github.io/epg/guides/tr/tvplus.com.tr.xml",
            "https://iptv-org.github.io/epg/guides/tr/tivibu.com.tr.xml"
        ]
        f.write(f'#EXTM3U refresh=1 x-tvg-url="{",".join(epg_urls)}"\n')
        for ch, stream_url in resolved:
            name = ch.get('name', 'Unknown').replace('\n', ' ').strip()
            tvg_id = ch.get('ids', {}).get('tvg', '')
            logo = ch.get('images', {}).get('logo', '')
            if logo and logo.startswith('/'):
                logo = 'http://131.123.43.89' + logo
            group = ', '.join(ch.get('tags', ['Turkey']))
            f.write(f'#EXTINF:-1 tvg-id="{tvg_id}" tvg-name="{name}" tvg-logo="{logo}" group-title="{group}",{name}\n')
            f.write(f'{stream_url}\n')
            
    print(f"Tamamlandı! {len(resolved)}/{len(channels)} kanal M3U dosyasına yazıldı.")

    # Token hem ortam değişkeninden hem de gizli dosyadan okunabilir
    token = os.environ.get('GIST_TOKEN')
    if not token and os.path.exists('/var/minis/workspace/.gist_token'):
        with open('/var/minis/workspace/.gist_token') as f: token = f.read().strip()

    gist_id = '9f92e178f8edb03579cbd4eda14cd2b3'
    if token and gist_id:
        try:
            with open(out_path, 'r', encoding='utf-8') as f: content = f.read()
            payload = json.dumps({'files': {'playlist.m3u': {'content': content}}}).encode('utf-8')
            req = urllib.request.Request(
                f'https://api.github.com/gists/{gist_id}',
                data=payload,
                headers={
                    'Authorization': f'Bearer {token}',
                    'Accept': 'application/vnd.github+json',
                    'User-Agent': 'Minis-M3U-Updater',
                    'X-GitHub-Api-Version': '2022-11-28'
                },
                method='PATCH'
            )
            urllib.request.urlopen(req, timeout=20)
            print("GitHub Gist başarıyla güncellendi.")
        except Exception as e:
            print(f"Gist güncelleme hatası: {e}")

if __name__ == '__main__':
    main()
