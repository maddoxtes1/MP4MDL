# mp4mdl/lecteur/uqload.py
from ..scrap import get_m3u8_url, get_best_qualite_url
from ..download import segment_downloader

def uqload(url, file_name, logger):
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    }
    match = [[r'eval\(function\(p,a,c,k,e,d\)\{.*?\}\(.*?\)\s*\)'],[r'(https?://[^\s]+/master\.m3u8\?[^\s\'"]+)', r'(https?://[^\s]+/master\.m3u8)']]
    m3u8_url = get_m3u8_url(url=url, headers=headers, match=match, list_match=True, deobfuscate=True, logger=logger)
    if not m3u8_url:
        return False

    best_qualite_url = get_best_qualite_url(m3u8_url=m3u8_url, headers=headers, logger=logger)
    if not best_qualite_url:
        return False

    downloader = segment_downloader(best_qualite_url=best_qualite_url, headers_dict=headers, user_agent=headers['User-Agent'], file_name=file_name, logger=logger)
    status = downloader.download_segments()
    return status