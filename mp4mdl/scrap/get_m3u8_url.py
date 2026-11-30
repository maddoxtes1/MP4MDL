from bs4 import BeautifulSoup
import re
import jsbeautifier

from ..errors import DownloadError, NO_VIDEO, UNKNOWN
from ..fetch import get_page


def get_m3u8_url(url, headers, match, logger, list_match=False, deobfuscate=False):
    """URL de la playlist m3u8 trouvée dans la page du lecteur.
    Lève DownloadError : page en erreur (not_found / blocked / network) ou aucune vidéo (no_video)."""
    if not match:
        logger.error("match non definis")
        raise DownloadError(UNKNOWN, "match non défini")

    response = get_page(url, headers, logger)
    soup = BeautifulSoup(response.content, 'html.parser')

    m3u8_url = None
    if list_match:
        if deobfuscate:
            scrip, urls = match
            for m in scrip:
                for u in urls:
                    m3u8_url = find_match_deofuscate(soup, (m, u), logger)
                    if m3u8_url:
                        return m3u8_url
        else:
            for m in match:
                m3u8_url = find_match(soup, m, logger)
                if m3u8_url:
                    return m3u8_url
    elif deobfuscate:
        m3u8_url = find_match_deofuscate(soup, match, logger)
    else:
        m3u8_url = find_match(soup, match, logger)

    if not m3u8_url:
        raise DownloadError(NO_VIDEO, "aucune playlist m3u8 dans la page du lecteur")
    return m3u8_url


def find_match(soup, match, logger):
    if match:
        scripts = soup.find_all('script')
        for script in scripts:
            script_content = script.string
            if script_content:
                matchs = re.search(match, script_content)
                if matchs:
                    m3u8_url = matchs.group(1)
                    if not m3u8_url:
                        logger.error("m3u8 URL non trouvée dans le script")
                        return None
                    else:
                        return m3u8_url
    logger.debug("Aucun match trouvé")
    return None


def find_match_deofuscate(soup, match, logger):
    if match:
        script_match, url_match = match
        scripts = soup.find_all('script')
        for script in scripts:
            script_content = script.string
            if script_content:
                script_matchs = re.search(script_match, script_content, re.DOTALL)
                if script_matchs:
                    beautified_script = jsbeautifier.beautify(script_content)
                    url_matchs = re.search(url_match, beautified_script)
                    if url_matchs:
                        m3u8_url = url_matchs.group(1)
                        if not m3u8_url:
                            logger.error("m3u8 URL non trouvée dans le script")
                            return None
                        else:
                            return m3u8_url
        logger.debug("Aucun script obfusqué trouvé")
        return None
