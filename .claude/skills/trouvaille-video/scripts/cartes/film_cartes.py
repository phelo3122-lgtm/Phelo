"""Vidéo « cartes » : photos nettes sur fond brun chocolat, voix IA, sans effet pixel.

Style validé par l'utilisateur le 21/12/2026 (fleur éternelle, version 2).
Règle visuelle : une collection de cartes qu'on présente comme un jeu de cartes.
  A  carrousel : modèle 1 → 2 → 3 (glissements doux, reflet sur le verre)
  B  la caméra recule : les 3 cartes forment un éventail, chacune se soulève à son tour
  C  l'éventail se redresse en lot de 3, un cadre bleu bébé se dessine autour (le trio)
  D  « Lien en bio » + marque, fin immobile

Photos : agrandies ×4 par nettete.py (Real-ESRGAN) puis toujours réduites à l'affichage.
Outils Cinetic v3 (MIT) : stage.render (flou de bougé seulement pendant les mouvements),
kinetic (texte). Installation et recette complète : references/style-cartes.md.

Usage (variables d'environnement CINETIC_SCRIPTS et CARTES_PHOTOS) :
  film_cartes.py images <dossier> <t> [<t> ...]       images PNG de contrôle (temps en secondes)
  film_cartes.py film <image.mp4>                     image seule (sans son)
  film_cartes.py son <voix_dossier> <son.wav>          voix 01.wav … 06.wav + bruitages
  film_cartes.py final <image.mp4> <son.wav> <video.mp4>   son à -14 LUFS, stéréo, assemblage

Pour un autre produit : changer MODELES, REGION/CROP (zone gardée de chaque photo), LIGNES,
PRIX, VOIX (départ de chaque phrase) et, si besoin, le calendrier.
"""
import math
import sys
from pathlib import Path

import os  # noqa: E402

CINE = os.environ.get("CINETIC_SCRIPTS", "")
if not Path(CINE, "kinetic.py").is_file():
    sys.exit("Indique le dossier « scripts » de Cinetic v3 dans CINETIC_SCRIPTS "
             "(voir references/style-cartes.md).")
sys.path.insert(0, CINE)

import cv2 as cv  # noqa: E402
import numpy as np  # noqa: E402
import skia as sk  # noqa: E402

import kinetic as kn  # noqa: E402
import stage  # noqa: E402

W, H, FPS = 1080, 1920, 30
DUREE = 14.9
# Charte Trouvaille (depuis le 21/12/2026) : brun, crème, bleu bébé. Le bleu est la seule
# couleur vive : prix, cadre du trio, point de la marque. Il se lit bien sur le brun (≈ 8:1).
BRUN = (59, 36, 24)            # #3B2418 : fond
BLEU = (156, 196, 232)         # #9CC4E8 : accent
CREME = (246, 238, 227)        # #F6EEE3 : texte
LUEUR = (196, 140, 96)         # halo caramel derrière les cartes
ICI = Path(__file__).resolve().parent
POLICE = str(ICI.parents[1] / "assets" / "polices" / "Inter-Medium.otf")   # Cinetic : regular ou medium
MODELES = ("1-roses-rouges", "2-pivoine-rose", "3-fleurs-roses")          # <nom>-x4.png dans CARTES_PHOTOS

# ---------- calendrier (secondes) ----------
T_SW, D_SW = (1.95, 4.05), .50            # glissements du carrousel
T_FAN, D_FAN = 6.20, .80                  # recul en éventail
T_VAGUE = (7.00, 7.22, 7.44)              # chaque carte se soulève
T_TRIO, D_TRIO = 9.25, .60                # l'éventail se redresse
T_CADRE, D_CADRE = 9.55, .75              # cadre bleu bébé
T_REFLETS = ((.75, 0), (2.85, 1), (4.95, 2))   # (début, carte), 0,7 s chacun
T_REFLETS_GROUPE = (8.30, 11.00)          # reflet sur l'éventail, puis sur le trio (0,9 s)
DERIVE_EVENTAIL, DERIVE_TRIO = .03, .035  # lent rapprochement pendant les tenues
T_FIN, D_FIN = 12.20, .60                 # le lot remonte un peu
T_MARQUE = 12.55
ROULEMENTS = (2.00, 4.10, 6.25, 9.30, 12.20)   # changement de ligne (0,27 s)
D_ROUL = .27
SOULIGNE = {3: 7.75, 4: 10.05}            # soulignement du prix
VOIX = (0.25, 2.25, 4.30, 6.50, 9.45, 12.35)

LIGNES = ["Ne se fane jamais.", "Pièce par pièce.", "Zéro entretien.",
          "3 modèles · 19,99 €", "Le trio · 39,99 €", "Lien en bio"]
PRIX = {3: "19,99 €", 4: "39,99 €"}
TY = 330

# ---------- cartes ----------
REGION = (130, 0)                 # origine de la zone agrandie ×4 (px de la photo d'origine)
CROP = (150, 15, 562, 735)        # la cloche, sans la boîte du fournisseur
CW, CH = 540, 944                 # carte au centre (échelle 1) ; 412×720 → 1,31×
RAYON = 36
NIVEAUX = (1.07, .93, .80, .68, .58)
CY = 930
EVENTAIL_S, EVENTAIL_A, EVENTAIL_R = .61, 10.0, 1100.0
PIVOT = (540.0, CY + EVENTAIL_R)
TRIO_DX = 200


def argb(c, a=255):
    return sk.ColorSetARGB(int(max(0, min(255, a))), *c)


def clamp(x):
    return min(1.0, max(0.0, x))


def io(x):                       # easeInOutCubic
    x = clamp(x)
    return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2


def sortie(x):                   # easeOutCubic
    return 1 - (1 - clamp(x)) ** 3


def bosse(x):
    return math.sin(math.pi * x) if 0 < x < 1 else 0.0


def charger(dossier, nom):
    im = cv.imread(str(Path(dossier) / f"{nom}-x4.png"), cv.IMREAD_COLOR)
    if im is None:
        sys.exit(f"Photo introuvable : {Path(dossier) / (nom + '-x4.png')} (faite avec nettete.py)")
    im = cv.cvtColor(im, cv.COLOR_BGR2RGB)
    x0, y0, x1, y1 = CROP
    im = im[(y0 - REGION[1]) * 4:(y1 - REGION[1]) * 4, (x0 - REGION[0]) * 4:(x1 - REGION[0]) * 4]
    niveaux = []
    for s in NIVEAUX:
        w, h = round(CW * s), round(CH * s)
        r = cv.resize(im, (w, h), interpolation=cv.INTER_AREA)
        rgba = np.ascontiguousarray(np.dstack([r, np.full((h, w), 255, np.uint8)]))
        niveaux.append((w, h, rgba, sk.Image.fromarray(rgba, colorType=sk.kRGBA_8888_ColorType)))
    return niveaux


_CARTES = []


def cartes():
    """Charge les photos au premier besoin (les modes son et final n'en ont pas besoin)."""
    if not _CARTES:
        d = os.environ.get("CARTES_PHOTOS")
        if not d:
            sys.exit("Indique le dossier des photos agrandies dans CARTES_PHOTOS.")
        _CARTES.extend(charger(d, n) for n in MODELES)
    return _CARTES


ECH = sk.SamplingOptions(sk.CubicResampler.CatmullRom())


def fond():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.hypot((xx - 540) / 620, (yy - CY) / 900)
    base = np.array(BRUN, np.float32) * (0.78 + 0.34 * np.exp(-r ** 2 * 1.4))[..., None]
    lueur = np.exp(-(np.hypot((xx - 540) / 520, (yy - CY) / 640)) ** 2 * 1.6)[..., None]
    img = base + (np.array(LUEUR, np.float32) - base) * (.10 * lueur)
    vig = np.clip(1 - .28 * (np.hypot((xx - 540) / 760, (yy - 960) / 1250) ** 2.2), .6, 1)
    img *= vig[..., None]
    rng = np.random.default_rng(3)
    img += rng.uniform(-.5, .5, img.shape) + rng.uniform(-.5, .5, img.shape)   # tramage anti-bandes
    out = np.empty((H, W, 4), np.uint8)
    out[..., :3] = np.clip(np.rint(img), 0, 255)
    out[..., 3] = 255
    return out


FOND = fond()


def dessiner_carte(c, k, cx, cy, s, angle=0.0, zoom=1.0, foyer=(.5, .42), voile=0.0, reflet=None):
    w, h = CW * s, CH * s
    besoin = w * zoom
    choix = cartes()[k][0]
    for niv in reversed(cartes()[k]):
        if niv[0] >= besoin - .5:
            choix = niv
            break
    iw, ih, _, img = choix
    sw, sh = iw / zoom, ih / zoom
    sx = min(max(foyer[0] * iw - sw / 2, 0), iw - sw)
    sy = min(max(foyer[1] * ih - sh / 2, 0), ih - sh)
    dst = sk.Rect.MakeXYWH(-w / 2, -h / 2, w, h)
    rr = sk.RRect.MakeRectXY(dst, RAYON * s, RAYON * s)
    c.save()
    c.translate(cx, cy)
    if angle:
        c.rotate(angle)
    ombre = sk.Paint(AntiAlias=True, Color=argb((0, 0, 0), 150))
    ombre.setMaskFilter(sk.MaskFilter.MakeBlur(sk.kNormal_BlurStyle, 30 * s))
    c.drawRRect(sk.RRect.MakeRectXY(dst.makeOffset(0, 26 * s), RAYON * s, RAYON * s), ombre)
    c.save()
    c.clipRRect(rr, True)
    c.drawImageRect(img, sk.Rect.MakeXYWH(sx, sy, sw, sh), dst, ECH)
    if voile > 0:
        c.drawRect(dst, sk.Paint(Color=argb(BRUN, 255 * voile)))
    if reflet is not None and 0 < reflet < 1:
        c.save()
        c.rotate(18)
        bw = .24 * w
        x = (-1.05 + 2.1 * reflet) * w
        force = 90 * math.sin(math.pi * reflet)
        sh_ = sk.GradientShader.MakeLinear([(x - bw, 0), (x + bw, 0)],
                                           [argb(CREME, 0), argb(CREME, force), argb(CREME, 0)], [0, .5, 1])
        p = sk.Paint(AntiAlias=True, Shader=sh_)
        p.setBlendMode(sk.BlendMode.kScreen)
        c.drawRect(sk.Rect.MakeLTRB(x - bw, -h, x + bw, h), p)
        c.restore()
    c.restore()
    c.drawRRect(rr, sk.Paint(AntiAlias=True, Style=sk.Paint.kStroke_Style, StrokeWidth=1.5,
                             Color=argb(CREME, 38)))
    c.restore()


# ---------- positions ----------
def carrousel(t):
    ci = sum(io((t - t0) / D_SW) for t0 in T_SW)
    etats = []
    for k in range(3):
        d = k - ci
        a = min(1.0, abs(d))
        x, y, s = 540 + 600 * d, CY, 1 - .14 * a
        if t < .6:                                   # entrée : déjà visible à la 1re image
            e = sortie((t + .12) / .6)
            if k == 0:
                s *= .94 + .06 * e
                y += 56 * (1 - e)
            else:
                x += 170 * (1 - e)
        etats.append(dict(x=x, y=y, s=s, a=0.0, v=.5 * a))
    return etats


def eventail(k):
    th = math.radians(EVENTAIL_A * (k - 1))
    return dict(x=PIVOT[0] + EVENTAIL_R * math.sin(th), y=PIVOT[1] - EVENTAIL_R * math.cos(th),
                s=EVENTAIL_S, a=EVENTAIL_A * (k - 1), v=0.0)


def melange(e0, e1, u):
    return {n: e0[n] + (e1[n] - e0[n]) * u for n in e0}


def positions(t):
    if t < T_FAN:
        return carrousel(t)
    if t < T_FAN + D_FAN:
        u = io((t - T_FAN) / D_FAN)
        return [melange(e, eventail(k), u) for k, e in enumerate(carrousel(T_FAN))]
    if t < T_TRIO:
        etats = []
        g = derive_eventail(t)
        for k in range(3):
            e = rapprocher(eventail(k), g)
            b = bosse((t - T_VAGUE[k]) / .42)
            th = math.radians(e["a"])
            e["x"] += 30 * b * math.sin(th)
            e["y"] -= 30 * b * math.cos(th)
            e["s"] *= 1 + .035 * b
            etats.append(e)
        return etats
    u = io((t - T_TRIO) / D_TRIO)
    fin = io((t - T_FIN) / D_FIN)
    g = 1 + DERIVE_TRIO * clamp((t - T_TRIO - D_TRIO) / (T_FIN - T_TRIO - D_TRIO))
    etats = []
    for k in range(3):
        trio = rapprocher(dict(x=540 + TRIO_DX * (k - 1), y=CY, s=EVENTAIL_S, a=0.0, v=0.0), g)
        bout = dict(x=540 + TRIO_DX * .98 * (k - 1), y=CY - 34, s=EVENTAIL_S * .98, a=0.0, v=0.0)
        trio = melange(trio, bout, fin)
        etats.append(melange(rapprocher(eventail(k), derive_eventail(T_TRIO)), trio, u))
    return etats


def derive_eventail(t):
    return 1 + DERIVE_EVENTAIL * clamp((t - T_FAN - D_FAN) / (T_TRIO - T_FAN - D_FAN))


def rapprocher(e, g):
    """Lent rapprochement de tout le groupe autour du centre (540, CY)."""
    e = dict(e)
    e["x"] = 540 + (e["x"] - 540) * g
    e["y"] = CY + (e["y"] - CY) * g
    e["s"] *= g
    return e


def zoom_lent(t, k):
    """Léger rapprochement dans la carte active (1,00 → 1,05), jamais d'agrandissement de la photo."""
    debut = (0.0, T_SW[0], T_SW[1])[k]
    return 1 + .05 * clamp((t - debut) / 4.0)


# ---------- texte ----------
RUNS = kn.alternates(POLICE, LIGNES, size=76, frame=(W, H), center=(.5, TY / H), margin=.05)
ACCENTS = {i: RUNS[i].select(p) for i, p in PRIX.items()}
for r in RUNS:
    l, t_, rr_, b = r.ink
    assert l >= 60 and rr_ <= 930 and t_ >= 230, (r.text, r.ink)
MARQUE = kn.title(POLICE, "Trouvaille.", size=64, frame=(W, H), center=(.5, 1330 / H), margin=.05)
POINT = MARQUE.select(".")


def ligne_active(t):
    return sum(1 for f in ROULEMENTS if t >= f)


def dessiner_ligne(c, k, dy=0.0, alpha=255):
    c.save()
    c.translate(0, dy)
    c.drawPath(RUNS[k].path, sk.Paint(AntiAlias=True, Color=argb(CREME, alpha)))
    if k in ACCENTS:
        c.drawPath(ACCENTS[k].path, sk.Paint(AntiAlias=True, Color=argb(BLEU, alpha)))
    c.restore()


def texte(c, t):
    roul = [(f, k + 1) for k, f in enumerate(ROULEMENTS) if f <= t < f + D_ROUL]
    if roul:
        f, k = roul[0]
        p = io((t - f) / D_ROUL)
        l, tt, r, b = RUNS[k - 1].ink
        L, T, R, B = RUNS[k].ink
        x, y, X, Y = min(l, L) - 6, min(tt, T) - 8, max(r, R) + 6, max(b, B) + 8
        pas = -(Y - y)
        c.save()
        c.clipRect(sk.Rect.MakeLTRB(x, y, X, Y), doAntiAlias=True)
        dessiner_ligne(c, k - 1, pas * p)
        dessiner_ligne(c, k, pas * (p - 1))
        c.restore()
    else:
        k = ligne_active(t)
        if k == 0:
            u = kn._remaining(t + .30, .06)
            kn.Reading(ink=RUNS[0], dx=0, dy=26 * u, remaining=u).draw(
                c, argb(CREME), start_color=argb(CREME, 0), blur=10)
        else:
            dessiner_ligne(c, k)
    k = ligne_active(t)
    if k in SOULIGNE and not roul and t >= SOULIGNE[k]:
        l, tt, r, b = ACCENTS[k].ink
        p = sortie((t - SOULIGNE[k]) / .38)
        y = b + 20
        c.drawLine(l + 3, y, l + 3 + (r - l - 6) * p, y,
                   sk.Paint(AntiAlias=True, Color=argb(BLEU), StrokeWidth=6, StrokeCap=sk.Paint.kRound_Cap))
    if t >= T_MARQUE:
        u = kn._remaining(t - T_MARQUE, .06)
        kn.Reading(ink=MARQUE, dx=0, dy=20 * u, remaining=u).draw(
            c, argb(CREME), start_color=argb(CREME, 0), blur=8)
        kn.Reading(ink=POINT, dx=0, dy=20 * u, remaining=u).draw(
            c, argb(BLEU), start_color=argb(BLEU, 0), blur=8)


def cadre(c, t, etats):
    p = sortie((t - T_CADRE) / D_CADRE)
    if p <= 0:
        return
    s = etats[0]["s"]
    w, h = CW * s, CH * s
    x0 = min(e["x"] for e in etats) - w / 2 - 22
    x1 = max(e["x"] for e in etats) + w / 2 + 22
    y0 = etats[1]["y"] - h / 2 - 22
    y1 = etats[1]["y"] + h / 2 + 22
    chemin = sk.Path()
    chemin.addRRect(sk.RRect.MakeRectXY(sk.Rect.MakeLTRB(x0, y0, x1, y1), RAYON * s + 22, RAYON * s + 22))
    m = sk.PathMeasure(chemin, False)
    longueur = m.getLength()
    # départ en haut au milieu, les deux côtés se dessinent en même temps
    haut = min(range(0, 400), key=lambda j: abs(m.getPosTan(longueur * j / 400)[0].x() - 540)
               + abs(m.getPosTan(longueur * j / 400)[0].y() - y0))
    o = longueur * haut / 400
    morceaux = []                # getSegment remplace le chemin de sortie : un chemin par morceau
    for a, b in ((o - longueur * p / 2, o), (o, o + longueur * p / 2)):
        for a2, b2 in ((a, b),) if 0 <= a and b <= longueur else (
                ((a + longueur, longueur), (0, b)) if a < 0 else ((a, longueur), (0, b - longueur))):
            if b2 > a2:
                morceau = sk.Path()
                if m.getSegment(a2, b2, morceau, True):
                    morceaux.append(morceau)
    halo = sk.Paint(AntiAlias=True, Style=sk.Paint.kStroke_Style, StrokeWidth=10, Color=argb(BLEU, 70),
                    StrokeCap=sk.Paint.kRound_Cap)
    halo.setMaskFilter(sk.MaskFilter.MakeBlur(sk.kNormal_BlurStyle, 8))
    trait = sk.Paint(AntiAlias=True, Style=sk.Paint.kStroke_Style, StrokeWidth=4.5,
                     Color=argb(BLEU), StrokeCap=sk.Paint.kRound_Cap)
    for morceau in morceaux:
        c.drawPath(morceau, halo)
    for morceau in morceaux:
        c.drawPath(morceau, trait)


def image(t):
    rgba = FOND.copy()
    surf = sk.Surface(rgba)
    etats = positions(t)
    with surf as c:
        for k in range(3):
            e = etats[k]
            if e["x"] + CW * e["s"] < -40 or e["x"] - CW * e["s"] > W + 40:
                continue
            reflet = None
            for t0, kk in T_REFLETS:
                if kk == k and t0 <= t < t0 + .7:
                    reflet = (t - t0) / .7
            for t0 in T_REFLETS_GROUPE:
                if t0 <= t < t0 + .9:
                    reflet = clamp((t - t0) / .9 * 1.25 - .125 * k)
            z = zoom_lent(t, k) if t < T_FAN + D_FAN else 1.0
            if T_FAN <= t < T_FAN + D_FAN:
                z = 1 + (zoom_lent(T_FAN, k) - 1) * (1 - io((t - T_FAN) / D_FAN))
            dessiner_carte(c, k, e["x"], e["y"], e["s"], e["a"], z, voile=e["v"], reflet=reflet)
        if t >= T_CADRE:
            cadre(c, t, etats)
        texte(c, t)
    return np.ascontiguousarray(rgba[..., :3])


def scene(t, i):
    return image(t)


MOUVEMENTS = [(0, .5)] + [(a, a + D_SW) for a in T_SW] + [(T_FAN, T_FAN + D_FAN), (T_TRIO, T_TRIO + D_TRIO)]


def echantillons(t):
    return 5 if any(a - .02 <= t <= b + .02 for a, b in MOUVEMENTS) else 1


# ---------- son ----------
SR = 48000


def _bp(x, lo, hi):
    from scipy.signal import butter, sosfilt
    return sosfilt(butter(2, [lo, hi], "bandpass", fs=SR, output="sos"), x)


def souffle(rng, duree=.5, lo=350, hi=3200, pic=.55):
    n = int(duree * SR)
    t = np.arange(n) / SR
    x = _bp(rng.standard_normal(n), lo, hi)
    u = t / duree
    env = np.where(u < pic, (u / pic) ** 2, ((1 - u) / (1 - pic)) ** 1.5)
    x = x * env
    return x / np.abs(x).max()


def tic(rng, f=2600.0):
    n = int(.04 * SR)
    t = np.arange(n) / SR
    x = np.sin(2 * np.pi * f * t) * np.exp(-t / .006) + .4 * _bp(rng.standard_normal(n), 2000, 8000) * np.exp(-t / .003)
    return x / np.abs(x).max()


def cloche(f, duree=1.2, partiels=((1, 1, .9), (2.0, .35, .35), (3.0, .18, .2), (4.16, .08, .12))):
    n = int(duree * SR)
    t = np.arange(n) / SR
    x = sum(a * np.sin(2 * np.pi * f * m * t) * np.exp(-t / d) for m, a, d in partiels)
    x *= np.minimum(1, t / .004)
    return x / np.abs(x).max()


def piste(voix_dossier, sortie_wav):
    import soundfile as sf
    from scipy.signal import resample_poly
    rng = np.random.default_rng(11)
    bus_voix = np.zeros(int(DUREE * SR) + 2 * SR)
    bus_fx = np.zeros_like(bus_voix)

    def poser(bus, x, s, g=1.0):
        a = int(round(s * SR))
        bus[a:a + len(x)] += g * x[:len(bus) - a]

    for k, s in enumerate(VOIX, 1):
        x, sr = sf.read(Path(voix_dossier) / f"{k:02d}.wav", dtype="float32")
        if sr != SR:
            g = math.gcd(SR, sr)
            x = resample_poly(x, SR // g, sr // g)
        poser(bus_voix, x, s)
        print(f"voix {k} : {s:5.2f} → {s + len(x) / SR:5.2f} s")
    poser(bus_fx, souffle(rng, .24, 300, 2600, .35), 0.0, .35)                   # entrée (finit avant la voix)
    for a in T_SW:                                                               # glissements
        poser(bus_fx, souffle(rng, D_SW + .1), a - .05, .8)
    poser(bus_fx, souffle(rng, D_FAN + .15, 250, 2200, .6), T_FAN - .05, .9)    # recul en éventail
    for k, a in enumerate(T_VAGUE):                                              # vague : do mi sol
        poser(bus_fx, cloche((1046.5, 1318.5, 1568.0)[k], .9), a + .12, .38)
    poser(bus_fx, souffle(rng, D_TRIO + .1, 400, 3000, .7), T_TRIO - .03, .6)   # redressement
    for j, f in enumerate((1568.0, 2093.0)):                                     # cadre du trio
        poser(bus_fx, cloche(f, .8), T_CADRE + .25 + .3 * j, .26)
    for f in ROULEMENTS:                                                         # lignes
        poser(bus_fx, tic(rng, rng.uniform(2400, 2900)), f + .05, .22)
    for k, a in SOULIGNE.items():
        poser(bus_fx, tic(rng, 3300), a + .02, .18)
    poser(bus_fx, cloche(880.0, 1.6, ((1, 1, 1.2), (2.76, .3, .4), (5.4, .12, .15))), T_MARQUE + .05, .55)
    mix = bus_voix + bus_fx * 10 ** (-13 / 20)
    mix = mix[:int(DUREE * SR)]
    fondu = int(.25 * SR)
    mix[-fondu:] *= np.linspace(1, 0, fondu)
    mix /= np.abs(mix).max() / 10 ** (-3 / 20)
    sf.write(sortie_wav, mix.astype(np.float32), SR)
    print("son :", len(mix) / SR, "s")


def finir(image_mp4, son_wav, sortie_mp4):
    """Son en stéréo à -14 LUFS (crête vraie ≤ -1,5 dBTP, gain linéaire), puis assemblage."""
    import json
    import subprocess as sp
    import tempfile

    def mesure(fichier, filtre=""):
        r = sp.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(fichier), "-af",
                    filtre + "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                   capture_output=True, text=True, check=True)
        e = r.stderr
        return json.loads(e[e.rindex("{"):e.rindex("}") + 1])

    stereo = "pan=stereo|c0=c0|c1=c0,"
    gain = -14.3 - float(mesure(son_wav, stereo)["input_i"])
    with tempfile.TemporaryDirectory() as tmp:
        lim, fin = Path(tmp) / "lim.wav", Path(tmp) / "fin.wav"
        sp.run(["ffmpeg", "-hide_banner", "-v", "error", "-y", "-i", str(son_wav), "-af",
                f"{stereo}volume={gain:.2f}dB,alimiter=limit=0.74:attack=3:release=60:level=disabled",
                "-c:a", "pcm_f32le", str(lim)], check=True)
        m = mesure(lim)
        af = ("loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={input_i}:measured_TP={input_tp}:"
              "measured_LRA={input_lra}:measured_thresh={input_thresh}:offset={target_offset}:"
              "linear=true,aresample=48000").format(**m)
        sp.run(["ffmpeg", "-hide_banner", "-v", "error", "-y", "-i", str(lim), "-af", af,
                "-ar", "48000", "-c:a", "pcm_s16le", str(fin)], check=True)
        sp.run(["ffmpeg", "-hide_banner", "-v", "error", "-y", "-i", str(image_mp4), "-i", str(fin),
                "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                "-ar", "48000", "-ac", "2", "-shortest", "-movflags", "+faststart", str(sortie_mp4)],
               check=True)
    r = sp.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(sortie_mp4), "-af", "ebur128=peak=true",
                "-f", "null", "-"], capture_output=True, text=True)
    bilan = [ligne.strip() for ligne in r.stderr.splitlines() if ligne.strip().startswith(("I:", "Peak:"))]
    print("vidéo :", sortie_mp4, " ".join(bilan[-2:]))


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "images":
        d = Path(sys.argv[2])
        d.mkdir(parents=True, exist_ok=True)
        for t in map(float, sys.argv[3:]):
            cv.imwrite(str(d / f"t{t:05.2f}.png"), cv.cvtColor(image(t), cv.COLOR_RGB2BGR))
    elif mode == "film":
        stage.render(scene, sys.argv[2], DUREE, width=W, height=H, fps=FPS, samples=echantillons,
                     shutter=.3, crf=16)
    elif mode == "son":
        piste(sys.argv[2], sys.argv[3])
    elif mode == "final":
        finir(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        sys.exit(__doc__)
