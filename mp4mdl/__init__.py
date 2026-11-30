"""
MP4MDL - Un outil pour télécharger et gérer des vidéos MP4
"""

__version__ = "0.2.0"

from .mp4mdl import mp4mdl, supported_hosts, supports, SUPPORTED_SITES
from .errors import DownloadError
from . import errors
