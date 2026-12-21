"""Charte graphique Trouvaille et petits outils de dessin (Pillow uniquement).

Utilisé par les scripts vidéo (copie de celle du skill trouvaille-produit). Aucune dépendance en dehors de Pillow : marche aussi bien
dans une session Claude Code que dans l'exécution de code de claude.ai.
"""
from __future__ import annotations

import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

DOSSIER_POLICES = Path(__file__).resolve().parent.parent / "assets" / "polices"

# Couleurs de la marque (depuis le 21/12/2026 : brun, crème et bleu bébé)
# Une seule couleur vive, le bleu bébé : mot clé, prix, bouton. Il est trop clair pour du texte
# sur fond clair (1,6:1 sur le crème) : là, il sert de surligneur derrière un texte brun.
# Sur fond brun, il peut être du texte (≈ 8:1). Jamais de texte blanc sur le bleu (1,7:1).
BRUN = (59, 36, 24)         # #3B2418 : texte principal, fonds sombres, logo
CREME = (246, 238, 227)     # #F6EEE3 : fond clair
SABLE = (234, 221, 203)     # #EADDCB : fonds de blocs et de photos
BLEU = (156, 196, 232)      # #9CC4E8 : accent
BLANC = (255, 255, 255)     # cartes posées sur le crème
GRIS = (107, 79, 58)        # #6B4F3A : texte secondaire (brun clair)
BORDURE = (227, 213, 195)   # #E3D5C3 : traits fins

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
    "logo": ["Poppins-Bold.ttf",                       # police du vrai logo
             "InterDisplay-ExtraBold.otf",
             "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"],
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


def est_clair(couleur) -> bool:
    """Vrai pour un fond clair (crème, sable, blanc, bleu bébé) : on y écrit en brun."""
    r, g, b = couleur[:3]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b > 140


def texte_sur(fond_couleur):
    """Couleur de texte lisible sur ce fond : brun sur clair, crème sur foncé."""
    return BRUN if est_clair(fond_couleur) else CREME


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
        (x0, y0 + decalage, x1, y1 + decalage), int(rayon), fill=(*BRUN, opacite))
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


def coche(fond: Image.Image, cx, cy, r, couleur=BLEU, trait=BRUN, finesse=4):
    """Pastille ronde avec une coche (dessinée, pas besoin de police)."""
    d = int(2 * r * finesse)
    grand = Image.new("RGBA", (d, d), (0, 0, 0, 0))
    g = ImageDraw.Draw(grand)
    g.ellipse((0, 0, d - 1, d - 1), fill=(*couleur, 255))
    pts = [(0.28 * d, 0.52 * d), (0.44 * d, 0.68 * d), (0.73 * d, 0.36 * d)]
    g.line(pts, fill=(*trait, 255), width=int(0.11 * d), joint="curve")
    petit = grand.resize((int(2 * r), int(2 * r)), Image.LANCZOS)
    fond.alpha_composite(petit, (int(cx - r), int(cy - r)))


def pastille_numero(fond: Image.Image, cx, cy, r, texte, couleur=BRUN, couleur_texte=CREME):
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
    (s'il y en a plusieurs) passe en accent."""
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


def dessiner_titre(fond, x, y, lignes, taille, largeur_max, couleur=BRUN, accent=BLEU,
                   centre=False, interligne=1.08, ombre_texte=False, surligne=None):
    """Dessine un titre multi-lignes avec mots en accent. Renvoie le y du bas.
    Texte foncé (fond clair) : les mots en accent sont surlignés en bleu bébé, texte brun
    (texte_sur(accent) : toujours lisible, même sur une photo avec surligne=True).
    Texte clair (fond foncé) : les mots en accent sont écrits en bleu bébé.
    surligne=True/False force l'un ou l'autre."""
    if surligne is None:
        surligne = not est_clair(couleur)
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
    if surligne:
        _, haut_h, _, bas_h = f.getbbox("H", anchor="la")
        for lx, ly, texte, acc in positions:
            if acc and texte.strip():
                g = len(texte) - len(texte.lstrip())          # pas de surlignage sous les espaces
                x0 = lx + d.textlength(texte[:g], font=f) - 0.11 * f.size
                x1 = lx + d.textlength(texte.rstrip(), font=f) + 0.11 * f.size
                carte(fond, (x0, ly + haut_h - 0.16 * f.size, x1, ly + bas_h + 0.17 * f.size),
                      0.2 * f.size, accent)
    for lx, ly, texte, acc in positions:
        if acc:
            remplissage = texte_sur(accent) if surligne else accent
        else:
            remplissage = couleur
        d.text((lx, ly), texte, font=f, fill=remplissage, anchor="la")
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


def pilule(fond, x, y, texte, f, fond_couleur=None, couleur=BRUN, contour=None, epaisseur=3, pad=(28, 14)):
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


def logo(fond, x_droite, y_base, taille=34, couleur=BRUN, nom="Trouvaille"):
    """« Trouvaille. » (police du logo), aligné à droite sur la ligne de base y_base.
    Sur fond clair, tout en brun ; sur fond foncé (couleur claire), le point est bleu bébé."""
    d = ImageDraw.Draw(fond)
    f = police("logo", taille)
    w, wp = d.textlength(nom, font=f), d.textlength(".", font=f)
    x = x_droite - w - wp
    d.text((x, y_base), nom, font=f, fill=couleur, anchor="ls")
    d.text((x + w, y_base), ".", font=f, fill=couleur if not est_clair(couleur) else BLEU, anchor="ls")
