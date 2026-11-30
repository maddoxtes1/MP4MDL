import os
import re
import threading
import time
from urllib.parse import urljoin

import ffmpeg
import requests

from ..errors import DownloadError, BLOCKED, UNKNOWN, reason_for_ffmpeg
from ..progress import NO_PROGRESS


def playlist_duration(text):
    """Durée totale (secondes) d'une playlist de segments : somme des #EXTINF. None si aucune."""
    durations = [float(d) for d in re.findall(r"#EXTINF:\s*([\d.]+)", text or "")]
    return sum(durations) if durations else None


def parse_progress_block(lines):
    """Un bloc de `ffmpeg -progress` (clé=valeur) -> (secondes faites, octets écrits, fini ?)."""
    values = {}
    for line in lines:
        key, _, value = line.partition("=")
        values[key.strip()] = value.strip()
    position = None
    for key in ("out_time_us", "out_time_ms"):  # out_time_ms est aussi en microsecondes (bizarrerie ffmpeg)
        raw = values.get(key)
        if raw and raw.lstrip("-").isdigit():
            position = max(int(raw), 0) / 1_000_000
            break
    size = values.get("total_size")
    size = int(size) if size and size.isdigit() else 0
    return position, size, values.get("progress") == "end"


class segment_downloader:
    def __init__(self, best_qualite_url, headers_dict, user_agent, file_name, logger,
                 use_urljoin=False, base_url=None, max_attempts=3, retry_delay=3, progress=None):
        self.best_qualite_url = best_qualite_url
        self.file_name = file_name
        self.logger = logger
        self.headers_dict = headers_dict
        self.user_agent = user_agent
        self.use_urljoin = use_urljoin
        self.base_url = base_url
        self.max_attempts = max_attempts  # nombre d'essais complets si la connexion est coupée
        self.retry_delay = retry_delay    # secondes entre deux essais
        self.progress = progress or NO_PROGRESS

    def _remove_partial_file(self):
        """Supprime le mp4 incomplet laissé par un téléchargement raté."""
        try:
            if os.path.exists(self.file_name):
                os.remove(self.file_name)
        except OSError as e:
            self.logger.warning(f"Impossible de supprimer le fichier partiel {self.file_name} : {e}")

    def _duration(self, m3u8_url):
        """Durée de la vidéo, pour le pourcentage. Pas grave si on ne la trouve pas."""
        headers = dict(self.headers_dict)
        headers.setdefault("User-Agent", self.user_agent)
        try:
            response = requests.get(m3u8_url, headers=headers, timeout=30)
            if response.ok:
                return playlist_duration(response.text)
        except requests.RequestException as e:
            self.logger.debug(f"Durée de la playlist inconnue : {e}")
        return None

    def _run_ffmpeg(self, m3u8_url, headers_string, duration):
        """Lance ffmpeg et lit son avancement. Retourne (code de sortie, texte d'erreur)."""
        input_stream = ffmpeg.input(
            m3u8_url,
            user_agent=self.user_agent,
            headers=headers_string,
            # Robustesse réseau (options d'entrée)
            reconnect=1,
            reconnect_streamed=1,
            reconnect_delay_max=5,
            http_persistent=0,      # nouvelle connexion par segment (évite les keepalive coupés)
            rw_timeout=15000000,    # 15 s sans données = erreur au lieu de rester bloqué
        )
        output_stream = ffmpeg.output(
            input_stream,
            self.file_name,
            c='copy'  # Copier les streams sans ré-encoder
        ).global_args("-hide_banner", "-nostats", "-progress", "pipe:1").overwrite_output()

        process = output_stream.run_async(pipe_stdout=True, pipe_stderr=True)

        # stderr est lu à part : sinon ffmpeg peut se bloquer quand le tampon est plein
        stderr_chunks = []
        reader = threading.Thread(target=lambda: stderr_chunks.append(process.stderr.read()), daemon=True)
        reader.start()

        started = time.monotonic()
        block = []
        for raw in iter(process.stdout.readline, b""):
            line = raw.decode(errors="replace").strip()
            if not line:
                continue
            block.append(line)
            if line.startswith("progress="):
                position, size, _ = parse_progress_block(block)
                block = []
                speed = size / max(time.monotonic() - started, 1e-6)
                self.progress.update(downloaded=size, speed=speed, position=position, duration=duration)

        process.wait()
        reader.join(timeout=5)
        stderr = b"".join(chunk or b"" for chunk in stderr_chunks).decode(errors="replace")
        return process.returncode, stderr

    def download_segments(self):
        """True si le fichier est complet. Lève DownloadError sinon (le fichier partiel est supprimé)."""
        m3u8_url = self.best_qualite_url
        try:
            self._remove_partial_file()

            # Construire l'URL complète si use_urljoin est True
            if self.use_urljoin and self.base_url:
                m3u8_url = urljoin(self.base_url, self.best_qualite_url)
                self.logger.debug(f"URL construite avec urljoin: {m3u8_url}")
            else:
                self.logger.debug(f"URL utilisée directement: {m3u8_url}")

            headers_string = '\r\n'.join(f"{k}: {v}" for k, v in self.headers_dict.items())
            duration = self._duration(m3u8_url)
            last_error = ""
            reason = UNKNOWN

            for attempt in range(1, self.max_attempts + 1):
                returncode, last_error = self._run_ffmpeg(m3u8_url, headers_string, duration)
                if returncode == 0:
                    self.progress.update(position=duration, duration=duration, force=True)
                    self.logger.debug(f"Téléchargement des segments réussi : {self.file_name}")
                    return True

                self._remove_partial_file()  # ne jamais garder un mp4 tronqué
                reason = reason_for_ffmpeg(last_error)

                # Un 403 (ou un 404) ne se règle pas en réessayant
                if reason != "network":
                    self.logger.error(f"Erreur ffmpeg ({reason}) pour url - {m3u8_url}")
                    if reason == BLOCKED:
                        self.logger.debug(f"{self.headers_dict}, {m3u8_url}, {self.file_name}")
                    self.logger.debug(f"Erreur ffmpeg : {last_error}")
                    raise DownloadError(reason, last_error.strip().splitlines()[-1] if last_error.strip() else reason)

                if attempt < self.max_attempts:
                    self.logger.warning(
                        f"Téléchargement interrompu (essai {attempt}/{self.max_attempts}), "
                        f"nouvel essai dans {self.retry_delay}s"
                    )
                    self.logger.debug(f"Erreur ffmpeg : {last_error}")
                    time.sleep(self.retry_delay)

            self.logger.error(f"Erreur ffmpeg après {self.max_attempts} essais : {last_error}")
            raise DownloadError(reason, f"échec après {self.max_attempts} essais")

        except DownloadError:
            self._remove_partial_file()
            raise
        except Exception as e:
            self._remove_partial_file()
            self.logger.error(f"Erreur lors du téléchargement des segments : {e}")
            raise DownloadError(UNKNOWN, str(e)) from e
