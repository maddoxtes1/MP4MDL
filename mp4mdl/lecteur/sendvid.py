from ..scrap import get_mp4_url
from ._common import UA_88, direct
from .sibnet import PAGE_HEADERS


def sendvid(url, file_name, logger, progress):
    video_url = get_mp4_url(url, PAGE_HEADERS, meta='og:video', logger=logger)
    # Referer gardé tel quel (v0.1.x) : il marche avec sendvid.
    headers = {"User-Agent": UA_88, "Referer": "https://video.sibnet.ru"}
    return direct(video_url, file_name, logger, progress, headers)
