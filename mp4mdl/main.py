"""Commande `mp4mdl` (installée par pip).

    mp4mdl URL fichier.mp4 [--temp DOSSIER] [-v]
    mp4mdl --hosts
"""
import argparse
import logging
import sys
import tempfile

from . import __version__
from .mp4mdl import mp4mdl, supported_hosts


def _print_progress(event):
    percent = event.get("percent")
    speed = event.get("speed")
    text = f"\r{event['stage']:<8} {'' if percent is None else f'{percent:5.1f} %'}"
    if speed:
        text += f"  {speed / 1024 / 1024:.1f} Mo/s"
    sys.stderr.write(text.ljust(40))
    sys.stderr.flush()


def main(argv=None):
    parser = argparse.ArgumentParser(prog="mp4mdl", description="Télécharge une vidéo depuis un lecteur en ligne.")
    parser.add_argument("url", nargs="?")
    parser.add_argument("output", nargs="?", help="fichier mp4 final")
    parser.add_argument("--temp", default=tempfile.gettempdir(), help="dossier temporaire")
    parser.add_argument("--hosts", action="store_true", help="liste les domaines supportés")
    parser.add_argument("-v", "--verbose", action="store_true")
    parser.add_argument("--version", action="version", version=f"mp4mdl {__version__}")
    args = parser.parse_args(argv)

    if args.hosts:
        print("\n".join(sorted(supported_hosts())))
        return 0
    if not args.url or not args.output:
        parser.error("URL et fichier de sortie requis")

    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.WARNING,
                        format="%(levelname)s %(name)s %(message)s")
    downloader = mp4mdl(download_path=args.temp, final_path=args.output, url=args.url)
    ok = downloader.download(progress=_print_progress)
    sys.stderr.write("\n")
    if not ok:
        print(f"Échec ({downloader.reason}) : {downloader.error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
