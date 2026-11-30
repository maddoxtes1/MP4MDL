from ..scrap import get_mp4_url
from ._common import UA_OLD, UA_88, direct

PAGE_HEADERS = {"User-Agent": UA_OLD,
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
                "Accept-Encoding": "gzip, deflate, br", "Connection": "keep-alive", "Upgrade-Insecure-Requests": "1"}


def sibnet(url, file_name, logger, progress):
    video_url = get_mp4_url(url, PAGE_HEADERS, match=r'player\.src\(\[\{src: "(.*?)"', logger=logger)
    headers = {"User-Agent": UA_88, "Referer": "https://video.sibnet.ru"}
    return direct(f"https://video.sibnet.ru{video_url}", file_name, logger, progress, headers)
