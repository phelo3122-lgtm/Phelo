"""Chemin de la caméra : même affiche et même pièce que film3d/prise.py, autre mouvement.

  python plan.py          où tombent les bords de l'affiche et le nom à l'écran, à vérifier avant tout calcul
"""
import math

import numpy as np

import reglages as g
import prise

FPS, DUREE = 30, g.R["duree"]
U_ = prise.LARG / 2480                         # une unité de l'affiche (2480 x 3507) en mètres
prise.FPS, prise.DUREE = FPS, DUREE
B = np.array

# étapes : (t, largeur vue en unités, x au centre de l'écran, y du haut de l'affiche à l'écran (px), lacet, tangage, roulis)
ETAPES = g.R["camera"]


def _pchip():
    from numpy import diff
    E = B(ETAPES, float)
    t, y = E[:, 0], E[:, 1:].copy()
    y[:, 0] = np.log(y[:, 0])
    h = diff(t)[:, None]; d = diff(y, axis=0) / h
    m = np.zeros_like(y)
    for i in range(1, len(t) - 1):             # Fritsch-Carlson : jamais de dépassement
        a, b = d[i - 1], d[i]
        w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
        ok = a * b > 0
        m[i] = np.where(ok, (w1 + w2) / np.where(ok, w1 / np.where(ok, a, 1) + w2 / np.where(ok, b, 1), 1), 0)
    return t, y, m


T, Y, M = _pchip()


def etat(t):
    t = min(max(t, T[0]), T[-1] - 1e-6)
    i = int(np.searchsorted(T, t, side="right") - 1)
    h = T[i + 1] - T[i]; u = (t - T[i]) / h
    h00, h10, h01, h11 = 2 * u ** 3 - 3 * u ** 2 + 1, u ** 3 - 2 * u ** 2 + u, -2 * u ** 3 + 3 * u ** 2, u ** 3 - u ** 2
    return h00 * Y[i] + h10 * h * M[i] + h01 * Y[i + 1] + h11 * h * M[i + 1]


SOURCE = (math.log(4350), 1255, 598, 2.6, 1.2, 0.0)   # la vue calculée une fois pour toutes, un peu plus large que la fin


def camera(t):
    lw, cx, haut, lac, tan, rou = etat(t) if t > -.5 else SOURCE
    w = math.exp(lw)
    # main légère, qui s'arrête pour la dernière seconde
    k = min(1, max(0, (DUREE - 1.3 - t) / 1.2)) if t > -.5 else 0
    o = lambda f, p: math.sin(f * t + p)  # noqa: E731
    cx += w * .0016 * k * (o(1.7, .4) + .5 * o(3.9, 1)); haut += 1.5 * k * (o(1.4, 2) + .4 * o(4.4, .3)); rou += .10 * k * o(1.2, 1)
    ech = 1080 / w
    y = (960 - haut) / ech                     # ligne de l'affiche au centre de l'écran
    vis = prise.papier((cx - 1240) * U_, prise.HAUT - y * U_)
    d = w * U_ / (36 * 9 / 16 / 50)
    a, b = math.radians(lac), math.radians(tan)
    n = prise.N * math.cos(a) * math.cos(b) + prise.U * math.sin(a) * math.cos(b) + prise.V * math.sin(b)
    s = min(1, max(0, (t - 3) / 6)) if t > -.5 else 1
    return vis + n * d, vis, math.radians(rou), 50.0, d, 4.0 * (1 - s) + 3.2 * s


prise.camera = camera


def tirage_plan():
    """Repère du petit tirage : x à droite, y vers le haut du papier, z vers la pièce ; il penche contre le cadre et tourne un peu."""
    a, r = math.radians(13.8), math.radians(-3.0)
    X, Y = B([1., 0, 0]), B([0, math.sin(a), math.cos(a)])
    Z = np.cross(X, Y)
    X2 = X * math.cos(r) + Y * math.sin(r); Y2 = Y * math.cos(r) - X * math.sin(r)
    o = B([*g.R.get("place_tirage", [-.1500, -.1085]), .0032])
    return np.vstack([np.stack([X2, Y2, Z, o], 1), [0, 0, 0, 1]])


def coins(t, l=1080, h=1920):
    """Coins de l'affiche (haut gauche, haut droit, bas droit, bas gauche) sur l'écran."""
    P = prise.papier([-prise.LARG / 2, prise.LARG / 2, prise.LARG / 2, -prise.LARG / 2], [prise.HAUT, prise.HAUT, 0, 0])
    x, y, *_ = prise.projeter(P, t, l, h)
    return np.stack([x, y], 1)


if __name__ == "__main__":
    gx, gy = g.R["goutte"]
    for t in np.arange(0, DUREE + .01, .5):
        c = coins(t); nom = prise.projeter(prise.papier([0], [prise.HAUT - 2856 * U_]), t); eau = prise.projeter(prise.papier([(gx - 1240) * U_], [prise.HAUT - gy * U_]), t)
        print(f"{t:5.2f} s  affiche : haut {c[0, 1]:6.0f}  bas {c[2, 1]:6.0f}  gauche {c[0, 0]:6.0f}  droite {c[1, 0]:6.0f}   nom y {nom[1][0]:5.0f} (< 1480)   goutte {eau[0][0]:5.0f},{eau[1][0]:5.0f}")
