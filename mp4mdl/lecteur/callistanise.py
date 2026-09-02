from ..scrap import get_m3u8_url, get_best_qualite_url
from ..download import segment_downloader

def callistanise(url, file_name, logger):
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/58.0.3029.110 Safari/537.3',
        'Referer': url,
        'Origin': url
    }

    match = [[r'eval\(function\(p,a,c,k,e,d\)\{.*?\}\(.*?\)\s*\)'],[r'(https?://[^\s]+/master\.m3u8\?[^\s\'"]+)', r'(https?://[^\s]+/master\.m3u8)']]
    m3u8_url = get_m3u8_url(url=url, headers=headers, match=match, list_match=True, deobfuscate=True, logger=logger)
    if not m3u8_url:
        return False

    # Couper l'URL avant '/master.m3u8' pour obtenir la base du chemin
    base_url = m3u8_url.split('/master.m3u8')[0] + '/'

    best_qualite_url = get_best_qualite_url(m3u8_url=m3u8_url, headers=headers, logger=logger)
    if not best_qualite_url:
        return False

    # Fusionner base_url avec best_qualite_url pour créer une URL complète
    final_url = base_url + best_qualite_url

    downloader = segment_downloader(best_qualite_url=final_url, headers_dict=headers, user_agent=headers['User-Agent'], file_name=file_name, logger=logger)
    status = downloader.download_segments()
    return status
