"""Photo -> peinture (aquarelle et encre), sans IA générative : filtres calculés sur place."""
import math
import cv2
import numba as nb
import numpy as np


def lis(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def bruit(h, w, echelle, octaves=5, graine=0, persistance=.5):
    rng, out, amp, tot = np.random.default_rng(graine), np.zeros((h, w), np.float32), 1., 0.
    for o in range(octaves):
        e = echelle / 2 ** o
        if e < 1.5:
            break
        gh, gw = int(h / e) + 4, int(w / e) + 4
        g = rng.random((gh, gw)).astype(np.float32) * 2 - 1
        dy, dx = rng.random(2)
        yy, xx = np.meshgrid((np.arange(h) / e + 1 + dy).astype(np.float32), (np.arange(w) / e + 1 + dx).astype(np.float32), indexing="ij")
        out += amp * cv2.remap(g, xx, yy, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        tot += amp
        amp *= persistance
    return out / tot


def flux(img, sigma):
    """Champ des tangentes (direction des formes) et anisotropie, par le tenseur de structure."""
    E = F = G = 0
    for c in range(3):
        gx, gy = cv2.Scharr(img[..., c], cv2.CV_32F, 1, 0) / 32, cv2.Scharr(img[..., c], cv2.CV_32F, 0, 1) / 32
        E, F, G = E + gx * gx, F + gx * gy, G + gy * gy
    E, F, G = (cv2.GaussianBlur(x, (0, 0), sigma) for x in (E, F, G))
    r = np.sqrt((E - G) ** 2 + 4 * F * F)
    l1, l2 = (E + G + r) / 2, (E + G - r) / 2
    tx, ty = l1 - E, -F
    n = np.hypot(tx, ty)
    ok = n > 1e-9
    tx, ty = np.where(ok, tx / np.maximum(n, 1e-9), 0), np.where(ok, ty / np.maximum(n, 1e-9), 1)
    return tx.astype(np.float32), ty.astype(np.float32), np.where(l1 + l2 > 1e-9, r / np.maximum(l1 + l2, 1e-9), 0).astype(np.float32)


@nb.njit(parallel=True, fastmath=True, cache=True)
def kuwahara(img, tx, ty, an, rayon, durete=8., q=8.):
    """Kuwahara anisotrope (Kyprianidis 2010) ; `rayon` : une valeur par point."""
    h, w = img.shape[:2]
    out = np.empty_like(img)
    s2 = math.sqrt(2) / 2
    for y in nb.prange(h):
        m = np.empty((8, 4)); s = np.empty((8, 3)); wk = np.empty(8)
        for x in range(w):
            R = rayon[y, x]
            if R < 1.2:
                out[y, x] = img[y, x]
                continue
            m[:] = 0; s[:] = 0
            A = an[y, x]
            a, b = R * min(max(1 + A, .1), 2.), R * min(max(1 / (1 + A), .1), 2.)
            cp, sp = tx[y, x], ty[y, x]
            mx, my = int(math.sqrt(a * a * cp * cp + b * b * sp * sp)), int(math.sqrt(a * a * sp * sp + b * b * cp * cp))
            zeta = 2 / R
            eta = (zeta + math.cos(.58)) / math.sin(.58) ** 2
            for j in range(-my, my + 1):
                yj = min(max(y + j, 0), h - 1)
                for i in range(-mx, mx + 1):
                    vx, vy = (cp * i + sp * j) / a, (-sp * i + cp * j) / b
                    d2 = vx * vx + vy * vy
                    if d2 > 1:
                        continue
                    xi = min(max(x + i, 0), w - 1)
                    c0, c1, c2 = img[yj, xi, 0], img[yj, xi, 1], img[yj, xi, 2]
                    vxx, vyy = zeta - eta * vx * vx, zeta - eta * vy * vy
                    wk[0] = max(0., vy + vxx) ** 2; wk[2] = max(0., -vx + vyy) ** 2
                    wk[4] = max(0., -vy + vxx) ** 2; wk[6] = max(0., vx + vyy) ** 2
                    ux, uy = s2 * (vx - vy), s2 * (vx + vy)
                    vxx, vyy = zeta - eta * ux * ux, zeta - eta * uy * uy
                    wk[1] = max(0., uy + vxx) ** 2; wk[3] = max(0., -ux + vyy) ** 2
                    wk[5] = max(0., -uy + vxx) ** 2; wk[7] = max(0., ux + vyy) ** 2
                    tot = wk.sum()
                    if tot <= 0:
                        continue
                    g = math.exp(-3.125 * d2) / tot
                    for k in range(8):
                        p = wk[k] * g
                        if p > 0:
                            m[k, 0] += c0 * p; m[k, 1] += c1 * p; m[k, 2] += c2 * p; m[k, 3] += p
                            s[k, 0] += c0 * c0 * p; s[k, 1] += c1 * c1 * p; s[k, 2] += c2 * c2 * p
            o0 = o1 = o2 = ow = 0.
            for k in range(8):
                p = m[k, 3]
                if p <= 0:
                    continue
                r0, r1, r2 = m[k, 0] / p, m[k, 1] / p, m[k, 2] / p
                v = abs(s[k, 0] / p - r0 * r0) + abs(s[k, 1] / p - r1 * r1) + abs(s[k, 2] / p - r2 * r2)
                p = 1 / (1 + (durete * 1000 * v) ** (.5 * q))
                o0 += r0 * p; o1 += r1 * p; o2 += r2 * p; ow += p
            out[y, x, 0], out[y, x, 1], out[y, x, 2] = o0 / ow, o1 / ow, o2 / ow
    return out


@nb.njit(fastmath=True, inline="always")
def _lire(a, y, x):
    h, w = a.shape
    x, y = min(max(x, 0.), w - 1.001), min(max(y, 0.), h - 1.001)
    x0, y0 = int(x), int(y)
    fx, fy = x - x0, y - y0
    return (a[y0, x0] * (1 - fx) + a[y0, x0 + 1] * fx) * (1 - fy) + (a[y0 + 1, x0] * (1 - fx) + a[y0 + 1, x0 + 1] * fx) * fy


@nb.njit(parallel=True, fastmath=True, cache=True)
def traits(L, tx, ty, se, tau, sm):
    """Différence de gaussiennes le long du flux (traits d'encre continus). L de 0 à 1."""
    h, w = L.shape
    sr = 1.6 * se
    n = int(math.ceil(2.4 * sr))
    dog, out = np.empty((h, w), np.float32), np.empty((h, w), np.float32)
    for y in nb.prange(h):
        for x in range(w):
            nx, ny = -ty[y, x], tx[y, x]
            a = b = wa = wb = 0.
            for i in range(-n, n + 1):
                v = _lire(L, y + ny * i, x + nx * i)
                ga, gb = math.exp(-i * i / (2 * se * se)), math.exp(-i * i / (2 * sr * sr))
                a += v * ga; b += v * gb; wa += ga; wb += gb
            dog[y, x] = a / wa - tau * b / wb
    m = int(math.ceil(2 * sm))
    for y in nb.prange(h):
        for x in range(w):
            tot, wt = float(dog[y, x]), 1.
            for sens in (-1., 1.):
                px, py = float(x), float(y)
                dx, dy = tx[y, x] * sens, ty[y, x] * sens
                for i in range(1, m + 1):
                    px += dx; py += dy
                    if px < 0 or py < 0 or px > w - 1 or py > h - 1:
                        break
                    g = math.exp(-i * i / (2 * sm * sm))
                    tot += _lire(dog, py, px) * g; wt += g
                    ax, ay = tx[int(py), int(px)], ty[int(py), int(px)]
                    if ax * dx + ay * dy < 0:
                        ax, ay = -ax, -ay
                    dx, dy = ax, ay
            out[y, x] = tot / wt
    return out


def lab(rgb):
    return cv2.cvtColor(rgb.astype(np.float32), cv2.COLOR_RGB2LAB)


def rvb(l):
    return np.clip(cv2.cvtColor(l.astype(np.float32), cv2.COLOR_LAB2RGB), 0, 1)


def pigment(c, d):
    """Densité de pigment (Bousseau 2006) : d > 1 fonce, d < 1 éclaircit, le blanc reste blanc."""
    d = d[..., None] if d.ndim == 2 else d
    return np.clip(c * (1 - (1 - c) * (d - 1)), 0, 1)
