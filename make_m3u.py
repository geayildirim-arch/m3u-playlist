import urllib.request, json, os

HEADERS = {'User-Agent': 'Mozilla/5.0'}

def main():
    final_content = '#EXTM3U refresh=1 cache=0\n'
    seen = set()
    
    # Tek ve en büyük kaynak (Geil.to - Tüm Türkiye kanalları ve arşivi)
    url = 'https://geil.to/live/catalog/live/channels.json'
    
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=30) as res:
            data = json.loads(res.read().decode('utf-8'))
            items = data.get('items', [])
            
            for ch in items:
                name = ch.get('name', 'Unknown')
                url_link = ch.get('url', '')
                tags = [t.lower() for t in ch.get('tags', [])]
                
                # Sadece Türkiye / TR kanallarını al (Hiçbir kategori etiketi eklemeden, ham haliyle)
                if 'turkey' in tags or 'tr' in tags or 'türkiye' in name.lower() or ' tr ' in name.lower() or name.lower().startswith('tr '):
                    if name not in seen and url_link:
                        seen.add(name)
                        logo = ch.get('images', {}).get('logo', '')
                        final_content += f'#EXTINF:-1 tvg-logo="{logo}",{name}\n{url_link}\n'
                        
    except Exception as e:
        print(f"Hata: {e}")

    token = os.environ.get('GIST_TOKEN')
    if token:
        payload = json.dumps({'files': {'playlist.m3u': {'content': final_content}}}).encode('utf-8')
        req = urllib.request.Request('https://api.github.com/gists/828a483b08a0fb434710fb36e122368f', data=payload, headers={'Authorization': f'Bearer {token}', 'Content-Type': 'application/json', 'User-Agent': 'Minis'}, method='PATCH')
        urllib.request.urlopen(req)

if __name__ == '__main__': main()
