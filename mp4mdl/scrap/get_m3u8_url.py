import requests
from bs4 import BeautifulSoup
import re
import jsbeautifier

def get_m3u8_url(url, headers, match, logger, list_match=False, deobfuscate=False):
    if not match:
        logger.error("match non definis")
        return None
    
    try:
        response = requests.get(url, headers=headers, allow_redirects=True)
        response.raise_for_status()
        soup = BeautifulSoup(response.content, 'html.parser')
    except Exception as e:
        logger.error(f"Erreur lors de la récupération de l'URL m3u8: {e}")
        return None
    
    if list_match:
        if deobfuscate:
            scrip, urls = match
            for m in scrip:
                for u in urls: 
                    m3u8_url = find_match_deofuscate(soup, (m, u), logger)
                    if m3u8_url:
                        return m3u8_url
            return None
        else:   
            for m in match:
                m3u8_url = find_match(soup, m, logger)
                if m3u8_url:
                    return m3u8_url
            return None
    else:
        if deobfuscate:
            m3u8_url = find_match_deofuscate(soup, match, logger)
        else:
            return find_match(soup, match, logger)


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
    logger.error("Aucun match trouvé")
    return None

def find_match_deofuscate(soup, match, logger):
    if match:
        script_match, url_match = match
        scripts = soup.find_all('script')
        for script in scripts:
            script_content = script.string
            if script_content:
                script_matchs = re.search(script_match,script_content,re.DOTALL)
                beautified_script = jsbeautifier.beautify(script_content)
                if script_matchs:
                    url_matchs = re.search(url_match, beautified_script)
                    if url_matchs:
                        m3u8_url = url_matchs.group(1)
                        if not m3u8_url:
                            logger.error("m3u8 URL non trouvée dans le script")
                            return None
                        else:
                            return m3u8_url
        logger.error("Aucun script obfusqué trouvé")
        return None