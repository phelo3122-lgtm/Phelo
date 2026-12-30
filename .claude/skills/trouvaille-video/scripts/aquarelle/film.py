"""5. Le film : la photo devient une aquarelle, puis une affiche dans la pièce au soleil.

  python film.py images DOSSIER t1 t2 …         images de contrôle, et leur planche
  python film.py film SORTIE.mp4 [--crf 14]     le film (4 processus, environ 2 min 30)

Python du portrait. Mettre NUMBA_CACHE_DIR et PYTHONDONTWRITEBYTECODE=1.
"""
import json
import math
import subprocess as sp
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import numba as nb
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import reglages as g_
import plan
import prise

F, CAL, DEPOT = g_.F, g_.R, g_.DEPOT
cv2.setNumThreads(1)
FPS, W, H = plan.FPS, 1080, 1920
lisse = lambda x, a, b: (lambda u: u * u * (3 - 2 * u))(min(1, max(0, (x - a) / (b - a))))      # noqa: E731
PAPIER = np.array([0xFD, 0xFB, 0xF6], np.float32) / 255


# ---------- couches ----------
_m = {}


def lire(n):
    if n not in _m:
        _m[n] = np.load(n, mmap_mode="r")
    return _m[n]


NIV = (1, .62, .42, .3)                                      # les mêmes que dans champs.py
CH = ("photo", "peint", "al", "ciel", "gouttes", "sol", "fin", "sans", "sujet", "blanc", "D1", "D2", "Tb", "Tg", "Ts", "Tt", "tache")
LIN = np.array([v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in np.linspace(0, 1, 4097)], np.float32)


@nb.njit(fastmath=True, cache=True)
def lis(x, a, b):
    u = (x - a) / (b - a)
    u = 0. if u < 0 else (1. if u > 1 else u)
    return u * u * (3 - 2 * u)


@nb.njit(fastmath=True, cache=True)
def composer(t, ech, photo, peint, al, ciel, gouttes, sol, fin, sans, sujet, blanc, D1, D2, Tb, Tg, Ts, Tt, tache, E, fibre, Df, rho, seche, R, papier, LIN, out):
    """Une vue de l'affiche à l'instant t, en lumière linéaire. s1, s2 : distance derrière le front d'eau (unités de l'affiche)."""
    h, w = al.shape
    lx, ly = -.60, -.80                                     # d'où vient le soleil, sur le papier
    c = np.empty(3); b = np.empty(3); f1 = np.empty(3); f2 = np.empty(3)
    for y in range(h):
        ym, yp = max(y - 1, 0), min(y + 1, h - 1)
        for x in range(w):
            xm, xp = max(x - 1, 0), min(x + 1, w - 1)
            a = al[y, x] / 255.
            s1 = Df - D1[y, x]
            clarte, eclat = 1., 0.
            if s1 < 1500:                                   # la photo, lavée par l'eau
                gx, gy = (D1[y, xp] - D1[y, xm]) * ech / (xp - xm), (D1[yp, x] - D1[ym, x]) * ech / (yp - ym)
                n = math.sqrt(gx * gx + gy * gy) + 1e-6
                se = s1 / max(n, .45)                       # vraie distance au bord de l'eau
                wb = lis(s1 + 230 * tache[y, x] * min(1., max(0., s1 / 160.)), 0., 560.); wd = lis(s1, -4., 120.)
                dil = (1 - wb) ** 1.7
                xa, ya = float(x), float(y)
                if -12 < se < 34:                           # l'eau bombée fait loupe
                    lo = 13. * math.exp(-((se - 9) / 9.) ** 2) * ech / n
                    xa, ya = min(max(x + gx * lo, 0.), w - 1.001), min(max(y + gy * lo, 0.), h - 1.001)
                xi, yi = int(xa), int(ya); ux, uy = xa - xi, ya - yi
                xj, yj = min(xi + 1, w - 1), min(yi + 1, h - 1)
                for k in range(3):
                    f1[k] = ((photo[yi, xi, k] * (1 - ux) + photo[yi, xj, k] * ux) * (1 - uy) + (photo[yj, xi, k] * (1 - ux) + photo[yj, xj, k] * ux) * uy) / 255.
                    f2[k] = ((peint[yi, xi, k] * (1 - ux) + peint[yi, xj, k] * ux) * (1 - uy) + (peint[yj, xi, k] * (1 - ux) + peint[yj, xj, k] * ux) * uy) / 255.
                bord = .55 * math.exp(-((se - 5) / 7.) ** 2) if se > -30 else 0.
                bu = .10 * math.exp(s1 / 26.) if s1 < 0 else 0.              # le papier boit un peu en avance
                for k in range(3):
                    ph = f1[k]
                    q = max(ph, .012) / papier[k]
                    b[k] = papier[k] * q ** dil * (1 - bord * .45) * (1 - bu)
                    d = f2[k]
                    c[k] = (ph * (1 - bu) * (1 - wd) + d * wd) * (1 - bord * .38)
            else:
                for k in range(3):
                    b[k] = papier[k]; c[k] = peint[y, x, k] / 255.
            s2 = rho - D2[y, x]
            if s2 > -.02 and a < .999:                       # le ciel s'ouvre dans l'eau
                if seche >= 1:
                    f = 1.
                else:
                    mou = 1 - seche
                    f = lis(s2, 0., .05) * (1 + .26 * mou * math.exp(-max(s2, 0.) / .30)) + mou * .50 * math.exp(-((s2 - .014) / .012) ** 2)
                if f > 0:
                    for k in range(3):
                        q = ciel[y, x, k] / 255. / papier[k]
                        if q < .999:
                            b[k] *= max(q, .004) ** f
            if t > Tg[y, x]:
                f = lis(t - Tg[y, x], 0., .13)
                for k in range(3):
                    b[k] *= 1 + (gouttes[y, x, k] / 255. - 1) * f
            f = lis(t - Ts[y, x], 0., .55)
            if f > 0:
                for k in range(3):
                    b[k] *= 1 + (sol[y, x, k] / 255. - 1) * f
            if blanc[y, x] and t > Tb[y, x]:
                f = blanc[y, x] / 255. * lis(t - Tb[y, x], 0., .16)
                b[0] += (1.0 - b[0]) * f; b[1] += (.992 - b[1]) * f; b[2] += (.973 - b[2]) * f
            if seche > 0 and seche * a < 1:                  # au séchage, exactement l'affiche vendue
                f = lis(seche, .5, 1.) if t < 7 else 1.
                if t > Tb[y, x] + .2 or blanc[y, x] == 0:
                    for k in range(3):
                        b[k] += (sujet[y, x, k] / 255. - b[k]) * f
            for k in range(3):
                c[k] = b[k] * (1 - a) + c[k] * a
            if t > Tt[y, x]:
                f = lis(t - Tt[y, x], 0., .12)
                for k in range(3):
                    c[k] += (float(fin[y, x, k]) - float(sans[y, x, k])) / 255. * f
            # le relief de l'eau : bord bombé qui accroche le soleil, puis film brillant qui sèche
            for quel in range(2):
                if quel == 0:
                    if s1 < -25 or s1 > 900:
                        continue
                    gx, gy = (D1[y, xp] - D1[y, xm]) * ech / (xp - xm), (D1[yp, x] - D1[ym, x]) * ech / (yp - ym)
                    s = s1 / max(math.sqrt(gx * gx + gy * gy), .45)
                    force = .22 + .78 * a                   # le reflet reste discret sur le fond, vif sur l'animal
                else:
                    if seche >= 1 or s2 < -.03 or s2 > .9 or D2[y, x] > 1.04:
                        continue
                    gx, gy = (D2[y, xp] - D2[y, xm]) * ech * R / (xp - xm), (D2[yp, x] - D2[ym, x]) * ech * R / (yp - ym)
                    s = s2 * R / max(math.sqrt(gx * gx + gy * gy), .45)
                    force = (1 - seche) * (1 - a) * .8
                n = math.sqrt(gx * gx + gy * gy) + 1e-9
                cote = (gx * lx + gy * ly) / n
                m = math.exp(-((s - 8) / 10.) ** 2)
                clarte *= 1 + force * (.26 * cote * m - (.16 * math.exp(-((s + 9) / 9.) ** 2) if cote < 0 else 0.) * -cote)
                if cote > 0:
                    eclat += force * .95 * cote ** 5 * math.exp(-((s - 7) / 4.5) ** 2)
                else:
                    eclat += force * .20 * cote ** 2 * math.exp(-((s - 20) / 7.) ** 2)
                if s > 0:
                    v = fibre[(y * 3) & 1023, (x * 3) & 1023]
                    if v > 1.0:
                        eclat += force * .055 * min(v - 1.0, 1.6) * math.exp(-s / 330.) * min(1., s / 40.)
            g = 1 + .0045 * fibre[y & 1023, x & 1023]
            for k in range(3):
                v = min(max(c[k], 0.), 1.) * 4096
                i = int(v); i = min(i, 4095)
                out[y, x, k] = (LIN[i] + (LIN[i + 1] - LIN[i]) * (v - i)) * E[y, x, k] * clarte * g + eclat * E[y, x, k]


def fibres():
    rng = np.random.default_rng(3)
    z = rng.standard_normal((1024, 1024)).astype(np.float32)
    z = np.tile(z, (3, 3))
    z = (cv2.GaussianBlur(z, (0, 0), 1.0) - .6 * cv2.GaussianBlur(z, (0, 0), 3.2))[1024:2048, 1024:2048]
    return z / z.std()


# ---------- calendrier de l'eau ----------
def front(t):
    u = t - CAL["eau"]
    return -1e4 if u <= 0 else 95 * (1 - math.exp(-u / .06)) + 1010 * u + 330 * u * u


def ouverture(t):
    a, b = CAL["ciel"]
    u = min(1, max(0, (t - a) / (b - a)))
    return -9. if t <= a else .24 + .90 * (1 - (1 - u) ** 2.0)


def seche(t):
    b = CAL["ciel"][1]
    return lisse(t, b - .25, b + .9)


# ---------- la pièce ----------
PIECE = F / "decor"
_r = {}
JOUR = np.float32([1.22, 1.17, 1.10])                      # la pièce un peu plus claire et plus chaude


def charger_piece():
    if _r:
        return
    for n in ("mur", "meuble", "cadre", "livres", "vase", "tirage", "balle"):
        _r[n] = np.load(PIECE / f"{n}.npy") * JOUR
        _r[n + "-a"] = np.load(PIECE / f"{n}-a.npy")
    _r["papier"] = np.load(PIECE / "papier.npy")
    lu = np.load(PIECE / "lumiere.npy"); mo = lu.mean((0, 1))
    _r["lum"] = (mo * (lu / mo) ** .58).astype(np.float32)          # ombres des branches un peu plus légères sur l'affiche
    _r["fibre"] = fibres()


A_ = np.array


def plans():
    v = lambda y, x=.75, z0=-.05, z1=1.1: A_([(-x, y, z1), (x, y, z1), (x, y, z0), (-x, y, z0)])
    q = lambda w: prise.papier([-.25, .25, .25, -.25], [.62, .62, -.03, -.03], w)
    return dict(mur=v(0.), cadre=q(prise.RETRAIT), papier=q(0.), livres=v(-.205), vase=v(-.185), balle=v(-.337), tirage=(plan.tirage_plan() @ A_([[-.07, .15, 0, 1], [.07, .15, 0, 1], [.07, -.005, 0, 1], [-.07, -.005, 0, 1]]).T).T[:, :3],
                dessus=A_([(-.7, 0, 0), (.7, 0, 0), (.7, -.44, 0), (-.7, -.44, 0)]), devant=A_([(-.7, -.42, 0), (.7, -.42, 0), (.7, -.42, -.45), (-.7, -.42, -.45)]))


PLANS = plans()
_h, _l = 2880, 1620


def homo(plan_, t, src=None):
    """Du décor calculé (ou de l'affiche) vers l'écran à l'instant t."""
    xs, ys, *_ = prise.projeter(PLANS[plan_], -1, _l, _h)
    xd, yd, *_ = prise.projeter(PLANS[plan_], t, W, H)
    return cv2.getPerspectiveTransform(np.float32(np.stack([xs, ys], 1) - .5), np.float32(np.stack([xd, yd], 1) - .5))


def vers(n, M, ordre=cv2.INTER_LINEAR, bord=cv2.BORDER_REPLICATE):
    return cv2.warpPerspective(_r[n], M, (W, H), flags=ordre, borderMode=bord)


def piece(t, papier, Mp):
    """Décor + papier peint, en lumière linéaire."""
    if papier is not None:
        P = cv2.warpPerspective(papier, Mp, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    c = plan.coins(t)
    plein = c[0, 0] < -6 and c[3, 0] < -6 and c[1, 0] > W + 6 and c[2, 0] > W + 6 and min(c[0, 1], c[1, 1]) < -6 and c[2, 1] > H + 6
    if plein:
        out = P
    else:
        out = vers("mur", homo("mur", t))
        M, N = homo("dessus", t), homo("devant", t)
        ar = prise.projeter(A_([[0, -.44, 0]]), t, W, H)[1][0]
        k = int(min(max(ar, 0), H))
        for q, M_, z in (("dessus", M, slice(0, k)), ("devant", N, slice(k, H))):
            if z.stop > z.start:
                a = vers("meuble-a", M_)[z][..., None]
                out[z] = vers("meuble", M_)[z] + out[z] * (1 - a)
        M = homo("cadre", t)
        a = vers("cadre-a", M, bord=cv2.BORDER_CONSTANT)[..., None]
        out = vers("cadre", M, bord=cv2.BORDER_CONSTANT) + out * (1 - a)
        out += vers("papier", M, bord=cv2.BORDER_CONSTANT)[..., None] * P
    for n in ("livres", "vase", "tirage", "balle"):
        M = homo(n, t)
        a = vers(n + "-a", M, bord=cv2.BORDER_CONSTANT)
        if a.max() > .003:
            out = vers(n, M, bord=cv2.BORDER_CONSTANT) + out * (1 - a[..., None])
    return out


# ---------- affiche ----------
def affiche(t):
    """La partie visible de l'affiche, à la bonne taille, et sa transformation vers l'écran."""
    xd, yd, *_ = prise.projeter(prise.papier(A_([-.5, .5, .5, -.5]) * prise.LARG, A_([1, 1, 0, 0]) * prise.HAUT), t, W, H)
    pu = np.float32([[0, 0], [2480, 0], [2480, 3507.0], [0, 3507.0]])
    G = cv2.getPerspectiveTransform(pu, np.float32(np.stack([xd, yd], 1)))
    px = math.hypot(xd[1] - xd[0], yd[1] - yd[0]) / 2480
    e = next((v for v in reversed(NIV) if v >= px * .98), NIV[0])
    Gi = np.linalg.inv(G)
    c = cv2.perspectiveTransform(np.float32([[[0, 0], [W, 0], [W, H], [0, H]]]), Gi)[0]
    ch = {k: lire(F / f"niveaux/{k}-{round(e * 100)}.npy") for k in CH}
    h, w = ch["al"].shape
    x0, x1 = (int(min(max(v, 0), w)) for v in (c[:, 0].min() * e - 12, c[:, 0].max() * e + 12))
    y0, y1 = (int(min(max(v, 0), h)) for v in (c[:, 1].min() * e - 12, c[:, 1].max() * e + 12))
    ou = np.s_[y0:y1, x0:x1]
    q = [np.ascontiguousarray(ch[k][ou]) for k in CH]
    lum = _r["lum"]
    ex, ey = lum.shape[1] / w, lum.shape[0] / h
    E = cv2.warpAffine(lum, np.float32([[ex, 0, x0 * ex + ex / 2 - .5], [0, ey, y0 * ey + ey / 2 - .5]]), (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
    out = np.empty((y1 - y0, x1 - x0, 3), np.float32)
    composer(t, e, *q, E, _r["fibre"], front(t), ouverture(t), seche(t), 1054., PAPIER, LIN, out)
    # les étoiles brillantes s'allument
    for sx, sy, mag, T in json.loads((F / "couches/brillantes.json").read_text()) if CAL["etoiles"][0] < t < CAL["etoiles"][1] + 1.5 else ():
        u = t - T
        if u <= 0 or u > 1.2:
            continue
        f = min(u / .07, 1) * math.exp(-u / .28)
        px_, py_, S_ = sx * e - x0, sy * e - y0, int(95 * e)
        X0, X1, Y0, Y1 = max(int(px_) - S_, 0), min(int(px_) + S_, out.shape[1]), max(int(py_) - S_, 0), min(int(py_) + S_, out.shape[0])
        if X1 <= X0 or Y1 <= Y0:
            continue
        gy, gx = np.mgrid[Y0:Y1, X0:X1].astype(np.float32)
        gx, gy = (gx - px_) / e, (gy - py_) / e
        d2 = gx * gx + gy * gy
        k = (3.4 - .55 * mag) * (.75 * np.exp(-d2 / 90) + .16 * np.exp(-d2 / 900) + .30 * np.exp(-np.abs(gx) / 17 - (gy / 2.1) ** 2) + .30 * np.exp(-np.abs(gy) / 17 - (gx / 2.1) ** 2))
        out[Y0:Y1, X0:X1] += (f * k)[..., None] * np.float32([1.0, .97, .90])
    M = G @ np.float64([[1 / e, 0, (x0 + .5) / e], [0, 1 / e, (y0 + .5) / e], [0, 0, 1]])
    return out, np.float64([[1, 0, -.5], [0, 1, -.5], [0, 0, 1]]) @ M, (e, x0, y0)


def recadrer(infos, t):
    """La même vue de l'affiche, posée à un instant voisin (flou de bougé)."""
    e, x0, y0 = infos
    xd, yd, *_ = prise.projeter(prise.papier(A_([-.5, .5, .5, -.5]) * prise.LARG, A_([1, 1, 0, 0]) * prise.HAUT), t, W, H)
    G = cv2.getPerspectiveTransform(np.float32([[0, 0], [2480, 0], [2480, 3507.0], [0, 3507.0]]), np.float32(np.stack([xd, yd], 1)))
    return np.float64([[1, 0, -.5], [0, 1, -.5], [0, 0, 1]]) @ G @ np.float64([[1 / e, 0, (x0 + .5) / e], [0, 1 / e, (y0 + .5) / e], [0, 0, 1]])


# ---------- étalonnage ----------
EXPO = 1.0
BAL = np.float32([.452, .512, .588])


@nb.njit(fastmath=True, cache=True)
def ton(x, bal, vig, grain, out):
    h, w = x.shape[:2]
    s = .70
    for y in range(h):
        for i in range(w):
            dx, dy = (i - w / 2) / (w / 2), (y - h / 2) / (h / 2)
            v = 1 - vig * (dx * dx * .35 + dy * dy * .65) ** 1.4
            for k in range(3):
                q = x[y, i, k] * bal[k] * v
                q = 0. if q < 0 else q
                if q > s:
                    q = s + (1 - s) * (1 - math.exp(-(q - s) / (1 - s)))
                q = 12.92 * q if q <= .0031308 else 1.055 * q ** (1 / 2.4) - .055
                q = q * 255 + grain[y & 511, (i * 1 + k * 170) & 511]
                out[y, i, k] = 0 if q < 0 else (255 if q > 255 else int(q + .5))


_g = (np.random.default_rng(1).standard_normal((512, 512)) * .55).astype(np.float32)


# ---------- titres ----------
INTER = str(DEPOT / "boutique/carte-du-ciel/polices/Inter-Medium.otf")
BRUN, CREME = (59, 36, 24), (250, 243, 232)
TITRES, LOGO_T = CAL["titres"], CAL["logo"]                  # texte, début, fin, ligne de base, taille, clair, opacité


def _sprite(txt, taille, clair):
    f = ImageFont.truetype(INTER, taille * 2)
    l = int(f.getlength(txt)) + 160
    m = Image.new("L", (l, taille * 4), 0)
    ImageDraw.Draw(m).text((80, taille * 2.6), txt, font=f, fill=255, anchor="ls")
    q = m.resize((l // 2, taille * 2), Image.LANCZOS)
    o = m.filter(ImageFilter.GaussianBlur(22)).resize((l // 2, taille * 2), Image.LANCZOS) if clair else None
    return np.asarray(q, np.float32) / 255, None if o is None else np.asarray(o, np.float32) / 255, taille * 1.3


_t = {}


def poser(img, a, x, y, coul):
    """Pose un masque a (0 à 1) à une position au quart de point près."""
    h, w = a.shape
    xi, yi = math.floor(x), math.floor(y)
    fx, fy = x - xi, y - yi
    if fx or fy:
        a = cv2.warpAffine(a, np.float32([[1, 0, fx], [0, 1, fy]]), (w + 1, h + 1), flags=cv2.INTER_LINEAR)
        h, w = a.shape
    Y0, Y1, X0, X1 = max(yi, 0), min(yi + h, H), max(xi, 0), min(xi + w, W)
    z = a[Y0 - yi:Y1 - yi, X0 - xi:X1 - xi, None]
    img[Y0:Y1, X0:X1] = np.clip(img[Y0:Y1, X0:X1] * (1 - z) + np.float32(coul) * z + .5, 0, 255).astype(np.uint8)


def titres(img, t):
    for txt, a, b, y, taille, clair, op in TITRES:
        k = (lisse(t, a, a + .32) if a > 0 else 1) * (1 - lisse(t, b - .26, b))
        if k <= 0:
            continue
        if txt not in _t:
            _t[txt] = _sprite(txt, taille, clair)
        q, o, base = _t[txt]
        dy = 14 * (1 - (lisse(t, a, a + .45) if a > 0 else 1))
        x, y_ = W / 2 - q.shape[1] / 2, y - base + dy
        if o is not None:
            poser(img, o * .62 * k, x, y_, (12, 7, 4))
        poser(img, q * k * op, x, y_, CREME if clair else BRUN)
    k = lisse(t, LOGO_T, LOGO_T + .4)
    if k > 0:
        if "logo" not in _t:
            g = Image.open(DEPOT / "boutique/marque/trouvaille-logo-brun.png").convert("RGBA")
            g = g.resize((300, round(300 * g.height / g.width)), Image.LANCZOS)
            _t["logo"] = np.asarray(g, np.float32) / 255
        g = _t["logo"]
        y, x = 388, W // 2 - g.shape[1] // 2
        z = g[..., 3:] * k
        img[y:y + g.shape[0], x:x + g.shape[1]] = np.clip(img[y:y + g.shape[0], x:x + g.shape[1]] * (1 - z) + g[..., :3] * 255 * z + .5, 0, 255).astype(np.uint8)


# ---------- image ----------
def vitesse(t):
    a, b = plan.coins(t - .5 / FPS), plan.coins(t + .5 / FPS)
    d = np.abs(np.clip(a, [-W, -H], [2 * W, 2 * H]) - np.clip(b, [-W, -H], [2 * W, 2 * H])).max()
    return float(d)


def image(i):
    t = i / FPS
    charger_piece()
    pap, M, infos = affiche(t)
    v = vitesse(t) * .5                                       # points parcourus pendant l'ouverture de l'obturateur
    n = 1 if v < .8 else min(5, max(2, math.ceil(v / 1.6)))
    if n == 1:
        x = piece(t, pap, M)
    else:
        x = 0
        for q in range(n):
            tt = t + ((q + .5) / n - .5) * .5 / FPS
            x = x + piece(tt, pap, recadrer(infos, tt)) / n
    out = np.empty((H, W, 3), np.uint8)
    ton(x.astype(np.float32), BAL * EXPO, .16, np.roll(_g, (i * 37) % 512, 0), out)
    titres(out, t)
    return out


def octets(i):
    return image(i).tobytes()


if __name__ == "__main__":
    if sys.argv[1] == "images":
        D, vues = Path(sys.argv[2]), []; D.mkdir(parents=True, exist_ok=True)
        for t in map(float, sys.argv[3:]):
            d = time.time(); im = image(round(t * FPS))
            cv2.imwrite(str(D / f"{t:05.2f}.png"), im[..., ::-1]); print(f"{t:5.2f} s : {time.time() - d:.2f} s", flush=True)
            vues.append(cv2.resize(im, (360, 640), interpolation=cv2.INTER_AREA))
        cv2.imwrite(str(D / "planche.png"), np.hstack(vues)[..., ::-1])
    if sys.argv[1] == "film":
        crf = sys.argv[sys.argv.index("--crf") + 1] if "--crf" in sys.argv else "14"
        n, d = round(CAL["duree"] * FPS), time.time()
        ff = sp.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-vf", ("crop=1080:1080:0:420," if CAL.get("carre") else "") + "scale=out_color_matrix=bt709:out_range=tv",
                       "-c:v", "libx264", "-preset", "slow", "-crf", crf, "-maxrate", "18M", "-bufsize", "30M", "-profile:v", "high", "-level", "4.2", "-refs", "4", "-pix_fmt", "yuv420p",
                       "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", sys.argv[2]], stdin=sp.PIPE)
        with ProcessPoolExecutor(4) as ex:
            for k, o in enumerate(ex.map(octets, range(n), chunksize=2)):
                ff.stdin.write(o)
                if k % 60 == 0:
                    print(k, "/", n, round(time.time() - d), "s", flush=True)
        ff.stdin.close(); ff.wait(); print("film :", sys.argv[2], round(time.time() - d), "s")
