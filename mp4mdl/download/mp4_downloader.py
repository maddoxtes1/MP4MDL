import logging
import os
import time

import urllib3

from ..errors import DownloadError, FILE, NETWORK, reason_for_status
from ..progress import NO_PROGRESS


class mp4_downloader:
    """Téléchargement d'un fichier mp4 direct (sibnet, sendvid)."""

    def __init__(self, headers, url, file_name, logger, progress=None):
        self.headers = headers
        self.url = url
        self.file_name = file_name
        self.logger = logger
        self.progress = progress or NO_PROGRESS

    def _remove_partial_file(self):
        try:
            if os.path.exists(self.file_name):
                os.remove(self.file_name)
        except OSError as e:
            self.logger.warning(f"Impossible de supprimer le fichier partiel {self.file_name} : {e}")

    def download(self):
        """True si le fichier est complet. Lève DownloadError sinon (le fichier partiel est supprimé)."""
        logging.getLogger("urllib3").setLevel(logging.WARNING)
        http = urllib3.PoolManager(timeout=urllib3.Timeout(connect=15, read=60))
        try:
            response = http.request('GET', self.url, headers=self.headers, preload_content=False)
        except urllib3.exceptions.HTTPError as e:
            self.logger.error(f"Erreur réseau lors du téléchargement : {e}")
            raise DownloadError(NETWORK, str(e)) from e

        try:
            if response.status != 200:
                self.logger.error(f"Erreur lors du téléchargement: {response.status}")
                raise DownloadError(reason_for_status(response.status), f"HTTP {response.status}")

            total = int(response.headers.get("Content-Length") or 0) or None
            downloaded = 0
            started = time.monotonic()
            chunk_size = 512 * 1024
            window_bytes = 0
            window_start = started

            try:
                f = open(self.file_name, 'wb')
            except OSError as e:
                raise DownloadError(FILE, str(e)) from e
            with f:
                for data in response.stream(chunk_size):
                    try:
                        f.write(data)
                    except OSError as e:
                        raise DownloadError(FILE, str(e)) from e
                    downloaded += len(data)
                    window_bytes += len(data)

                    # Ajuster la taille du chunk en fonction de la vitesse (toutes les secondes)
                    now = time.monotonic()
                    elapsed = now - window_start
                    if elapsed >= 1:
                        speed = window_bytes / elapsed
                        if speed > 1024 * 1024:
                            chunk_size = min(chunk_size * 2, 5 * 1024 * 1024)
                        elif speed < 512 * 1024:
                            chunk_size = max(chunk_size // 2, 4096)
                        window_bytes = 0
                        window_start = now

                    average = downloaded / max(now - started, 1e-6)
                    self.progress.update(downloaded=downloaded, total=total, speed=average)

            if total and downloaded < total:
                raise DownloadError(NETWORK, f"fichier incomplet ({downloaded}/{total} octets)")
            self.progress.update(downloaded=downloaded, total=total or downloaded, force=True)
            self.logger.debug(f"Téléchargement réussi : {self.file_name}")
            return True

        except DownloadError:
            self._remove_partial_file()
            raise
        except (urllib3.exceptions.HTTPError, OSError) as e:
            self._remove_partial_file()
            self.logger.error(f"Erreur lors du téléchargement: {e}")
            raise DownloadError(NETWORK, str(e)) from e
        finally:
            response.release_conn()
