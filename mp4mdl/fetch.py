"""Requêtes HTTP communes : délai maximum et erreurs traduites en raisons (voir errors.py)."""
import requests

from .errors import DownloadError, NETWORK, reason_for_status

TIMEOUT = 30


def get_page(url, headers, logger, allow_redirects=True):
    try:
        response = requests.get(url, headers=headers, allow_redirects=allow_redirects, timeout=TIMEOUT)
    except requests.RequestException as e:
        logger.error(f"Erreur réseau sur {url} : {e}")
        raise DownloadError(NETWORK, str(e)) from e
    if response.status_code >= 400:
        reason = reason_for_status(response.status_code)
        logger.error(f"HTTP {response.status_code} sur {url}")
        raise DownloadError(reason, f"HTTP {response.status_code}")
    return response
