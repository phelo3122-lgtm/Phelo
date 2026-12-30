"""Détache le sujet d'une photo (animal, personne) de son fond. Tout se calcule sur place : la photo n'est envoyée nulle part.

Modèle BiRefNet (licence MIT), version légère distribuée par rembg (licence MIT), 224 Mo, téléchargé une seule fois.
"""
import hashlib
import os
import urllib.request
from pathlib import Path

import cv2
import numpy as np

ADRESSE = "https://github.com/danielgatis/rembg/releases/download/v0.0.0/BiRefNet-general-bb_swin_v1_tiny-epoch_232.onnx"
EMPREINTE = "5600024376f572a557870a5eb0afb1e5961636bef4e1e22132025467d0f03333"
COTE = 1024


def modele():
    f = Path(os.environ.get("TROUVAILLE_MODELES", Path.home() / ".cache" / "trouvaille")) / "birefnet-leger.onnx"
    if not f.exists():
        f.parent.mkdir(parents=True, exist_ok=True)
        print("   téléchargement du modèle de découpe (224 Mo, une seule fois)…")
        essai = f.with_suffix(".part")
        urllib.request.urlretrieve(ADRESSE, essai)
        if hashlib.sha256(essai.read_bytes()).hexdigest() != EMPREINTE:
            essai.unlink()
            raise SystemExit("Le modèle téléchargé n'est pas celui attendu : rien n'a été gardé.")
        essai.rename(f)
    return f


def masque(rgb):
    """Part de sujet dans chaque point de la photo, de 0 (fond) à 1 (sujet)."""
    import onnxruntime as ort
    s = ort.InferenceSession(str(modele()), providers=["CPUExecutionProvider"])
    x = cv2.resize(rgb, (COTE, COTE), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    x = (x - np.array([.485, .456, .406], np.float32)) / np.array([.229, .224, .225], np.float32)
    y = s.run(None, {s.get_inputs()[0].name: x.transpose(2, 0, 1)[None]})[0][0, 0]
    y = 1 / (1 + np.exp(-y))
    y = (y - y.min()) / (y.max() - y.min() + 1e-6)
    return sans_miettes(cv2.resize(y.astype(np.float32), rgb.shape[1::-1], interpolation=cv2.INTER_CUBIC).clip(0, 1))


def sans_miettes(k, part=.12):
    """Retire les petits morceaux détachés du sujet : brins d'herbe, jouet, coin de meuble."""
    n, zones, infos, _ = cv2.connectedComponentsWithStats((k > .35).astype(np.uint8), connectivity=8)
    if n < 3:
        return k
    aires = infos[1:, cv2.CC_STAT_AREA]
    garde = np.isin(zones, 1 + np.where(aires >= part * aires.max())[0]).astype(np.uint8)
    marge = max(3, round(max(k.shape) / 120)) | 1          # les poils fins autour du sujet restent
    return k * cv2.dilate(garde, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (marge, marge)))


def sans_lisere(rgb, k):
    """Sur le contour, la couleur du fond (herbe, mur) se mélange à celle du poil : on retire la part du fond."""
    r = max(2, round(max(k.shape) / 260))
    rond = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
    dedans, dehors = (cv2.erode(z.astype(np.uint8), rond) for z in (k > .95, k < .05))
    if not dedans.any() or not dehors.any():
        return rgb
    x = rgb.astype(np.float32) / 255
    doux = cv2.GaussianBlur(x, (0, 0), r / 2)

    def voisin(zone):                                      # couleur du point de la zone le plus proche
        _, no = cv2.distanceTransformWithLabels(1 - zone, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
        ys, xs = np.where(zone)
        rang = np.zeros(no.max() + 1, np.int64)
        rang[no[ys, xs]] = np.arange(len(ys))
        return doux[ys, xs][rang[no]]
    poil, fond = voisin(dedans), voisin(dehors)
    ecart = poil - fond
    taille = (ecart ** 2).sum(-1)
    part = np.clip(((x - fond) * ecart).sum(-1) / (taille + 1e-4), 0, 1)      # part de poil dans le mélange
    reste = np.sqrt(((x - fond - part[..., None] * ecart) ** 2).sum(-1))      # autre couleur (moustache, oreille) : ne pas toucher
    sur = np.exp(-(reste / (.30 * np.sqrt(taille) + .03)) ** 2) * np.clip(taille / .02, 0, 1)
    bord = 1 - cv2.GaussianBlur(dedans.astype(np.float32), (0, 0), r / 2)
    x += ((1 - part) * sur * bord)[..., None] * ecart
    return (x.clip(0, 1) * 255 + .5).astype(np.uint8)
