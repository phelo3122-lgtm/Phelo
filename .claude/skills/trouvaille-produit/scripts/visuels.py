#!/usr/bin/env python3
"""Visuels de vente carrés aux couleurs de Trouvaille, à partir d'un fichier JSON.

    python3 visuels.py spec.json [--sortie DOSSIER]

Les chemins d'images du JSON sont relatifs au dossier du JSON. Exemple de spec :

{
  "marque": "Trouvaille",
  "taille": 1200,
  "visuels": [
    {"type": "accroche", "fichier": "5-cadeau.jpg", "photo": "1-roses-rouges.jpg",
     "titre": ["Le cadeau qui", "ne fane jamais."],
     "etiquettes": ["Saint-Valentin", "Anniversaire", "Fête des mères"]},
    {"type": "etapes", "fichier": "6-comment-ca-marche.jpg", "titre": ["Comment *ça marche ?*"],
     "etapes": [["Ouvre la boîte", "Les briques, le socle et la cloche."],
                ["Construis ta fleur", "Un moment relaxant, seul ou à deux."],
                ["Expose-la", "Sans eau, sans entretien."]]},
    {"type": "modeles", "fichier": "7-choisis-ton-modele.jpg", "titre": ["Choisis *ton modèle*"],
     "modeles": [{"photo": "1-roses-rouges.jpg", "nom": "Roses rouges", "prix": "19,99 €"}],
     "offre": {"titre": "Le trio : les 3 modèles", "sous_titre": "Un pour toi, deux à offrir.",
               "prix": "44,99 €"}},
    {"type": "liste", "fichier": "8-contenu.jpg", "photo": "1-roses-rouges.jpg",
     "titre": ["Ce que *tu reçois*"], "points": ["Toutes les briques", "Le socle et la cloche"]}
  ]
}

Titres : une liste de lignes. Les mots entre *astérisques* sont surlignés en bleu bébé ;
sans astérisque, la dernière ligne l'est. Option "centre": [x, y] (0 à 1) sur
une photo pour choisir la partie gardée au recadrage. Les emoji sont retirés des
images (la police n'en a pas).
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from charte import (BLANC, BLEU, BRUN, CREME, GRIS, SABLE, carte, coche, coller_arrondi,  # noqa: E402
                    couper_lignes, couvrir, dessiner_titre, logo, mesurer_pilule, ouvrir,
                    pastille_numero, pilule, police, sans_emoji, taille_qui_tient, segments)


class Contexte:
    def __init__(self, taille, base, marque):
        self.S = int(taille)
        self.k = self.S / 1200          # tout est dessiné sur une base 1200 px
        self.base = base
        self.marque = marque

    def px(self, v):
        return int(round(v * self.k))

    def photo(self, chemin):
        p = Path(chemin)
        if not p.is_absolute():
            p = self.base / p
        if not p.exists():
            raise SystemExit(f"Image introuvable : {p}")
        return ouvrir(p)


def nouveau(c: Contexte, couleur=CREME):
    return Image.new("RGBA", (c.S, c.S), (*couleur, 255))


def accroche(c: Contexte, v):
    """Grande photo en haut, titre + étiquettes (occasions, bénéfices) en bas."""
    im = nouveau(c)
    h_photo = c.px(760)
    im.paste(couvrir(c.photo(v["photo"]), c.S, h_photo, tuple(v.get("centre", (0.5, 0.5)))), (0, 0))
    haut = c.px(700)
    carte(im, (0, haut, c.S, c.S + c.px(60)), c.px(48), CREME, coins=(True, True, False, False))
    y = dessiner_titre(im, c.px(64), haut + c.px(52), v["titre"], c.px(76), c.S - c.px(128))
    etiquettes = v.get("etiquettes", [])
    if etiquettes:
        d = ImageDraw.Draw(im)
        f = police("gras", c.px(30))
        pad = (c.px(28), c.px(14))
        x, y = c.px(64), y + c.px(30)
        limite_x, limite_y = c.S - c.px(64), c.S - c.px(96)
        for i, t in enumerate(etiquettes):
            w, h = mesurer_pilule(d, t, f, pad)
            if x + w > limite_x and x > c.px(64):
                x, y = c.px(64), y + h + c.px(16)
            if y + h > limite_y:
                print(f"  ! étiquette « {t} » ignorée : plus de place", file=sys.stderr)
                break
            if i == 0:
                pilule(im, x, y, t, f, fond_couleur=BLEU, couleur=BRUN, pad=pad)
            else:
                pilule(im, x, y, t, f, couleur=BRUN, contour=BRUN, epaisseur=c.px(3), pad=pad)
            x += w + c.px(16)
    logo(im, c.S - c.px(56), c.S - c.px(40), c.px(34), nom=c.marque)
    return im


def etapes(c: Contexte, v):
    """« Comment ça marche ? » : 2 à 5 étapes numérotées dans des cartes blanches."""
    im = nouveau(c)
    y = dessiner_titre(im, c.px(70), c.px(80), v["titre"], c.px(76), c.S - c.px(140))
    liste = v["etapes"]
    n = len(liste)
    if not 1 <= n <= 5:
        raise SystemExit("etapes : il faut entre 1 et 5 étapes")
    haut, bas = y + c.px(50), c.S - c.px(110)
    gap = c.px(30)
    h = min(c.px(250), (bas - haut - gap * (n - 1)) / n)
    haut += (bas - haut - (h * n + gap * (n - 1))) / 2   # centre verticalement
    d = ImageDraw.Draw(im)
    for i, etape in enumerate(liste):
        titre, texte = (etape + [""])[:2] if isinstance(etape, list) else (etape, "")
        x0, y0, x1, y1 = c.px(70), haut + i * (h + gap), c.S - c.px(70), haut + i * (h + gap) + h
        carte(im, (x0, y0, x1, y1), c.px(36), BLANC, avec_ombre=True)
        r = min(c.px(48), h * 0.3)
        pastille_numero(im, x0 + c.px(40) + r, (y0 + y1) / 2, r, str(i + 1))
        tx = x0 + c.px(40) + 2 * r + c.px(36)
        larg = x1 - tx - c.px(40)
        f_t = taille_qui_tient(d, [segments(titre)], "gras", c.px(44), larg)
        f_p = police("texte", c.px(31))
        lignes = couper_lignes(d, texte, f_p, larg)[:3] if texte else []
        bloc = f_t.size * 1.15 + len(lignes) * f_p.size * 1.35
        ty = (y0 + y1) / 2 - bloc / 2
        d.text((tx, ty), sans_emoji(titre), font=f_t, fill=BRUN, anchor="la")
        ty += f_t.size * 1.25
        for l in lignes:
            d.text((tx, ty), l, font=f_p, fill=GRIS, anchor="la")
            ty += f_p.size * 1.35
    logo(im, c.S - c.px(56), c.S - c.px(40), c.px(34), nom=c.marque)
    return im


def modeles(c: Contexte, v):
    """Grille des variantes (photo + nom + prix) et, en option, un bandeau d'offre (lot)."""
    im = nouveau(c)
    y = dessiner_titre(im, c.px(56), c.px(70), v["titre"], c.px(76), c.S - c.px(112))
    liste = v["modeles"]
    n = len(liste)
    if not 1 <= n <= 6:
        raise SystemExit("modeles : il faut entre 1 et 6 modèles")
    cols = n if n <= 3 else (2 if n == 4 else 3)
    rangs = math.ceil(n / cols)
    offre = v.get("offre")
    haut = y + c.px(44)
    bas = c.S - (c.px(320) if offre else c.px(110))
    gap = c.px(24)
    lc = (c.S - 2 * c.px(56) - (cols - 1) * gap) / cols
    hc = min((bas - haut - (rangs - 1) * gap) / rangs, lc * 1.75)
    h_photo = hc - c.px(128)
    d = ImageDraw.Draw(im)
    for i, m in enumerate(liste):
        col, rang = i % cols, i // cols
        nb_rang = min(cols, n - rang * cols)                     # centre le dernier rang
        decal = (cols - nb_rang) * (lc + gap) / 2
        x0 = c.px(56) + decal + col * (lc + gap)
        y0 = haut + rang * (hc + gap)
        carte(im, (x0, y0, x0 + lc, y0 + hc), c.px(32), BLANC, avec_ombre=True)
        ph = couvrir(c.photo(m["photo"]), int(lc), int(h_photo), tuple(m.get("centre", (0.38, 0.45))))
        coller_arrondi(im, ph, x0, y0, c.px(32), coins=(True, True, False, False))
        f_n = taille_qui_tient(d, [segments(m["nom"])], "gras", c.px(31), lc - c.px(24))
        d.text((x0 + lc / 2, y0 + h_photo + c.px(42)), sans_emoji(m["nom"]), font=f_n, fill=BRUN, anchor="mm")
        if m.get("prix"):                     # prix en brun sur une pastille bleu bébé
            f_p = police("titre", c.px(29))
            wp, hp = mesurer_pilule(d, m["prix"], f_p, (c.px(18), c.px(8)))
            pilule(im, x0 + lc / 2 - wp / 2, y0 + h_photo + c.px(92) - hp / 2, m["prix"], f_p,
                   fond_couleur=BLEU, couleur=BRUN, pad=(c.px(18), c.px(8)))
    if offre:
        y0, y1 = c.S - c.px(290), c.S - c.px(100)
        carte(im, (c.px(56), y0, c.S - c.px(56), y1), c.px(32), BRUN)
        prix = offre.get("prix", "")
        f_prix = police("titre", c.px(52))
        lp = d.textlength(prix, font=f_prix) + c.px(68) if prix else 0
        larg = c.S - 2 * c.px(56) - c.px(96) - lp - c.px(24)
        f_t = taille_qui_tient(d, [segments(offre["titre"])], "gras", c.px(44), larg)
        cy = (y0 + y1) / 2
        sous = offre.get("sous_titre", "")
        d.text((c.px(104), cy - (c.px(22) if sous else 0)), sans_emoji(offre["titre"]), font=f_t,
               fill=CREME, anchor="lm")
        if sous:
            d.text((c.px(104), cy + c.px(30)), sans_emoji(sous), font=police("texte", c.px(29)),
                   fill=SABLE, anchor="lm")
        if prix:
            hp = c.px(100)
            x1 = c.S - c.px(104)
            carte(im, (x1 - lp, cy - hp / 2, x1, cy + hp / 2), c.px(24), BLEU)
            d.text((x1 - lp / 2, cy), prix, font=f_prix, fill=BRUN, anchor="mm")
    logo(im, c.S - c.px(56), c.S - c.px(40), c.px(34), nom=c.marque)
    return im


def liste(c: Contexte, v):
    """Photo en haut + liste à coches (contenu de la boîte, caractéristiques vérifiées)."""
    im = nouveau(c)
    h_photo = c.px(660)
    im.paste(couvrir(c.photo(v["photo"]), c.S, h_photo, tuple(v.get("centre", (0.5, 0.5)))), (0, 0))
    haut = c.px(610)
    carte(im, (0, haut, c.S, c.S + c.px(60)), c.px(48), CREME, coins=(True, True, False, False))
    y = dessiner_titre(im, c.px(64), haut + c.px(48), v["titre"], c.px(68), c.S - c.px(128))
    d = ImageDraw.Draw(im)
    points = v.get("points", [])
    f = police("gras", c.px(37))
    y += c.px(24)
    for p in points:
        lignes = couper_lignes(d, p, f, c.S - c.px(64) - c.px(140))
        if y + len(lignes) * f.size * 1.3 > c.S - c.px(80):
            print(f"  ! point « {p} » ignoré : plus de place", file=sys.stderr)
            break
        coche(im, c.px(64) + c.px(22), y + f.size * 0.62, c.px(22))
        for l in lignes:
            d.text((c.px(64) + c.px(64), y), l, font=f, fill=BRUN, anchor="la")
            y += f.size * 1.3
        y += c.px(22)
    logo(im, c.S - c.px(56), c.S - c.px(40), c.px(34), nom=c.marque)
    return im


TYPES = {"accroche": accroche, "etapes": etapes, "modeles": modeles, "liste": liste}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec", help="fichier JSON décrivant les visuels")
    ap.add_argument("--sortie", help="dossier de sortie (par défaut : celui du JSON)")
    a = ap.parse_args()
    spec_path = Path(a.spec).resolve()
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    base = spec_path.parent
    sortie = Path(a.sortie).resolve() if a.sortie else base
    sortie.mkdir(parents=True, exist_ok=True)
    c = Contexte(spec.get("taille", 1200), base, spec.get("marque", "Trouvaille"))
    for i, v in enumerate(spec["visuels"], 1):
        t = v.get("type")
        if t not in TYPES:
            raise SystemExit(f"Type inconnu « {t} ». Types possibles : {', '.join(TYPES)}")
        im = TYPES[t](c, v).convert("RGB")
        nom = v.get("fichier") or f"visuel-{i}-{t}.jpg"
        chemin = sortie / nom
        im.save(chemin, quality=90, optimize=True)
        print(f"✅ {chemin}  ({c.S}x{c.S})")


if __name__ == "__main__":
    main()
