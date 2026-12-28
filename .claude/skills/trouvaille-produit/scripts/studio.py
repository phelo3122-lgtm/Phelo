#!/usr/bin/env python3
"""Photo « studio Trouvaille » : détoure de vraies photos et les pose sur un fond de la marque.

    python3 studio.py studio.json [--modele isnet-general-use.onnx] [--sortie DOSSIER]

À quoi ça sert : les photos des fournisseurs ont toutes un décor différent. Avec le même fond, la boutique
ressemble à une vraie marque, et un lot peut être montré en entier à partir de photos du même objet.
On ne redessine jamais l'objet : on le découpe, on le pose, on ajoute son ombre.

{
  "taille": 1600,
  "images": [
    {"fichier": "1-duo.jpg", "fond": "bleu", "base": 1130, "ecart": -20,
     "objets": [{"photo": "a.jpg", "hauteur": 620, "trous": [[[418, 564], [400, 561]]]},
                {"photo": "b.jpg", "hauteur": 640, "descend": 20}]}
  ]
}
fond     bleu, brun, sable ou creme (couleurs de la marque)
base     hauteur de la table, en pixels depuis le haut
ecart    espace entre deux objets (négatif : ils se chevauchent un peu)
trous    zones à vider (l'intérieur d'une anse…), en pixels de la photo sans ses bandes unies (et après « boite »)
boite    [gauche, haut, droite, bas] : garde cette partie de la photo, pour laisser dehors un vase ou un tableau.
         L'objet doit y être en entier, sinon il est coupé
photo    une image déjà découpée (fond transparent, .webp ou .png) est posée telle quelle
descend  objet posé un peu plus près de nous
groupe   true : plusieurs objets dans la même photo (un service) ; chacun reçoit son ombre

Modèle de détourage (178 Mo, jamais dans le dépôt) :
https://github.com/danielgatis/rembg/releases/download/v0.0.0/isnet-general-use.onnx
Bibliothèques : pip install onnxruntime numpy pillow scipy
"""
import argparse
import json
import os

import numpy as np
import onnxruntime as ort
from PIL import Image, ImageDraw, ImageFilter, ImageOps
from scipy import ndimage as nd

# haut du fond, bas du fond, couleur des ombres, force des ombres
FONDS = {
    "bleu": ((172, 208, 237), (150, 191, 228), (52, 84, 120), 0.50),
    "brun": ((74, 48, 34), (52, 32, 22), (14, 7, 4), 0.80),
    "sable": ((232, 218, 198), (214, 194, 168), (104, 76, 52), 0.50),
    "creme": ((247, 240, 230), (236, 225, 209), (120, 94, 70), 0.42),
}


def sans_bandes(image):
    """Enlève les bandes unies que certains fournisseurs ajoutent en haut et en bas."""
    t = np.asarray(image).astype(int)
    pleines = np.where(t.std(axis=1).max(axis=1) >= 2)[0]
    if len(pleines) == 0 or (pleines[0] < 4 and pleines[-1] > image.height - 5):
        return image
    return image.crop((0, int(pleines[0]) + 2, image.width, int(pleines[-1]) - 1))


def detourer(chemin, session, trous=(), boite=None):
    brute = Image.open(chemin)
    if brute.mode == "RGBA":                                 # déjà découpée et corrigée à la main
        return brute.crop(brute.getchannel("A").point(lambda v: 255 if v > 128 else 0).getbbox())
    photo = sans_bandes(ImageOps.exif_transpose(brute).convert("RGB"))
    if boite:
        photo = photo.crop(tuple(boite))
    x = np.asarray(photo.resize((1024, 1024), Image.LANCZOS)).astype(np.float32) / 255 - 0.5
    m = session.run(None, {session.get_inputs()[0].name: x.transpose(2, 0, 1)[None]})[0][0, 0]
    m = (m - m.min()) / max(float(m.max() - m.min()), 1e-6)
    m = np.asarray(Image.fromarray((m * 255).astype("uint8")).resize(photo.size, Image.LANCZOS)) / 255
    m = np.clip((m - 0.5) / 0.4, 0, 1)                       # pas de voile autour de l'objet
    zones, n = nd.label(m > 0.5)
    if n == 0:
        raise SystemExit(f"{chemin} : aucun objet trouvé.")
    principal = zones == int(np.argmax(nd.sum(m > 0.5, zones, range(1, n + 1)))) + 1
    m *= nd.binary_dilation(principal, iterations=3)
    if trous:
        z = 3                                                # dessin agrandi puis réduit : bord lisse
        vide = Image.new("L", (photo.width * z, photo.height * z), 0)
        for t in trous:
            ImageDraw.Draw(vide).polygon([(px * z, py * z) for px, py in t], fill=255)
        vide = vide.resize(photo.size, Image.LANCZOS).filter(ImageFilter.GaussianBlur(1))
        m *= 1 - np.asarray(vide) / 255
    objet = photo.convert("RGBA")
    objet.putalpha(Image.fromarray((m * 255).astype("uint8")))
    return objet.crop(objet.getchannel("A").point(lambda v: 255 if v > 128 else 0).getbbox())


def fond(nom, taille):
    haut, bas, _, _ = FONDS[nom]
    y = np.linspace(0, 1, taille)[:, None, None]
    x = np.linspace(-1, 1, taille)[None, :, None]
    a = np.array(haut)[None, None] * (1 - y) + np.array(bas)[None, None] * y
    a = np.broadcast_to(a, (taille, taille, 3)).copy()
    a += (255 - a) * np.exp(-((x + 0.2) ** 2 / 0.9 + (y - 0.4) ** 2 / 0.25)) * 0.14
    a += np.random.default_rng(1).normal(0, 0.9, (taille, taille, 1))      # évite les rayures de dégradé
    return Image.fromarray(np.clip(a, 0, 255).astype("uint8"))


def assise(objet):
    """Bords gauche et droit de la partie posée sur la table (sans l'anse)."""
    a = np.asarray(objet.getchannel("A")) > 128
    h = a.shape[0]
    c = np.where(a[int(h * 0.90):int(h * 0.97)].any(axis=0))[0]
    return int(c[0]), int(c[-1])


def ombre(image, objet, x, y, nom):
    _, _, couleur, force = FONDS[nom]
    g, d = assise(objet)
    larg, pied, e = d - g, y + objet.height, objet.height / 620
    aplat = Image.new("RGB", image.size, couleur)
    for boite, flou, f in (
        ((x + g + larg * 0.05, pied - 62 * e, x + d + larg * 0.55, pied + 16 * e), 30 * e, force * 0.75),
        ((x + g - larg * 0.02, pied - 44 * e, x + d + larg * 0.14, pied + 14 * e), 14 * e, force),
        ((x + g + larg * 0.02, pied - 26 * e, x + d + larg * 0.01, pied + 6 * e), 5 * e, min(1, force * 1.5)),
    ):
        m = Image.new("L", image.size, 0)
        ImageDraw.Draw(m).ellipse(boite, fill=round(255 * f))
        image.paste(aplat, (0, 0), m.filter(ImageFilter.GaussianBlur(flou)))


def ombre_groupe(image, objet, x, y, nom):
    """Ombre douce sous chaque objet d'une photo de groupe, plus légère vers le haut (le fond est loin)."""
    _, _, couleur, force = FONDS[nom]
    e = objet.height / 1100
    rampe = np.clip((np.linspace(0, 1, objet.height) - 0.25) / 0.25, 0, 1)[:, None]
    masque = Image.fromarray((np.asarray(objet.getchannel("A")) * rampe).astype("uint8"))
    aplat = Image.new("RGB", image.size, couleur)
    for dx, dy, flou, f in ((26, 34, 30, 0.55), (10, 16, 11, 0.7), (2, 6, 3.5, 0.9)):
        m = Image.new("L", image.size, 0)
        m.paste(masque, (round(x + dx * e), round(y + dy * e)))
        image.paste(aplat, (0, 0), m.filter(ImageFilter.GaussianBlur(flou * e)).point(lambda v, k=f * force: round(v * k)))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("spec")
    p.add_argument("--modele", default=os.environ.get("MODELE_DETOURAGE", "isnet-general-use.onnx"))
    p.add_argument("--sortie")
    a = p.parse_args()
    spec = json.load(open(a.spec, encoding="utf-8"))
    dossier = os.path.dirname(os.path.abspath(a.spec))
    sortie = a.sortie or dossier
    session = ort.InferenceSession(a.modele, providers=["CPUExecutionProvider"])
    taille = spec.get("taille", 1600)
    for v in spec["images"]:
        image = fond(v["fond"], taille)
        poses = []
        for o in v["objets"]:
            objet = detourer(os.path.join(dossier, o["photo"]), session, o.get("trous", ()), o.get("boite"))
            h = o["hauteur"]
            poses.append([objet.resize((round(objet.width * h / objet.height), h), Image.LANCZOS),
                          o.get("descend", 0), ombre_groupe if o.get("groupe") else ombre])
        ecart = v.get("ecart", 40)
        x = (taille - sum(q[0].width for q in poses) - ecart * (len(poses) - 1)) // 2 + v.get("decale", 0)
        for q in poses:
            q += [x, v["base"] - q[0].height + q[1]]
            x += q[0].width + ecart
        for objet, _, poser_ombre, px, py in poses:
            poser_ombre(image, objet, px, py, v["fond"])
        for objet, _, _, px, py in poses:
            image.paste(objet, (px, py), objet)
        chemin = os.path.join(sortie, v["fichier"])
        image.save(chemin, quality=92, subsampling=0, optimize=True)
        print(chemin, image.size, f"{os.path.getsize(chemin) // 1024} Ko")


if __name__ == "__main__":
    main()
