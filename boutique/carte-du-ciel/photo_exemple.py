"""Fausse « photo souvenir » pour les exemples : un couple de dos, main dans la main, face au coucher du soleil.
Tout est dessiné ici : aucune vraie personne, aucun droit à demander.   python photo_exemple.py sortie.jpg"""
import sys

import cv2
import numpy as np
import skia as sk

W, H, HOR = 2400, 1600, 1060
ECH, SOL = 930, 1492                                             # taille de l'homme et niveau des pieds, en points
XL, ECART = 1005, .42                                            # axe de l'homme ; distance jusqu'à l'axe de la femme
SX, SY = XL + .228 * ECH, 872                                    # soleil entre les deux
rng = np.random.default_rng(5)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)


def bruit(h, l, ex, ey, octaves=5):
    s, a = np.zeros((h, l), np.float32), 1.
    for o in range(octaves):
        n = rng.normal(0, 1, (max(2, int(h / ey * 2 ** o)), max(2, int(l / ex * 2 ** o)))).astype(np.float32)
        s += a * cv2.resize(n, (l, h), interpolation=cv2.INTER_CUBIC); a *= .5
    return (s - s.min()) / (s.max() - s.min())


def degrade(y, pts):
    ys, cs = [p[0] for p in pts], np.array([p[1] for p in pts], np.float32)
    return np.stack([np.interp(y, ys, cs[:, k]) for k in range(3)], -1).astype(np.float32)


def ecran(a, b):                                                 # la lumière s'ajoute sans jamais saturer d'un coup
    return 255 - (255 - np.clip(a, 0, 255)) * (255 - np.clip(b, 0, 255)) / 255


CIEL = [(0, (46, 60, 100)), (300, (84, 86, 124)), (600, (158, 116, 130)), (830, (222, 150, 120)), (HOR, (250, 194, 138))]
ciel = degrade(yy, CIEL)
nua = np.clip((bruit(H, W, 1700, 150) - .50) * 3.4, 0, 1) * np.interp(yy, (120, 420, 900, HOR), (.25, 1, .8, .1)).astype(np.float32)
ciel = ciel * (1 - .62 * nua[..., None]) + .62 * nua[..., None] * degrade(yy, [(0, (92, 84, 118)), (480, (206, 132, 128)), (800, (255, 178, 134)), (HOR, (255, 214, 160))])
d = np.hypot((xx - SX) * .82, yy - SY)
ciel = ecran(ciel, np.exp(-(d / 430) ** 1.15)[..., None] * np.array([235, 150, 74], np.float32))
ciel = ecran(ciel, np.exp(-(d / 105) ** 1.4)[..., None] * np.array([255, 236, 190], np.float32))

t = np.clip(yy - HOR, 0, None)                                    # mer en perspective
tuile = bruit(1024, 1024, 60, 26, 4); tuile = (tuile + tuile[:, ::-1] + tuile[::-1] + tuile[::-1, ::-1]) / 4
tuile = (tuile - tuile.mean()) / tuile.std()
def vagues(ku, kv, dx):
    u = (xx - SX) / (t + 34) * ku + dx; v = kv * np.log1p(t / 26)
    return cv2.remap(tuile, np.mod(u, 1023).astype(np.float32), np.mod(v, 1023).astype(np.float32), cv2.INTER_LINEAR)
o1, o2 = vagues(150, 330, 300), vagues(330, 700, 40)
miroir = degrade(2 * HOR - yy * 1.0, CIEL)
mer = miroir * np.interp(t, (0, 60, 420), (.86, .62, .50)).astype(np.float32)[..., None] + np.array([6, 8, 20], np.float32)
mer *= (1 + .13 * o1 + .08 * o2)[..., None]
sillage = np.exp(-((xx - SX) / (46 + .62 * t)) ** 2) * np.clip(.42 + .5 * o1 + .42 * o2, 0, 1.3)
mer = ecran(mer, sillage[..., None] * np.array([255, 178, 104], np.float32) * np.interp(t, (0, 80, 430), (.95, .8, .5)).astype(np.float32)[..., None])
m = np.clip((yy - HOR) / 4, 0, 1)[..., None]
im = ciel * (1 - m) + mer * m
bord = 1372 + 20 * np.sin(xx / 330 + .6) + 9 * np.sin(xx / 118)   # sable mouillé : il renvoie le ciel
sable = degrade(yy, [(1360, (104, 74, 66)), (H, (58, 40, 38))]) * (.93 + .16 * bruit(H, W, 90, 34, 4))[..., None]
reflet = cv2.GaussianBlur(im[::-1], (0, 0), 26)
reflet = np.roll(reflet, 1160, 0)
sable = sable * .62 + reflet * np.interp(yy, (1370, H), (.46, .22)).astype(np.float32)[..., None]
ms = np.clip((yy - bord) / 7, 0, 1)[..., None]
im = im * (1 - ms) + sable * ms
ecume = np.exp(-((yy - bord + 3) / 5.5) ** 2) * np.clip(bruit(H, W, 210, 60, 4) * 2.4 - .7, 0, 1)
im = ecran(im, ecume[..., None] * np.array([214, 178, 160], np.float32))
im = cv2.GaussianBlur(im, (0, 0), 4.2)                            # arrière-plan un peu flou


def lisse(p, n=26):
    p = np.array(p, float); q = []
    for i in range(len(p) - 1):
        a, b, c, d = (p[min(max(i + k, 0), len(p) - 1)] for k in (-1, 0, 1, 2))
        for t in np.linspace(0, 1, n, endpoint=False):
            q.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(q + [p[-1]])


surf = sk.Surface(W, H); cv = surf.getCanvas(); cv.clear(0)
B = sk.Paint(AntiAlias=True, Color=sk.ColorWHITE)


class Corps:
    def __init__(self, x0): self.x0 = x0
    def pt(self, x, y): return self.x0 + x * ECH, SOL - y * ECH
    def membre(self, pts):                                        # (x, y, rayon) : épaisseur qui varie
        for x, y, r in lisse(pts, 60):
            cv.drawCircle(*self.pt(x, y), max(r, 0) * ECH, B)
    def forme(self, pts):
        q = lisse(pts + [pts[0]], 18); ch = sk.Path(); ch.moveTo(*self.pt(*q[0]))
        for v in q[1:]: ch.lineTo(*self.pt(*v))
        ch.close(); cv.drawPath(ch, B)
    def ovale(self, x, y, a, b, rot=0):
        px, py = self.pt(x, y); cv.save(); cv.rotate(rot, px, py)
        cv.drawOval(sk.Rect.MakeLTRB(px - a * ECH, py - b * ECH, px + a * ECH, py + b * ECH), B); cv.restore()


lui = Corps(XL)
G = [(-.031, .880), (-.036, .846), (-.072, .824), (-.112, .806), (-.128, .776), (-.116, .706), (-.101, .625), (-.101, .545), (-.107, .478)]
lui.forme(G + [(-.05, .468), (0, .472), (.05, .468)] + [(-x, y) for x, y in G[::-1]])
lui.ovale(.010, .928, .0455, .066, 6); lui.ovale(.004, .955, .0475, .043, 4); lui.ovale(-.036, .921, .010, .016, 4); lui.ovale(.057, .915, .009, .016, 8)
for a in np.linspace(200, 340, 16):                               # cheveux courts, un peu irréguliers
    r = np.radians(a); lui.ovale(.006 + .043 * np.cos(r), .957 - .041 * np.sin(r), .0085, .0075 + .003 * rng.random())
lui.membre([(-.052, .47, .053), (-.059, .27, .038), (-.064, .10, .031), (-.066, .045, .031), (-.067, .024, .029)]); lui.ovale(-.071, .015, .034, .015)
lui.membre([(.052, .47, .053), (.058, .27, .038), (.066, .10, .031), (.068, .045, .031), (.069, .024, .029)]); lui.ovale(.074, .015, .034, .015)
lui.membre([(-.102, .782, .035), (-.139, .650, .029), (-.146, .530, .022), (-.142, .478, .020), (-.136, .440, .010)])
lui.membre([(.102, .782, .035), (.150, .650, .029), (.192, .535, .022), (.211, .487, .020)])
elle = Corps(XL + ECART * ECH)
elle.forme([(-.021, .795), (-.027, .768), (-.058, .755), (-.086, .738), (-.090, .708), (-.075, .655), (-.054, .594), (-.066, .535), (-.094, .450), (-.120, .360), (-.134, .296),
            (-.094, .279), (-.050, .290), (-.006, .270), (.044, .284), (.096, .264), (.150, .290), (.214, .312), (.186, .372), (.134, .452), (.084, .535), (.054, .594), (.075, .655), (.090, .708), (.086, .738), (.058, .755), (.027, .768), (.021, .795)])
elle.ovale(-.012, .852, .040, .058, -7)
elle.forme([(-.022, .916), (-.053, .898), (-.065, .856), (-.061, .806), (-.066, .750), (-.056, .694), (-.034, .662), (-.006, .650), (.022, .654), (.050, .672), (.074, .690), (.066, .730), (.048, .782), (.037, .846), (.018, .898)])
for x, y, ex, ey, r in ((.030, .80, .118, .728, .010), (.036, .77, .104, .690, .011), (.030, .74, .086, .662, .012), (.034, .83, .110, .765, .006), (-.030, .72, -.062, .652, .010)):
    elle.membre([(x, y, r), ((x + ex) / 2, (y + ey) / 2 + .004, r * .8), (ex, ey, .0012)])
elle.membre([(-.034, .31, .027), (-.038, .205, .0235), (-.041, .10, .0145), (-.042, .045, .012), (-.043, .012, .0125)]); elle.ovale(-.045, .012, .019, .012)
elle.membre([(.030, .31, .027), (.036, .205, .0235), (.041, .10, .0145), (.043, .045, .012), (.044, .012, .0125)]); elle.ovale(.047, .012, .019, .012)
elle.membre([(-.080, .722, .024), (-.129, .612, .0195), (-.188, .518, .0145), (-.209, .488, .0165)])
elle.membre([(.080, .722, .024), (.121, .612, .0195), (.147, .505, .0145), (.155, .470, .0145), (.158, .437, .006)])
a = surf.makeImageSnapshot().toarray(colorType=sk.ColorType.kRGBA_8888_ColorType)[..., 3].astype(np.float32) / 255
a = cv2.GaussianBlur(a, (0, 0), 1.5)

ref = np.zeros_like(a); n = H - SOL                                # reflet des silhouettes sur le sable mouillé
ref[SOL:] = a[SOL - n:SOL][::-1]
ref = cv2.GaussianBlur(ref, (0, 0), 7) * np.clip((yy - SOL + 4) / 8, 0, 1) * np.interp(yy, (SOL, H), (.72, .30)).astype(np.float32)
im *= (1 - .75 * ref)[..., None]
fl = cv2.GaussianBlur(a, (0, 0), 4.5)                             # contre-jour : liseré seulement du côté du soleil
gx, gy = -cv2.Sobel(fl, cv2.CV_32F, 1, 0), -cv2.Sobel(fl, cv2.CV_32F, 0, 1)
vx, vy = SX - xx, SY - yy; vn = np.hypot(vx, vy) + 1
lis = np.clip((gx * vx + gy * vy) / vn, 0, None); lis = np.clip(lis / .32, 0, 1) * np.exp(-(d / 560) ** 1.4)
sil = np.array([30, 19, 21], np.float32) * (.85 + .3 * bruit(H, W, 80, 80, 3))[..., None]
sil = ecran(sil, np.exp(-(d / 330) ** 1.5)[..., None] * np.array([120, 58, 26], np.float32))       # la lumière mange un peu les bords
sil = ecran(sil, lis[..., None] * np.array([255, 158, 84], np.float32) * .8)
im = im * (1 - a[..., None]) + sil * a[..., None]
im = ecran(im, cv2.GaussianBlur(np.clip(im - 196, 0, 70), (0, 0), 46) * .85)
r = np.hypot((xx - W / 2) / (W / 2), (yy - H / 2) / (H / 2)); im = im * (1.03 - .20 * np.clip(r, 0, 1.4) ** 2)[..., None]
im += cv2.GaussianBlur(rng.normal(0, 7, (H, W)).astype(np.float32), (0, 0), .8)[..., None]
cv2.imwrite(sys.argv[1], np.clip(im, 0, 255).astype(np.uint8)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 94])
