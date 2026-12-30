"""Affiche de naissance : la vraie Lune du jour (phase, relief et lumière réels), le prénom, la date, l'heure, le poids et la taille.

Exemple :
    python3 affiche_naissance.py --prenom Jade --ville Lyon --date 2024-08-15 --heure 6:42 \
        --poids "3,280 kg" --taille "49 cm" --style brun --format A3 --sortie affiche.png

- L'heure est l'heure locale du lieu. Sans --heure, le calcul se fait à midi et l'heure n'est pas écrite :
  d'une heure à l'autre, la Lune change à peine.
- --poids, --taille et --phrase sont facultatifs. Sortie : PNG à 300 points par pouce, A4, A3 ou A2.
- Le lieu se donne avec --ville, ou avec --fuseau (ex. Europe/Paris) et --lieu pour un village introuvable.

Dépendances : numpy, pillow, skia-python, ephem, geonamescache (seulement pour --ville).
"""
import argparse
import datetime as dt
import math
import re
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI.parent / "carte-du-ciel"))
from carte_du_ciel import FORMATS, MOIS, POLICES, SYMBOLES, heure_douteuse, trouver_ville  # noqa: E402
import lune  # noqa: E402

# Charte Trouvaille. `tons` : couleur de la Lune, de l'ombre à la pleine lumière.
STYLES = {
    "brun": dict(fond="#3B2418", texte="#F6EEE3", second="#CDB9A3", trait="#9CC4E8", petite=("#5E4434", "#F6EEE3"), contour=0,
                 repere="#9CC4E8", choisie=("#3B2418", "#FFF9EF"),
                 tons=((0, "#24140C"), (.16, "#3A2519"), (.40, "#8A6A50"), (.68, "#D3B898"), (1, "#FFF8EC"))),
    "creme": dict(fond="#F6EEE3", texte="#3B2418", second="#6B4F3A", trait="#3B2418", petite=("#3B2418", "#FFFCF6"), contour=.55,
                  repere="#9CC4E8", choisie=("#3B2418", "#FFFCF6"),
                  tons=((0, "#3B2418"), (.16, "#543828"), (.40, "#8E6D53"), (.68, "#C6A888"), (.90, "#E6D3BA"), (1.06, "#FFFBF4"))),
    "bleu": dict(fond="#9CC4E8", texte="#3B2418", second="#4A3022", trait="#3B2418", petite=("#7AA6CF", "#FFFBF3"), contour=0,
                 repere="#3B2418", choisie=("#7A5C48", "#FFFBF3"),
                 tons=((0, "#76A2CC"), (.16, "#8AB2D8"), (.40, "#B9BFC0"), (.68, "#E4D5C0"), (1, "#FFFBF3"))),
}


def rvb(h):
    return [int(h[i:i + 2], 16) for i in (1, 3, 5)]


def peindre(lumiere, sol, bord, tons, eclairee):
    """Tableau RGBA de la Lune : la partie dans l'ombre reste visible, la partie au soleil est bien claire."""
    g = lumiere * (.30 + .70 * sol)
    repere = np.percentile(g[bord > .5], 99.0) if (g > .02).any() else 1
    g = np.clip(g / max(repere, .12), 0, 1.06) ** .80
    # lumière cendrée, renforcée pour l'impression ; comme en vrai, plus le croissant est fin, plus elle se voit
    nuit = .015 + (.15 + .22 * (1 - eclairee / 100) ** 2) * sol
    g = nuit + (1 - nuit) * g
    x = [p for p, _ in tons]
    c = np.stack([np.interp(g, x, [rvb(h)[k] for _, h in tons]) for k in range(3)] + [bord * 255], -1)
    return c.round().astype(np.uint8)


def heure_texte(d):
    return f"{d.hour} h {d.minute:02d}"


def rendre(quand, prenom, lieu="", poids="", taille="", phrase="La Lune de ta naissance", style="brun", fmt="A3", dpi=300, avec_heure=True):
    """Renvoie une image Pillow. `quand` : datetime avec fuseau horaire."""
    import skia as sk
    from PIL import Image
    s = STYLES[style]
    prenom, phrase, lieu, poids, taille = (x.strip().replace("'", "’") for x in (prenom, phrase, lieu, poids, taille))
    larg_mm, haut_mm = FORMATS[fmt]
    mm = dpi / 25.4 * larg_mm / 297.0                # le dessin est pensé pour un A3 (297 mm de large)
    W, H = round(larg_mm * dpi / 25.4), round(haut_mm * dpi / 25.4)
    e = lune.etat(quand)

    def coul(h, a=1.):
        return sk.ColorSetARGB(round(a * 255), *rvb(h))

    surf = sk.Surface(W, H)
    c = surf.getCanvas()
    c.clear(coul(s["fond"]))
    cx, cy, R, RC = W / 2, 141 * mm, 84 * mm, 104.5 * mm

    if style == "brun":                              # léger halo autour de la Lune
        c.drawCircle(cx, cy, R * 1.75, sk.Paint(AntiAlias=True, Shader=sk.GradientShader.MakeRadial(
            (cx, cy), R * 1.75, [coul("#7A5438", .50), coul("#7A5438", .18), coul("#7A5438", 0)], [R / (R * 1.75) * .9, .74, 1])))

    # la Lune
    cote = round(2 * R)
    rgba = peindre(*lune.rendre_lune(e, cote), s["tons"], e["eclairee"])
    img = sk.Image.fromarray(np.ascontiguousarray(rgba), colorType=sk.ColorType.kRGBA_8888_ColorType)
    c.drawImageRect(img, sk.Rect.MakeXYWH(cx - R, cy - R, 2 * R, 2 * R), sk.SamplingOptions(sk.FilterMode.kLinear))

    if s["contour"]:                                 # papier clair : un trait fin termine le bord au soleil
        c.drawCircle(cx, cy, R, sk.Paint(AntiAlias=True, Color=coul("#6B4F3A", s["contour"]), Style=sk.Paint.kStroke_Style, StrokeWidth=.28 * mm))

    # couronne : le cycle complet en 30 petites lunes, celle de la naissance sur un rond de couleur
    r = 4.35 * mm
    choisie = round(e["cycle"] / 12) % 30
    for i in range(30):
        a = math.radians(i * 12)
        x, y = cx + RC * math.sin(a), cy - RC * math.cos(a)
        sombre, claire = s["choisie" if i == choisie else "petite"]
        if i == choisie:
            c.drawCircle(x, y, r + 2.6 * mm, sk.Paint(AntiAlias=True, Color=coul(s["repere"])))
        c.drawCircle(x, y, r, sk.Paint(AntiAlias=True, Color=coul(sombre)))
        k, sens = math.cos(a), 1 if i <= 15 else -1  # part éclairée ; croissante : lumière à droite
        b = abs(k) * r
        ch = sk.Path()
        ch.moveTo(x, y - r)
        ch.arcTo(sk.Rect.MakeLTRB(x - r, y - r, x + r, y + r), -90, 180 * sens, False)
        if b > .02 * r:
            ch.arcTo(sk.Rect.MakeLTRB(x - b, y - r, x + b, y + r), 90, (-180 if k > 0 else 180) * sens, False)
        ch.close()
        if i:
            c.drawPath(ch, sk.Paint(AntiAlias=True, Color=coul(claire)))
        if s["contour"]:
            c.drawCircle(x, y, r, sk.Paint(AntiAlias=True, Color=coul(s["texte"]), Style=sk.Paint.kStroke_Style, StrokeWidth=.28 * mm))

    inter = sk.Typeface.MakeFromFile(str(POLICES / "Inter-Medium.otf"))
    serif = sk.Typeface.MakeFromFile(str(POLICES / "InstrumentSerif-Italic.ttf"))

    def police(corps, face):
        f = sk.Font(face, corps * mm)
        f.setSubpixel(True)
        return f

    def ecrire(t, y, corps, face, couleur, x=None, largeur_max=None):
        # un cœur dans le prénom est pris dans Inter ; une lettre qu'aucune police n'a arrête tout (sinon : carré vide imprimé)
        parts = [(q, inter if q in SYMBOLES else face) for q in re.split(f"([{SYMBOLES}])", t) if q]
        absents = [x for q, f in parts for x in q if f.unicharToGlyph(ord(x)) == 0]
        if absents:
            raise SystemExit(f"Impossible d'imprimer {' '.join(absents)} dans « {t} » : demander un autre texte au client.")

        def fontes():
            return [(q, police(corps * (.62 if f is inter and face is serif else 1), f)) for q, f in parts]
        while largeur_max and sum(f.measureText(q) for q, f in fontes()) > largeur_max * mm:
            corps *= .98
        px = (cx if x is None else x) - sum(f.measureText(q) for q, f in fontes()) / 2
        for q, f in fontes():
            c.drawString(q, px, y * mm, f, sk.Paint(AntiAlias=True, Color=coul(couleur)))
            px += f.measureText(q)

    ecrire(prenom, 301, 46, serif, s["texte"], largeur_max=235)
    if phrase:
        ecrire(phrase, 325, 8.2, inter, s["texte"], largeur_max=225)

    # date, heure, poids, taille : une colonne pour chaque information donnée
    jour = f"{'1er' if quand.day == 1 else quand.day} {MOIS[quand.month - 1]} {quand.year}"
    cases = [("date", jour)] + ([("heure", heure_texte(quand))] if avec_heure else [])
    cases += [(n, v) for n, v in (("poids", poids), ("taille", taille)) if v]
    corps, marge = 7.6, 9.0
    while True:
        f = police(corps, inter)
        larg = [max(f.measureText(v) / mm, 15) for _, v in cases]
        total = sum(larg) + 2 * marge * (len(cases) - 1)
        if total <= 240 or corps < 4:
            break
        corps *= .97
    x = 148.5 - total / 2
    trait = sk.Paint(AntiAlias=True, Color=coul(s["trait"]), StrokeWidth=.45 * mm)
    for i, ((n, v), l) in enumerate(zip(cases, larg)):
        ecrire(v, 354, corps, inter, s["texte"], x=(x + l / 2) * mm)
        ecrire(n, 363, 4.7, inter, s["second"], x=(x + l / 2) * mm)
        x += l + marge
        if i < len(cases) - 1:
            c.drawLine(x * mm, 347 * mm, x * mm, 364 * mm, trait)
        x += marge

    phase = lune.nom_phase(e["cycle"])
    pourcent = round(e["eclairee"])
    detail = phase[0].upper() + phase[1:] if phase.endswith("Lune") else f"Lune : {phase}" if phase.startswith(("premier", "dernier")) else f"Lune {phase}"
    if phase != "nouvelle Lune":
        detail += f", éclairée à {pourcent} %"
    ecrire(" · ".join(filter(None, (lieu, detail))), 385, 5.0, inter, s["second"], largeur_max=235)
    a = surf.makeImageSnapshot().toarray(colorType=sk.ColorType.kRGBA_8888_ColorType)
    return Image.fromarray(a[..., :3])


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--prenom", required=True)
    p.add_argument("--ville"); p.add_argument("--pays", default="FR", help="pays préféré si plusieurs villes ont le même nom")
    p.add_argument("--fuseau", help="ex. Europe/Paris"); p.add_argument("--lieu", help="texte du lieu écrit sur l'affiche")
    p.add_argument("--date", required=True, help="AAAA-MM-JJ"); p.add_argument("--heure", help="heure locale, HH:MM")
    p.add_argument("--poids", default=""); p.add_argument("--taille", default="")
    p.add_argument("--phrase", default="La Lune de ta naissance")
    p.add_argument("--style", choices=STYLES, default="brun"); p.add_argument("--format", choices=FORMATS, default="A3")
    p.add_argument("--dpi", type=int, default=300)
    p.add_argument("--sortie", required=True)
    a = p.parse_args()
    if a.ville:
        nom, _, _, fuseau, pays = trouver_ville(a.ville, a.pays)
    elif a.fuseau:
        nom, fuseau, pays = "", a.fuseau, ""
    else:
        raise SystemExit("Indique --ville, ou --fuseau (ex. Europe/Paris) et --lieu.")
    h, m = map(int, (a.heure or "12:00").split(":"))
    quand = dt.datetime.combine(dt.date.fromisoformat(a.date), dt.time(h, m), ZoneInfo(a.fuseau or fuseau))
    if a.heure and heure_douteuse(quand):
        print("⚠️ ", heure_douteuse(quand))
    im = rendre(quand, a.prenom, a.lieu or nom, a.poids, a.taille, a.phrase, a.style, a.format, a.dpi, bool(a.heure))
    im.save(a.sortie, dpi=(a.dpi, a.dpi))
    e = lune.etat(quand)
    print(f"✅ {a.sortie}  {im.width}x{im.height}  {a.lieu or nom}{f' ({pays})' if pays else ''}, "
          f"{quand:%d/%m/%Y} {heure_texte(quand) if a.heure else '(heure inconnue : midi)'}, {lune.nom_phase(e['cycle'])}, éclairée à {e['eclairee']:.1f} %")


if __name__ == "__main__":
    main()
