import re

from ..errors import DownloadError, NO_VIDEO
from ..fetch import get_page


def get_best_qualite_url(m3u8_url, headers, logger):
    """Meilleure variante d'une master playlist (hauteur, largeur, puis débit).
    Lève DownloadError si la playlist est en erreur ou vide."""
    response = get_page(m3u8_url, headers, logger)
    best_url = pick_best_variant(response.text, logger)
    if best_url:
        return best_url

    # Pas de master playlist : si c'est déjà une playlist de segments, on l'utilise telle quelle
    if "#EXTINF" in response.text:
        logger.debug("Playlist sans variantes, utilisation directe.")
        return m3u8_url

    raise DownloadError(NO_VIDEO, "playlist m3u8 vide")


def pick_best_variant(text, logger=None):
    lines = [line.strip() for line in text.splitlines()]
    best_url = None
    best_score = None

    for i, line in enumerate(lines):
        if not line.startswith("#EXT-X-STREAM-INF"):
            continue

        # Résolution (hauteur/largeur)
        res = re.search(r"RESOLUTION=(\d+)x(\d+)", line)
        width, height = (int(res.group(1)), int(res.group(2))) if res else (0, 0)

        # Bitrate : départage les variantes de même résolution
        # (une variante à fort fps a un bitrate plus élevé)
        bw = re.search(r"[:,]BANDWIDTH=(\d+)", line) or re.search(r"AVERAGE-BANDWIDTH=(\d+)", line)
        bandwidth = int(bw.group(1)) if bw else 0

        # L'URL est la prochaine ligne qui n'est ni vide ni un commentaire
        j = i + 1
        while j < len(lines) and (not lines[j] or lines[j].startswith("#")):
            j += 1
        if j >= len(lines):
            continue

        score = (height, width, bandwidth)
        if best_score is None or score > best_score:
            best_score = score
            best_url = lines[j]

    if best_url and logger:
        logger.debug(f"Meilleure qualité choisie {best_score} : {best_url}")
    return best_url
