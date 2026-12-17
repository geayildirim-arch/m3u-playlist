# ... (Üst kısımlar aynı kalabilir) ...
# Sadece şu kısmı (Gist ID ve URL yapısını) güncelle:

    # ... (main fonksiyonunun sonundaki Gist güncelleme kısmı) ...
    token = os.environ.get('GIST_TOKEN')
    gist_id = '828a483b08a0fb434710fb36e122368f' # DÜZELTİLDİ
    if token and gist_id:
        try:
            with open(out_path, 'r', encoding='utf-8') as f: content = f.read()
            # Buraya linkleri tazeleyen mantığı ekledik
            payload = json.dumps({'files': {'playlist.m3u': {'content': content}}}).encode('utf-8')
            # ... (geri kalan aynı)
