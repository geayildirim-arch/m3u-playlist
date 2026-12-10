import urllib.request
import urllib.parse
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from collections import defaultdict

BASE_CATALOG_1 = 'http://131.123.43.89/live/catalog/live/channels.json?region=TR&language=tr&sort=trending'
BASE_RESOLVE_1 = 'http://131.123.43.89/live/resolve?region=TR&language=tr&url='

BASE_CATALOG_2 = 'https://vavoo.to/live/catalog/live/channels.json?region=TR&language=tr'
BASE_RESOLVE_2 = 'https://vavoo.to/live/resolve?region=TR&language=tr&url='

HEADERS = {'User-Agent': 'Mozilla/5.0'}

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

def fetch_tr_channels(catalog_url):
    cursor = None
    tr_channels = []
    seen_ids = set()
    pages = 0
    while True:
        url = catalog_url + (f'&cursor={urllib.parse.quote(str(cursor))}' if cursor else '')
        try:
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
            if not cursor or not items or pages >= 30: break
        except Exception:
            break
    return tr_channels

def resolve_channel(ch, resolve_base, source_name):
    play_url = ch.get('url')
    if not play_url: return None
    req_url = resolve_base + urllib.parse.quote(play_url, safe='')
    try:
        req = urllib.request.Request(req_url, headers=HEADERS)
        res = urllib.request.urlopen(req, timeout=8)
        data = json.loads(res.read().decode('utf-8'))
        return (ch, data.get('url'), source_name) if data.get('url') else None
    except: return None

def clean_channel_name(name):
    import re
    cleaned = re.sub(r'\s*\(\d+\)\s*', '', name)
    cleaned = re.sub(r'\s*(HQ|FHD|UHD|HD|4K|BACKUP|50 FPS|FEED)\s*', '', cleaned, flags=re.IGNORECASE)
    return cleaned.strip()

def get_clean_logo(base_name, current_logo):
    # IPTV-org resmi yüksek çözünürlüklü logo deposu
    base_lower = base_name.lower()
    if 'bein sports 1' in base_lower: return 'https://raw.githubusercontent.com/iptv-org/iptv/master/logos/beINSports1Turkey.png'
    if 'bein sports 2' in base_lower: return 'https://raw.githubusercontent.com/iptv-org/iptv/master/logos/beINSports2Turkey.png'
    if 'bein sports 3' in base_lower: return 'https://raw.githubusercontent.com/iptv-org/iptv/master/logos/beINSports3Turkey.png'
    if 'bein sports 4' in base_lower: return 'https://raw.githubusercontent.com/iptv-org/iptv/master/logos/beINSports4Turkey.png'
    if 'bein sports max 1' in base_lower: return 'https://raw.githubusercontent.com/iptv-org/iptv/master/logos/beINSportsMAX1Turkey.png'
    if 'bein sports max 2' in base_lower: return 'https://raw.githubusercontent.com/iptv-org/iptv/master/logos/beINSportsMAX2Turkey.png'
    if 's sport 1' in base_lower or 'ssport 1' in base_lower: return 'https://raw.githubusercontent.com/iptv-org/iptv/master/logos/SSportTurkey.png'
    if 's sport 2' in base_lower or 'ssport 2' in base_lower: return 'https://raw.githubusercontent.com/iptv-org/iptv/master/logos/SSport2Turkey.png'
    if 'spor smart' in base_lower: return 'https://raw.githubusercontent.com/iptv-org/iptv/master/logos/SporSmartTurkey.png'
    if 'tivibu spor' in base_lower: return 'https://raw.githubusercontent.com/iptv-org/iptv/master/logos/TivibuSpor.png'
    if 'a spor' in base_lower: return 'https://raw.githubusercontent.com/iptv-org/iptv/master/logos/ASpor.png'
    if 'trt spor yıldız' in base_lower: return 'https://raw.githubusercontent.com/iptv-org/iptv/master/logos/TRTSporYildiz.png'
    if 'trt spor' in base_lower: return 'https://raw.githubusercontent.com/iptv-org/iptv/master/logos/TRTSpor.png'
    if 'ht spor' in base_lower: return 'https://raw.githubusercontent.com/iptv-org/iptv/master/logos/HTSpor.png'
    if 'trt 1' in base_lower: return 'https://raw.githubusercontent.com/iptv-org/iptv/master/logos/TRT1.png'
    if 'atv' in base_lower and 'a2' not in base_lower: return 'https://raw.githubusercontent.com/iptv-org/iptv/master/logos/ATVTurkey.png'
    if 'kanal d' in base_lower: return 'https://raw.githubusercontent.com/iptv-org/iptv/master/logos/KanalD.png'
    if 'show tv' in base_lower or 'show' in base_lower: return 'https://raw.githubusercontent.com/iptv-org/iptv/master/logos/ShowTV.png'
    if 'star tv' in base_lower or 'star' in base_lower: return 'https://raw.githubusercontent.com/iptv-org/iptv/master/logos/StarTVTurkey.png'
    if 'tv8.5' in base_lower or 'tv8,5' in base_lower: return 'https://raw.githubusercontent.com/iptv-org/iptv/master/logos/TV85.png'
    if 'tv8' in base_lower: return 'https://raw.githubusercontent.com/iptv-org/iptv/master/logos/TV8Turkey.png'
    if 'fox' in base_lower or 'now' in base_lower: return 'https://raw.githubusercontent.com/iptv-org/iptv/master/logos/NOWTurkey.png'
    if 'ntv' in base_lower: return 'https://raw.githubusercontent.com/iptv-org/iptv/master/logos/NTVTurkey.png'
    if 'a haber' in base_lower: return 'https://raw.githubusercontent.com/iptv-org/iptv/master/logos/AHaber.png'
    if 'habertürk' in base_lower or 'haberturk' in base_lower: return 'https://raw.githubusercontent.com/iptv-org/iptv/master/logos/HaberturkTV.png'
    if 'cnn türk' in base_lower or 'cnn turk' in base_lower: return 'https://raw.githubusercontent.com/iptv-org/iptv/master/logos/CNNTurk.png'
    if 'haber global' in base_lower: return 'https://raw.githubusercontent.com/iptv-org/iptv/master/logos/HaberGlobal.png'
    if 'szc' in base_lower or 'sözcü' in base_lower or 'sozcu' in base_lower: return 'https://raw.githubusercontent.com/iptv-org/iptv/master/logos/SozcuTV.png'
    if 'halk tv' in base_lower: return 'https://raw.githubusercontent.com/iptv-org/iptv/master/logos/HalkTV.png'
    if 'tele1' in base_lower: return 'https://raw.githubusercontent.com/iptv-org/iptv/master/logos/Tele1.png'
    if 'nat geo' in base_lower or 'national geographic' in base_lower: return 'https://raw.githubusercontent.com/iptv-org/iptv/master/logos/NationalGeographicTurkey.png'
    if 'discovery' in base_lower: return 'https://raw.githubusercontent.com/iptv-org/iptv/master/logos/DiscoveryChannelTurkey.png'
    if 'trt çocuk' in base_lower or 'trt cocuk' in base_lower: return 'https://raw.githubusercontent.com/iptv-org/iptv/master/logos/TRTCocuk.png'
    if 'cartoon network' in base_lower: return 'https://raw.githubusercontent.com/iptv-org/iptv/master/logos/CartoonNetworkTurkey.png'

    # Eğer yukarıdaki havuzda yoksa mevcut logoyu temizleyip HTTPS yapalım
    if current_logo:
        if current_logo.startswith('/'): return 'http://131.123.43.89' + current_logo
        return current_logo
    return ''

def main():
    print("1. Kaynak (MediaHub - 131.123.43.89) çekiliyor...")
    channels_1 = fetch_tr_channels(BASE_CATALOG_1)
    
    print("2. Kaynak (Vavoo.to) çekiliyor...")
    channels_2 = fetch_tr_channels(BASE_CATALOG_2)
    
    resolved = []
    with ThreadPoolExecutor(max_workers=25) as ex:
        futures1 = [ex.submit(resolve_channel, ch, BASE_RESOLVE_1, "Kaynak-1 [MediaHub]") for ch in channels_1]
        futures2 = [ex.submit(resolve_channel, ch, BASE_RESOLVE_2, "Kaynak-2 [Vavoo.to]") for ch in channels_2]
        
        for f in as_completed(futures1 + futures2):
            res = f.result()
            if res: resolved.append(res)
    
    grouped_channels = defaultdict(list)
    for ch, stream_url, source_label in resolved:
        base_name = clean_channel_name(ch.get('name', 'Unknown'))
        grouped_channels[base_name].append((ch, stream_url, source_label))

    # Resmi kalıcı yedekleri de ekleyelim
    for official_name, official_url in OFFICIAL_BACKUPS.items():
        base_name = clean_channel_name(official_name)
        dummy_ch = {
            'name': official_name,
            'ids': {'tvg': official_name.replace(' ', '').replace('HD', '').replace('FHD', '') + '.tr'},
            'images': {'logo': ''},
            'tags': ['Turkey', 'Official']
        }
        grouped_channels[base_name].insert(0, (dummy_ch, official_url, "Kaynak-0 [Resmi CDN]"))

    out_path = 'turkiye_kanallari.m3u'
    timestamp = int(time.time())
    with open(out_path, 'w', encoding='utf-8') as f:
        epg_urls = [
            "https://iptv-org.github.io/epg/guides/tr/digiturk.com.tr.xml",
            "https://iptv-org.github.io/epg/guides/tr/tvplus.com.tr.xml",
            "https://iptv-org.github.io/epg/guides/tr/tivibu.com.tr.xml"
        ]
        f.write(f'#EXTM3U refresh=1 cache=0 x-tvg-url="{",".join(epg_urls)}"\n')
        f.write(f'# --- Cok Kaynakli Etiketli Guncelleme: {timestamp} ---\n')
        
        for base_name, items in grouped_channels.items():
            for idx, (ch, stream_url, source_label) in enumerate(items):
                orig_name = ch.get('name', base_name).replace('\n', ' ').strip()
                
                # Hangi kaynaktan geldiğini açıkça etikete yazıyoruz
                display_name = f"{orig_name} ({source_label})"
                
                tvg_id = ch.get('ids', {}).get('tvg', '')
                raw_logo = ch.get('images', {}).get('logo', '')
                logo = get_clean_logo(base_name, raw_logo)
                
                group = get_group(base_name, ch.get('tags', []))
                
                final_url = stream_url if 'daioncdn.net' in stream_url or 'ercdn.net' in stream_url else (f"{stream_url}&_t={timestamp}" if '?' in stream_url else f"{stream_url}?_t={timestamp}")
                
                f.write(f'#EXTINF:-1 tvg-id="{tvg_id}" tvg-name="{base_name}" tvg-logo="{logo}" group-title="{group}",{display_name}\n')
                f.write(f'{final_url}\n')
            
    print(f"Tamamlandı! Cok kaynakli {len(grouped_channels)} kanal grubu M3U dosyasına yazıldı.")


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
