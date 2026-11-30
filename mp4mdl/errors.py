"""Raisons d'échec d'un téléchargement.

Chaque étape (lecture de la page du lecteur, playlist, téléchargement) lève `DownloadError`
avec une raison. `mp4mdl.download()` l'attrape et la garde dans `self.reason`, pour que
l'appelant sache si le lien est mort ou si c'était passager.
"""

UNSUPPORTED = "unsupported"   # lecteur (domaine) que mp4mdl ne sait pas lire
NOT_FOUND = "not_found"       # la page ou le fichier n'existe plus (404 / 410) : vidéo supprimée
NO_VIDEO = "no_video"         # la page répond, mais aucune vidéo dedans (vidéo retirée, ou lecteur changé)
BLOCKED = "blocked"           # 403 / 429 : refusé (IP, en-têtes), pas forcément la faute du lien
NETWORK = "network"           # coupure, délai dépassé, erreur 5xx : passager
FILE = "file"                 # problème disque (écriture, déplacement)
UNKNOWN = "unknown"           # erreur inattendue

# Raisons qui veulent dire « ce lien ne marche plus » (les autres sont passagères ou locales).
LINK_DEAD = frozenset({NOT_FOUND, NO_VIDEO})


class DownloadError(Exception):
    def __init__(self, reason, message=""):
        super().__init__(message or reason)
        self.reason = reason
        self.message = message or reason


def reason_for_status(status):
    """Raison d'une réponse HTTP en erreur."""
    if status in (404, 410):
        return NOT_FOUND
    if status in (401, 403, 429):
        return BLOCKED
    return NETWORK


def reason_for_ffmpeg(stderr):
    """Raison d'une erreur ffmpeg, d'après son texte."""
    text = stderr or ""
    if "404 Not Found" in text or "410 Gone" in text:
        return NOT_FOUND
    if "403 Forbidden" in text or ("429" in text and "Too Many Requests" in text):
        return BLOCKED
    if "No space left" in text or "Permission denied" in text:
        return FILE
    return NETWORK
