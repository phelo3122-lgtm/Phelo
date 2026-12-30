"""La photo du client, peinte à l'aquarelle devant le vrai ciel de sa date. Aucun service payant, aucune photo envoyée ailleurs.

    python3 portrait_ciel.py --photo chien.jpg --noms "Ruby" --phrase "Le soir où tu es entrée dans notre vie" \
        --lat 50.6292 --lon 3.0573 --fuseau Europe/Paris --lieu Lille --date 2014-08-09 --heure 23:00 --sortie ruby.png

--ambiance : nuit (violet et orange), bleu ou brun. --largeur : 1240 points pour un essai, 2480 pour imprimer.
--cadre g,h,d,b : partie de la photo à garder (parts de 0 à 1). --graine : un autre nombre change les taches de peinture.
--personne : pour un visage. Le teint reste celui de la photo, mais le rendu n'est pas encore assez beau pour être vendu.

Dépendances : numpy, pillow, opencv-python-headless, numba, onnxruntime (et geonamescache avec --ville).
"""
import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ICI = Path(__file__).resolve().parent
sys.path[:0] = [str(ICI), str(ICI.parent)]
import carte_du_ciel as C  # noqa: E402
import peinture as P  # noqa: E402

# ciel : du haut vers le bas. ombres, lumieres : couleurs glissées dans le sujet pour le lier au ciel.
AMBIANCES = {
    "nuit": dict(ciel=["#232A5C", "#4B4391", "#8A5FA8", "#E58A78", "#F6BE83"],
                 ombres=["#3A3F86", "#6E57AE", "#4F79C0", "#4B3E8C"], lumieres=["#E8876F", "#F4B377", "#C78BC0"]),
    "bleu": dict(ciel=["#1E3557", "#2F5D8C", "#5E93C9", "#9CC4E8", "#EBCFA8"],
                 ombres=["#2F5D8C", "#4A7DB5", "#6A66A8", "#27507D"], lumieres=["#D9A878", "#9CC4E8", "#EBCFA8"]),
    "brun": dict(ciel=["#2C1A10", "#4A2D1C", "#7A4E33", "#B98F6B", "#9CC4E8"],
                 ombres=["#4A2D1C", "#6B4530", "#5F7F9E", "#3B2418"], lumieres=["#C99B74", "#9CC4E8", "#E2C4A0"]),
}
PAPIER, ENCRE = "#FDFBF6", "#241A33"
hexa = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255  # noqa: E731


def melange(H, W, couleurs, u, graine, echelle):
    """Couleurs mélangées en grandes zones douces."""
    somme, poids = np.zeros((H, W, 3), np.float32), 0
    for i, c in enumerate(couleurs):
        p = np.exp(4.2 * P.bruit(H, W, echelle * u, 4, graine + i))
        somme, poids = somme + p[..., None] * hexa(c), poids + p
    return somme / poids[..., None]


def grain(H, W, u, graine):
    b = np.random.default_rng(graine).standard_normal((H, W)).astype(np.float32)
    g = cv2.GaussianBlur(b, (0, 0), 1.0 * u) - cv2.GaussianBlur(b, (0, 0), 2.6 * u)
    return g / g.std()


def peindre(photo, k, M, W, H, u, amb, graine, personne):
    """Le sujet, peint : touches qui suivent les formes, lavis, pigment et traits d'encre."""
    e, force = float(M[0, 0]), .40 if personne else 1.
    src = photo.astype(np.float32) / 255
    if e < 1:
        src = cv2.GaussianBlur(src, (0, 0), .45 / e)
    a = cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).clip(0, 1)
    if e > 1.5:                                            # photo agrandie : lisser les carrés
        a = cv2.bilateralFilter(a, 0, .05, 2.0 * u)
    L = P.lab(a)
    if personne:                                           # la couleur de peau du client ne change pas
        L[..., 1:] *= 1.06
    else:                                                  # ouvrir les ombres d'un pelage sombre
        bas, moitie, haut = np.percentile(L[..., 0][k > .6], (2, 50, 98))
        etendue = max(haut - bas, 25)
        g = np.clip(np.log(.60) / np.log(np.clip((moitie - bas) / etendue, .08, .9)), .70, 1.1)
        vif = np.hypot(L[..., 1], L[..., 2])
        L[..., 0] = np.clip((L[..., 0] - bas) / etendue, 0, 1.03) ** g * 88 + 11
        L[..., 1:] *= (1.34 - .38 * P.lis(vif, 22, 65))[..., None]
    avant, a = L.copy(), P.rvb(L)
    tx, ty, an = P.flux(cv2.GaussianBlur(a, (0, 0), 1.2 * u), 3.4 * u)
    clair = P.lab(a)[..., 0]
    detail = cv2.GaussianBlur(np.abs(clair - cv2.GaussianBlur(clair, (0, 0), 4 * u)), (0, 0), 7 * u)
    rayon = (9.5 - 5.8 * P.lis(detail, 1.6, 6.0)) * u       # yeux, bouche, poils fins : touches plus petites
    rayon[k < .02] = 0
    q = P.lab(P.kuwahara(a, tx, ty, an, rayon.astype(np.float32)))
    pas = 13.                                              # lavis par paliers doux
    n = np.round(q[..., 0] / pas) * pas
    q[..., 0] = .68 * (n + pas / 2 * np.tanh(3.4 * (q[..., 0] - n) / pas)) + .32 * q[..., 0]
    calme = 1 - .75 * P.lis(detail, 2.2, 6.5)              # yeux, bouche : vraies couleurs
    vif = np.hypot(q[..., 1], q[..., 2])
    for noms, graines, poids in (
            ("ombres", (300, 210), .66 * (1 - P.lis(q[..., 0], 20, 60)) * (1 - .45 * P.lis(vif, 18, 50))),
            ("lumieres", (320, 240), .20 * P.lis(q[..., 0], 42, 62) * (1 - P.lis(q[..., 0], 80, 96)))):
        teinte, w = P.lab(melange(H, W, amb[noms], u, graine + graines[0], graines[1])), poids * force * calme
        q[..., 1:] = q[..., 1:] * (1 - w[..., None]) + teinte[..., 1:] * w[..., None] * (1.15 if noms == "ombres" else 1)
    if not personne:                                       # les lumières sont laissées au papier
        q[..., 1:] *= (1 - .7 * P.lis(q[..., 0], 84, 98))[..., None]
        q[..., 0] = 100 - (100 - q[..., 0]) * .93
    doux = cv2.GaussianBlur(q[..., 0], (0, 0), 1.2 * u)     # bords foncés des lavis, auréoles de séchage, grain
    bord = np.clip(np.hypot(cv2.Sobel(doux, cv2.CV_32F, 1, 0), cv2.Sobel(doux, cv2.CV_32F, 0, 1)) * u / 55, 0, 1)
    aur = P.bruit(H, W, 85 * u, 5, graine + 210)
    trace = np.exp(-(np.abs(aur - .12) / .022) ** 2) * P.lis(P.bruit(H, W, 160 * u, 3, graine + 211), -.1, .3)
    peint = P.pigment(P.rvb(q), 1 + .42 * P.bruit(H, W, 130 * u, 4, graine + 200) + .14 * (aur > .12) + .30 * trace
                      + .10 * grain(H, W, u, graine + 201) + .55 * bord)
    if personne:                                           # recaler les grandes zones sur la photo : même teint
        poids = cv2.GaussianBlur(k, (0, 0), 26 * u) + 1e-3
        for _ in range(2):
            z = P.lab(peint)
            ecart = z - avant
            z -= .9 * np.dstack([cv2.GaussianBlur(ecart[..., c] * k, (0, 0), 26 * u) / poids for c in range(3)])
            peint = P.rvb(z)
    trait = P.traits((P.lab(cv2.GaussianBlur(a, (0, 0), .9 * u))[..., 0] / 100).astype(np.float32), tx, ty, 1.25 * u, .985, 6 * u)
    trait = P.lis(-trait, .005, .030) * (.70 + .6 * P.bruit(H, W, 16 * u, 3, graine + 202)).clip(0, 1) * P.lis(k, .55, .95) * .82
    return peint * (1 - trait[..., None]) + hexa(ENCRE) * trait[..., None]


def ciel(H, W, u, cx, cy, R, quand, lat, lon, amb, graine, sujet):
    """Papier blanc et ciel rond au lavis, avec les vraies étoiles, constellations et Voie lactée."""
    papier = np.ones((H, W, 3), np.float32) * hexa(PAPIER)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    onde = lambda echelle, ampleur, s: P.bruit(H, W, echelle * u, 5, graine + s) * ampleur * u  # noqa: E731
    Y = yy + onde(170, 26, 3) + onde(40, 7, 4)
    r = np.hypot(xx + onde(170, 26, 1) + onde(40, 7, 2) - cx, Y - cy) / R
    g = grain(H, W, u, graine + 5)
    t = np.clip((Y + onde(330, 170, 6) - (cy - R)) / (2 * R), 0, 1) ** 1.15 * (len(amb["ciel"]) - 1)
    couleurs = np.stack([hexa(c) for c in amb["ciel"]])
    i = np.clip(t.astype(int), 0, len(couleurs) - 2)
    f = P.lis(t - i, 0, 1)[..., None]
    c = .74 * (couleurs[i] * (1 - f) + couleurs[i + 1] * f) + .26 * melange(H, W, amb["ciel"][:4], u, graine + 20, 260)
    brume = P.lis(.9 * P.bruit(H, W, 240 * u, 3, graine + 7) + .62 * (yy - cy) / R, .42, .85)   # bord net, sauf vers le bas
    m = P.lis(1 - r + .0011 * g, 0, .005) * (1 - brume) + P.lis(1 - r, -.01, .24) * brume
    aur = P.bruit(H, W, 150 * u, 5, graine + 11)
    dens = (1 + .55 * P.bruit(H, W, 200 * u, 5, graine + 8) + .20 * P.bruit(H, W, 60 * u, 4, graine + 9) + .075 * g
            + .75 * np.exp(-((1 - r) / .018) ** 2) * (1 - brume)
            + .30 * np.exp(-(np.abs(aur - .15) / .016) ** 2) - .16 * (aur > .15))
    jj, n = C.jour_julien(quand.astimezone(dt.timezone.utc)), 900
    lactee = cv2.warpAffine(C.voie_lactee(jj, lat, lon, n).astype(np.float32),
                            np.float32([[2 * R / n, 0, cx - R], [0, 2 * R / n, cy - R]]), (W, H))
    dens -= .50 * lactee * (1 + .8 * P.bruit(H, W, 50 * u, 4, graine + 12))
    rond = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * round(3 * u) + 1,) * 2)      # un poil isolé ne fait pas de bulle
    d = cv2.distanceTransform(1 - cv2.morphologyEx((sujet >= .5).astype(np.uint8), cv2.MORPH_OPEN, rond), cv2.DIST_L2, 5) / u
    dens *= 1 - .42 * np.exp(-d / 26)                      # plus clair autour du sujet, avec un filet de papier par endroits
    m = m * (.35 + .65 * P.lis(d + 11 * P.bruit(H, W, 60 * u, 4, graine + 13), .8, 3.0))
    out = papier * (1 - m[..., None] + P.pigment(c, np.clip(dens, .25, 1.9)) * m[..., None])

    lignes = np.zeros((H, W), np.uint8)                    # constellations et étoiles : gouache blanche, vraies positions
    for ft in json.loads((C.DONNEES / "constellations.lines.json").read_text())["features"]:
        for ligne in ft["geometry"]["coordinates"]:
            for (r0, d0), (r1, d1) in zip(ligne, ligne[1:]):
                r1 = r0 + (r1 - r0 + 180) % 360 - 180
                v = np.linspace(0, 1, 25)
                alt, az = C.horizontal(r0 + (r1 - r0) * v, d0 + (d1 - d0) * v, jj, lat, lon)
                x, y = C.projeter(alt, az)
                p = np.stack([cx + x * R, cy + y * R], 1)[(alt > 0) & (np.hypot(x, y) < .955)]
                if len(p) > 1:
                    cv2.polylines(lignes, [np.round(p * 16).astype(np.int32)], False, 255, max(1, round(1.25 * u)), cv2.LINE_AA, 4)
    blanc = lignes.astype(np.float32) / 255 * .50
    et = np.load(C.DONNEES / "etoiles.npz")
    alt, az = C.horizontal(et["ra"], et["dec"], jj, lat, lon)
    x, y = C.projeter(alt, az)
    for j in np.where((alt > 0) & (et["mag"] <= 6.6) & (np.hypot(x, y) < .955))[0]:
        mag = float(et["mag"][j])
        ray, op = max(.12, 1.25 * 10 ** (-.15 * (mag + 1))) * R / 122 * 1.15, float(np.interp(mag, (4., 6.6), (1, .5)))
        px, py, S = cx + x[j] * R, cy + y[j] * R, int(ray * 4) + 2
        ou = np.s_[max(int(py) - S, 0):min(int(py) + S + 1, H), max(int(px) - S, 0):min(int(px) + S + 1, W)]
        dd = np.hypot(xx[ou] - px, yy[ou] - py)
        cov = np.clip(ray + .5 - dd, 0, 1) * min(1, (ray / .5) ** 1.2) * op
        if mag < 2.3:
            cov = np.maximum(cov, .42 * np.exp(-(dd / (ray * 2.1)) ** 2))
        blanc[ou] = np.maximum(blanc[ou], cov)
    blanc *= P.lis(m, .3, .7)
    return out * (1 - blanc[..., None]) + hexa("#FFFDF8") * blanc[..., None]


def gouttes(out, u, cx, cy, R, couleurs, graine, n=150):
    H, W = out.shape[:2]
    rng = np.random.default_rng(graine)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    for _ in range(n):
        a, q = rng.uniform(0, 2 * np.pi), 1.03 + rng.exponential(.10)
        x, y, r = cx + np.cos(a) * R * q, cy + np.sin(a) * R * q, min(rng.exponential(2.1) + .7, 11) * u
        if not (.03 * W < x < .97 * W and .02 * H < y < .77 * H):
            continue
        c, S = hexa(couleurs[rng.integers(len(couleurs))]), int(r * 1.6) + 2
        ou = np.s_[max(int(y) - S, 0):min(int(y) + S, H), max(int(x) - S, 0):min(int(x) + S, W)]
        dd = np.hypot((xx[ou] - x) / rng.uniform(.85, 1.15), yy[ou] - y) / r
        g = P.lis(1 - dd, 0, .2) * (.45 + .4 * np.clip(dd, 0, 1) ** 3) * rng.uniform(.4, 1)
        out[ou] *= 1 - (1 - c) * g[..., None]


def textes(im, noms, phrase, lieu, quand, lat, lon):
    d, W = ImageDraw.Draw(im), im.width
    mm = W / 297                                           # le dessin est pensé pour un A3, comme la carte du ciel
    vide = 0 if phrase else 6                              # sans phrase, le reste se resserre
    serif, inter = (str(C.POLICES / n) for n in ("InstrumentSerif-Italic.ttf", "Inter-Medium.otf"))
    for t, y, corps, police, couleur, maxi in (
            (noms, 342 + vide, 31, serif, "#3B2418", 240), (phrase, 359, 8.2, inter, "#3B2418", 230),
            (f"{lieu} · {C.date_longue(quand)}", 382 - vide, 6., inter, "#3B2418", 230),
            (C.coordonnees(lat, lon), 392.5 - vide, 4.6, inter, "#6B4F3A", 230)):
        morceaux, taille = [q for q in re.split("([❤♥♡★∞])", t) if q], corps * mm
        while morceaux:                                    # un cœur dans le nom est pris dans l'autre police, plus petit
            f = [ImageFont.truetype(inter if q in "❤♥♡★∞" else police, round(taille * (.62 if q in "❤♥♡★∞" and police == serif else 1))) for q in morceaux]
            larg = [d.textlength(q, font=g) for q, g in zip(morceaux, f)]
            if sum(larg) <= maxi * mm:
                break
            taille *= .97
        x = (W - sum(larg)) / 2 if morceaux else 0
        for q, g, l in zip(morceaux, f if morceaux else [], larg if morceaux else []):
            d.text((x, y * mm), q, font=g, fill=couleur, anchor="ls")
            x += l
    d.line([(W / 2 - 9 * mm, (369.5 - vide) * mm), (W / 2 + 9 * mm, (369.5 - vide) * mm)], fill="#9CC4E8", width=max(2, round(.6 * mm)))


def affiche(photo, k, noms, phrase, lieu, quand, lat, lon, ambiance="nuit", W=1240, graine=1, personne=False, finale=0):
    """Renvoie l'affiche (image Pillow). `photo` : tableau RVB. `k` : sujet (0 à 1), voir decoupe.masque.
    `finale` : largeur du fichier d'impression, si elle dépasse W. La peinture est agrandie, les textes restent nets."""
    H, u, amb = round(W * 2 ** .5), W / 1240, AMBIANCES[ambiance]
    h, l = k.shape
    ys, xs = np.where(k > .5)
    if len(xs) < .02 * k.size:
        raise SystemExit("Aucun sujet net sur cette photo : en demander une autre au client.")
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    coupe = {c: float((v > .5).mean()) > .02 for c, v in dict(gauche=k[:, :3], droite=k[:, -3:], haut=k[:3], bas=k[-3:]).items()}
    e = min(.72 * W / (x1 - x0), (.52 if coupe["bas"] else .60) * H / (y1 - y0))
    pied = (.725 if coupe["bas"] else .705) * H
    M = np.float32([[e, 0, W / 2 - e * (x0 + x1) / 2], [0, e, pied - e * y1]])
    if coupe["haut"]:
        print("⚠️  le haut du sujet est coupé sur la photo : en demander une où l'on voit toute la tête.")
    if (y1 - y0) < 450:
        print(f"⚠️  sujet petit ({y1 - y0} points de haut) : demander une photo plus proche ou plus grande.")
    k = cv2.warpAffine(k, M, (W, H), flags=cv2.INTER_LINEAR, borderValue=0)
    peint = peindre(photo, k, M, W, H, u, amb, graine, personne)

    # le sujet se fond dans le papier là où la photo est coupée : plus aucune trace avant le bord
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    al = P.lis(k + .10 * grain(H, W, u, graine + 60) * (k > .05) * (k < .95), .34, .70)
    b, fondu = P.bruit(H, W, 105 * u, 5, graine + 203), np.ones((H, W), np.float32)
    if coupe["bas"]:
        f = (M[1, 2] + e * h - yy) / (.17 * H)
        fondu *= P.lis(f + (.62 * b + .022 * grain(H, W, u, graine + 61)) * P.lis(f, 0, .45) - .08, .02, .50)
    for c, dist in (("gauche", xx - M[0, 2]), ("droite", M[0, 2] + e * l - xx), ("haut", yy - M[1, 2])):
        if coupe[c]:
            f = dist / (.17 * W)
            fondu *= P.lis(f + .9 * b * P.lis(f, 0, .5) - .06, .02, .50)
    al *= fondu

    cx, cy, R = W / 2, .372 * H, .425 * W
    out = ciel(H, W, u, cx, cy, R, quand, lat, lon, amb, graine, al)
    gouttes(out, u, cx, cy, R, amb["ciel"], graine + 90)
    if not coupe["bas"]:                                   # animal vu en entier : un lavis au sol
        sol = 1 - np.sqrt(((xx - W / 2) / (.60 * e * (x1 - x0))) ** 2
                          + ((yy + 22 * u * P.bruit(H, W, 90 * u, 4, graine + 81) - pied + 12 * u) / (44 * u)) ** 2)
        sol = P.lis(sol, 0, .5) * (.40 + .35 * P.bruit(H, W, 120 * u, 4, graine + 82))
        out *= 1 - (1 - melange(H, W, amb["ciel"][1:4], u, graine + 83, 300)) * sol[..., None]
    n, zones, infos, milieux = cv2.connectedComponentsWithStats((k < .5).astype(np.uint8), connectivity=4)
    petits = (infos[:, cv2.CC_STAT_AREA] < .01 * (k > .5).sum()) & (np.hypot(*(milieux - (cx, cy)).T) > .9 * R)
    petits[0] = False
    if petits.any():                                       # petit trou entre les pattes, sous le ciel : une ombre, pas une tache
        trou = cv2.GaussianBlur(cv2.dilate(petits[zones].astype(np.float32), None, iterations=max(1, round(1.5 * u))) * fondu, (0, 0), u)[..., None]
        autour = cv2.GaussianBlur(np.dstack([peint * al[..., None], al]), (0, 0), 9 * u)
        out = out * (1 - trou) + trou * .6 * autour[..., :3] / (autour[..., 3:] + 1e-3)
    out = out * (1 - al[..., None]) + peint * al[..., None]
    im = Image.fromarray((np.clip(out, 0, 1) * 255 + .5).astype(np.uint8))
    if finale > W:
        im = im.resize((finale, round(finale * 2 ** .5)), Image.LANCZOS)
    textes(im, C.propre(noms), C.propre(phrase), C.propre(lieu), quand, lat, lon)
    return im


def preparer(fichier, cadre=""):
    """Photo du client → (photo, sujet). `cadre` : « gauche,haut,droite,bas », en parts de 0 à 1."""
    from decoupe import masque, sans_lisere, sans_miettes
    photo = np.asarray(C.ouvrir_photo(fichier).convert("RGB"))
    if max(photo.shape) > 3000:                            # largement assez pour une peinture, et bien plus rapide
        e = 3000 / max(photo.shape)
        photo = cv2.resize(photo, None, fx=e, fy=e, interpolation=cv2.INTER_AREA)
    k = masque(photo)
    if cadre:
        g, h, d, b = (round(v * s) for v, s in zip(map(float, cadre.split(",")), photo.shape[1::-1] * 2))
        photo, k = photo[h:b, g:d].copy(), sans_miettes(k[h:b, g:d])
    return sans_lisere(photo, k), k


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--photo", required=True, help="photo du client (jamais dans ce dépôt)"); p.add_argument("--cadre")
    p.add_argument("--noms", required=True); p.add_argument("--phrase", default="")
    p.add_argument("--ville"); p.add_argument("--pays", default="FR"); p.add_argument("--lieu")
    p.add_argument("--lat", type=float); p.add_argument("--lon", type=float); p.add_argument("--fuseau")
    p.add_argument("--date", required=True, help="AAAA-MM-JJ"); p.add_argument("--heure", default="22:00")
    p.add_argument("--ambiance", choices=AMBIANCES, default="nuit"); p.add_argument("--personne", action="store_true")
    p.add_argument("--largeur", type=int, default=1240); p.add_argument("--graine", type=int, default=1)
    p.add_argument("--sortie", required=True)
    a = p.parse_args()
    if a.ville:
        nom, lat, lon, fuseau, _ = C.trouver_ville(a.ville, a.pays)
    elif None not in (a.lat, a.lon) and a.fuseau and a.lieu:
        nom, lat, lon, fuseau = a.lieu, a.lat, a.lon, a.fuseau
    else:
        raise SystemExit("Indique --ville, ou --lat, --lon, --fuseau et --lieu.")
    quand = dt.datetime.fromisoformat(f"{a.date}T{a.heure}").replace(tzinfo=ZoneInfo(a.fuseau or fuseau))
    if C.heure_douteuse(quand):
        print("⚠️ ", C.heure_douteuse(quand))
    photo, k = preparer(a.photo, a.cadre)
    im = affiche(photo, k, a.noms, a.phrase, a.lieu or nom, quand, lat, lon, a.ambiance, a.largeur, a.graine, a.personne)
    ppp = round(a.largeur / 297 * 25.4)
    im.save(a.sortie, dpi=(ppp, ppp))
    print(f"✅ {a.sortie}  {im.width}x{im.height}, {ppp} points par pouce en A3, {round(ppp * 2 ** .5)} en A4")


if __name__ == "__main__":
    main()
