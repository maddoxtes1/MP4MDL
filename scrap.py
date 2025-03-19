import requests 
from bs4 import BeautifulSoup
import logging
import re

def sibnet_scrap(url):
    logger = logging.getLogger("Sibnet Scraper")
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/58.0.3029.110 Safari/537.36", "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8", "Accept-Encoding": "gzip, deflate, br", "Connection": "keep-alive", "Upgrade-Insecure-Requests": "1"}
    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        soup = BeautifulSoup(response.content, 'html.parser')
        scripts = soup.find_all('script', type="text/javascript")
        for script in scripts:
            script_content = script.string
            if script_content:
                match = re.search(r'player\.src\(\[\{src: "(.*?)"', script_content)
                if match:
                    video_url = match.group(1)
                    url = f"https://video.sibnet.ru{video_url}"
                    return url
    except Exception as e:
        logger.error(f"Erreur pendant l'extrait mp4: {e}")
        return False

def vidmoly_scrap(url):
    pass

def oneupload_scrap(url):
    pass

def sendvid_scrap(url):
    pass

