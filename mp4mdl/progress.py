"""Avancement d'un téléchargement.

L'appelant passe `progress=fonction` à `mp4mdl.download()`. La fonction reçoit un dict :

    {"stage": "resolve" | "download" | "move" | "done",
     "percent": 0–100 ou None (total inconnu),
     "downloaded": octets écrits,
     "total": octets attendus ou None,
     "speed": octets / seconde ou None,
     "position": secondes de vidéo faites (flux en segments) ou None,
     "duration": durée totale en secondes ou None}

Les appels sont espacés (au plus deux par seconde), sauf le changement d'étape et la fin.
Une erreur dans la fonction de l'appelant n'arrête jamais le téléchargement.
"""
import time


class Progress:
    def __init__(self, callback=None, logger=None, interval=0.5):
        self.callback = callback
        self.logger = logger
        self.interval = interval
        self._last = 0.0
        self._stage = None

    def stage(self, name):
        self._stage = name
        self._send({"stage": name, "percent": 100.0 if name == "done" else None, "downloaded": 0,
                    "total": None, "speed": None, "position": None, "duration": None}, force=True)

    def update(self, downloaded=0, total=None, speed=None, position=None, duration=None, force=False):
        percent = None
        if total:
            percent = min(100.0, downloaded * 100.0 / total)
        elif duration and position is not None:
            percent = min(100.0, position * 100.0 / duration)
        self._send({"stage": self._stage or "download", "percent": None if percent is None else round(percent, 1),
                    "downloaded": downloaded, "total": total, "speed": speed,
                    "position": position, "duration": duration}, force=force)

    def _send(self, event, force=False):
        if not self.callback:
            return
        now = time.monotonic()
        if not force and now - self._last < self.interval:
            return
        self._last = now
        try:
            self.callback(event)
        except Exception as e:  # la fonction de l'appelant ne doit pas casser le téléchargement
            if self.logger:
                self.logger.debug(f"Erreur dans la fonction d'avancement : {e}")


NO_PROGRESS = Progress()
