import urllib.request
import urllib.parse
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from collections import defaultdict

BASE_CATALOG = 'http://131.123.43.89/live/catalog/live/channels.json?region=TR&language=tr&sort=trending'
BASE_RESOLVE = 'http://131.123.43.89/live/resolve?region=TR&language=tr&url='
HEADERS = {'User-Agent': 'Mozilla/5.0'}

# Asla kapanmaz, token istemeyen resmi CDN kalıcı yedekleri
OFFICIAL_BACKUPS = {
    'TRT 1 FHD': 'https://trt.daioncdn.net/trt-1/master.m3u8?app=web&platform=trtizle',
    'TRT Spor HD': 'https://trt.daioncdn.net/trtspor/master.m3u8?app=web&platform=trtspor',
    'TRT Spor Yıldız HD': 'https://trt.daioncdn.net/trtspor-yildiz/master.m3u8?app=web&platform=trtspor',
    'A Spor HD': 'https://rnttwmjcin.turknet.ercdn.net/lcpmvefbyo/aspor/aspor.m3u8',
    'HT Spor HD': 'https://ciner.daioncdn.net/ht-spor/ht-spor.m3u8?app=web',
    'ATV HD': 'https://rnttwmjcin.turknet.ercdn.net/lcpmvefbyo/atv/atv.m3u8',
    'A Haber HD': 'https://rnttwmjcin.turknet.ercdn.net/lcpmvefbyo/ahaber/ahaber.m3u8',
    'Bloomberg HT HD': 'https://ciner.daioncdn.net/bloomberght/bloomberght.m3u8?app=web'
}

def get_group(name, tags):
    name_lower = name.lower()
    if any(x in name_lower for x in ['bein', 'spor', 'smart', 'dazn']): return 'TR: Spor'
    if any(x in name_lower for x in ['haber', 'ntv', 'trt haber']): return 'TR: Haber'
    if any(x in name_lower for x in ['trt 1', 'kanal d', 'atv', 'show', 'star', 'tv8']): return 'TR: Ulusal'
    if any(x in name_lower for x in ['nat geo', 'discovery', 'history', 'love nature']): return 'TR: Belgesel'
    if any(x in name_lower for x in ['cartoon', 'nick', 'disney']): return 'TR: Çocuk'
    return 'TR: Diğer'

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
            if cid in seen_ids: continue
            seen_ids.add(cid)
            tags = [t.lower() for t in it.get('tags', [])]
            if any(t in tags for t in ['turkey', 'türkiye', 'tr']):
                tr_channels.append(it)
        pages += 1
        cursor = data.get('nextCursor')
        if not cursor or not items or pages >= max_pages: break
    return tr_channels

def resolve_channel(ch):
    play_url = ch.get('url')
    if not play_url: return None
    req_url = BASE_RESOLVE + urllib.parse.quote(play_url, safe='')
    try:
        req = urllib.request.Request(req_url, headers=HEADERS)
        res = urllib.request.urlopen(req, timeout=8)
        data = json.loads(res.read().decode('utf-8'))
        return (ch, data.get('url')) if data.get('url') else None
    except: return None

def clean_channel_name(name):
    import re
    cleaned = re.sub(r'\s*\(\d+\)\s*', '', name)
    cleaned = re.sub(r'\s*(HQ|FHD|UHD|HD|4K|BACKUP|50 FPS|FEED)\s*', '', cleaned, flags=re.IGNORECASE)
    return cleaned.strip()

def main():
    print("Türkiye kanalları çekiliyor...")
    channels = fetch_tr_channels(max_pages=40)
    resolved = []
    with ThreadPoolExecutor(max_workers=20) as ex:
        futures = [ex.submit(resolve_channel, ch) for ch in channels]
        for f in as_completed(futures):
            res = f.result()
            if res: resolved.append(res)
    
    grouped_channels = defaultdict(list)
    for ch, stream_url in resolved:
        base_name = clean_channel_name(ch.get('name', 'Unknown'))
        grouped_channels[base_name].append((ch, stream_url))

    # Resmi kalıcı yedekleri ilgili gruplara en üste veya yedek olarak ekleyelim
    for official_name, official_url in OFFICIAL_BACKUPS.items():
        base_name = clean_channel_name(official_name)
        # Sahte bir channel objesi oluşturup en başa ekleyelim (Kalıcı Resmi Yedek)
        dummy_ch = {
            'name': official_name,
            'ids': {'tvg': official_name.replace(' ', '').replace('HD', '').replace('FHD', '') + '.tr'},
            'images': {'logo': ''},
            'tags': ['Turkey', 'Official']
        }
        grouped_channels[base_name].insert(0, (dummy_ch, official_url))

    out_path = 'turkiye_kanallari.m3u'
    timestamp = int(time.time())
    with open(out_path, 'w', encoding='utf-8') as f:
        epg_urls = [
            "https://iptv-org.github.io/epg/guides/tr/digiturk.com.tr.xml",
            "https://iptv-org.github.io/epg/guides/tr/tvplus.com.tr.xml",
            "https://iptv-org.github.io/epg/guides/tr/tivibu.com.tr.xml"
        ]
        f.write(f'#EXTM3U refresh=1 cache=0 x-tvg-url="{",".join(epg_urls)}"\n')
        f.write(f'# --- Resmi CDN Destekli Güncelleme: {timestamp} ---\n')
        
        for base_name, items in grouped_channels.items():
            for idx, (ch, stream_url) in enumerate(items):
                orig_name = ch.get('name', base_name).replace('\n', ' ').strip()
                # Eğer resmi CDN ise özel isim verelim
                if 'Official' in ch.get('tags', []):
                    display_name = f"⭐ {base_name} (Resmi Kalıcı Kaynak)"
                else:
                    display_name = orig_name if idx == 0 else f"{base_name} (Yedek {idx})"
                
                tvg_id = ch.get('ids', {}).get('tvg', '')
                logo = ch.get('images', {}).get('logo', '')
                if logo and logo.startswith('/'): logo = 'http://131.123.43.89' + logo
                
                group = get_group(base_name, ch.get('tags', []))
                
                # Resmi CDN'ler zaten kalıcı olduğu için zaman damgası istemez ama diğerlerine ekleyebiliriz
                final_url = stream_url if 'daioncdn.net' in stream_url or 'ercdn.net' in stream_url else (f"{stream_url}&_t={timestamp}" if '?' in stream_url else f"{stream_url}?_t={timestamp}")
                
                f.write(f'#EXTINF:-1 tvg-id="{tvg_id}" tvg-name="{base_name}" tvg-logo="{logo}" group-title="{group}",{display_name}\n')
                f.write(f'{final_url}\n')
            
    print(f"Tamamlandı! Resmi CDN destekli {len(grouped_channels)} kanal grubu yazıldı.")

    token = os.environ.get('GIST_TOKEN')
    gist_id = '9f92e178f8edb03579cbd4eda14cd2b3'
    if token and gist_id:
        try:
            with open(out_path, 'r', encoding='utf-8') as f: content = f.read()
            payload = json.dumps({'files': {'playlist.m3u': {'content': content}}}).encode('utf-8')
            req = urllib.request.Request(
                f'https://api.github.com/gists/{gist_id}',
                data=payload,
                headers={'Authorization': f'Bearer {token}', 'Accept': 'application/vnd.github+json', 'User-Agent': 'Minis', 'X-GitHub-Api-Version': '2022-11-28'},
                method='PATCH'
            )
            urllib.request.urlopen(req, timeout=20)
            print("GitHub Gist resmi CDN yedekleriyle güncellendi.")
        except Exception as e: print(f"Gist güncelleme hatası: {e}")

if __name__ == '__main__': main()
