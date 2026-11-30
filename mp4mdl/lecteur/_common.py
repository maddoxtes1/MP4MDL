"""Étapes communes aux lecteurs : page du lecteur -> playlist -> meilleure qualité -> téléchargement."""
from urllib.parse import urljoin

from ..download import mp4_downloader, segment_downloader
from ..scrap import get_best_qualite_url, get_m3u8_url

UA_OLD = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
          "Chrome/58.0.3029.110 Safari/537.36")
UA_88 = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
         "Chrome/88.0.4324.190 Safari/537.36")
UA_131 = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
          "Chrome/131.0.0.0 Safari/537.36")

# Lien vers la master playlist, dans un script (en clair ou désobfusqué).
MASTER_M3U8 = [r'(https?://[^\s]+/master\.m3u8\?[^\s\'"]+)', r'(https?://[^\s]+/master\.m3u8)']
PACKED_JS = [r'eval\(function\(p,a,c,k,e,d\)\{.*?\}\(.*?\)\s*\)']


def hls(url, file_name, logger, progress, page_headers, match, stream_headers=None,
        list_match=False, deobfuscate=False):
    """Flux en segments : trouve la playlist, choisit la meilleure qualité, la télécharge.
    Lève DownloadError en cas d'échec."""
    m3u8_url = get_m3u8_url(url=url, headers=page_headers, match=match, list_match=list_match,
                            deobfuscate=deobfuscate, logger=logger)
    best = get_best_qualite_url(m3u8_url=m3u8_url, headers=page_headers, logger=logger)
    # Une variante peut être relative à la master playlist : on la complète.
    final_url = urljoin(m3u8_url, best)
    progress.stage("download")
    downloader = segment_downloader(best_qualite_url=final_url,
                                    headers_dict=stream_headers if stream_headers is not None else page_headers,
                                    user_agent=page_headers['User-Agent'], file_name=file_name,
                                    logger=logger, progress=progress)
    return downloader.download_segments()


def direct(video_url, file_name, logger, progress, headers):
    """Fichier mp4 direct. Lève DownloadError en cas d'échec."""
    progress.stage("download")
    return mp4_downloader(headers, video_url, file_name, logger, progress=progress).download()
