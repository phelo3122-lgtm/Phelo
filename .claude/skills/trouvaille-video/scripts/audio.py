#!/usr/bin/env python3
"""Ajoute musique et bruitages à une vidéo déjà montée (l'image n'est pas réencodée).

    python3 audio.py VIDEO --sortie FINALE.mp4 [--musique SON.mp3] [--volume-musique 0.8]
                     [--debut-musique 12] [--son-video garder|couper] [--volume-video 1]
                     [--bruitage pop@0] [--bruitage ding@7.5:0.6] [--bruitage clic.wav@3.2]
    python3 audio.py --essai-bruitages DOSSIER     # exporte pop, clic, ding, whoosh en .wav

Bruitages intégrés (fabriqués par le script, libres de droits) : pop, clic, ding,
whoosh. Format : NOM_OU_FICHIER@SECONDES[:VOLUME].
Musique : seulement un fichier que tu as le droit d'utiliser commercialement (ta
propre création, licence libre qui l'autorise, achat avec licence). Pour TikTok,
le plus sûr est d'ajouter un son de la Bibliothèque musicale commerciale dans l'app.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from video_outils import BRUITAGES, ENC_AUDIO, entrees_audio, ffmpeg, infos, verifier_ffmpeg  # noqa: E402


def lire_bruitage(texte):
    quoi, _, reste = texte.partition("@")
    instant, _, volume = reste.partition(":")
    if not quoi or not instant:
        raise SystemExit(f"Bruitage mal écrit : {texte!r} (exemple : pop@1.5 ou ding@7:0.6)")
    if quoi not in BRUITAGES and not Path(quoi).is_file():
        raise SystemExit(f"Bruitage inconnu : {quoi} (intégrés : {', '.join(BRUITAGES)} ; ou un fichier audio)")
    return quoi, float(instant.replace(",", ".")), float((volume or "0.7").replace(",", "."))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video", nargs="?")
    ap.add_argument("--sortie")
    ap.add_argument("--musique")
    ap.add_argument("--volume-musique", type=float)
    ap.add_argument("--debut-musique", type=float, default=0.0, help="commencer la musique à N s")
    ap.add_argument("--son-video", choices=["garder", "couper"], default="garder")
    ap.add_argument("--volume-video", type=float, default=1.0)
    ap.add_argument("--bruitage", action="append", default=[])
    ap.add_argument("--essai-bruitages", metavar="DOSSIER")
    a = ap.parse_args()
    verifier_ffmpeg()

    if a.essai_bruitages:
        dossier = Path(a.essai_bruitages)
        dossier.mkdir(parents=True, exist_ok=True)
        for nom, source in BRUITAGES.items():
            ffmpeg(["-f", "lavfi", "-i", source, "-ac", "2", "-ar", "44100", str(dossier / f"{nom}.wav")], nom)
            print(f"🔊 {dossier / (nom + '.wav')}")
        return
    if not a.video or not a.sortie:
        ap.error("donne la VIDEO et --sortie (ou --essai-bruitages DOSSIER)")

    inf = infos(a.video)
    garder = a.son_video == "garder" and inf["son"]
    vol_musique = a.volume_musique if a.volume_musique is not None else (0.3 if garder else 0.8)
    musique = (Path(a.musique).resolve(), vol_musique) if a.musique else None
    bruitages = [lire_bruitage(b) for b in a.bruitage]
    args, filtre, sortie_audio = entrees_audio(inf["duree"], musique, a.debut_musique, bruitages,
                                               (0, a.volume_video) if garder else None)
    ffmpeg(["-i", a.video, *args, "-filter_complex", filtre, "-map", "0:v", "-map", sortie_audio,
            "-c:v", "copy", *ENC_AUDIO, "-t", f"{inf['duree']:.3f}", "-movflags", "+faststart", a.sortie],
           "mixage audio")
    print(f"✅ {a.sortie}")


if __name__ == "__main__":
    main()
