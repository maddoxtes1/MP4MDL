import logging
import os
import shutil
import uuid
from urllib.parse import urlparse

from . import errors
from .errors import DownloadError
from .lecteur import callistanise, oneupload, sendvid, sibnet, uqload, vidmoly
from .progress import Progress

# Domaine -> lecteur. Pour ajouter un lecteur : une ligne ici, et une nouvelle version de mp4mdl.
SUPPORTED_SITES = {
    "video.sibnet.ru": sibnet,
    "vidmoly.to": vidmoly,
    "vidmoly.biz": vidmoly,
    "vidmoly.org": vidmoly,
    "vidmoly.me": vidmoly,
    "ansembed.net": vidmoly,
    "oneupload.to": oneupload,
    "sendvid.com": sendvid,
    "uqload.vc": uqload,
    "uqload.is": uqload,
    "callistanise.com": callistanise,
    "minochinos.com": callistanise,
}


def host_of(url):
    return (urlparse(url).hostname or "").lower()


def supported_hosts():
    """Domaines que cette version de mp4mdl sait lire."""
    return frozenset(SUPPORTED_SITES)


def supports(url):
    """True si mp4mdl sait lire cette URL (https et domaine connu)."""
    return urlparse(url).scheme in ("https", "http") and host_of(url) in SUPPORTED_SITES


class mp4mdl:
    """
    Classe pour télécharger des vidéos depuis différents sites.

    Args:
        download_path (str): Chemin où télécharger temporairement les fichiers
        final_path (str): Chemin final où déplacer les fichiers
        url (str): URL de la vidéo à télécharger
        logger (logging.Logger, optional): Logger personnalisé (par défaut, "MP4mdl" avec le titre "MP4mdl-{title})
        title (str, optional): Titre pour le logger seulement si logger est None

    Après `download()` :
        reason (str | None): raison de l'échec (voir mp4mdl.errors), None si réussi
        error (str | None): message de l'échec
    """

    # Gardé pour la compatibilité (0.1.x) : même contenu que le dict du module.
    SUPPORTED_SITES = SUPPORTED_SITES

    def __init__(self, download_path, final_path, url, logger=None, title=None):
        # Validation des entrées
        if not all([download_path, final_path, url]):
            raise ValueError("Tous les paramètres sont requis")

        if logger is None:
            logger = logging.getLogger(f"MP4mdl-{title}" if title else "MP4mdl")
        self.logger = logger

        # Normalisation des chemins
        self.download_path = os.path.normpath(download_path)
        self.final_path = os.path.normpath(final_path)
        self.url = url
        self.reason = None
        self.error = None

        # Le dossier temporaire est créé au moment du téléchargement. Un nom unique par
        # téléchargement : deux threads sur la même URL ne se marchent pas dessus.
        self.temp_name = uuid.uuid4().hex
        self.temp_path = os.path.join(self.download_path, self.temp_name)
        self.file_name = os.path.join(self.temp_path, f"{self.temp_name}.mp4")

    def download(self, progress=None):
        """Télécharge la vidéo vers `final_path`. Retourne True / False.

        progress (callable, optional): reçoit l'avancement (voir mp4mdl.progress).
        En cas d'échec, `self.reason` dit pourquoi (errors.LINK_DEAD = le lien ne marche plus).
        """
        self.reason = self.error = None
        tracker = Progress(progress, self.logger)
        try:
            handler = SUPPORTED_SITES.get(host_of(self.url))
            if handler is None:
                raise DownloadError(errors.UNSUPPORTED, f"Le site {host_of(self.url)} n'est pas supporté")

            try:
                os.makedirs(self.temp_path, exist_ok=True)
            except OSError as e:
                raise DownloadError(errors.FILE, str(e)) from e

            tracker.stage("resolve")
            self.logger.debug(f"call de la function {handler.__name__} pour {self.url}")
            handler(url=self.url, file_name=self.file_name, logger=self.logger, progress=tracker)

            tracker.stage("move")
            if not os.path.exists(self.file_name):
                raise DownloadError(errors.FILE, f"Le fichier source n'existe pas: {self.file_name}")
            try:
                shutil.move(self.file_name, self.final_path)
            except OSError as e:
                raise DownloadError(errors.FILE, f"Erreur lors du déplacement du fichier: {e}") from e

            tracker.stage("done")
            return True

        except DownloadError as e:
            self.reason, self.error = e.reason, e.message
            self.logger.error(f"Échec ({e.reason}) : {e.message}")
            return False
        except Exception as e:  # lecteur qui plante : on ne laisse rien remonter
            self.reason, self.error = errors.UNKNOWN, str(e)
            self.logger.exception(f"Erreur inattendue : {e}")
            return False
        finally:
            try:
                if os.path.exists(self.temp_path):
                    shutil.rmtree(self.temp_path)
            except OSError as e:
                self.logger.error(f"Erreur lors de la suppression du dossier temporaire: {e}")

    @property
    def link_dead(self):
        """True si l'échec veut dire que le lien ne marche plus (vidéo supprimée ou introuvable)."""
        return self.reason in errors.LINK_DEAD
