import os
import time
import ffmpeg
from urllib.parse import urljoin

class segment_downloader:
    def __init__(self, best_qualite_url, headers_dict, user_agent, file_name, logger,
                 use_urljoin=False, base_url=None, max_attempts=3, retry_delay=3):
        self.best_qualite_url = best_qualite_url
        self.file_name = file_name
        self.logger = logger
        self.headers_dict = headers_dict
        self.user_agent = user_agent
        self.use_urljoin = use_urljoin
        self.base_url = base_url
        self.max_attempts = max_attempts  # nombre d'essais complets si la connexion est coupée
        self.retry_delay = retry_delay    # secondes entre deux essais

    def _remove_partial_file(self):
        """Supprime le mp4 incomplet laissé par un téléchargement raté."""
        try:
            if os.path.exists(self.file_name):
                os.remove(self.file_name)
        except OSError as e:
            self.logger.warning(f"Impossible de supprimer le fichier partiel {self.file_name} : {e}")

    def download_segments(self):
        m3u8_url = self.best_qualite_url
        try:
            self._remove_partial_file()

            # Construire l'URL complète si use_urljoin est True
            if self.use_urljoin and self.base_url:
                m3u8_url = urljoin(self.base_url, self.best_qualite_url)
                self.logger.debug(f"URL construite avec urljoin: {m3u8_url}")
            else:
                m3u8_url = self.best_qualite_url
                self.logger.debug(f"URL utilisée directement: {m3u8_url}")

            headers_string = '\r\n'.join(f"{k}: {v}" for k, v in self.headers_dict.items())
            last_error = ""

            for attempt in range(1, self.max_attempts + 1):
                try:
                    # Créer le stream d'entrée avec les headers
                    input_stream = ffmpeg.input(
                        m3u8_url,
                        #protocol_whitelist="file,https,http,tls,tcp",
                        user_agent=self.user_agent,
                        headers=headers_string,
                        # Robustesse réseau (options d'entrée)
                        reconnect=1,
                        reconnect_streamed=1,
                        reconnect_delay_max=5,
                        http_persistent=0,      # nouvelle connexion par segment (évite les keepalive coupés)
                        rw_timeout=15000000,    # 15 s sans données = erreur au lieu de rester bloqué
                    )

                    # Configurer le stream de sortie
                    output_stream = ffmpeg.output(
                        input_stream,
                        self.file_name,
                        c='copy'  # Copier les streams sans ré-encoder
                    ).global_args("-hide_banner", "-nostats")

                    # Exécuter la commande
                    ffmpeg.run(output_stream, capture_stdout=True, capture_stderr=True)

                    self.logger.debug(f"Téléchargement des segments réussi : {self.file_name}")
                    return True

                except ffmpeg.Error as e:
                    last_error = e.stderr.decode(errors="replace")
                    self._remove_partial_file()  # ne jamais garder un mp4 tronqué

                    # Un 403 ne se règle pas en réessayant
                    if "403 Forbidden" in last_error:
                        self.logger.error(f"Erreur ffmpeg 403: Forbidden for url - {m3u8_url}")
                        self.logger.debug(f"{self.headers_dict}, {m3u8_url}, {self.file_name}")
                        self.logger.debug(f"Erreur ffmpeg : {last_error}")
                        return False

                    if attempt < self.max_attempts:
                        self.logger.warning(
                            f"Téléchargement interrompu (essai {attempt}/{self.max_attempts}), "
                            f"nouvel essai dans {self.retry_delay}s"
                        )
                        self.logger.debug(f"Erreur ffmpeg : {last_error}")
                        time.sleep(self.retry_delay)

            self.logger.error(f"Erreur ffmpeg après {self.max_attempts} essais : {last_error}")
            return False

        except Exception as e:
            self._remove_partial_file()
            self.logger.error(f"Erreur lors du téléchargement des segments : {e}")
            return False
