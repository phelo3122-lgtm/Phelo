"""Vidéo de la carte du ciel : on remonte le temps jusqu'à « ce soir-là », puis la caméra recule
du ciel plein écran jusqu'à l'affiche encadrée au mur (17,1 s).

Une seule idée visuelle : un long recul, sans coupe.
  A   0,0   la roue des mois recule jusqu'à la date, les étoiles tournent (filé d'étoiles)
  B   2,7   les constellations se dessinent, le disque apparaît en entier
  C   4,7   les prénoms et la phrase s'écrivent
  D   7,0   l'affiche encadrée au mur : une rencontre, une naissance, un cadeau pour maman
  E  10,8   les trois affiches, « Imprimée en France », le prix, la question, la marque

Rien n'est truqué : la roue recule de mois en mois et, à chaque « 14 » du mois, les étoiles sont à
leur vraie place, à la même heure solaire. Le mur, les cadres et la lumière sont une mise en scène :
la mention « Affiche vendue sans cadre » s'affiche avec le prix.

Le ciel vient de boutique/carte-du-ciel (carte_du_ciel.py et mise_en_scene.py) ; les bruitages et le
mixage final viennent de film_cartes.py. Recette des vidéos : references/style-cartes.md.

Usage (variable d'environnement CINETIC_SCRIPTS, comme film_cartes.py) :
  film_ciel.py images <dossier> <t> [<t> ...]        images PNG de contrôle (temps en secondes)
  film_ciel.py film <image.mp4>                      image seule, calculée en 4 morceaux à la fois
  film_ciel.py son <voix_dossier> <son.wav>          voix 01.wav … 06.wav + bruitages
  film_ciel.py final <image.mp4> <son.wav> <video.mp4>   son à -14 LUFS, assemblage

Les affiches sont fabriquées une fois dans CIEL_AFFICHES (défaut : dossier temporaire).
"""
import datetime as dt
import json
import math
import os
import subprocess
import sys
import tempfile
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo

ICI = Path(__file__).resolve().parent
RACINE = ICI.parents[4]
sys.path[:0] = [str(ICI), str(RACINE / "boutique" / "carte-du-ciel")]

import cv2 as cv  # noqa: E402
import numpy as np  # noqa: E402
import skia as sk  # noqa: E402

import carte_du_ciel as cc  # noqa: E402
import film_cartes as fc  # noqa: E402
import mise_en_scene as ms  # noqa: E402
from film_cartes import BLEU, BRUN, CREME, FPS, H, POLICE, W, argb, clamp, io, kn, sortie  # noqa: E402

DUREE = 17.1
CIEL, SECOND = (42, 24, 15), (107, 79, 58)

# ---------- les trois affiches ----------
AFFICHES = {
    "brun": dict(lat=48.85341, lon=2.3488, quand=(2025, 2, 14, 21, 30), noms="Léa & Tom",
                 phrase="Le soir où tout a commencé", lieu="Paris"),
    "creme": dict(lat=43.29695, lon=5.38107, quand=(2024, 8, 3, 4, 12), noms="Inès",
                  phrase="Le ciel de ta naissance", lieu="Marseille"),
    "bleu": dict(lat=45.74846, lon=4.84671, quand=(1999, 6, 21, 23, 45), noms="Maman",
                 phrase="Le jour où tu m'as offert le monde", lieu="Lyon"),
}
HEROS = AFFICHES["brun"]
PARIS = ZoneInfo("Europe/Paris")

# ---------- calendrier (secondes) ----------
VOIX = ((0.25, 1), (2.80, 2), (4.95, 3), (7.45, 4, 0, .85), (8.62, 4, .85, 1.76), (9.80, 4, 1.76, 9),
        (11.02, 5), (14.38, 6))              # (départ, phrase) ; la 4 est coupée à ses pauses, une affiche à la fois
T_STOP, V0, MOIS0 = 2.50, 6.5, 12            # la roue : une année, 6,5 mois par seconde puis elle ralentit
T_VOL, D_VOL = 2.66, .50                     # la date monte sous le titre
T_LIGNES, D_LIGNES = 2.85, 1.35              # les constellations se dessinent
T_NOMS, T_PHRASE, T_DATE = 5.15, 5.92, 6.42  # textes de l'affiche
T_MUR, D_MUR = 7.00, .95                     # l'affiche apparaît au mur
T_PRIX, T_MARQUE = 12.60, 14.72
T_REFLET = 12.95                             # un reflet passe sur les cadres
T_CALME = 15.60                              # plus rien ne bouge jusqu'à la fin

TITRES = [(0.0, "Tu te souviens ?"), (2.66, "Le vrai ciel de ce soir-là"), (4.72, None),
          (7.70, "Une rencontre"), (8.50, "Une naissance"), (9.58, None), (10.04, "Un cadeau pour maman"),
          (10.82, None), (11.46, "Imprimée en France"), (12.32, "Dès 24,90 €"), (14.32, "Et toi, quelle date ?")]
D_ROUL, TY = .27, 330

# ---------- le mur (px du mur ; 1 = la petite affiche à sa taille maximale à l'écran) ----------
MW, MH = 2800, 4900
GL, PL = 1262, 631                           # largeur des affiches : A2 et A4, à l'échelle
GH, PH = round(GL * 420 / 297), round(PL * 420 / 297)
GX, MILIEU = 340, 2230
GY = MILIEU - GH // 2
PX = GX + GL + 170
P1Y, P2Y = MILIEU - 125 - PH, MILIEU + 125
K = GL / 297                                 # px du mur par millimètre d'affiche
CX, CY, R = 148.5, 158.0, 122.0              # disque du ciel (mm)


def vue(X, Y, sx, sy, k):
    """Caméra (point du mur au centre de l'écran, échelle) qui place le point (X, Y) du mur en (sx, sy)."""
    return X - (sx - 540) / k, Y - (sy - 960) / k, k


def vue_affiche(x, y, sx, sy, s):
    """Même chose pour un point de la grande affiche en mm, avec une échelle en px par mm."""
    return vue(GX + x * K, GY + y * K, sx, sy, s / K)


def trio(k):
    return vue((GX - 38 + PX + PL + 19) / 2, MILIEU, 540, 872, k)


# (début du mouvement, arrivée, vue à l'arrivée, vue juste avant le mouvement suivant, creux du zoom)
ETAPES = [
    (-1.0, 0.0, vue_affiche(CX, CY, 540, 1000, 9.95), vue_affiche(CX, CY, 540, 1000, 9.62), 0),
    (2.72, 3.98, vue_affiche(CX, CY, 540, 940, 3.62), vue_affiche(CX, CY, 540, 940, 3.70), 0),
    (4.70, 5.45, vue_affiche(CX, 345, 540, 930, 4.85), vue_affiche(CX, 343, 540, 930, 5.12), 0),
    (T_MUR, T_MUR + D_MUR, vue(GX + GL / 2, MILIEU, 540, 950, .565), vue(GX + GL / 2, MILIEU, 540, 950, .575), 0),
    (8.46, 9.04, vue(PX + PL / 2, P1Y + PH / 2, 540, 930, 1.0), vue(PX + PL / 2, P1Y + PH / 2, 540, 930, 1.03), 0),
    (9.62, 10.20, vue(PX + PL / 2, P2Y + PH / 2, 540, 930, 1.0), vue(PX + PL / 2, P2Y + PH / 2, 540, 930, 1.03), .10),
    (10.84, 11.69, trio(.394), trio(.416), 0),
    (T_CALME, DUREE + 1, trio(.416), trio(.416), 0),
]


def aller(a, b, u, creux=0.0):
    """Passage d'une vue à l'autre : zoom régulier, sans glissement parasite."""
    ka, kb = a[2], b[2]
    k = ka * (kb / ka) ** u
    w = u if abs(ka - kb) < 1e-9 else (1 / ka - 1 / k) / (1 / ka - 1 / kb)
    return a[0] + (b[0] - a[0]) * w, a[1] + (b[1] - a[1]) * w, k * (1 - creux * math.sin(math.pi * u))


def camera(t):
    i = max(j for j, e in enumerate(ETAPES) if e[0] <= max(t, 0))
    debut, fin, arrivee, depart, creux = ETAPES[i]
    if t < fin and i:
        return aller(ETAPES[i - 1][3], arrivee, io((t - debut) / (fin - debut)), creux)
    if i + 1 == len(ETAPES):
        return depart
    return aller(arrivee, depart, clamp((t - fin) / (ETAPES[i + 1][0] - fin)))


# ---------- le temps qui recule ----------
def t_frein():
    return 2 * MOIS0 / V0 - T_STOP            # vitesse constante, puis freinage régulier jusqu'à T_STOP


_JOURS = [(dt.date(2025 + (1 + m) // 12, (1 + m) % 12 + 1, 14) - dt.date(2025, 2, 14)).days for m in range(34)]


def mois(t):
    """Nombre de mois qui séparent encore la roue du 14 février 2025."""
    if t <= t_frein():
        return MOIS0 - V0 * t
    return max(0.0, T_STOP - t) ** 2 * V0 / (T_STOP - t_frein()) / 2


def tour(t):
    """Rotation du ciel en degrés : 0,9856° par jour, à la même heure solaire."""
    return .98564736629 * float(np.interp(mois(t), range(len(_JOURS)), _JOURS))


# ---------- le ciel (mm de la grande affiche) ----------
JJ = cc.jour_julien(dt.datetime(*HEROS["quand"], tzinfo=PARIS).astimezone(dt.timezone.utc))
_ET = np.load(cc.DONNEES / "etoiles.npz")
AD, DEC, MAG = _ET["ra"], _ET["dec"], _ET["mag"]
RAYON = np.maximum(.085, 1.15 * 10 ** (-.15 * (MAG + 1.0)))          # mêmes règles que l'affiche imprimée
FORCE = np.interp(MAG, (4.5, 7.4), (1, .45))
CLASSE = np.clip((MAG * 8).astype(int), -12, 60)
ETOILE = (255, 249, 239)
_ALEA = np.random.default_rng(5)
PHASE = _ALEA.uniform(0, 2 * math.pi, len(MAG))
RYTHME = _ALEA.uniform(2.2, 4.6, len(MAG))


def place(ad, dec, degres=0.0):
    alt, az = cc.horizontal(ad, dec, JJ, HEROS["lat"], HEROS["lon"] + degres)
    x, y = cc.projeter(alt, az)
    return CX + R * x, CY + R * y, alt > 0


def par_classe(X, Y, garder):
    """Étoiles regroupées par éclat : (largeur, opacité, points), pour les dessiner d'un coup."""
    groupes = []
    for q in np.unique(CLASSE[garder]):
        i = np.flatnonzero(garder & (CLASSE == q))
        groupes.append((float(MAG[i].mean()), 2 * float(RAYON[i].mean()), float(FORCE[i].mean()),
                        [sk.Point(float(a), float(b)) for a, b in zip(X[i], Y[i])]))
    return groupes


@lru_cache(None)
def ciel_fixe():
    X, Y, haut = place(AD, DEC)
    return X, Y, haut, par_classe(X, Y, haut & (MAG >= 4))


@lru_cache(None)
def fond_lacte():
    return cc.fond_lacte()


def lactee(degres, n):
    mw = cc.voie_lactee(JJ, HEROS["lat"], HEROS["lon"] + degres, n, fond_lacte())
    rgba = np.empty((n, n, 4), np.uint8)
    rgba[..., :3] = (185, 143, 107)
    rgba[..., 3] = mw * 105
    return rgba


@lru_cache(None)
def lactee_fixe():
    a = lactee(0.0, 900)
    return a, sk.Image.fromarray(a, colorType=sk.kRGBA_8888_ColorType)


@lru_cache(None)
def constellations():
    """Traits des constellations : (chemin, longueur, retard de 0 à 1), du centre vers le bord."""
    traits = []
    rng = np.random.default_rng(8)
    for f in json.loads((cc.DONNEES / "constellations.lines.json").read_text())["features"]:
        for ligne in f["geometry"]["coordinates"]:
            X, Y, haut = [], [], []
            for (r0, d0), (r1, d1) in zip(ligne, ligne[1:]):
                r1 = r0 + (r1 - r0 + 180) % 360 - 180
                u = np.linspace(0, 1, 25)
                a, b, h = place(r0 + (r1 - r0) * u, d0 + (d1 - d0) * u)
                X += list(a); Y += list(b); haut += list(h)
            morceau = []
            for x, y, h in [*zip(X, Y, haut), (0, 0, False)]:
                if h:
                    morceau.append((x, y))
                elif len(morceau) > 1:
                    ch = sk.Path()
                    ch.addPoly([sk.Point(float(a), float(b)) for a, b in morceau], False)
                    m = np.array(morceau)
                    d = np.hypot(m[:, 0] - CX, m[:, 1] - CY).min() / R
                    traits.append((ch, sk.PathMeasure(ch, False).getLength(), clamp(.75 * d + rng.uniform(0, .25))))
                    morceau = []
                else:
                    morceau = []
    return traits


def point(c, x, y, r, couleur, alpha=255):
    c.drawCircle(x, y, r, sk.Paint(AntiAlias=True, Dither=True, Shader=sk.GradientShader.MakeRadial(
        (x, y), r, [argb(couleur, alpha), argb(couleur, 0)])))


POSE = .38                                   # secondes de pose du filé d'étoiles
VIVES = 4.0                                  # magnitude limite du filé : peu de traits, nets même recompressés
QUEUE = 12                                   # la fin de la traîne s'efface en 12 pas


def file_etoiles(c, t, zone):
    """Chaque étoile brillante laisse l'arc parcouru pendant les POSE dernières secondes, comme en photo.

    Le corps de la traîne garde le même éclat : d'une image à l'autre presque rien ne change, donc
    TikTok peut compresser ce passage sans pixels."""
    a0, a1 = tour(t - POSE), tour(t)
    n = 3 * QUEUE * math.ceil((a0 - a1) / 100)
    vives = MAG < VIVES
    ad, dec, mag, cl = AD[vives], DEC[vives], MAG[vives], CLASSE[vives]
    pas = [place(ad, dec, a) for a in np.linspace(a0, a1, n + 1)]
    X, Y, haut = (np.array([p[i] for p in pas]) for i in range(3))
    vus = haut.any(0) & (X.max(0) > zone[0]) & (X.min(0) < zone[2]) & (Y.max(0) > zone[1]) & (Y.min(0) < zone[3])
    fin_queue = n // 3
    for q in np.unique(cl[vus] // 4):
        i = np.flatnonzero(vus & (cl // 4 == q))
        m = float(mag[i].mean())
        larg = 2 * max(.12, float(np.maximum(.085, 1.15 * 10 ** (-.15 * (m + 1)))) * .55)
        eclat = float(np.interp(m, (0, 2.5, VIVES), (.92, .62, .20)))
        morceaux = [(fin_queue * j // QUEUE, fin_queue * (j + 1) // QUEUE, (j + .5) / QUEUE) for j in range(QUEUE)]
        for u, v, f in [*morceaux, (fin_queue, n, 1.0)]:
            ch = sk.Path()
            for j in i:
                ch.addPoly([sk.Point(float(X[s_, j]), float(Y[s_, j])) for s_ in range(u, v + 1)], False)
            c.drawPath(ch, sk.Paint(AntiAlias=True, Style=sk.Paint.kStroke_Style, StrokeWidth=larg,
                                    StrokeJoin=sk.Paint.kRound_Join, Color=argb(ETOILE, 255 * eclat * f ** 1.3)))


def etoiles(c, t):
    """Étoiles nettes. Pendant la rotation, les plus fines s'allument quand le ciel ralentit."""
    a = tour(t)
    vitesse = tour(t - .1) - a               # degrés parcourus en un dixième de seconde
    fines = 1 - clamp((vitesse - 1.0) / 9.0)
    tetes = 1 - .75 * clamp((vitesse - 6) / 12)                   # à pleine vitesse, la traîne suffit
    if a:
        X, Y, haut = place(AD, DEC, a)
        groupes = par_classe(X, Y, haut & (MAG >= 4) & (MAG < (7.5 if fines > 0 else VIVES)))
    else:
        X, Y, haut, groupes = ciel_fixe()
    for m, larg, force, pts in groupes:
        f = force * (tetes if m < VIVES else fines ** 1.5)
        if f > .01:
            c.drawPoints(sk.Canvas.kPoints_PointMode, pts, sk.Paint(
                AntiAlias=True, StrokeWidth=larg, StrokeCap=sk.Paint.kRound_Cap, Color=argb(ETOILE, 255 * f)))
    calme = clamp((t - T_STOP) / .6)
    for i in np.flatnonzero(haut & (MAG < 4)):
        x, y = float(X[i]), float(Y[i])
        s = 1 + .13 * calme * math.sin(RYTHME[i] * t + PHASE[i])     # scintillement léger
        r = float(RAYON[i]) * s
        if MAG[i] < 2.2:
            point(c, x, y, r * 3.2, ETOILE, 87 * s * tetes)
        c.drawCircle(x, y, r, sk.Paint(AntiAlias=True, Color=argb(ETOILE, 255 * tetes)))


@lru_cache(None)
def trace(texte, police="inter"):
    """Contour d'un texte en taille 1 (origine : début de la ligne de base), et sa largeur."""
    f = sk.Font(sk.Typeface.MakeFromFile(POLICE if police == "inter" else str(cc.POLICES / "InstrumentSerif-Italic.ttf")), 1000)
    f.setHinting(sk.FontHinting.kNone)
    glyphes = f.textToGlyphs(texte)
    ch, x = sk.Path(), 0.0
    for g, l in zip(glyphes, f.getWidths(glyphes)):
        contour = f.getPath(g)
        if contour is not None:
            ch.addPath(contour, x, 0)
        x += l
    ch.transform(sk.Matrix.Scale(.001, .001))
    return ch, x / 1000


def ecrire(c, texte, x, y, taille, couleur, alpha=1.0, ancre=.5, police="inter", ey=1.0, ecrit=1.0):
    """Texte ancré en x (0 = à gauche, .5 = centré, 1 = à droite). `ecrit` < 1 : il s'écrit de gauche à droite."""
    ch, l = trace(texte, police)
    p = sk.Paint(AntiAlias=True, Color=argb(couleur, 255 * alpha))
    if ecrit <= 0 or alpha <= 0:
        return
    if ecrit < 1:
        bord = (l + .9) * ecrit
        p.setShader(sk.GradientShader.MakeLinear([(bord - .9, 0), (bord, 0)], [argb(couleur, 255 * alpha), argb(couleur, 0)]))
    c.save()
    c.translate(x - ancre * l * taille, y)
    c.scale(taille, taille * ey)
    c.drawPath(ch, p)
    c.restore()


def trait(couleur, largeur, alpha=1.0):
    return sk.Paint(AntiAlias=True, Color=argb(couleur, 255 * alpha), Style=sk.Paint.kStroke_Style, StrokeWidth=largeur,
                    StrokeCap=sk.Paint.kRound_Cap, StrokeJoin=sk.Paint.kRound_Join)


def affiche_vivante(c, t, zone):
    """La grande affiche dessinée en direct, en mm : ciel qui tourne, traits et textes animés."""
    marge = 260 * (1 - io((t - T_MUR) / D_MUR)) ** 1.7            # le brun du fond se resserre jusqu'au papier
    c.drawRect(sk.Rect.MakeLTRB(-marge, -marge, 297 + marge, 420 + marge), sk.Paint(AntiAlias=True, Color=argb(BRUN)))
    c.save()
    rond = sk.Path()
    rond.addCircle(CX, CY, R)
    c.clipPath(rond, sk.ClipOp.kIntersect, True)
    c.drawCircle(CX, CY, R, sk.Paint(AntiAlias=True, Color=argb(CIEL)))
    a = tour(t)
    garde = lactee(a, 300) if a else None
    img = sk.Image.fromarray(garde, colorType=sk.kRGBA_8888_ColorType) if a else lactee_fixe()[1]
    c.drawImageRect(img, sk.Rect.MakeXYWH(CX - R, CY - R, 2 * R, 2 * R), sk.SamplingOptions(sk.CubicResampler.Mitchell()))
    grille = .13 * clamp((t - T_STOP - .1) / .8)                  # la grille arrive quand le ciel s'arrête
    for h in (30, 60):
        c.drawCircle(CX, CY, R * math.tan(math.radians(90 - h) / 2), trait(CREME, .18, grille))
    for d in range(0, 180, 45):
        dx, dy = math.sin(math.radians(d)) * R, math.cos(math.radians(d)) * R
        c.drawLine(CX - dx, CY - dy, CX + dx, CY + dy, trait(CREME, .18, grille))
    if t > T_LIGNES:
        for ch, lg, retard in constellations():
            u = sortie((t - T_LIGNES - retard * (D_LIGNES - .6)) / .6)
            if u <= 0:
                continue
            p = trait(BLEU, .33, .72)
            if u < 1:
                p.setPathEffect(sk.DashPathEffect.Make([u * lg, lg + 1], 0))
            c.drawPath(ch, p)
            if u < 1:                                             # petite lumière au bout du trait
                bout = sk.PathMeasure(ch, False).getPosTan(u * lg)[0]
                point(c, bout.x(), bout.y(), 2.2, CREME, 210 * math.sin(math.pi * min(1, u)))
    if a:
        file_etoiles(c, t, zone)
    etoiles(c, t)
    c.restore()

    c.drawCircle(CX, CY, R, trait(CREME, .55))
    c.drawCircle(CX, CY, R + 5.2, trait(CREME, .22))
    for d in range(0, 360, 5):
        if d % 90:
            long = 2.6 if d % 45 == 0 else 1.9 if d % 15 == 0 else 1.1
            dx, dy = math.sin(math.radians(d)), math.cos(math.radians(d))
            c.drawLine(CX + dx * (R + 5.2), CY + dy * (R + 5.2), CX + dx * (R + 5.2 - long), CY + dy * (R + 5.2 - long),
                       trait(CREME, .22))
    for nom, dx, dy in (("N", 0, -1), ("S", 0, 1), ("E", -1, 0), ("O", 1, 0)):
        x, y = CX + dx * (R + 2.6), CY + dy * (R + 2.6)
        c.drawCircle(x, y, 4.1, sk.Paint(AntiAlias=True, Color=argb(BRUN)))
        ecrire(c, nom, x, y + 1.75, 4.9, CREME)
    u = io((t - T_NOMS) / .75)
    ecrire(c, HEROS["noms"], CX, 330, 31, CREME, police="serif", ecrit=u)
    ecrire(c, HEROS["phrase"].replace("'", "’"), CX, 348, 8.2, CREME, ecrit=io((t - T_PHRASE) / .6))
    v = sortie((t - T_DATE) / .4)
    if v > 0:
        c.drawLine(CX - 9 * v, 359.5, CX + 9 * v, 359.5, sk.Paint(AntiAlias=True, Color=argb(BLEU), StrokeWidth=.6))
        q = dt.datetime(*HEROS["quand"], tzinfo=PARIS)
        ecrire(c, f"{HEROS['lieu']} · {cc.date_longue(q)}", CX, 373, 6.0, CREME, alpha=v)
        ecrire(c, cc.coordonnees(HEROS["lat"], HEROS["lon"]), CX, 384, 4.6, (205, 185, 163), alpha=v)


# ---------- le mur ----------
def dossier_affiches():
    """Fabrique les trois affiches à la taille exacte où elles sont montrées (une seule fois)."""
    d = Path(os.environ.get("CIEL_AFFICHES") or Path(tempfile.gettempdir()) / "affiches-ciel")
    d.mkdir(parents=True, exist_ok=True)
    for style, a in AFFICHES.items():
        f = d / f"{style}-{GL if style == 'brun' else PL}.png"
        if not f.exists():
            larg = GL if style == "brun" else PL
            im = cc.rendre(a["lat"], a["lon"], dt.datetime(*a["quand"], tzinfo=PARIS), a["noms"], a["phrase"], a["lieu"],
                           style, "A3", larg * 25.4 / 297)
            im.save(f)
    return d


@lru_cache(None)
def mur():
    """Le mur et ses trois cadres en plusieurs tailles, et la lumière de la fenêtre à part."""
    d = dossier_affiches()
    surf, c = ms.mur(MW, MH)
    ms.cadre(c, d / f"brun-{GL}.png", GX, GY, GL)
    ms.cadre(c, d / f"creme-{PL}.png", PX, P1Y, PL)
    ms.cadre(c, d / f"bleu-{PL}.png", PX, P2Y, PL)
    plein = surf.makeImageSnapshot().toarray(colorType=sk.kRGBA_8888_ColorType)
    niveaux = []
    for s in (.42, .50, .60, .72, .85, 1.0):
        a = np.ascontiguousarray(plein if s == 1 else cv.resize(plein, (round(MW * s), round(MH * s)), interpolation=cv.INTER_AREA))
        niveaux.append((a.shape[1] / MW, a, sk.Image.fromarray(a, colorType=sk.kRGBA_8888_ColorType)))
    lum = sk.Surface((MW + 400) // 4, (MH + 400) // 4)
    with lum as l:
        l.clear(argb((255, 255, 255)))
        l.scale(.25, .25)
        l.translate(200, 200)
        ms.lumiere(l, MW, MH)
    return niveaux, lum.makeImageSnapshot()


def reflets(c, t, X, Y, k):
    """Un reflet passe sur le verre des trois cadres, l'un après l'autre."""
    c.save()
    c.translate(540 - X * k, 960 - Y * k)
    c.scale(k, k)
    for n, (x, y, l, h) in enumerate(((GX, GY, GL, GH), (PX, P1Y, PL, PH), (PX, P2Y, PL, PH))):
        u = (t - T_REFLET - .22 * n) / 1.0
        if not 0 < u < 1:
            continue
        c.save()
        c.clipRect(sk.Rect.MakeXYWH(x, y, l, h))
        c.translate(x + l / 2, y + h / 2)
        c.rotate(20)
        b, m = .30 * l, (-1.25 + 2.5 * io(u)) * l
        c.drawRect(sk.Rect.MakeLTRB(m - b, -h, m + b, h), sk.Paint(BlendMode=sk.BlendMode.kScreen, Shader=sk.GradientShader.MakeLinear(
            [(m - b, 0), (m + b, 0)], [argb(CREME, 0), argb(CREME, 88), argb(CREME, 0)], [0, .5, 1])))
        c.restore()
    c.restore()


def dessiner_mur(c, t, X, Y, k):
    niveaux, lum = mur()
    s, _, img = next((n for n in niveaux if n[0] >= k - .004), niveaux[-1])
    zone = sk.Rect.MakeLTRB(X - 540 / k, Y - 960 / k, X + 540 / k, Y + 960 / k)
    src = sk.Rect.MakeLTRB(zone.left() * s, zone.top() * s, zone.right() * s, zone.bottom() * s)
    c.drawImageRect(img, src, sk.Rect.MakeWH(W, H), fc.ECH)
    glisse = 20 * (min(t, T_CALME) - T_MUR)                       # le soleil tourne doucement
    x, y = zone.left() + 200 - glisse, zone.top() + 200 - .1 * glisse
    p = sk.Paint(BlendMode=sk.BlendMode.kMultiply, Alpha=165)     # ombre légère : les couleurs restent vraies
    c.drawImageRect(lum, sk.Rect.MakeXYWH(x / 4, y / 4, zone.width() / 4, zone.height() / 4), sk.Rect.MakeWH(W, H),
                    sk.SamplingOptions(sk.FilterMode.kLinear), p)
    if T_REFLET < t < T_REFLET + 1.5:
        reflets(c, t, X, Y, k)


# ---------- la roue des mois ----------
ROUE_Y, PAS, TAILLE = 905, 116, 74
COL_JOUR, COL_MOIS, COL_AN = 262, 304, 730


def rangee(c, texte, o, x, ancre, alpha=1.0):
    """Une ligne de la roue ; o = écart au centre, en lignes. Bombé comme un cylindre."""
    ang = math.radians(25) * o
    if abs(ang) > 1.35 or alpha <= 0:
        return
    rayon = PAS / math.sin(math.radians(25))
    f = alpha * (1 - .66 * min(1, abs(o) * 1.5)) * math.cos(ang) ** 1.3
    ecrire(c, texte, x, ROUE_Y + rayon * math.sin(ang) + .36 * TAILLE * math.cos(ang), TAILLE, CREME, f, ancre, ey=math.cos(ang))


def roue(c, t):
    fin = clamp((t - T_STOP - .02) / .20)
    m = mois(t)
    if t > T_VOL + D_VOL:
        return
    voile = 1 - io((t - T_VOL) / .4)
    if voile > 0:                                                 # ombre douce derrière la roue
        c.save()
        c.translate(540, ROUE_Y)
        c.scale(1, .50)
        c.drawCircle(0, 0, 760, sk.Paint(AntiAlias=True, Dither=True, Shader=sk.GradientShader.MakeRadial(
            (0, 0), 760, [argb((22, 12, 7), a * voile) for a in (232, 222, 0)], [0, .45, 1])))
        c.restore()
        eclat = math.sin(math.pi * clamp((t - T_STOP) / .34))
        bande = sk.RRect.MakeRectXY(sk.Rect.MakeLTRB(140, ROUE_Y - 60, 940, ROUE_Y + 60), 34, 34)
        c.drawRRect(bande, sk.Paint(AntiAlias=True, Color=argb(CREME, (30 + 26 * eclat) * voile)))
        c.drawRRect(bande, sk.Paint(AntiAlias=True, Style=sk.Paint.kStroke_Style, StrokeWidth=3,
                                    Color=argb(BLEU, (110 + 145 * max(fin, eclat)) * voile)))
    if t < T_STOP + .22:
        for j in range(math.floor(m) - 2, math.ceil(m) + 3):
            o = j - m
            if fin and abs(o) < .01:
                continue
            rangee(c, cc.MOIS[(1 + j) % 12], o, COL_MOIS, 0, 1 - fin)
        ans = 2025 + clamp(m - 10) + clamp(m - 22)
        for an in range(2024, 2029):
            if not (fin and an == 2025):
                rangee(c, str(an), an - ans, COL_AN, 0, 1 - fin)
        for j in (13, 15):
            rangee(c, str(j), j - 14, COL_JOUR, 1, 1 - fin)
        if not fin:
            rangee(c, "14", 0, COL_JOUR, 1)
    if fin:                                                       # la date se verrouille, puis monte sous le titre
        u = io((t - T_VOL) / D_VOL)
        s = TAILLE + (SOUS - TAILLE) * u
        x0 = 540 - trace(DATE)[1] * SOUS / 2
        coul = tuple(round(a + (b - a) * sortie(fin)) for a, b in zip(CREME, BLEU))
        l14 = trace("14")[1]
        for mot, x, avant in (("14", COL_JOUR - l14 * TAILLE, ""), ("février", COL_MOIS, "14 "), ("2025", COL_AN, "14 février ")):
            ecrire(c, mot, x + (x0 + trace(avant)[1] * SOUS - x if avant else x0 - x) * u,
                   ROUE_Y + .36 * TAILLE + (SOUS_Y - ROUE_Y - .36 * TAILLE) * u, s, coul, ancre=0)


# ---------- titres ----------
TXT = [x for _, x in TITRES if x]
RUNS = dict(zip(TXT, kn.alternates(POLICE, TXT, size=72, frame=(W, H), center=(.5, TY / H), margin=.05)))
PRIX = RUNS["Dès 24,90 €"].select("24,90 €")
LEGENDE = kn.title(POLICE, "Vos prénoms, votre phrase", size=60, frame=(W, H), center=(.5, 1318 / H), margin=.05)
TAILLE_PRIX = kn.title(POLICE, "en 21 × 30 cm", size=46, frame=(W, H), center=(.5, 408 / H), margin=.05)
MENTION = kn.title(POLICE, "Affiche vendue sans cadre", size=36, frame=(W, H), center=(.5, 1372 / H), margin=.05)
LIEN = kn.title(POLICE, "Lien en bio", size=46, frame=(W, H), center=(.5, 1446 / H), margin=.05)
DATE, SOUS, SOUS_Y = "14 février 2025 · 21 h 30", 46, 440
for r in (LEGENDE, TAILLE_PRIX, MENTION, LIEN):
    assert r.ink[0] >= 60 and r.ink[2] <= 930 and r.ink[3] <= 1480, (r.text, r.ink)


def encre(t):
    return CREME if t < T_MUR else BRUN


def dessiner_titre(c, texte, t, dy=0.0, alpha=1.0):
    c.save()
    c.translate(0, dy)
    if texte == "Dès 24,90 €":                                    # le prix est surligné en bleu bébé
        p = sortie((t - T_PRIX) / .45)
        g, h, d, b = PRIX.ink
        if p > 0:
            c.drawRect(sk.Rect.MakeLTRB(g - 10, b - 22, g - 10 + (d - g + 20) * p, b + 10),
                       sk.Paint(AntiAlias=True, Color=argb(BLEU, 255 * alpha)))
    c.drawPath(RUNS[texte].path, sk.Paint(AntiAlias=True, Color=argb(encre(t), 255 * alpha)))
    c.restore()


def titres(c, t):
    i = max(j for j, (a, _) in enumerate(TITRES) if a <= t)
    debut, texte = TITRES[i]
    avant = TITRES[i - 1][1] if i else None
    p = io((t - debut) / D_ROUL)
    if i and p < 1 and avant and texte:
        g, h, d, b = RUNS[avant].ink
        G, H_, D, B = RUNS[texte].ink
        g, h, d, b = min(g, G) - 16, min(h, H_) - 10, max(d, D) + 16, max(b, B) + 12
        c.save()
        c.clipRect(sk.Rect.MakeLTRB(g, h, d, b), doAntiAlias=True)
        dessiner_titre(c, avant, t, -(b - h) * p)
        dessiner_titre(c, texte, t, (b - h) * (1 - p))
        c.restore()
    elif texte:
        dessiner_titre(c, texte, t, 26 * (1 - p) if i and not avant else 0, p if i and not avant else 1)
    elif avant and p < 1:
        dessiner_titre(c, avant, t, -26 * p, 1 - p)


def apparait(c, run, t, debut, fin=99.0, couleur=BRUN):
    a = sortie((t - debut) / .35) * (1 - clamp((t - fin) / .2))
    if a > 0:
        c.save()
        c.translate(0, 18 * (1 - sortie((t - debut) / .35)))
        c.drawPath(run.path, sk.Paint(AntiAlias=True, Color=argb(couleur, 255 * a)))
        c.restore()


@lru_cache(None)
def logo(larg=430):
    im = cv.cvtColor(cv.imread(str(RACINE / "boutique/marque/trouvaille-logo-brun.png"), cv.IMREAD_UNCHANGED), cv.COLOR_BGRA2RGBA)
    im = im[90:272, 100:1116]
    a = im.astype(np.float32)
    a[..., :3] *= a[..., 3:] / 255                                # couleurs prémultipliées : pas de liseré
    a = cv.resize(a, (larg, round(larg * im.shape[0] / im.shape[1])), interpolation=cv.INTER_AREA)
    a = np.ascontiguousarray(np.clip(np.rint(a), 0, 255).astype(np.uint8))
    return a, sk.Image.fromarray(a, colorType=sk.kRGBA_8888_ColorType, alphaType=sk.kPremul_AlphaType)


def voile_haut(c, t):
    """Assombrit le haut du ciel derrière le titre, tant que les étoiles passent dessous."""
    f = 1 - io((t - 3.45) / .55)
    if f > 0:
        c.drawRect(sk.Rect.MakeWH(W, 760), sk.Paint(Dither=True, Shader=sk.GradientShader.MakeLinear(
            [(0, 150), (0, 720)], [argb((22, 12, 7), 215 * f), argb((22, 12, 7), 195 * f), argb((22, 12, 7), 0)], [0, .42, 1])))


VIGNETTE = [(0, 0), (.62, 0), (1, 92)]


def image(t):
    rgba = np.zeros((H, W, 4), np.uint8)
    rgba[..., 3] = 255
    surf = sk.Surface(rgba)
    X, Y, k = camera(t)
    vif = 1 - io((t - T_MUR - D_MUR + .15) / .35)                 # l'affiche dessinée laisse la place à celle du mur
    with surf as c:
        if t >= T_MUR:
            dessiner_mur(c, t, X, Y, k)
        if vif > 0:
            if vif < 1:
                c.saveLayerAlpha(None, round(255 * vif))
            c.save()
            c.translate(540 - X * k, 960 - Y * k)
            c.scale(k, k)
            c.translate(GX, GY)
            c.scale(K, K)
            s = k * K
            ox, oy = (540 - X * k) + GX * k, (960 - Y * k) + GY * k
            affiche_vivante(c, t, (-ox / s, -oy / s, (W - ox) / s, (H - oy) / s))
            c.restore()
            if vif < 1:
                c.restore()
            f = 1 - io((t - T_MUR) / .5)
            if f > 0:
                c.drawRect(sk.Rect.MakeWH(W, H), sk.Paint(Dither=True, Shader=sk.GradientShader.MakeRadial(
                    (540, 960), 1130, [argb((14, 7, 4), a * f) for _, a in VIGNETTE], [p for p, _ in VIGNETTE])))
        voile_haut(c, t)
        if t < T_VOL + D_VOL:
            roue(c, t)
        elif t < T_NOMS:
            a = 1 - clamp((t - 4.72) / .25)
            ecrire(c, DATE, 540, SOUS_Y, SOUS, BLEU, a)
        if T_VOL + .3 < t < T_VOL + D_VOL:                        # « · 21 h 30 » arrive avec la date
            x0 = 540 - trace(DATE)[1] * SOUS / 2
            ecrire(c, " · 21 h 30", x0 + trace("14 février 2025")[1] * SOUS, SOUS_Y, SOUS, BLEU,
                   clamp((t - T_VOL - .3) / (D_VOL - .3)), ancre=0)
        titres(c, t)
        apparait(c, LEGENDE, t, T_NOMS + .1, T_MUR - .05, CREME)
        apparait(c, TAILLE_PRIX, t, T_PRIX + .12, 14.30, SECOND)
        apparait(c, MENTION, t, T_PRIX + .45, T_MARQUE - .30, SECOND)
        a = sortie((t - T_MARQUE) / .35)
        if a > 0:
            im = logo()[1]
            c.drawImage(im, 540 - im.width() / 2, 1366 - im.height() / 2 + 18 * (1 - a), sk.SamplingOptions(sk.FilterMode.kLinear),
                        sk.Paint(Alpha=round(255 * a)))
        apparait(c, LIEN, t, T_MARQUE + .12)
    return np.ascontiguousarray(rgba[..., :3])


OBTURATEUR = .3


def echantillons(t):
    """Flou de bougé seulement quand ça bouge : au plus 2,5 px entre deux copies de la même image."""
    if t < T_STOP:
        return 4 if t < 1.9 else 2
    a, b = camera(t), camera(t + OBTURATEUR / FPS)
    ecart = max(math.hypot((X - b[0]) * b[2] - (X - a[0]) * a[2], (Y - b[1]) * b[2] - (Y - a[1]) * a[2])
                for X in (a[0] - 540 / a[2], a[0] + 540 / a[2]) for Y in (a[1] - 800 / a[2], a[1] + 800 / a[2]))
    return min(18, max(1, math.ceil(ecart / 2.5)))


def film(sortie_mp4, processus=4):
    """Calcule l'image en plusieurs morceaux à la fois, puis les colle sans réencoder."""
    dossier_affiches()
    total = round(DUREE * FPS)
    with tempfile.TemporaryDirectory(dir=Path(sortie_mp4).resolve().parent) as tmp:
        # le début (étoiles qui tournent) et les mouvements coûtent plus cher : morceaux courts, file d'attente
        bornes = list(range(0, total, 24)) + [total]
        lots, actifs = list(enumerate(zip(bornes, bornes[1:]))), []
        while lots or actifs:
            while lots and len(actifs) < processus:
                n, (a, b) = lots.pop(0)
                actifs.append(subprocess.Popen([sys.executable, __file__, "morceau", f"{tmp}/{n:03d}.mp4", str(a), str(b)]))
            p = actifs.pop(0)
            if p.wait():
                for q in actifs:
                    q.terminate()
                sys.exit("Un morceau a échoué.")
        liste = Path(tmp) / "liste.txt"
        liste.write_text("".join(f"file '{n:03d}.mp4'\n" for n in range(len(bornes) - 1)))
        subprocess.run(["ffmpeg", "-hide_banner", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(liste),
                        "-c", "copy", str(sortie_mp4)], check=True)


# ---------- son ----------
def piste(voix_dossier, sortie_wav):
    import soundfile as sf
    from scipy.signal import resample_poly
    SR, rng = fc.SR, np.random.default_rng(21)
    voix, fx = np.zeros(int(DUREE * SR) + 3 * SR), np.zeros(int(DUREE * SR) + 3 * SR)

    def poser(bus, x, s, g=1.0):
        a = int(round(s * SR))
        bus[a:a + len(x)] += g * x[:len(bus) - a]

    for s, n, *bornes in VOIX:
        x, sr = sf.read(Path(voix_dossier) / f"{n:02d}.wav", dtype="float32")
        if bornes:
            x = x[round(bornes[0] * sr):round(bornes[1] * sr)].copy()
            f = int(.012 * sr)
            x[:f] *= np.linspace(0, 1, f)
            x[-f:] *= np.linspace(1, 0, f)
        if sr != SR:
            g = math.gcd(SR, sr)
            x = resample_poly(x, SR // g, sr // g)
        poser(voix, x, s)
        print(f"phrase {n} : {s:5.2f} → {s + len(x) / SR:5.2f} s")

    # la roue : un petit tic par mois, de plus en plus espacés, et un souffle grave qui retombe
    t = np.arange(int(T_STOP * SR)) / SR
    m = np.array([mois(a) for a in t[::48]])
    for n in range(MOIS0 - 1, -1, -1):
        a = float(t[::48][np.argmax(m <= n + 1e-3)]) if n else T_STOP
        if a > .55:                                               # rien sous le premier mot
            poser(fx, fc.tic(rng, 1900 + 14 * (MOIS0 - n)), a, .10 + .12 * (1 - n / MOIS0) ** 3)
    vent = fc._bp(rng.standard_normal(len(t)), 160, 900) * np.interp(t, (0, .1, t_frein(), T_STOP), (.0, 1, 1, 0)) ** 1.5
    poser(fx, vent / np.abs(vent).max(), 0, .16)
    poser(fx, fc.cloche(1046.5, 1.6), T_STOP, .42)
    for k_, (a, f) in enumerate(((2.98, 1568.0), (3.22, 2093.0), (3.44, 1760.0), (3.70, 2637.0), (3.98, 2349.3))):
        poser(fx, fc.cloche(f, .9), a, .13 - .01 * k_)            # étincelles des constellations
    for (a, b, *_), g in zip(ETAPES[1:-1], (.45, .55, .95, .62, .62, .75)):
        poser(fx, fc.souffle(rng, b - a + .12, 260, 2300, .58), a - .04, g)
    poser(fx, fc.cloche(784.0, 1.2), T_NOMS + .12, .20)
    poser(fx, fc.cloche(1046.5, 1.2), T_PHRASE + .10, .18)
    n = int(.35 * SR)                                             # l'affiche se pose au mur
    x = np.arange(n) / SR
    poser(fx, np.sin(2 * math.pi * (92 + 40 * np.exp(-x / .03)) * x) * np.exp(-x / .07) * np.minimum(1, x / .003), T_MUR + D_MUR - .12, .55)
    for a, texte in TITRES[1:]:
        if texte:
            poser(fx, fc.tic(rng, rng.uniform(2400, 2900)), a + .06, .20)
    poser(fx, fc.cloche(1318.5, 1.0), T_PRIX + .10, .30)
    poser(fx, fc.cloche(880.0, 1.9, ((1, 1, 1.2), (2.76, .3, .4), (5.4, .12, .15))), T_MARQUE + .05, .50)

    mix = (voix + fx * 10 ** (-13 / 20))[:int(DUREE * SR)]
    fondu = int(.30 * SR)
    mix[-fondu:] *= np.linspace(1, 0, fondu)
    mix /= np.abs(mix).max() / 10 ** (-3 / 20)
    sf.write(sortie_wav, mix.astype(np.float32), SR)
    print("son :", len(mix) / SR, "s")


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "images":
        d = Path(sys.argv[2])
        d.mkdir(parents=True, exist_ok=True)
        for t_ in map(float, sys.argv[3:]):
            cv.imwrite(str(d / f"t{t_:05.2f}.png"), cv.cvtColor(image(t_), cv.COLOR_RGB2BGR))
    elif mode == "film":
        film(sys.argv[2])
    elif mode == "morceau":
        fc.stage.render(lambda t, i: image(t), sys.argv[2], DUREE, width=W, height=H, fps=FPS, samples=echantillons,
                        shutter=OBTURATEUR, crf=16, start=int(sys.argv[3]), stop=int(sys.argv[4]), threads=2)
    elif mode == "son":
        piste(sys.argv[2], sys.argv[3])
    elif mode == "final":
        fc.finir(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        sys.exit(__doc__)
