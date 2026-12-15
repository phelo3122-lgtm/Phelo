"""Charte graphique Trouvaille et petits outils de dessin (Pillow uniquement).

Utilisé par les scripts vidéo (copie de celle du skill trouvaille-produit). Aucune dépendance en dehors de Pillow : marche aussi bien
dans une session Claude Code que dans l'exécution de code de claude.ai.
"""
from __future__ import annotations

import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

DOSSIER_POLICES = Path(__file__).resolve().parent.parent / "assets" / "polices"

# Couleurs de la marque
MARINE = (26, 26, 46)       # #1A1A2E : texte principal, fonds sombres
ORANGE = (255, 90, 54)      # #FF5A36 : accent (mot clé, prix, bouton)
CREME = (251, 246, 241)     # #FBF6F1 : fond clair
BLANC = (255, 255, 255)
GRIS = (85, 85, 106)        # texte secondaire

_POLICES = {
    # rôle -> fichiers essayés dans l'ordre (dossier de la skill, puis système)
    "titre": ["InterDisplay-ExtraBold.otf",
              "/usr/share/fonts/opentype/inter/InterDisplay-ExtraBold.otf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"],
    "gras": ["Inter-SemiBold.otf",
             "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf",
             "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"],
    "texte": ["Inter-Regular.otf",
              "/usr/share/fonts/opentype/inter/Inter-Regular.otf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"],
}
_cache: dict = {}


def police(role: str, taille: float) -> ImageFont.FreeTypeFont:
    cle = (role, max(8, int(taille)))
    if cle not in _cache:
        for nom in _POLICES[role]:
            chemin = Path(nom) if nom.startswith("/") else DOSSIER_POLICES / nom
            if chemin.exists():
                _cache[cle] = ImageFont.truetype(str(chemin), cle[1])
                break
        else:
            _cache[cle] = ImageFont.load_default(size=cle[1])
    return _cache[cle]


# Les polices n'ont pas d'emoji : on les retire des textes dessinés (ils restent
# utilisables dans les légendes TikTok et les descriptions Shopify).
_EMOJI = re.compile("[\U0001F000-\U0001FAFF☀-➿⌀-⏿⬀-⯿️‍]")


def sans_emoji(texte: str) -> str:
    return re.sub(r"\s{2,}", " ", _EMOJI.sub("", texte)).strip()


# --------------------------------------------------------------------------- images

def ouvrir(chemin) -> Image.Image:
    im = Image.open(chemin)
    im = ImageOps.exif_transpose(im)
    return im.convert("RGB")


def couvrir(im: Image.Image, largeur: int, hauteur: int, centre=(0.5, 0.5)) -> Image.Image:
    """Remplit exactement largeur x hauteur en recadrant (comme « cover » en CSS).
    centre = point à garder visible, de (0,0) en haut à gauche à (1,1) en bas à droite."""
    r = max(largeur / im.width, hauteur / im.height)
    nl, nh = max(largeur, round(im.width * r)), max(hauteur, round(im.height * r))
    im = im.resize((nl, nh), Image.LANCZOS)
    x = round((nl - largeur) * centre[0])
    y = round((nh - hauteur) * centre[1])
    return im.crop((x, y, x + largeur, y + hauteur))


def masque_arrondi(taille, rayon, coins=(True, True, True, True), finesse=3) -> Image.Image:
    """Masque à coins arrondis lissés (dessiné en grand puis réduit)."""
    l, h = int(taille[0]), int(taille[1])
    grand = Image.new("L", (l * finesse, h * finesse), 0)
    ImageDraw.Draw(grand).rounded_rectangle(
        (0, 0, l * finesse - 1, h * finesse - 1), int(rayon * finesse), fill=255, corners=coins)
    return grand.resize((l, h), Image.LANCZOS)


def ombre(fond: Image.Image, boite, rayon, flou=22, decalage=10, opacite=34):
    """Ombre douce sous une carte. fond doit être en RGBA."""
    x0, y0, x1, y1 = [int(v) for v in boite]
    calque = Image.new("RGBA", fond.size, (0, 0, 0, 0))
    ImageDraw.Draw(calque).rounded_rectangle(
        (x0, y0 + decalage, x1, y1 + decalage), int(rayon), fill=(*MARINE, opacite))
    fond.alpha_composite(calque.filter(ImageFilter.GaussianBlur(flou)))


def carte(fond: Image.Image, boite, rayon, couleur, avec_ombre=False, coins=(True,) * 4, opacite=255):
    """Rectangle arrondi lissé (plein) collé sur fond (RGBA)."""
    x0, y0, x1, y1 = [int(round(v)) for v in boite]
    if avec_ombre:
        ombre(fond, (x0, y0, x1, y1), rayon)
    masque = masque_arrondi((x1 - x0, y1 - y0), rayon, coins)
    if opacite < 255:
        masque = masque.point(lambda v: v * opacite // 255)
    fond.paste(Image.new("RGBA", masque.size, (*couleur, 255)), (x0, y0), masque)


def coller_arrondi(fond: Image.Image, im: Image.Image, x, y, rayon, coins=(True,) * 4):
    fond.paste(im.convert("RGBA"), (int(x), int(y)), masque_arrondi(im.size, rayon, coins))


def contour_arrondi(fond: Image.Image, boite, rayon, couleur, epaisseur, finesse=3):
    x0, y0, x1, y1 = [int(round(v)) for v in boite]
    l, h = x1 - x0, y1 - y0
    grand = Image.new("L", (l * finesse, h * finesse), 0)
    ImageDraw.Draw(grand).rounded_rectangle(
        (0, 0, l * finesse - 1, h * finesse - 1), int(rayon * finesse), outline=255,
        width=max(1, int(epaisseur * finesse)))
    fond.paste(Image.new("RGBA", (l, h), (*couleur, 255)), (x0, y0), grand.resize((l, h), Image.LANCZOS))


def coche(fond: Image.Image, cx, cy, r, couleur=ORANGE, trait=BLANC, finesse=4):
    """Pastille ronde avec une coche (dessinée, pas besoin de police)."""
    d = int(2 * r * finesse)
    grand = Image.new("RGBA", (d, d), (0, 0, 0, 0))
    g = ImageDraw.Draw(grand)
    g.ellipse((0, 0, d - 1, d - 1), fill=(*couleur, 255))
    pts = [(0.28 * d, 0.52 * d), (0.44 * d, 0.68 * d), (0.73 * d, 0.36 * d)]
    g.line(pts, fill=(*trait, 255), width=int(0.11 * d), joint="curve")
    petit = grand.resize((int(2 * r), int(2 * r)), Image.LANCZOS)
    fond.alpha_composite(petit, (int(cx - r), int(cy - r)))


def pastille_numero(fond: Image.Image, cx, cy, r, texte, couleur=MARINE, couleur_texte=BLANC):
    d = int(2 * r * 4)
    grand = Image.new("RGBA", (d, d), (0, 0, 0, 0))
    ImageDraw.Draw(grand).ellipse((0, 0, d - 1, d - 1), fill=(*couleur, 255))
    fond.alpha_composite(grand.resize((int(2 * r), int(2 * r)), Image.LANCZOS), (int(cx - r), int(cy - r)))
    ImageDraw.Draw(fond).text((cx, cy), texte, font=police("titre", r), fill=couleur_texte, anchor="mm")


# --------------------------------------------------------------------------- textes

def segments(ligne: str, accent_par_defaut=False):
    """'Comment *ça marche ?*' -> [('Comment ', False), ('ça marche ?', True)]."""
    ligne = sans_emoji(ligne)
    if "*" not in ligne:
        return [(ligne, accent_par_defaut)]
    morceaux, accent = [], False
    for i, bout in enumerate(ligne.split("*")):
        if bout:
            morceaux.append((bout, accent))
        accent = not accent
    return morceaux


def lignes_titre(lignes):
    """Prépare des lignes de titre. Sans astérisque nulle part, la dernière ligne
    (s'il y en a plusieurs) passe en orange."""
    if isinstance(lignes, str):
        lignes = [lignes]
    marque = any("*" in l for l in lignes)
    return [segments(l, accent_par_defaut=(not marque and len(lignes) > 1 and i == len(lignes) - 1))
            for i, l in enumerate(lignes)]


def largeur_segments(d: ImageDraw.ImageDraw, segs, f) -> float:
    return sum(d.textlength(t, font=f) for t, _ in segs)


def taille_qui_tient(d, lignes_segs, role, taille, largeur_max, taille_min=18):
    """Plus grande police <= taille pour que toutes les lignes tiennent en largeur."""
    taille = int(taille)
    while taille > taille_min:
        f = police(role, taille)
        if all(largeur_segments(d, s, f) <= largeur_max for s in lignes_segs):
            return f
        taille -= 2
    return police(role, taille_min)


def dessiner_titre(fond, x, y, lignes, taille, largeur_max, couleur=MARINE, accent=ORANGE,
                   centre=False, interligne=1.08, ombre_texte=False):
    """Dessine un titre multi-lignes avec mots en accent. Renvoie le y du bas."""
    d = ImageDraw.Draw(fond)
    segs = lignes_titre(lignes)
    f = taille_qui_tient(d, segs, "titre", taille, largeur_max)
    h = int(f.size * interligne)
    positions, yy = [], y
    for s in segs:
        lx = x - largeur_segments(d, s, f) / 2 if centre else x
        for texte, acc in s:
            positions.append((lx, yy, texte, acc))
            lx += d.textlength(texte, font=f)
        yy += h
    if ombre_texte:  # ombre semi-transparente sur un calque à part, puis fusion
        calque = Image.new("RGBA", fond.size, (0, 0, 0, 0))
        dc = ImageDraw.Draw(calque)
        for lx, ly, texte, _ in positions:
            dc.text((lx + 3, ly + 4), texte, font=f, fill=(0, 0, 0, 150), anchor="la")
        fond.alpha_composite(calque.filter(ImageFilter.GaussianBlur(3)))
    for lx, ly, texte, acc in positions:
        d.text((lx, ly), texte, font=f, fill=accent if acc else couleur, anchor="la")
    return yy


def couper_lignes(d, texte, f, largeur_max):
    mots, lignes, cour = sans_emoji(texte).split(), [], ""
    for m in mots:
        essai = (cour + " " + m).strip()
        if not cour or d.textlength(essai, font=f) <= largeur_max:
            cour = essai
        else:
            lignes.append(cour)
            cour = m
    if cour:
        lignes.append(cour)
    return lignes


def mesurer_pilule(d, texte, f, pad=(28, 14)):
    return d.textlength(sans_emoji(texte), font=f) + 2 * pad[0], f.size + 2 * pad[1]


def pilule(fond, x, y, texte, f, fond_couleur=None, couleur=MARINE, contour=None, epaisseur=3, pad=(28, 14)):
    """Étiquette arrondie. Renvoie (largeur, hauteur)."""
    d = ImageDraw.Draw(fond)
    texte = sans_emoji(texte)
    w, h = mesurer_pilule(d, texte, f, pad)
    if fond_couleur:
        carte(fond, (x, y, x + w, y + h), h / 2, fond_couleur)
    if contour:
        contour_arrondi(fond, (x, y, x + w, y + h), h / 2, contour, epaisseur)
    d.text((x + w / 2, y + h / 2), texte, font=f, fill=couleur, anchor="mm")
    return w, h


def logo(fond, x_droite, y_base, taille=34, couleur=MARINE, nom="Trouvaille"):
    """« Trouvaille. » avec le point orange, aligné à droite sur la ligne de base y_base."""
    d = ImageDraw.Draw(fond)
    f = police("titre", taille)
    w, wp = d.textlength(nom, font=f), d.textlength(".", font=f)
    x = x_droite - w - wp
    d.text((x, y_base), nom, font=f, fill=couleur, anchor="ls")
    d.text((x + w, y_base), ".", font=f, fill=ORANGE, anchor="ls")
