#!/usr/bin/env python3
"""Transforme des captures d'écran (AliExpress, Temu…) en photos produit propres.

Pourquoi : la visionneuse plein écran d'AliExpress donne souvent un écran noir en
capture, donc on recadre la photo depuis la page produit. Attention : l'image que
tu VOIS (Claude) est souvent réduite (ex. 924 px de large) alors que la capture
réelle d'un iPhone fait 1170 px de large. Les coordonnées doivent être en pixels
réels : utilise « grille », ou --vue-largeur pour convertir.

Commandes :
  info IMAGE...
      Affiche la taille réelle de chaque image.
  grille IMAGE --sortie GRILLE.png [--pas 100]
      Copie avec un quadrillage numéroté en pixels réels : regarde-la pour lire
      les coordonnées de la zone à garder.
  couper IMAGE --boite x0,y0,x1,y1 --sortie PHOTO.jpg
         [--vue-largeur 924] [--carre flou|creme|blanc] [--taille 2048]
      Recadre la zone. --vue-largeur : largeur de l'image telle que tu l'as vue,
      si tes coordonnées viennent de cette vue réduite. --carre : complète en carré
      (fond flou de la photo, crème Trouvaille ou blanc). --taille : côté max final.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

CREME = (251, 246, 241)


def ouvrir(chemin):
    im = Image.open(chemin)
    return ImageOps.exif_transpose(im).convert("RGB")


def police(taille):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              str(Path(__file__).resolve().parent.parent / "assets" / "polices" / "Inter-SemiBold.otf")):
        if Path(p).exists():
            return ImageFont.truetype(p, taille)
    return ImageFont.load_default(size=taille)


def cmd_info(a):
    for f in a.images:
        im = Image.open(f)
        print(f"{f} : {im.width} x {im.height} px")


def cmd_grille(a):
    im = ouvrir(a.image)
    pas = a.pas or (100 if im.width <= 1600 else 200)
    calque = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(calque)
    f = police(max(14, im.width // 45))
    for x in range(0, im.width, pas):
        fort = x % (pas * 5) == 0
        d.line([(x, 0), (x, im.height)], fill=(255, 0, 80, 200 if fort else 110), width=3 if fort else 1)
        d.text((x + 4, 4), str(x), font=f, fill=(255, 0, 80, 255), stroke_width=3, stroke_fill=(255, 255, 255, 255))
    for y in range(0, im.height, pas):
        fort = y % (pas * 5) == 0
        d.line([(0, y), (im.width, y)], fill=(0, 120, 255, 200 if fort else 110), width=3 if fort else 1)
        d.text((4, y + 2), str(y), font=f, fill=(0, 120, 255, 255), stroke_width=3, stroke_fill=(255, 255, 255, 255))
    out = Image.alpha_composite(im.convert("RGBA"), calque).convert("RGB")
    out.save(a.sortie)
    print(f"✅ grille : {a.sortie}  (image réelle {im.width} x {im.height}, un trait tous les {pas} px)")


def cmd_couper(a):
    im = ouvrir(a.image)
    try:
        x0, y0, x1, y1 = [float(v) for v in a.boite.split(",")]
    except ValueError:
        sys.exit("--boite doit ressembler à 0,255,1170,1055")
    if a.vue_largeur:
        k = im.width / a.vue_largeur
        x0, y0, x1, y1 = x0 * k, y0 * k, x1 * k, y1 * k
        print(f"Coordonnées converties (x{k:.3f}) : {int(x0)},{int(y0)},{int(x1)},{int(y1)}")
    x0, y0 = max(0, int(round(x0))), max(0, int(round(y0)))
    x1, y1 = min(im.width, int(round(x1))), min(im.height, int(round(y1)))
    if x1 - x0 < 50 or y1 - y0 < 50:
        sys.exit(f"Zone trop petite ou hors de l'image ({im.width} x {im.height}).")
    photo = im.crop((x0, y0, x1, y1))
    if a.carre:
        cote = max(photo.size)
        if a.carre == "flou":
            r = max(cote / photo.width, cote / photo.height)
            fond = photo.resize((int(photo.width * r) + 2, int(photo.height * r) + 2), Image.LANCZOS)
            fx, fy = (fond.width - cote) // 2, (fond.height - cote) // 2
            fond = fond.crop((fx, fy, fx + cote, fy + cote)).filter(ImageFilter.GaussianBlur(cote // 25))
        else:
            fond = Image.new("RGB", (cote, cote), CREME if a.carre == "creme" else (255, 255, 255))
        fond.paste(photo, ((cote - photo.width) // 2, (cote - photo.height) // 2))
        photo = fond
    if a.taille and max(photo.size) > a.taille:
        photo.thumbnail((a.taille, a.taille), Image.LANCZOS)
    Path(a.sortie).parent.mkdir(parents=True, exist_ok=True)
    photo.save(a.sortie, quality=92, optimize=True)
    print(f"✅ {a.sortie}  ({photo.width} x {photo.height})  — vérifie-la : plus de barre, bouton ni prix d'AliExpress ?")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("info")
    p.add_argument("images", nargs="+")
    p.set_defaults(func=cmd_info)
    p = sub.add_parser("grille")
    p.add_argument("image")
    p.add_argument("--sortie", required=True)
    p.add_argument("--pas", type=int)
    p.set_defaults(func=cmd_grille)
    p = sub.add_parser("couper")
    p.add_argument("image")
    p.add_argument("--boite", required=True, help="x0,y0,x1,y1 en pixels réels (ou de la vue, avec --vue-largeur)")
    p.add_argument("--sortie", required=True)
    p.add_argument("--vue-largeur", type=float)
    p.add_argument("--carre", choices=["flou", "creme", "blanc"])
    p.add_argument("--taille", type=int, default=2048)
    p.set_defaults(func=cmd_couper)
    a = ap.parse_args()
    a.func(a)


if __name__ == "__main__":
    main()
