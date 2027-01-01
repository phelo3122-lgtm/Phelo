"""Images de vente des cartes du ciel, à partir des affiches de carte_du_ciel.py.

    python3 mise_en_scene.py seule AFFICHE sortie.jpg            # une affiche encadrée, près d'une fenêtre
    python3 mise_en_scene.py trio GRANDE HAUT BAS sortie.jpg     # trois affiches au mur
    python3 mise_en_scene.py tailles AFFICHE sortie.jpg          # A4, A3 et A2 à l'échelle, avec les prix
    python3 mise_en_scene.py detail AFFICHE sortie.jpg X Y       # gros plan ; X et Y de 0 à 1
    python3 mise_en_scene.py legende AFFICHE sortie.jpg          # à quoi sert chaque partie de l'affiche
    python3 mise_en_scene.py photo SANS ROND COEUR HAUT sortie.jpg   # les 3 mises en page avec une photo
    python3 mise_en_scene.py fichier AFFICHE sortie.jpg         # le format « Fichier à imprimer » : e-mail, puis feuilles A4 et A3

Les cadres sont une mise en scène : écrire sur la fiche « affiche vendue sans cadre ».
Dépendances : numpy, pillow, skia-python.
"""
import sys
from pathlib import Path

import numpy as np
import skia as sk
from PIL import Image

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / ".claude/skills/trouvaille-produit/scripts"))
import charte  # noqa: E402

TAILLES = [("21 × 30 cm", 297, "24,90 €"), ("30 × 42 cm", 420, "34,90 €"), ("42 × 59 cm", 594, "44,90 €")]


def col(h, a=1.):
    n = int(h[1:], 16)
    return sk.ColorSetARGB(round(a * 255), n >> 16 & 255, n >> 8 & 255, n & 255)


def lisse():
    return sk.SamplingOptions(sk.FilterMode.kLinear, sk.MipmapMode.kLinear)


def mur(W, H):
    surf = sk.Surface(W, H)
    c = surf.getCanvas()
    c.drawPaint(sk.Paint(Shader=sk.GradientShader.MakeLinear([(0, 0), (W, H)], [col("#F3E9DC"), col("#E2D2BE")])))
    c.drawPaint(sk.Paint(Shader=sk.GradientShader.MakeRadial((W * .24, H * .12), H * .95, [col("#FFFFFF", .38), col("#FFFFFF", 0)])))
    return surf, c


def cadre(c, fichier, x, y, larg):
    """Affiche dans un cadre en bois clair. (x, y) = coin haut gauche de l'affiche. Renvoie le bas du cadre."""
    im = Image.open(fichier).convert("RGBA")
    haut, b, k = larg * im.height / im.width, larg * .030, larg / 900
    r = sk.Rect.MakeXYWH(x - b, y - b, larg + 2 * b, haut + 2 * b)
    for dx, dy, f, a in ((10, 14, 9, .30), (26, 42, 38, .26), (44, 86, 90, .16)):          # ombre portée
        c.drawRect(r.makeOffset(dx * k, dy * k), sk.Paint(AntiAlias=True, Color=col("#2A180F", a), MaskFilter=sk.MaskFilter.MakeBlur(sk.kNormal_BlurStyle, f * k)))
    c.drawRect(r, sk.Paint(AntiAlias=True, Shader=sk.GradientShader.MakeLinear([(r.left(), r.top()), (r.right(), r.bottom())], [col("#D9B98F"), col("#B98F63")])))
    c.save()
    c.clipRect(r)
    rng = np.random.default_rng(3)
    for _ in range(26):                                                                    # fil du bois
        a, u = rng.uniform(.03, .09), rng.uniform(0, b)
        p = sk.Paint(AntiAlias=True, Color=col("#7A5433", a), StrokeWidth=1.1)
        c.drawLine(r.left() + u, r.top() + u, r.left() + u, r.bottom() - u, p)
        c.drawLine(r.right() - u, r.top() + u, r.right() - u, r.bottom() - u, p)
        c.drawLine(r.left() + u, r.top() + u, r.right() - u, r.top() + u, p)
        c.drawLine(r.left() + u, r.bottom() - u, r.right() - u, r.bottom() - u, p)
    for ax, ay, bx, by in ((r.left(), r.top(), x, y), (r.right(), r.top(), x + larg, y),   # coupes d'onglet
                           (r.left(), r.bottom(), x, y + haut), (r.right(), r.bottom(), x + larg, y + haut)):
        c.drawLine(ax, ay, bx, by, sk.Paint(AntiAlias=True, Color=col("#6B4A2C", .55), StrokeWidth=1.4))
    c.restore()
    zone = sk.Rect.MakeXYWH(x, y, larg, haut)
    c.drawImageRect(sk.Image.fromarray(np.asarray(im), colorType=sk.ColorType.kRGBA_8888_ColorType), zone, lisse())
    c.drawLine(x, y, x + larg, y, sk.Paint(Color=col("#1C0F08", .45), StrokeWidth=5 * k))
    c.drawLine(x, y, x, y + haut, sk.Paint(Color=col("#1C0F08", .30), StrokeWidth=4 * k))
    reflet = sk.Path()
    reflet.moveTo(x, y); reflet.lineTo(x + larg * .55, y); reflet.lineTo(x, y + haut * .62); reflet.close()
    c.save()
    c.clipRect(zone)
    c.drawPath(reflet, sk.Paint(AntiAlias=True, Shader=sk.GradientShader.MakeLinear([(x, y), (x + larg * .5, y + haut * .5)], [col("#FFFFFF", .07), col("#FFFFFF", 0)])))
    c.restore()
    return y + haut + b


def lumiere(c, W, H):
    """Ombre douce de la pièce, sauf les carreaux de la fenêtre : la lumière tombe en biais sur le mur."""
    ch = sk.Path()
    ch.addRect(sk.Rect.MakeLTRB(-200, -200, W + 200, H + 200))
    for i in range(2):
        for j in range(3):
            x, y, l, h = W * (.30 + .235 * i), H * (-.02 + .235 * j), W * .205, H * .20
            pts = [(x, y), (x + l, y), (x + l, y + h), (x, y + h)]
            ch.addPoly([sk.Point(px - .42 * (py - H * .2), py + .10 * (px - W * .4)) for px, py in pts], True)
    ch.setFillType(sk.PathFillType.kEvenOdd)
    c.drawPath(ch, sk.Paint(AntiAlias=True, Color=col("#E9E3DC"), BlendMode=sk.BlendMode.kMultiply, MaskFilter=sk.MaskFilter.MakeBlur(sk.kNormal_BlurStyle, 16)))


def vers_pil(surf):
    return Image.fromarray(surf.makeImageSnapshot().toarray(colorType=sk.ColorType.kRGBA_8888_ColorType)[..., :3])


def seule(affiche, sortie):
    W = H = 2000
    surf, c = mur(W, H)
    larg = 1130
    cadre(c, affiche, (W - larg) / 2 - 10, 178, larg)
    lumiere(c, W, H)
    return vers_pil(surf), sortie


def trio(grande, haut, bas, sortie):
    surf, c = mur(2000, 2500)
    cadre(c, grande, 150, 250, 1010)
    cadre(c, haut, 1330, 250, 520)
    cadre(c, bas, 1330, 1115, 520)
    return vers_pil(surf).crop((0, 0, 2000, 2030)), sortie


def tailles(affiche, sortie, formats=TAILLES):
    from PIL import ImageDraw
    W = H = 2000
    surf, c = mur(W, H)
    ech, base = 1.80, 1500
    largeurs = [h / 1.4142 * ech for _, h, _ in formats]
    ecart = (W - 2 * 95 - sum(largeurs)) / 2
    x, centres = 95, []
    for (_, h, _), l in zip(formats, largeurs):
        cadre(c, affiche, x, base - h * ech, l)
        centres.append(x + l / 2)
        x += l + ecart
    im = vers_pil(surf).convert("RGBA")
    charte.dessiner_titre(im, W / 2, 130, ["Choisissez *votre taille*"], 118, W - 200, centre=True)
    d = ImageDraw.Draw(im)
    for (nom, _, prix), cx in zip(formats, centres):
        d.text((cx, 1590), nom, font=charte.police("gras", 54), fill=charte.BRUN, anchor="ma")
        f = charte.police("titre", 74)            # pastille pleine : un trait derrière les chiffres ressemble à un prix barré
        l, _ = charte.mesurer_pilule(d, prix, f, (30, 12))
        charte.pilule(im, cx - l / 2, 1674, prix, f, charte.BLEU, charte.BRUN, pad=(30, 12))
        d = ImageDraw.Draw(im)
    d.text((W / 2, 1870), "Affiche vendue sans cadre, aux formats A4, A3 et A2", font=charte.police("texte", 44), fill=charte.GRIS, anchor="ma")
    return im.convert("RGB"), sortie


def feuille(c, affiche, x, y, larg, angle):
    """Affiche imprimée sur une feuille, sans cadre, posée de travers. (x, y) = coin haut gauche avant rotation.
    Le bord blanc est celui que laisse une imprimante ordinaire."""
    im = Image.open(affiche).convert("RGBA")
    im.thumbnail((round(larg * 2), round(larg * 3)), Image.LANCZOS)
    haut = larg * im.height / im.width
    c.save()
    c.translate(x + larg / 2, y + haut / 2)
    c.rotate(angle)
    r = sk.Rect.MakeXYWH(-larg / 2, -haut / 2, larg, haut)
    for dx, dy, f, a in ((3, 5, 5, .30), (12, 22, 26, .24), (22, 46, 60, .14)):
        c.drawRect(r.makeOffset(dx, dy), sk.Paint(AntiAlias=True, Color=col("#2A180F", a), MaskFilter=sk.MaskFilter.MakeBlur(sk.kNormal_BlurStyle, f)))
    c.drawRect(r, sk.Paint(AntiAlias=True, Color=col("#FFFDF9")))
    b = larg * .022
    c.drawImageRect(sk.Image.fromarray(np.asarray(im), colorType=sk.ColorType.kRGBA_8888_ColorType), r.makeInset(b, b * im.height / im.width), lisse(), sk.Paint(AntiAlias=True))
    c.drawRect(r, sk.Paint(AntiAlias=True, Shader=sk.GradientShader.MakeLinear([(r.left(), r.top()), (r.right(), r.bottom())], [col("#FFFFFF", .10), col("#FFFFFF", 0), col("#2A180F", .10)])))
    c.restore()


def fichier(affiche, sortie, objet=("Votre carte du ciel", "est prête"), nom="carte-du-ciel", quand="sous 48 h"):
    """Ce que reçoit le client du format « Fichier à imprimer » : un e-mail avec trois fichiers, puis il imprime."""
    from PIL import ImageDraw
    W = H = 2000
    surf, c = mur(W, H)
    feuille(c, affiche, 965, 400, 590, -3)
    feuille(c, affiche, 1452, 890, 417, 4)
    x, y, l, h = 150, 380, 620, 1190                                        # téléphone
    tel = lambda m, r: sk.RRect.MakeRectXY(sk.Rect.MakeLTRB(x + m, y + m, x + l - m, y + h - m), r, r)
    for dx, dy, f, a in ((8, 12, 10, .30), (22, 40, 40, .26), (40, 80, 90, .16)):
        c.drawRRect(tel(0, 92).makeOffset(dx, dy), sk.Paint(AntiAlias=True, Color=col("#2A180F", a), MaskFilter=sk.MaskFilter.MakeBlur(sk.kNormal_BlurStyle, f)))
    c.drawRRect(tel(0, 92), sk.Paint(AntiAlias=True, Color=col("#2A180F")))
    c.drawRRect(tel(20, 74), sk.Paint(AntiAlias=True, Color=col("#FFFDF9")))
    c.drawRRect(sk.RRect.MakeRectXY(sk.Rect.MakeXYWH(x + l / 2 - 78, y + 40, 156, 40), 20, 20), sk.Paint(AntiAlias=True, Color=col("#2A180F")))
    trait = sk.Paint(AntiAlias=True, Color=col("#3B2418"), Style=sk.Paint.kStroke_Style, StrokeWidth=11, StrokeCap=sk.Paint.kRound_Cap, StrokeJoin=sk.Paint.kRound_Join)
    ch = sk.Path(); ch.moveTo(806, 1345); ch.quadTo(930, 1450, 1085, 1392); c.drawPath(ch, trait)
    ch = sk.Path(); ch.moveTo(1030, 1354); ch.lineTo(1090, 1390); ch.lineTo(1052, 1448); c.drawPath(ch, trait)
    im = vers_pil(surf).convert("RGBA")
    charte.dessiner_titre(im, W / 2, 116, ["Le fichier *à imprimer*"], 128, W - 200, centre=True)
    d = ImageDraw.Draw(im)
    g, py = x + 56, y + 118                                                 # l'e-mail
    charte.carte(im, (g, py, g + 74, py + 74), 37, charte.BLEU)
    d.text((g + 37, py + 38), "T", font=charte.police("logo", 40), fill=charte.BRUN, anchor="mm")
    d.text((g + 94, py + 8), "Trouvaille", font=charte.police("gras", 32), fill=charte.BRUN, anchor="la")
    d.text((g + 94, py + 45), "à vous", font=charte.police("texte", 26), fill=charte.GRIS, anchor="la")
    for i, t in enumerate(objet):
        d.text((g, py + 108 + 46 * i), t, font=charte.police("titre", 42), fill=charte.BRUN, anchor="la")
    vue = Image.open(affiche).convert("RGB")
    vue = vue.resize((330, round(330 * vue.height / vue.width)), Image.LANCZOS)
    im.paste(vue, (round(x + l / 2 - 165), py + 224))
    yy = py + 224 + vue.height + 26
    for f in ("-A4.pdf", "-A3.pdf", ".jpg"):
        charte.carte(im, (g, yy, x + l - 56, yy + 82), 20, charte.CREME)
        charte.carte(im, (g + 14, yy + 14, g + 92, yy + 68), 10, charte.BRUN)
        d = ImageDraw.Draw(im)
        d.text((g + 53, yy + 41), f.rsplit(".", 1)[1].upper(), font=charte.police("gras", 24), fill=charte.CREME, anchor="mm")
        d.text((g + 110, yy + 41), nom + f, font=charte.police("texte", 29), fill=charte.BRUN, anchor="lm")
        yy += 94
    for cx, cy, t in ((1225, 1296, "A3"), (1690, 1542, "A4")):                # formats, sous chaque feuille
        w, _ = charte.mesurer_pilule(d, t, charte.police("titre", 46))
        charte.pilule(im, cx - w / 2, cy, t, charte.police("titre", 46), charte.BLEU, charte.BRUN)
    d = ImageDraw.Draw(im)
    for cx, t, u in ((x + l / 2, "Reçu par e-mail", quand), (1430, "Vous l'imprimez", "chez vous ou en boutique")):
        d.text((cx, 1690), t, font=charte.police("titre", 62), fill=charte.BRUN, anchor="mm")
        d.text((cx, 1766), u, font=charte.police("texte", 48), fill=charte.GRIS, anchor="mm")
    d.text((W / 2, 1906), "Fichier numérique : aucune affiche n'est envoyée par la poste", font=charte.police("texte", 44), fill=charte.GRIS, anchor="mm")
    return im.convert("RGB"), sortie


def detail(affiche, sortie, fx, fy, titre=("Les vraies étoiles,", "*à leur vraie place*"), part=.40):
    im = Image.open(affiche).convert("RGB")
    cote = round(im.width * part)
    x, y = round(im.width * float(fx) - cote / 2), round(im.height * float(fy) - cote / 2)
    im = im.crop((x, y, x + cote, y + cote)).resize((2000, 2000), Image.LANCZOS).convert("RGBA")
    voile = Image.new("L", (1, 2000), 0)
    voile.putdata([round(225 * max(0, min(1, (v - 1250) / 420))) for v in range(2000)])
    im.paste(Image.new("RGBA", im.size, (*charte.BRUN, 255)), (0, 0), voile.resize(im.size))
    charte.dessiner_titre(im, 120, 1610, list(titre), 124, 1760, couleur=charte.CREME)
    return im.convert("RGB"), sortie


# (x, y) du point sur l'affiche en mm sur un A3, hauteur du texte, titre, détail
POINTS_CIEL = [(262, 112, 700, "Le vrai ciel", ["les étoiles et les", "constellations au-dessus", "de la ville, à cette heure-là"]),
               (214, 321, 1238, "Les prénoms", []),
               (210, 345.5, 1392, "Votre phrase", []),
               (199.5, 371, 1546, "Ville, date et heure", []),
               (184.5, 382.6, 1700, "Position de la ville", [])]


def legende(affiche, sortie, points=POINTS_CIEL, halo=None):
    """L'affiche telle qu'elle est livrée (sans cadre), avec un trait vers chaque élément. `halo` : trait brun cerné de cette couleur, lisible sur tous les fonds."""
    from PIL import ImageDraw
    W = H = 2000
    X, Y, larg = 90, 340, 1050
    k, haut = larg / 297, larg * 420 / 297
    surf = sk.Surface(W, H)
    c = surf.getCanvas()
    c.clear(col("#F6EEE3"))
    zone = sk.Rect.MakeXYWH(X, Y, larg, haut)
    for dy, f, a in ((8, 8, .22), (34, 44, .20)):
        c.drawRect(zone.makeOffset(0, dy), sk.Paint(AntiAlias=True, Color=col("#2A180F", a), MaskFilter=sk.MaskFilter.MakeBlur(sk.kNormal_BlurStyle, f)))
    c.drawImageRect(sk.Image.fromarray(np.asarray(Image.open(affiche).convert("RGBA")), colorType=sk.ColorType.kRGBA_8888_ColorType), zone, lisse())
    XT = 1260
    for dans in (True, False):                    # trait bleu sur l'affiche brune, brun sur le fond crème
        c.save()
        c.clipRect(zone, sk.ClipOp.kIntersect if dans else sk.ClipOp.kDifference, True)
        coul = col("#6B4F3A" if halo or not dans else "#9CC4E8")
        for x, y, yt, _, _ in points:
            px, py = X + x * k, Y + y * k
            ch = sk.Path()
            ch.moveTo(px, py)
            ch.lineTo(X + larg - 118 if x < 250 else px + 60, py if x < 250 else py - 20)
            ch.lineTo(XT - 62, yt)
            ch.lineTo(XT - 26, yt)
            for teinte, plus in ((halo and col(halo), 4), (coul, 0)):
                if teinte is None:
                    continue
                c.drawPath(ch, sk.Paint(AntiAlias=True, Color=teinte, Style=sk.Paint.kStroke_Style, StrokeWidth=5 + 2 * plus, StrokeJoin=sk.Paint.kRound_Join, StrokeCap=sk.Paint.kRound_Cap))
                c.drawCircle(px, py, 11 + plus, sk.Paint(AntiAlias=True, Color=teinte))
        c.restore()
    im = vers_pil(surf).convert("RGBA")
    charte.dessiner_titre(im, 90, 120, ["Sur *votre affiche*"], 124, W - 180)
    d = ImageDraw.Draw(im)
    for _, _, yt, titre, detail in points:
        d.text((XT, yt), titre, font=charte.police("titre", 66), fill=charte.BRUN, anchor="lm")
        for i, l in enumerate(detail):
            d.text((XT, yt + 74 + 62 * i), l, font=charte.police("texte", 51), fill=charte.GRIS, anchor="lm")
    return im.convert("RGB"), sortie


def photo(sans, rond, coeur, haut, sortie):
    """L'affiche actuelle et les 3 mises en page avec une photo, numérotées."""
    from PIL import ImageDraw
    W, H, larg = 2000, 3120, 800
    surf, c = mur(W, H)
    cases = [(sans, "", "Sans photo"), (rond, "1", "Photo au milieu"), (coeur, "2", "Photo en cœur"), (haut, "3", "Photo en haut")]
    lieux = [(120 + i % 2 * 960, 330 + i // 2 * 1340) for i in range(4)]
    for (f, _, _), (x, y) in zip(cases, lieux):
        cadre(c, f, x, y, larg)
    im = vers_pil(surf).convert("RGBA")
    charte.dessiner_titre(im, W / 2, 110, ["Avec *votre photo*"], 124, W - 200, centre=True)
    d = ImageDraw.Draw(im)
    for (_, n, nom), (x, y) in zip(cases, lieux):
        cx, yt = x + larg / 2, y + larg * 420 / 297 + 92
        f = charte.police("titre", 62)
        l = d.textlength(nom, font=f)
        g = 100 if n else 0
        if n:
            charte.pastille_numero(im, cx - (l + g) / 2 + 38, yt, 38, n)
        ImageDraw.Draw(im).text((cx - (l + g) / 2 + g, yt), nom, font=f, fill=charte.BRUN if n else charte.GRIS, anchor="lm")
    ImageDraw.Draw(im).text((W / 2, H - 92), "Photo d’exemple dessinée. Affiche vendue sans cadre.", font=charte.police("texte", 46), fill=charte.GRIS, anchor="mm")
    return im.convert("RGB"), sortie


if __name__ == "__main__":
    modes = {"legende": (legende, 2), "photo": (photo, 5), "fichier": (fichier, 2), "seule": (seule, 2), "trio": (trio, 4), "tailles": (tailles, 2), "detail": (detail, 4)}
    if len(sys.argv) < 2 or sys.argv[1] not in modes or len(sys.argv) - 2 != modes[sys.argv[1]][1]:
        raise SystemExit(__doc__)
    image, chemin = modes[sys.argv[1]][0](*sys.argv[2:])
    image.save(chemin, quality=90)
    print("✅", chemin, image.size)
