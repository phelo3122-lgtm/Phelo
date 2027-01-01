"""Photos de vente du portrait d'animal, avec les mises en scène de la carte du ciel.

    python3 photos.py DOSSIER_DES_AFFICHES DOSSIER_DES_PHOTOS DOSSIER_DE_SORTIE

DOSSIER_DES_AFFICHES : violet.png, brun.png, bleu.png (2480 points de large), faites avec portrait_ciel.py et des noms
inventés. DOSSIER_DES_PHOTOS : violet.jpg, brun.jpg, bleu.jpg, les photos de départ, libres pour un usage commercial ;
les auteurs sont cités dans la description du produit. Les cadres sont une mise en scène : affiche vendue sans cadre.
"""
import sys
from pathlib import Path

import numpy as np
import skia as sk
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import mise_en_scene as scene  # noqa: E402
from mise_en_scene import charte, col  # noqa: E402

FORMATS = [("21 × 30 cm", 297, "29,90 €"), ("30 × 42 cm", 420, "39,90 €"), ("42 × 59 cm", 594, "49,90 €")]


def partie(image, g, h, d, b):
    """Un morceau de photo, en parts de 0 à 1."""
    im = Image.open(image).convert("RGB")
    return im.crop((round(im.width * g), round(im.height * h), round(im.width * d), round(im.height * b)))


def bords(affiche, haut, bas):
    """Bord droit (en mm sur un A3) de ce qui est écrit entre deux hauteurs, pour y accrocher un trait."""
    im = np.asarray(Image.open(affiche).convert("RGB")).astype(int)
    k = im.shape[1] / 297
    bande = im[round(haut * k):round(bas * k)]
    return (np.abs(bande - bande[:, :3].mean((0, 1))).sum(-1) > 160).any(0).nonzero()[0].max() / k + 4


def points(affiche, animal, ciel):
    return [(*ciel, 560, "Le vrai ciel", ["les étoiles et les", "constellations de cette", "date, sur votre ville"]),
            (*animal, 960, "Son portrait", ["façon aquarelle,", "d'après votre photo"]),
            (bords(affiche, 322, 341), 333, 1270, "Son nom", []),
            (bords(affiche, 352, 361), 356, 1420, "Votre phrase", []),
            (bords(affiche, 376, 384), 380, 1570, "Ville, date et heure", []),
            (bords(affiche, 388, 393), 390.8, 1720, "Position de la ville", [])]


def avant_apres(photo, affiche, sortie):
    """La photo du client, puis son affiche au mur."""
    W = H = 2000
    surf, c = scene.mur(W, H)
    scene.cadre(c, affiche, 985, 400, 880)
    l = 640
    h = round(l * photo.height / photo.width)
    c.save()
    c.translate(130 + l / 2, 640 + h / 2)
    c.rotate(-4)
    tour = sk.Rect.MakeXYWH(-l / 2 - 26, -h / 2 - 26, l + 52, h + 118)      # tirage photo, avec sa marge blanche
    for dy, f, a in ((8, 9, .26), (26, 34, .20)):
        c.drawRect(tour.makeOffset(6, dy), sk.Paint(AntiAlias=True, Color=col("#2A180F", a), MaskFilter=sk.MaskFilter.MakeBlur(sk.kNormal_BlurStyle, f)))
    c.drawRect(tour, sk.Paint(AntiAlias=True, Color=col("#FFFDF9")))
    c.drawImageRect(sk.Image.fromarray(np.asarray(photo.convert("RGBA")), colorType=sk.ColorType.kRGBA_8888_ColorType), sk.Rect.MakeXYWH(-l / 2, -h / 2, l, h), scene.lisse())
    c.restore()
    ch, trait = sk.Path(), sk.Paint(AntiAlias=True, Color=col("#3B2418"), Style=sk.Paint.kStroke_Style, StrokeWidth=11, StrokeCap=sk.Paint.kRound_Cap, StrokeJoin=sk.Paint.kRound_Join)
    ch.moveTo(560, 560); ch.quadTo(740, 420, 902, 520); c.drawPath(ch, trait)
    ch = sk.Path(); ch.moveTo(845, 528); ch.lineTo(906, 523); ch.lineTo(886, 465); c.drawPath(ch, trait)
    im = scene.vers_pil(surf).convert("RGBA")
    charte.dessiner_titre(im, W / 2, 120, ["De *sa photo* à votre mur"], 128, W - 200, centre=True)
    d = ImageDraw.Draw(im)
    for x, t in ((130 + l / 2, "Votre photo"), (985 + 440, "Son portrait")):
        d.text((x, 1800), t, font=charte.police("titre", 62), fill=charte.BRUN, anchor="mm")
    d.text((W / 2, 1912), "Vous le voyez par e-mail avant l'impression", font=charte.police("texte", 48), fill=charte.GRIS, anchor="mm")
    return im.convert("RGB"), sortie


def quelle_photo(cases, sortie):
    """Deux bonnes photos, deux mauvaises : (image, bonne ou pas, légende)."""
    W = H = 2000
    im = Image.new("RGBA", (W, H), (*charte.CREME, 255))
    charte.dessiner_titre(im, W / 2, 96, ["Quelle photo *choisir ?*"], 128, W - 200, centre=True)
    l, h = 880, 655
    for i, (photo, bonne, texte) in enumerate(cases):
        x, y = 100 + i % 2 * (l + 40), 330 + i // 2 * (h + 150)
        charte.coller_arrondi(im, charte.couvrir(photo, l, h), x, y, 40)
        cx, cy = x + 66, y + h + 58
        if bonne:
            charte.coche(im, cx, cy, 36)
        else:
            d = ImageDraw.Draw(im)
            d.ellipse((cx - 36, cy - 36, cx + 36, cy + 36), fill=charte.BRUN)
            for s in (-1, 1):
                d.line((cx - 14, cy - 14 * s, cx + 14, cy + 14 * s), fill=charte.CREME, width=9)
        ImageDraw.Draw(im).text((cx + 62, cy), texte, font=charte.police("gras", 50), fill=charte.BRUN, anchor="lm")
    return im.convert("RGB"), sortie


def main(affiches, photos, sortie):
    a, p, s = Path(affiches), Path(photos), Path(sortie)
    s.mkdir(parents=True, exist_ok=True)
    violet, brun, bleu = (str(a / f"{n}.png") for n in ("violet", "brun", "bleu"))
    setter = Image.open(p / "violet.jpg").convert("RGB")
    berger, coupe = partie(p / "brun.jpg", .16, .0, 1, .94), partie(p / "brun.jpg", .42, .20, .80, .62)
    chaton = partie(p / "bleu.jpg", .25, .0, .95, .69)
    ratee = ImageEnhance.Brightness(chaton.filter(ImageFilter.GaussianBlur(chaton.width / 90))).enhance(.5)
    faites = [scene.seule(violet, s / "1-portrait-animal-violet.jpg"),
              avant_apres(setter.crop((250, 40, 850, 782)), violet, s / "2-portrait-animal-photo-affiche.jpg"),
              scene.legende(violet, s / "3-portrait-animal-legende.jpg", points(violet, (196, 214), (248, 134)), "#FDFBF6"),
              scene.seule(brun, s / "4-portrait-animal-brun.jpg"),
              scene.seule(bleu, s / "5-portrait-animal-bleu.jpg"),
              scene.trio(violet, bleu, brun, s / "6-portrait-animal-3-ciels.jpg"),
              scene.detail(brun, s / "7-portrait-animal-details.jpg", .52, .405, ("Son regard,", "*façon aquarelle*"), .46),
              scene.tailles(violet, s / "8-portrait-animal-tailles-2.jpg", FORMATS),
              quelle_photo([(berger, True, "Toute la tête, bien nette"), (chaton, True, "De jour, à sa hauteur"),
                            (coupe, False, "Oreilles coupées"), (ratee, False, "Floue ou trop sombre")], s / "10-portrait-animal-quelle-photo.jpg"),
              scene.fichier(violet, s / "11-portrait-animal-fichier.jpg", ("Votre portrait", "est prêt"), "portrait", "après votre oui")]
    for image, chemin in faites:
        image.save(chemin, quality=90)
        print("✅", chemin.name, image.size)


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
