"""Photos de vente de l'affiche de naissance, avec les mises en scène de la carte du ciel.

    python3 photos.py DOSSIER_DES_AFFICHES DOSSIER_DE_SORTIE

DOSSIER_DES_AFFICHES contient brun.png, creme.png, bleu.png (A3) et detail.png (A2, 300 points par pouce), faites avec
affiche_naissance.py et des prénoms inventés. Les cadres sont une mise en scène : l'affiche est vendue sans cadre.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "carte-du-ciel"))
import mise_en_scene as scene  # noqa: E402

FORMATS = [("21 × 30 cm", 297, "22,90 €"), ("30 × 42 cm", 420, "32,90 €"), ("42 × 59 cm", 594, "42,90 €")]


def fin_du_texte(affiche, haut, bas):
    """Bord droit (en mm sur un A3) de ce qui est écrit entre deux hauteurs, pour y accrocher un trait."""
    im = np.asarray(Image.open(affiche).convert("RGB")).astype(int)
    k = im.shape[1] / 297
    bande = im[round(haut * k):round(bas * k)]
    ecrit = (np.abs(bande - bande[:, :3].mean((0, 1))).sum(-1) > 120).any(0)
    return ecrit.nonzero()[0].max() / k + 4


def points(affiche):
    return [(208, 119.5, 520, "La vraie Lune", ["ses cratères et sa lumière,", "le jour et à l'heure", "de la naissance"]),
            (247.5, 193.2, 850, "Son cycle", ["30 étapes, celle de", "la naissance est entourée"]),
            (fin_du_texte(affiche, 275, 305), 291, 1128, "Le prénom", []),
            (fin_du_texte(affiche, 316, 328), 322.4, 1290, "Votre phrase", []),
            (fin_du_texte(affiche, 346, 356), 351, 1452, "La naissance", ["date, heure, poids, taille"]),
            (fin_du_texte(affiche, 380, 387), 383.4, 1690, "La ville", ["et la phase de la Lune"])]


def main(affiches, sortie):
    a, s = Path(affiches), Path(sortie)
    s.mkdir(parents=True, exist_ok=True)
    brun, creme, bleu = (str(a / f"{n}.png") for n in ("brun", "creme", "bleu"))
    faites = [scene.seule(brun, s / "1-lune-de-naissance-brun.jpg"),
              scene.legende(brun, s / "2-lune-de-naissance-legende.jpg", points(brun)),
              scene.seule(creme, s / "3-lune-de-naissance-creme.jpg"),
              scene.seule(bleu, s / "4-lune-de-naissance-bleu.jpg"),
              scene.trio(brun, creme, bleu, s / "5-lune-de-naissance-3-couleurs.jpg"),
              scene.tailles(creme, s / "6-lune-de-naissance-tailles-2.jpg", FORMATS),
              scene.detail(str(a / "detail.png"), s / "8-lune-de-naissance-relief.jpg", .50, .335,
                           ("Les vrais cratères,", "*sous la vraie lumière*"), .34)]
    for image, chemin in faites:
        image.save(chemin, quality=90)
        print("✅", chemin.name, image.size)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
