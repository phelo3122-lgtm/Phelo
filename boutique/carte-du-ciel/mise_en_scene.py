"""Trois affiches encadrées sur un mur crème, pour la fiche produit (image presque carrée).

    python3 mise_en_scene.py grande.png petite_haut.png petite_bas.png sortie.jpg

Les affiches viennent de carte_du_ciel.py (n'importe quel format A). Les cadres sont une mise
en scène : écrire sur la fiche « affiche vendue sans cadre ».
Dépendances : numpy, pillow, skia-python.
"""
import sys

import numpy as np
import skia as sk
from PIL import Image

if len(sys.argv) != 5:
    raise SystemExit(__doc__)
GRANDE, HAUT, BAS, SORTIE = sys.argv[1:]
W, H = 2000, 2500


def col(h, a=1.):
    n = int(h[1:], 16)
    return sk.ColorSetARGB(round(a * 255), n >> 16 & 255, n >> 8 & 255, n & 255)


surf = sk.Surface(W, H); c = surf.getCanvas()
c.drawPaint(sk.Paint(Shader=sk.GradientShader.MakeLinear([(0, 0), (W, H)], [col("#F3E9DC"), col("#E2D2BE")])))
c.drawPaint(sk.Paint(Shader=sk.GradientShader.MakeRadial((W*.24, H*.12), H*.95, [col("#FFFFFF", .38), col("#FFFFFF", 0)])))


def cadre(fichier, x, y, larg):
    im = Image.open(fichier).convert("RGBA"); haut = larg * im.height / im.width; b = larg * .030
    r = sk.Rect.MakeXYWH(x - b, y - b, larg + 2*b, haut + 2*b)
    for dx, dy, f, a in ((10, 14, 9, .30), (26, 42, 38, .26), (44, 86, 90, .16)):
        k = larg / 900
        c.drawRect(r.makeOffset(dx*k, dy*k), sk.Paint(AntiAlias=True, Color=col("#2A180F", a), MaskFilter=sk.MaskFilter.MakeBlur(sk.kNormal_BlurStyle, f*k)))
    c.drawRect(r, sk.Paint(AntiAlias=True, Shader=sk.GradientShader.MakeLinear([(r.left(), r.top()), (r.right(), r.bottom())], [col("#D9B98F"), col("#B98F63")])))
    c.save(); c.clipRect(r)                     # veines du bois, onglets et chant intérieur
    rng = np.random.default_rng(3)
    for _ in range(26):                        # le fil du bois suit la longueur de chaque montant
        a, u = rng.uniform(.03, .09), rng.uniform(0, b)
        p = sk.Paint(AntiAlias=True, Color=col("#7A5433", a), StrokeWidth=1.1)
        c.drawLine(r.left()+u, r.top()+u, r.left()+u, r.bottom()-u, p); c.drawLine(r.right()-u, r.top()+u, r.right()-u, r.bottom()-u, p)
        c.drawLine(r.left()+u, r.top()+u, r.right()-u, r.top()+u, p); c.drawLine(r.left()+u, r.bottom()-u, r.right()-u, r.bottom()-u, p)
    for (ax, ay, bx, by) in ((r.left(), r.top(), x, y), (r.right(), r.top(), x+larg, y), (r.left(), r.bottom(), x, y+haut), (r.right(), r.bottom(), x+larg, y+haut)):
        c.drawLine(ax, ay, bx, by, sk.Paint(AntiAlias=True, Color=col("#6B4A2C", .55), StrokeWidth=1.4))
    c.restore()
    img = sk.Image.fromarray(np.asarray(im), colorType=sk.ColorType.kRGBA_8888_ColorType)
    c.drawImageRect(img, sk.Rect.MakeXYWH(x, y, larg, haut), sk.SamplingOptions(sk.FilterMode.kLinear, sk.MipmapMode.kLinear))
    c.drawLine(x, y, x+larg, y, sk.Paint(Color=col("#1C0F08", .45), StrokeWidth=5*larg/900)); c.drawLine(x, y, x, y+haut, sk.Paint(Color=col("#1C0F08", .30), StrokeWidth=4*larg/900))
    v = sk.Path(); v.moveTo(x, y); v.lineTo(x+larg*.55, y); v.lineTo(x, y+haut*.62); v.close()
    c.save(); c.clipRect(sk.Rect.MakeXYWH(x, y, larg, haut)); c.drawPath(v, sk.Paint(AntiAlias=True, Shader=sk.GradientShader.MakeLinear([(x, y), (x+larg*.5, y+haut*.5)], [col("#FFFFFF", .07), col("#FFFFFF", 0)]))); c.restore()


cadre(GRANDE, 150, 250, 1010)
cadre(HAUT, 1330, 250, 520)
cadre(BAS, 1330, 1115, 520)
im = Image.fromarray(surf.makeImageSnapshot().toarray(colorType=sk.ColorType.kRGBA_8888_ColorType)[..., :3])
im = im.crop((0, 0, W, 2030))
im.save(SORTIE, quality=90)
print("✅", SORTIE, im.size)
