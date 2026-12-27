"""Montage : décor 3D recalé sur chaque image + étoiles, flamme et poussières dessinées en lumière réelle.

  python film.py planche CLES SORTIE.png t1 t2 ... [--l 540]
  python film.py film CLES SORTIE.mp4 [--l 1080] [--crf 14]
"""
import argparse
import datetime as dt
import json
import math
import subprocess as sp
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from zoneinfo import ZoneInfo

import cv2
import numpy as np
import skia as sk

DEPOT = Path(__file__).resolve().parents[5]
sys.path[:0] = [str(Path(__file__).resolve().parent), str(DEPOT / "boutique/carte-du-ciel")]
import carte_du_ciel as cc  # noqa: E402
import post  # noqa: E402
import prise  # noqa: E402
from prise import FPS, lisse  # noqa: E402

cv2.setNumThreads(1)
B = np.array

# ---------- calendrier (secondes) ----------
T_ENVOL, D_ENVOL, K_ENVOL = .95, 3.0, .85         # départ près d'Orion, puis de proche en proche
T_RETOUR, D_RETOUR, K_RETOUR = 6.75, 1.25, .30
T_LAMPE = 7.75
TOURNE = 26.0                                     # degrés dont le ciel tourne dans la pièce
RAYON, CREUX = .455, .92                          # rayon du dôme (m), profondeur


# ---------- le ciel de la carte ----------
LAT, LON = 48.85341, 2.3488
JJ = cc.jour_julien(dt.datetime(2025, 2, 14, 21, 30, tzinfo=ZoneInfo("Europe/Paris")).astimezone(dt.timezone.utc))
_e = np.load(cc.DONNEES / "etoiles.npz")
_alt, _az = cc.horizontal(_e["ra"], _e["dec"], JJ, LAT, LON)
_ok = (_e["mag"] < 5.7) & (_alt > .015)
AD, DEC, MAG = _e["ra"][_ok], _e["dec"][_ok], _e["mag"][_ok]
_h = np.random.default_rng(5)
HAS = _h.random((len(AD), 6))
TEINTE = np.where(HAS[:, 0:1] < .30, B([[.62, .80, 1.0]]), np.where(HAS[:, 0:1] < .82, B([[1.0, .95, .88]]), B([[1.0, .82, .60]])))


def _traits():
    A, D, S = [], [], []
    n = 0
    for f in json.loads((cc.DONNEES / "constellations.lines.json").read_text())["features"]:
        for ligne in f["geometry"]["coordinates"]:
            for (r0, d0), (r1, d1) in zip(ligne, ligne[1:]):
                r1 = r0 + (r1 - r0 + 180) % 360 - 180
                u = np.linspace(0, 1, 9)
                alt, _ = cc.horizontal(r0 + (r1 - r0) * u, d0 + (d1 - d0) * u, JJ, LAT, LON)
                if (alt > 0).all():
                    A.append(r0 + (r1 - r0) * u); D.append(d0 + (d1 - d0) * u); S.append(n); n += 1
    return np.array(A), np.array(D)


LA, LD = _traits()                                # (segments, 9 points)
_x, _y = cc.projeter(*cc.horizontal(83.8, -1.2, JJ, LAT, LON))
ORION = (float(_x), float(_y))


def heure_ciel(t):
    """Le ciel tourne pendant qu'il flotte, puis revient à la minute exacte de l'affiche."""
    a = lisse((t - 3.2) / 3.6) * TOURNE * (1 - lisse((t - T_RETOUR + .15) / (D_RETOUR + .35)))
    return float(a) / 360.9856


def envol(x, y, t):
    d = np.hypot(x - ORION[0], y - ORION[1])
    a = lisse((t - T_ENVOL - K_ENVOL * d) / D_ENVOL)
    r = np.clip((t - T_RETOUR - K_RETOUR * (1.3 - d) / 1.3) / D_RETOUR, 0, 1)
    return a * (1 - r ** 2.6 * (3.6 - 2.6 * r)), d, r


def ampleur(t):
    """Le ciel gonfle au rythme du recul : les étoiles restent toujours entre la caméra et l'affiche."""
    d = float((prise.camera(t)[0] - prise.ORIG) @ prise.N)
    x = .74 * d / (RAYON * CREUX + .02)
    return x / (1 + x ** 4) ** .25


def lieu(ad, dec, t, has=None):
    """Position dans la pièce d'un point du ciel, à l'instant t."""
    alt, az = cc.horizontal(ad, dec, JJ, LAT, LON)
    x, y = cc.projeter(alt, az)
    a, d, r = envol(x, y, t)
    h = heure_ciel(t)
    if h:
        alt, az = cc.horizontal(ad, dec, JJ + h, LAT, LON)
    ca = np.cos(alt)
    s = ampleur(t)
    ra = prise.R_CARTE * 1.04 + (RAYON - prise.R_CARTE * 1.04) * s
    u1, v1, w1 = -np.sin(az) * ca * ra, prise.V_CARTE + .045 * s + np.cos(az) * ca * ra, (.02 + np.sin(alt) * RAYON * CREUX) * s
    u0, v0 = x * prise.R_CARTE, prise.V_CARTE - y * prise.R_CARTE
    m = np.sin(np.pi * a) * (.35 + .65 * s)
    # légère turbulence en route
    tu = .020 * m * np.sin(5.1 * x + 2.2 * t + 1) * np.cos(3.7 * y - 1.3 * t)
    tv = .020 * m * np.sin(4.3 * y - 1.9 * t + 2) * np.cos(4.9 * x + 1.1 * t)
    u, v, w = u0 + (u1 - u0) * a + tu, v0 + (v1 - v0) * a + tv, .0006 + (w1 - .0006) * a
    if has is not None:
        f = .007 * a * s
        u = u + f * np.sin(1.3 * t + 6.3 * has[:, 1]); v = v + f * np.sin(1.1 * t + 6.3 * has[:, 2]); w = w + f * np.sin(.9 * t + 6.3 * has[:, 3])
    allume = lisse((t - (T_ENVOL + K_ENVOL * d - 1.55)) / 1.15)
    eteint = 1 - lisse((t - T_RETOUR - D_RETOUR - K_RETOUR * (1.3 - d) / 1.3) / .55)
    return prise.papier(u, v, w), a, allume * eteint, alt


# ---------- lumière de la pièce ----------
def lumieres(t):
    vac = 1 + .055 * math.sin(11.3 * t) * math.sin(4.1 * t + 1) + .035 * math.sin(23 * t + 2) + .03 * math.sin(7.1 * t)
    parti = float(lisse((t - 1.3) / 2.6)) * (1 - float(lisse((t - T_RETOUR - .5) / 1.0)))
    plein = float(lisse((t - 2.6) / 2.6)) * (1 - float(lisse((t - T_RETOUR - .1) / 1.1)))
    eclair = math.exp(-((t - T_RETOUR - D_RETOUR - .10) / .22) ** 2)
    lampe = float(lisse((t - T_LAMPE) / 1.15))
    pres = 1 - float(lisse((t - 2.0) / 2.2))         # au tout début : la lune frôle le papier
    return dict(lune=B([.25, .32, .46]) * (1 + 1.15 * pres) * (1 - .45 * lampe), bougie=1.55 * vac * B([.98, 1.20, .86]),
                lampe=B([1.0, 1.06, 1.17]) * 1.32 * lampe, halo=B([.92, 1.0, 1.1]) * (.40 * parti + .38 * eclair + .30 * lampe),
                piece=B([.9, 1.0, 1.12]) * (.13 * plein + .08 * eclair), nuit=B([3., 3.4, 4.2]))


# ---------- décor : images clés recalées ----------
class Decor:
    def __init__(self, dossier, l, h):
        self.d = Path(dossier)
        self.cles = sorted(float(f.stem) for f in self.d.glob("*.exr") if not f.stem.endswith("z") and (self.d / f"{f.stem}-z.exr").exists())
        self.l, self.h, self.memo = l, h, {}
        self.gx, self.gy = np.meshgrid(np.arange(l, dtype=np.float32) + .5, np.arange(h, dtype=np.float32) + .5)

    def cle(self, k):
        if k not in self.memo:
            if len(self.memo) > 2:
                self.memo.pop(next(iter(self.memo)))
            g = post.charger(self.d / f"{k:07.2f}.exr")
            z = post.charger(self.d / f"{k:07.2f}-z.exr")
            e = post.charger(self.d / f"{k:07.2f}-e.exr")
            enc = np.maximum(g.pop("imprime"), 0)
            for n in e:                       # lumière reçue par le papier (mesurée sur du papier blanc)
                q = cv2.GaussianBlur(np.maximum(e[n], 0) / .8, (0, 0), 1.2)
                g["encre-" + n] = enc * (cv2.resize(q, (enc.shape[1], enc.shape[0]), interpolation=cv2.INTER_CUBIC) if q.shape != enc.shape else q)
            self.memo[k] = ({n: cv2.resize(v, (self.l, self.h), interpolation=cv2.INTER_CUBIC) if v.shape[1] != self.l else v for n, v in g.items()},
                            cv2.resize(z, (self.l, self.h), interpolation=cv2.INTER_NEAREST) if z.shape[1] != self.l else z)
        return self.memo[k]

    def voisins(self, t):
        i = t * FPS
        a = max([k for k in self.cles if k <= i + 1e-6], default=self.cles[0])
        b = min([k for k in self.cles if k >= i - 1e-6], default=self.cles[-1])
        return a, b, 0.0 if a == b else (i - a) / (b - a)

    def presence(self, k, t):
        """1 où le ciel est encore imprimé (ou revenu), 0 où il a quitté le papier."""
        d = 4
        gx, gy = self.gx[::d, ::d] + d / 2, self.gy[::d, ::d] + d / 2
        p, r_, h_, a_ = prise.base(k / FPS)
        f = prise.camera(k / FPS)[3] / 36 * self.h
        D = ((gx - self.l / 2) / f)[..., None] * r_ + ((self.h / 2 - gy) / f)[..., None] * h_ + a_
        s = ((prise.ORIG - p) @ prise.N) / (D @ prise.N)
        P = p + s[..., None] * D - prise.ORIG
        x, y = P @ prise.U / prise.R_CARTE, (prise.V_CARTE - P @ prise.V) / prise.R_CARTE
        a, _, _ = envol(x, y, t)
        m = 1 - lisse((a - .004) / .10)
        return cv2.resize(m.astype(np.float32), (self.l, self.h), interpolation=cv2.INTER_LINEAR)[..., None]

    def flux(self, k, t):
        """Pour chaque pixel de l'instant t : où le chercher dans l'image clé k (et l'erreur)."""
        z = self.cle(k)[1]
        tk = k / FPS
        p0, r0, h0, a0 = (x.astype(np.float32) for x in prise.base(t))
        p1, r1, h1, a1 = (x.astype(np.float32) for x in prise.base(tk))
        f0, f1 = prise.camera(t)[3] / 36 * self.h, prise.camera(tk)[3] / 36 * self.h
        cx, cy = self.l / 2, self.h / 2
        X, Y = (self.gx - cx) / f0, (cy - self.gy) / f0
        n = prise.N.astype(np.float32)
        den = X * (r0 @ n) + Y * (h0 @ n) + a0 @ n
        s = np.clip(((prise.ORIG - p0) @ n) / np.where(np.abs(den) < 1e-3, 1e-3, den), .02, 30)
        def vers(P, p, r, h, a, f):
            d = P - p
            q = np.maximum(d @ a, 1e-3)
            return cx + f * (d @ r) / q, cy - f * (d @ h) / q
        P = p0 + s[..., None] * (X[..., None] * r0 + Y[..., None] * h0 + a0)
        qx, qy = vers(P.astype(np.float32), p1, r1, h1, a1, f1)
        ech = None
        for _ in range(6):
            zz = cv2.remap(z, qx.astype(np.float32) - .5, qy.astype(np.float32) - .5, cv2.INTER_NEAREST, borderMode=cv2.BORDER_REPLICATE)
            P = p1 + zz[..., None] * (((qx - cx) / f1)[..., None] * r1 + ((cy - qy) / f1)[..., None] * h1 + a1)
            x, y = vers(P, p0, r0, h0, a0, f0)
            ex, ey = self.gx - x, self.gy - y
            k_ = np.clip(zz / np.maximum((P - p0) @ a0, .02), .2, 5) ** -1 if ech is None else ech
            qx, qy = qx + ex * k_, qy + ey * k_
        dedans = np.clip(np.minimum(np.minimum(qx, self.l - qx), np.minimum(qy, self.h - qy)) / 3, 0, 1)
        return qx.astype(np.float32) - .5, qy.astype(np.float32) - .5, np.hypot(ex, ey) + 8 * (1 - dedans)

    def image(self, t, reg, n=1, pose=.5):
        """Décor à l'instant t, avec le flou de bougé de la caméra (n sous-images)."""
        a, b, u = self.voisins(t)
        ims = []
        for k, w in ((a, 1 - u), (b, u)):
            if w <= 1e-6 and a != b:
                continue
            g = self.cle(k)[0]
            col = sum(g[c] * reg[c].astype(np.float32) for c in reg)
            col = col + self.presence(k, t) * sum(g["encre-" + c] * reg[c].astype(np.float32) for c in reg)
            t0, t1 = t, t + pose / FPS
            f0 = self.flux(k, t0)
            f1 = self.flux(k, t1) if n > 1 else f0
            som, poi = 0, 0
            for j in range(n):
                q = (j + .5) / n
                x, y = f0[0] + (f1[0] - f0[0]) * q, f0[1] + (f1[1] - f0[1]) * q
                som = som + cv2.remap(col, x, y, cv2.INTER_CUBIC if n < 3 else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            err = cv2.blur(np.minimum(np.maximum(f0[2], f1[2]), 8), (3, 3))
            v = np.clip(1.6 - err / 1.5, .004, 1)
            ims.append((som / n, w * v))
        if len(ims) == 1:
            return ims[0][0]
        tot = ims[0][1] + ims[1][1]
        return (ims[0][0] * (ims[0][1] / tot)[..., None] + ims[1][0] * (ims[1][1] / tot)[..., None])

    def direct(self, i, reg):
        """Image calculée en entier pour cet instant (passages rapides, flou de bougé compris), ou None."""
        f = self.d / "direct" / f"{i:07.2f}.exr"
        if not f.exists():
            return None
        g = post.charger(f)
        im = sum(np.maximum(g[c], 0) * reg[c].astype(np.float32) for c in reg)
        return im if im.shape[1] == self.l else np.maximum(cv2.resize(im, (self.l, self.h), interpolation=cv2.INTER_CUBIC), 0)

    def visible(self, P, t):
        """Vrai si rien du décor ne cache le point."""
        a, b, u = self.voisins(t)
        k = a if u < .5 else b
        z = self.cle(k)[1]
        x, y, zz, _ = prise.projeter(P, k / FPS, self.l, self.h)
        i, j = np.clip(np.nan_to_num(y), 0, self.h - 1).astype(int), np.clip(np.nan_to_num(x), 0, self.l - 1).astype(int)
        dehors = (x < 0) | (x >= self.l) | (y < 0) | (y >= self.h)
        return dehors | (zz < z[i, j] + .006)


# ---------- lumières dessinées ----------
ECH = 1 / 128                                     # Skia plafonne l'addition à 1 : on dessine 128 fois moins fort
RAY = np.maximum(.085, 1.15 * 10 ** (-.15 * (MAG + 1))) * prise.ECH / 1000
_g = np.random.default_rng(11)
POU = np.c_[_g.uniform(-.55, .55, 170), _g.uniform(-.10, 1.0, 170), _g.uniform(.05, 1.75, 170)]
POUH = _g.random((170, 5))


def disque(c, x, y, r, coul, bord=.35):
    k = sk.Color4f(*(float(min(v * ECH, 1)) for v in coul), 1.0)
    c.drawCircle(x, y, r, sk.Paint(AntiAlias=True, Color4f=k, BlendMode=sk.BlendMode.kPlus))
    if r > 5 and bord:                            # liseré lumineux des grands ronds de flou
        w = max(1.0, r * .07)
        k = sk.Color4f(*(float(min(v * ECH * bord, 1)) for v in coul), 1.0)
        c.drawCircle(x, y, r - w / 2, sk.Paint(AntiAlias=True, Color4f=k, BlendMode=sk.BlendMode.kPlus, Style=sk.Paint.kStroke_Style, StrokeWidth=w))


NIV = [0, 1.2, 2.4, 4.8, 9.6, 19, 38, 76, 150]


def noyau(r):
    n = int(math.ceil(r)) * 2 + 1
    k = np.zeros((n, n), np.uint8)
    q = 16
    cv2.circle(k_ := np.zeros((n * q, n * q), np.uint8), (n * q // 2, n * q // 2), int(r * q), 255, -1)
    k = cv2.resize(k_, (n, n), interpolation=cv2.INTER_AREA).astype(np.float32)
    return k / max(k.sum(), 1e-6)


def tampon(l, h):
    m = np.zeros((h, l, 4), np.float32)
    return m, sk.Surface.MakeRasterDirect(sk.ImageInfo.Make(l, h, sk.ColorType.kRGBA_F32_ColorType, sk.AlphaType.kPremul_AlphaType), m, m.strides[0]).getCanvas()


def file(c, x0, y0, x1, y1, r, coul, bord=.35):
    """Un point lumineux qui file de (x0, y0) à (x1, y1) : même lumière, étalée sur la traînée."""
    d = math.hypot(x1 - x0, y1 - y0)
    if d < .35 * r or d < .25:
        return disque(c, (x0 + x1) / 2, (y0 + y1) / 2, r, coul, bord)
    q = math.pi * r / (math.pi * r + 2 * d) * ECH
    c.drawLine(x0, y0, x1, y1, sk.Paint(AntiAlias=True, Color4f=sk.Color4f(*(float(min(v * q, 1)) for v in coul), 1.0), BlendMode=sk.BlendMode.kPlus,
                                        Style=sk.Paint.kStroke_Style, StrokeWidth=2 * r, StrokeCap=sk.Paint.kRound_Cap))


def etoiles(decor, t, pose, l, h):
    """Lumières dessinées pendant la pose [t, t + pose] : (étoiles et poussières, traits), en lumière linéaire."""
    s, tm = h / 1920, t + pose / 2
    f = prise.camera(tm)[3] / 36 * h
    buf, c = tampon(l, h)
    # poussières dans le rayon de lune
    P = prise.ORIG + np.c_[POU[:, 0] + .02 * np.sin(.5 * t + 6 * POUH[:, 0]) + .012 * t * (POUH[:, 1] - .5), -POU[:, 2], POU[:, 1] + .015 * np.sin(.6 * t + 6 * POUH[:, 2]) - .006 * t]
    (x0, y0, z, fl), (x1, y1, _, _) = prise.projeter(P, t, l, h), prise.projeter(P, t + pose, l, h)
    vu = (z > .09) & decor.visible(P, tm)
    jour = 1 - float(lisse((t - T_LAMPE + .3) / 1.0))          # lampe allumée : plus de poussières (elles feraient des taches)
    for i in np.flatnonzero(vu):
        r0 = .00022 * (0.6 + POUH[i, 3]) / z[i] * f
        r = math.hypot(r0, fl[i]) + .35 * max(s, .5)
        e = min(5.0 * r0 * r0 / (r * r), 1.2) * (.6 + .4 * math.sin(2.1 * t + 6 * POUH[i, 4])) * jour
        if -r < x0[i] < l + r and -r < y0[i] < h + r and e > .0008:
            file(c, x0[i], y0[i], x1[i], y1[i], r, B([.62, .80, 1.0]) * e, .2)
    # étoiles : positions au début, au milieu… et à la fin de la pose
    P, a, feu, alt = lieu(AD, DEC, tm, HAS)
    x, y, z, fl = prise.projeter(P, tm, l, h)
    vu = (z > .055) & (feu > .002) & decor.visible(P, tm) & (alt > -.03)
    vu &= (x > -.3 * l) & (x < 1.3 * l) & (y > -.2 * h) & (y < 1.2 * h)
    n = 3
    X = [prise.projeter(lieu(AD, DEC, t + pose * k / n, HAS)[0], t + pose * k / n, l, h)[:2] for k in range(n + 1)]
    r0 = RAY * (1 + .25 * a) / np.maximum(z, 1e-3) * f
    r = np.hypot(np.maximum(r0, .30 * s), fl)
    e = 15.0 * np.interp(MAG, (-1, 5.7), (1.35, .55)) * feu * np.interp(alt, (0, .45), (.30, 1)) * np.clip((z - .055) / .09, 0, 1)
    e = e * (1 + .28 * np.sin(tm * (3 + 5 * HAS[:, 4]) + 6.3 * HAS[:, 5]) * np.clip(a * 3 + .3, 0, 1))
    e = e * (r0 * r0 + (.42 * s) ** 2) / (r * r + .2 * s * s)
    for i in np.flatnonzero(vu):
        q = TEINTE[i] * e[i]
        if math.hypot(X[n][0][i] - X[0][0][i], X[n][1][i] - X[0][1][i]) < max(1.0, .5 * r[i]):
            disque(c, x[i], y[i], r[i], q)
            continue
        px, py = [X[k][0][i] for k in range(n + 1)], [X[k][1][i] for k in range(n + 1)]
        dx, dy = px[n] - px[0], py[n] - py[0]
        ecart = max(abs((px[k] - px[0]) * dy - (py[k] - py[0]) * dx) for k in range(1, n)) / math.hypot(dx, dy)
        if ecart < max(.5, .35 * r[i]):               # trajet presque droit : une seule traînée, bien unie
            file(c, px[0], py[0], px[n], py[n], r[i], q)
        else:
            for k in range(n):
                file(c, px[k], py[k], px[k + 1], py[k + 1], r[i], q / n)
    im = buf[..., :3] / ECH
    tr = np.zeros_like(im)

    # constellations : une couche par niveau de flou, avec assez d'instants pour que la traînée soit lisse
    pas = 2 if t > 4.4 else 1
    A_, D_ = LA[:, ::pas], LD[:, ::pas]
    q = A_.shape
    def ou(tt):
        P, a, feu, alt = lieu(A_.ravel(), D_.ravel(), tt)
        return P, *(v.reshape(q) for v in (*prise.projeter(P, tt, l, h), a, feu, alt))
    d0, d1 = ou(t), ou(t + pose)
    champ = (d0[3] > .06) & (d0[6] > .01) & (d0[1] > 0) & (d0[1] < l) & (d0[2] > 0) & (d0[2] < h)
    v = np.hypot(d1[1] - d0[1], d1[2] - d0[2])[champ]
    nt = int(np.clip(math.ceil(np.percentile(v, 96) / (1.25 * max(s, .5))), 2, 30)) if v.size else 1
    niv = [v * s for v in NIV]
    red = [1, 1, 1, 2, 2, 4, 8, 16, 16]
    bufs = {}
    ep = .00047 / 2
    libre = decor.visible(d0[0], tm).reshape(q)
    for k_ in range(nt):
        _, x, y, z, fl, a, feu, alt = ou(t + pose * (k_ + .5) / nt)
        m_ = 200 * s
        bon = (feu.max(1) >= .01) & (z.min(1) >= .06) & (x.max(1) > -m_) & (x.min(1) < l + m_) & (y.max(1) > -m_) & (y.min(1) < h + m_)
        b, zz = (fl[:, :-1] + fl[:, 1:]) / 2, (z[:, :-1] + z[:, 1:]) / 2
        w = np.maximum(2 * ep / zz * f, .9 * s)
        e = (.62 + .35 * np.minimum(1, 3 * a[:, :-1])) * feu[:, :-1] * np.minimum(1, 2 * ep / zz * f / (.9 * s))
        e = e * np.where(a[:, :-1] > .02, np.clip((zz - .10) / .30, 0, 1), 1.0)
        kn = np.minimum(np.searchsorted(niv, b, "right") - 1, len(niv) - 2)
        lo = np.take(niv, kn)
        u = np.minimum((b - lo) / (np.take(niv, kn + 1) - lo), 1)
        bon = bon[:, None] & libre[:, :-1] & libre[:, 1:] & (alt[:, :-1] >= -.02)
        for i, j in zip(*np.nonzero(bon)):
            for kk, ww in ((kn[i, j], 1 - u[i, j]), (kn[i, j] + 1, u[i, j])):
                if ww * e[i, j] < .003:
                    continue
                kk = int(kk)
                if kk not in bufs:
                    d = red[kk]
                    bufs[kk] = tampon(-(-l // d) + 24, -(-h // d) + 24)
                    bufs[kk][1].translate(12, 12); bufs[kk][1].scale(1 / d, 1 / d)
                v = float(ww * e[i, j] * ECH / nt)
                g = float(max(w[i, j], (.9 if red[kk] == 1 else 1.0) * red[kk]))
                bufs[kk][1].drawLine(float(x[i, j]), float(y[i, j]), float(x[i, j + 1]), float(y[i, j + 1]),
                                     sk.Paint(AntiAlias=True, Color4f=sk.Color4f(.42 * v, .68 * v, v, 1), BlendMode=sk.BlendMode.kPlus, StrokeWidth=g,
                                              StrokeCap=sk.Paint.kButt_Cap, Style=sk.Paint.kStroke_Style))
    for kk, (m, _) in bufs.items():
        d = red[kk]
        g = m[..., :3] / ECH
        r = niv[kk] / d
        if r > .4:
            g = cv2.filter2D(g, -1, noyau(max(r, .8)), borderType=cv2.BORDER_CONSTANT)
        g = g[12:-12, 12:-12]
        tr += g if d == 1 else cv2.resize(g, (g.shape[1] * d, g.shape[0] * d), interpolation=cv2.INTER_LINEAR)[:h, :l]
    return np.stack([im, tr])


def flamme(t, l, h):
    """Flamme de la bougie : goutte de lumière qui vacille."""
    x, y, z, fl = prise.projeter(prise.FLAMME[None], t, l, h)
    x, y, z, fl = float(x[0]), float(y[0]), float(z[0]), float(fl[0])
    im = np.zeros((h, l, 3), np.float32)
    f = prise.camera(t)[3] / 36 * h
    H_, W_ = .036 / z * f, .0048 / z * f
    if not (-3 * H_ < x < l + 3 * H_ and -3 * H_ < y < h + 3 * H_) or z < .2:
        return im
    H_ *= 1 + .06 * math.sin(9.1 * t) + .05 * math.sin(17.3 * t + 1)
    pen = .16 * math.sin(3.3 * t) + .08 * math.sin(8.7 * t + 2)
    x0, x1, y0, y1 = (int(v) for v in (max(0, x - 2 * H_), min(l, x + 2 * H_), max(0, y - 1.8 * H_), min(h, y + H_)))
    if x1 <= x0 or y1 <= y0:
        return im
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32) + .5
    v = (y - yy) / H_
    vv = np.clip(v, 0, 1)
    axe = x + pen * H_ * .35 * vv ** 1.7
    larg = W_ * (2.35 * np.sqrt(np.maximum(vv, 0)) * (1 - vv) ** .85 * 1.05 + .02)
    dd = np.abs(xx - axe) / np.maximum(larg, .3)
    m = np.clip((1.12 - dd) / .30, 0, 1) * (v > -.02) * (v < 1)
    coeur = np.clip(1.15 - dd * .75, 0, 1) * np.interp(vv, (0, .12, .35, .8, 1), (.10, .30, 1, .95, .35))
    c = np.stack([coeur * 24, coeur ** 1.25 * (12.0 + 2 * vv), coeur ** 1.8 * (3.6 - 2.0 * vv) + .6 * np.exp(-vv * 14)], -1) * m[..., None]
    b = max(fl, .8)
    c = cv2.GaussianBlur(c, (0, 0), b * .55)
    im[y0:y1, x0:x1] = c
    return im


def eclat(im):
    """Halo des lumières fortes, comme dans un vrai objectif."""
    h, l = im.shape[:2]
    p = cv2.resize(im, (l // 2, h // 2), interpolation=cv2.INTER_AREA)
    tot = 0
    for sig, k in ((3, .30), (9, .20), (26, .13), (70, .075)):
        s = sig * h / 1920
        q = p
        while s > 4:
            q = cv2.resize(q, (max(1, q.shape[1] // 2), max(1, q.shape[0] // 2)), interpolation=cv2.INTER_AREA); s /= 2
        q = cv2.GaussianBlur(q, (0, 0), max(s, .6))
        tot = tot + k * cv2.resize(q, (l, h), interpolation=cv2.INTER_LINEAR)
    return tot


# ---------- textes ----------
POLICE = sk.Typeface.MakeFromFile(str(cc.POLICES / "Inter-Medium.otf"))
LOGO = sk.Image.open(str(DEPOT / "boutique/marque/trouvaille-logo-brun.png"))


def textes(img, t):
    h, l = img.shape[:2]
    s = h / 1920
    rgba = np.dstack([img, np.full((h, l), 255, np.uint8)]).copy()
    c = sk.Surface.MakeRasterDirect(sk.ImageInfo.Make(l, h, sk.ColorType.kRGBA_8888_ColorType, sk.AlphaType.kOpaque_AlphaType), rgba, rgba.strides[0]).getCanvas()

    def titre(txt, a, y, taille=62, clair=True):
        if a <= 0:
            return
        f = sk.Font(POLICE, taille * s); f.setSubpixel(True)
        x = l / 2 - f.measureText(txt) / 2
        if clair:
            o = sk.Paint(AntiAlias=True, Color=sk.ColorSetARGB(int(150 * a), 12, 7, 4), MaskFilter=sk.MaskFilter.MakeBlur(sk.kNormal_BlurStyle, 11 * s))
            c.drawString(txt, x, y * s, f, o)
        c.drawString(txt, x, y * s, f, sk.Paint(AntiAlias=True, Color=sk.ColorSetARGB(int(255 * a), *((250, 243, 232) if clair else (59, 36, 24)))))

    def fondu(a, b, e=.35):
        return float(lisse((t - a) / e) * (1 - lisse((t - b) / e))) if a > 0 else float(1 - lisse((t - b) / e))
    titre("Regarde bien les étoiles", fondu(-1, 2.05), 345)
    titre("Le vrai ciel de ce soir-là", fondu(4.55, 6.75), 345)
    titre("Et toi, quelle date ?", fondu(8.35, 99), 312, 70, clair=False)
    titre("Affiche vendue sans cadre", .82 * fondu(8.85, 99), 486, 30, clair=False)
    a = fondu(8.60, 99)
    if a > 0:
        w = 320 * s
        c.drawImageRect(LOGO, sk.Rect.MakeXYWH(l / 2 - w / 2, 344 * s, w, w * LOGO.height() / LOGO.width()), sk.SamplingOptions(sk.CubicResampler.Mitchell()), sk.Paint(AntiAlias=True, Alphaf=a))
    return rgba[..., :3]


def carre(x, t):
    """Version boutique, 1080 × 1080 : même film sans titres, le cadre remonte doucement quand la lampe s'allume.
    Une vidéo verticale agrandirait toute la galerie du téléphone ; le carré garde la taille des photos."""
    l = x.shape[1]
    s = l / 1080
    y = (470 - 70 * float(lisse((t - 6.6) / 2.2))) * s
    if abs(y - round(y)) < 1e-6:
        c = x[round(y):round(y) + l].copy()
    else:
        c = cv2.warpAffine(x, np.array([[1, 0, 0], [0, 1, y]], np.float64), (l, l), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP)
    a = float(lisse((t - 8.7) / .35))
    if a <= 0:
        return c
    rgba = np.dstack([c, np.full((l, l), 255, np.uint8)]).copy()
    k = sk.Surface.MakeRasterDirect(sk.ImageInfo.Make(l, l, sk.ColorType.kRGBA_8888_ColorType, sk.AlphaType.kOpaque_AlphaType), rgba, rgba.strides[0]).getCanvas()
    f = sk.Font(POLICE, 38 * s); f.setSubpixel(True)
    txt = "Affiche vendue sans cadre"
    k.drawString(txt, l / 2 - f.measureText(txt) / 2, 92 * s, f, sk.Paint(AntiAlias=True, Color=sk.ColorSetARGB(int(255 * a), 59, 36, 24)))
    return rgba[..., :3]


def voile(t, l, h):
    a = float(lisse((t - 4.35) / .5) * (1 - lisse((t - 6.75) / .4)))
    yy, xx = np.mgrid[0:1920:h * 1j, 0:1080:l * 1j].astype(np.float32)
    q = np.clip(1.25 - np.hypot(np.maximum(np.abs(xx - 540) - 330, 0), (yy - 325) * 1.5) / 130, 0, 1)
    return (a * q * q * (3 - 2 * q))[..., None]


# ---------- une image finie ----------
_D = {}


def image(dossier, i, l, titres=True, deux=False):
    h = l * 16 // 9
    if (dossier, l) not in _D:
        _D[dossier, l] = Decor(dossier, l, h)
    d = _D[dossier, l]
    t = i / FPS
    # vitesse apparente : nombre de sous-images
    P = prise.papier(B([-.4, .4, 0, 0]), B([.3, .3, -.2, .8]), 0.)
    a, b = prise.projeter(P, t, l, h), prise.projeter(P, t + .5 / FPS, l, h)
    v = float(np.nanmax(np.hypot(np.clip(a[0], -l, 2 * l) - np.clip(b[0], -l, 2 * l), np.clip(a[1], -h, 2 * h) - np.clip(b[1], -h, 2 * h))))
    n = int(np.clip(math.ceil(v / (3 * h / 1920)), 1, 14))
    im = d.direct(i, lumieres(t))
    if im is None:
        im = d.image(t, lumieres(t), n)
    lum = etoiles(d, t, .5 / FPS, l, h)
    if titres:                                       # le ciel se calme derrière les titres
        v = 1 - .72 * voile(t, l, h)
        lum = lum * v
    fl = flamme(t, l, h)
    im = im + lum[0] + lum[1] + fl + eclat(lum[0] + .30 * lum[1] + fl + np.maximum(im - 1.0, 0))
    # vignettage, étalonnage, grain
    yy, xx = np.mgrid[-1:1:h * 1j, -1:1:l * 1j].astype(np.float32)
    im = im * (1 - .20 * np.clip(xx * xx * .55 + yy * yy * .75, 0, 1))[..., None]
    x = post.etalonner(im)
    g = np.random.default_rng(i)
    gr = cv2.GaussianBlur(g.standard_normal((h, l)).astype(np.float32), (0, 0), .62 * max(h / 1920, .5))
    lu = x.mean(-1)
    x = x + (gr / gr.std() * .0075 * (1 - .55 * lu))[..., None]
    x = np.clip(x * 255 + g.random((h, l, 1), np.float32), 0, 255).astype(np.uint8)
    if deux:
        return textes(x, t), carre(x, t)
    return textes(x, t) if titres else x


def _une(a):
    return image(*a)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("mode"); a.add_argument("cles"); a.add_argument("sortie"); a.add_argument("t", nargs="*", type=float)
    a.add_argument("--carre", help="fait en même temps la version carrée de la boutique (mp4)")
    a.add_argument("--nu", action="store_true", help="sans aucun titre (fond de la page d'accueil)")
    a.add_argument("--l", type=int, default=540); a.add_argument("--crf", type=int, default=14); a.add_argument("--col", type=int, default=6)
    a = a.parse_args()
    if a.mode == "planche":
        with ProcessPoolExecutor(4) as x:
            v = list(x.map(_une, [(a.cles, round(t * FPS), a.l) for t in a.t]))
        for im, t in zip(v, a.t):
            cv2.putText(im, f"{t:.2f}", (8, 26), 0, .75, (255, 255, 0), 2)
        while len(v) % a.col:
            v.append(np.zeros_like(v[0]))
        cv2.imwrite(a.sortie, np.vstack([np.hstack(v[i:i + a.col]) for i in range(0, len(v), a.col)])[..., ::-1])
    else:
        n = round(prise.DUREE * FPS)

        def encodeur(sortie, h):
            return sp.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-video_size", f"{a.l}x{h}", "-framerate", str(FPS), "-i", "-",
                             "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "medium", "-crf", str(a.crf), "-pix_fmt", "yuv420p",
                             "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", sortie], stdin=sp.PIPE)
        flux = [encodeur(a.sortie, a.l * 16 // 9)] + ([encodeur(a.carre, a.l)] if a.carre else [])
        with ProcessPoolExecutor(4) as x:
            for k, im in enumerate(x.map(_une, [(a.cles, i, a.l, not a.nu, bool(a.carre)) for i in range(n)], chunksize=6)):
                for f, v in zip(flux, im if a.carre else (im,)):
                    f.stdin.write(v.tobytes())
                if k % 24 == 0:
                    print(k, "/", n, flush=True)
        for f in flux:
            f.stdin.close(); f.wait()
