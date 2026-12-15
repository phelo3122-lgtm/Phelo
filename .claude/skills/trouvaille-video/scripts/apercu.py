#!/usr/bin/env python3
"""Planche d'images d'une vidéo (pour la vérifier sans la lire) et infos techniques.

    python3 apercu.py VIDEO [--sortie planche.jpg] [--images 12] [--colonnes 4] [--zones]
    python3 apercu.py VIDEO --temps 0,1.5,3.2          # images à des instants précis
    python3 apercu.py --infos VIDEO [VIDEO...]         # taille, durée, HDR, son…

--zones colorie en rouge les zones cachées par l'interface TikTok (haut, bas,
boutons à droite) : aucun texte important ne doit s'y trouver.
Les vidéos HDR de l'iPhone sont converties pour l'aperçu comme pour le montage.
"""
from __future__ import annotations

import argparse
import io
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from charte import MARINE, police  # noqa: E402
from video_outils import BAS_LIBRE, DROITE_LIBRE, HAUT_LIBRE, H, L, decrire, filtre_sdr, infos, verifier_ffmpeg  # noqa: E402


def image_a(video, inf, t, cote=480):
    vf = f"{filtre_sdr(inf)}scale='if(gt(iw,ih),{cote},-2)':'if(gt(iw,ih),-2,{cote})'"
    r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-ss", f"{t:.3f}", "-i", str(video),
                        "-frames:v", "1", "-vf", vf, "-f", "image2pipe", "-c:v", "png", "-"],
                       capture_output=True)
    if r.returncode or not r.stdout:
        return None
    return Image.open(io.BytesIO(r.stdout)).convert("RGB")


def zones(im):
    w, h = im.size
    calque = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(calque)
    rouge = (230, 40, 40, 90)
    d.rectangle((0, 0, w, int(h * HAUT_LIBRE / H)), fill=rouge)
    d.rectangle((0, int(h * BAS_LIBRE / H), w, h), fill=rouge)
    d.rectangle((int(w * DROITE_LIBRE / L), int(h * 0.45), w, int(h * BAS_LIBRE / H)), fill=rouge)
    return Image.alpha_composite(im.convert("RGBA"), calque).convert("RGB")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("videos", nargs="+")
    ap.add_argument("--infos", action="store_true", help="afficher seulement les infos")
    ap.add_argument("--sortie", help="image de sortie (défaut : VIDEO-planche.jpg)")
    ap.add_argument("--images", type=int, default=12)
    ap.add_argument("--colonnes", type=int)
    ap.add_argument("--temps", help="instants en secondes séparés par des virgules (ex. 0,1.5,3)")
    ap.add_argument("--zones", action="store_true", help="montrer les zones cachées par TikTok")
    a = ap.parse_args()
    verifier_ffmpeg()

    for v in a.videos:
        print(decrire(infos(v)))
    if a.infos:
        return

    video = Path(a.videos[0])
    inf = infos(video)
    if a.temps:
        instants = [float(x) for x in a.temps.replace(" ", "").split(",") if x]
    else:
        n = max(1, a.images)
        instants = [inf["duree"] * (i + 0.5) / n for i in range(n)]
    vignettes = []
    for t in instants:
        im = image_a(video, inf, min(t, max(0.0, inf["duree"] - 0.05)))
        if im is not None:
            vignettes.append((t, zones(im) if a.zones else im))
    if not vignettes:
        raise SystemExit("Aucune image extraite : la vidéo est-elle lisible ?")

    vw, vh = vignettes[0][1].size
    col = a.colonnes or (6 if vw > vh else 4)
    col = min(col, len(vignettes))
    lignes = (len(vignettes) + col - 1) // col
    marge, legende = 12, 40
    planche = Image.new("RGB", (col * (vw + marge) + marge, lignes * (vh + legende + marge) + marge), (235, 235, 240))
    d = ImageDraw.Draw(planche)
    f = police("gras", 26)
    for i, (t, im) in enumerate(vignettes):
        x = marge + (i % col) * (vw + marge)
        y = marge + (i // col) * (vh + legende + marge)
        planche.paste(im.resize((vw, vh)), (x, y))
        d.text((x + vw / 2, y + vh + 6), f"{t:.1f} s".replace(".", ","), font=f, fill=MARINE, anchor="ma")
    sortie = Path(a.sortie) if a.sortie else video.with_name(video.stem + "-planche.jpg")
    planche.save(sortie, quality=85)
    print(f"🖼️  {sortie}")


if __name__ == "__main__":
    main()
