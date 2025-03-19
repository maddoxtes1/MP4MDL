from scrap import *
from downloaders import *
from urllib.parse import urlparse
import os
import uuid
import shutil

class manager:
    def __init__(self, download_path, url):
        site = {"video.sibnet.ru": self.sibnet, "vidmoly.to": self.vidmoly, "oneupload.to": self.oneupload, "sendvid.com": self.sendvid}
        self.download_path = download_path
        self.url = url

        self.success_path = f"{self.download_path}/success"
        if not os.path.exists(self.success_path):
            os.makedirs(self.success_path)
    
        random_name = str(uuid.uuid4())
        self.temp_name = f"{random_name}"
        self.temp_path = f"{download_path}/{self.temp_name}"
        if not os.path.exists(self.temp_path):
            os.makedirs(self.temp_path, exist_ok=True)
        self.file_name = f"{self.temp_path}/{self.temp_name}.mp4"

    
        parsed_url = urlparse(url)
        base_name = parsed_url.netloc

        if base_name in site:
            status = site[base_name]()
            if status:
                path= self.move_to_success(self.file_name)
                if path == False:
                    self.cleanup()
                    return False
                else:
                    self.cleanup()
                    return True
            else:
                self.cleanup()
                return False
        else:
            raise ValueError(f"Le site {base_name} n'est pas supporté")
    
    def move_to_success(self, file_path):
        try:
            file_name = os.path.basename(file_path)
            new_path = os.path.join(self.success_path, file_name)
            shutil.move(file_path, new_path)
            return new_path
        except Exception as e:
            print(f"Erreur lors du déplacement du fichier: {e}")
            return False

    def cleanup(self):
        try:
            shutil.rmtree(self.temp_name)
        except Exception as e:
            print(f"Erreur lors de la suppression du dossier temporaire: {e}")
    
    def sibnet(self):
        mp4_url = sibnet_scrap(self.url)
        if mp4_url:
            headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/88.0.4324.190 Safari/537.36", "Referer": f"https://video.sibnet.ru"}
            status = mp4_downloader(headers, mp4_url, self.file_name)
            return status
        else:
            return False
    
    def vidmoly(self):
        pass

    def oneupload(self):
        pass
    
    def sendvid(self):
        pass



