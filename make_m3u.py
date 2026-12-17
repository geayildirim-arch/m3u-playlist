import urllib.request, json, os

HEADERS = {'User-Agent': 'Mozilla/5.0'}

def main():
    final_content = '#EXTM3U refresh=1 cache=0\n'
    
    # Sadece MediaHub kaynağı
    url = 'http://131.123.43.89/live/catalog/live/channels.json'
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=20) as res:
            items = json.loads(res.read().decode('utf-8')).get('items', [])
            
            for ch in items:
                # Sadece Türkçe etiketli olanları al
                tags = [t.lower() for t in ch.get('tags', [])]
                if any(kw in tags or kw in ch.get('name', '').lower() for kw in ['tr', 'türk', 'turkey']):
                    
                    name = ch.get('name', 'Unknown')
                    stream = ch.get('url', '')
                    # MediaHub'ın kendi kategorisini kullanıyoruz
                    group = tags[0].capitalize() if tags else "TR: Diğer"
                    
                    final_content += f'#EXTINF:-1 group-title="{group}" tvg-logo="{ch.get("images", {}).get("logo", "")}",{name}\n{stream}\n'
                    
    except Exception as e:
        print(f"Hata oluştu: {e}")

    # Gist Güncelleme
    token = os.environ.get('GIST_TOKEN')
    if token:
        payload = json.dumps({'files': {'playlist.m3u': {'content': final_content}}}).encode('utf-8')
        req = urllib.request.Request('https://api.github.com/gists/828a483b08a0fb434710fb36e122368f', data=payload, headers={'Authorization': f'Bearer {token}', 'Content-Type': 'application/json', 'User-Agent': 'Minis'}, method='PATCH')
        urllib.request.urlopen(req)

if __name__ == '__main__': main()
