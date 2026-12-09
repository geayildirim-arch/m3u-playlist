import urllib.request
import urllib.parse
import json
import os
from datetime import datetime
from xml.sax.saxutils import escape
from concurrent.futures import ThreadPoolExecutor, as_completed

BASE_CATALOG = 'http://131.123.43.89/live/catalog/live/channels.json?region=TR&language=tr&sort=trending'
BASE_RESOLVE = 'http://131.123.43.89/live/resolve?region=TR&language=tr&url='
HEADERS = {'User-Agent': 'Mozilla/5.0'}
GIST_ID = '9f92e178f8edb03579cbd4eda14cd2b3'
EPG_RAW_URL = f'https://gist.githubusercontent.com/geayildirim-arch/{GIST_ID}/raw/epg.xml'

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

def format_xmltv_time(iso_str):
    try:
        dt = datetime.strptime(iso_str, '%Y-%m-%dT%H:%M:%SZ')
        return dt.strftime('%Y%m%d%H%M%S +0000')
    except Exception:
        return ''

def build_epg_xml(resolved):
    lines = ['<?xml version="1.0" encoding="UTF-8"?>', '<tv generator-info-name="Minis-EPG">']
    seen_tvg_ids = set()
    
    # Kanal tanımları
    for ch, _ in resolved:
        tvg_id = ch.get('ids', {}).get('tvg') or ch.get('id', '')
        if not tvg_id or tvg_id in seen_tvg_ids:
            continue
        seen_tvg_ids.add(tvg_id)
        name = ch.get('name', 'Unknown').replace('\n', ' ').strip()
        logo = ch.get('images', {}).get('logo', '')
        if logo and logo.startswith('/'):
            logo = 'http://131.123.43.89' + logo
        lines.append(f'  <channel id="{escape(tvg_id)}">')
        lines.append(f'    <display-name lang="tr">{escape(name)}</display-name>')
        if logo:
            lines.append(f'    <icon src="{escape(logo)}" />')
        lines.append('  </channel>')

    # Program tanımları
    seen_progs = set()
    for ch, _ in resolved:
        tvg_id = ch.get('ids', {}).get('tvg') or ch.get('id', '')
        if not tvg_id:
            continue
        for prog in ch.get('epg', []):
            start = format_xmltv_time(prog.get('start', ''))
            stop = format_xmltv_time(prog.get('end', ''))
            title = (prog.get('title') or '').strip()
            if not start or not stop or not title:
                continue
            key = (tvg_id, start, stop)
            if key in seen_progs:
                continue
            seen_progs.add(key)
            lines.append(f'  <programme start="{start}" stop="{stop}" channel="{escape(tvg_id)}">')
            lines.append(f'    <title lang="tr">{escape(title)}</title>')
            lines.append('  </programme>')

    lines.append('</tv>')
    return '\n'.join(lines)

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
    
    out_m3u = 'turkiye_kanallari.m3u'
    with open(out_m3u, 'w', encoding='utf-8') as f:
        f.write(f'#EXTM3U refresh=1 x-tvg-url="{EPG_RAW_URL}"\n')
        for ch, stream_url in resolved:
            name = ch.get('name', 'Unknown').replace('\n', ' ').strip()
            tvg_id = ch.get('ids', {}).get('tvg') or ch.get('id', '')
            logo = ch.get('images', {}).get('logo', '')
            if logo and logo.startswith('/'):
                logo = 'http://131.123.43.89' + logo
            group = ', '.join(ch.get('tags', ['Turkey']))
            f.write(f'#EXTINF:-1 tvg-id="{tvg_id}" tvg-name="{name}" tvg-logo="{logo}" group-title="{group}",{name}\n')
            f.write(f'{stream_url}\n')
            
    epg_content = build_epg_xml(resolved)
    out_epg = 'epg.xml'
    with open(out_epg, 'w', encoding='utf-8') as f:
        f.write(epg_content)

    print(f"Tamamlandı! {len(resolved)}/{len(channels)} kanal M3U ve EPG dosyalarına yazıldı.")

    token = os.environ.get('GIST_TOKEN')
    if not token and os.path.exists('/var/minis/workspace/.gist_token'):
        with open('/var/minis/workspace/.gist_token') as f: token = f.read().strip()

    if token and GIST_ID:
        try:
            with open(out_m3u, 'r', encoding='utf-8') as f: m3u_content = f.read()
            payload = json.dumps({
                'files': {
                    'playlist.m3u': {'content': m3u_content},
                    'epg.xml': {'content': epg_content}
                }
            }).encode('utf-8')
            req = urllib.request.Request(
                f'https://api.github.com/gists/{GIST_ID}',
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
            print("GitHub Gist (playlist.m3u + epg.xml) başarıyla güncellendi.")
        except Exception as e:
            print(f"Gist güncelleme hatası: {e}")

if __name__ == '__main__':
    main()
