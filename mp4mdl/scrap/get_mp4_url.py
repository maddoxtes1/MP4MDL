from bs4 import BeautifulSoup
import re

from ..errors import DownloadError, NO_VIDEO, UNKNOWN
from ..fetch import get_page


def get_mp4_url(url, headers, logger, match=None, meta=None):
    """URL du fichier mp4 trouvée dans la page du lecteur (par regex dans un script, ou balise meta).
    Lève DownloadError : page en erreur (not_found / blocked / network) ou aucune vidéo (no_video)."""
    if not match and not meta:
        logger.error("match ou meta non definis")
        raise DownloadError(UNKNOWN, "match ou meta non défini")

    response = get_page(url, headers, logger)
    soup = BeautifulSoup(response.content, 'html.parser')

    if match:
        for script in soup.find_all('script', type="text/javascript"):
            script_content = script.string
            if script_content:
                matchs = re.search(match, script_content)
                if matchs and matchs.group(1):
                    return matchs.group(1)
        logger.error("URL de la vidéo non trouvée dans les scripts de la page")
        raise DownloadError(NO_VIDEO, "aucune vidéo dans la page du lecteur")

    meta_tag = soup.find("meta", property=meta)
    video_url = meta_tag.get('content') if meta_tag else None
    if not video_url:
        logger.error("Aucune vidéo trouvée dans la page")
        raise DownloadError(NO_VIDEO, "aucune vidéo dans la page du lecteur")
    return video_url
