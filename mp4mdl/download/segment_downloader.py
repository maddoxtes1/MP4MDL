import os
import ffmpeg
from urllib.parse import urljoin

class segment_downloader:
    def __init__(self, best_qualite_url, headers_dict, user_agent, file_name, logger, use_urljoin=False, base_url=None):
        self.best_qualite_url = best_qualite_url
        self.file_name = file_name
        self.logger = logger
        self.headers_dict = headers_dict
        self.user_agent = user_agent
        self.use_urljoin = use_urljoin
        self.base_url = base_url

    def download_segments(self):
        try:
            if os.path.exists(self.file_name):
                os.remove(self.file_name)
            
            # Construire l'URL complète si use_urljoin est True
            if self.use_urljoin and self.base_url:
                m3u8_url = urljoin(self.base_url, self.best_qualite_url)
                self.logger.debug(f"URL construite avec urljoin: {m3u8_url}")
            else:
                m3u8_url = self.best_qualite_url
                self.logger.debug(f"URL utilisée directement: {m3u8_url}")
            
            headers_string = '\r\n'.join(f"{k}: {v}" for k, v in self.headers_dict.items())
            # Créer le stream d'entrée avec les headers
            input_stream = ffmpeg.input(
                m3u8_url,
                #protocol_whitelist="file,https,http,tls,tcp",
                user_agent=self.user_agent,
                headers=headers_string
            )
            
            # Configurer le stream de sortie
            output_stream = ffmpeg.output(
                input_stream,
                self.file_name,
                c='copy'  # Copier les streams sans ré-encoder
            )
            
            # Exécuter la commande
            ffmpeg.run(output_stream, capture_stdout=True, capture_stderr=True)
            
            self.logger.debug(f"Téléchargement des segments réussi : {self.file_name}")
            return True
            
        except ffmpeg.Error as e:
            error_message = e.stderr.decode()
            if "403 Forbidden" in error_message:
                self.logger.error(f"Erreur ffmpeg 403: Forbidden for url - {m3u8_url}")
                self.logger.debug(f"{self.headers_dict}, {m3u8_url}, {self.file_name}")
                self.logger.debug(f"Erreur ffmpeg : {error_message}")
                return False
            self.logger.error(f"Erreur ffmpeg : {error_message}")
            return False
        except Exception as e:
            self.logger.error(f"Erreur lors du téléchargement des segments : {e}")
            return False
