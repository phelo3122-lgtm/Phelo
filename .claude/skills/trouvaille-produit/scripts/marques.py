#!/usr/bin/env python3
"""Repère les marques déposées et personnages sous licence dans un texte.

    python3 marques.py "Building blocks compatible Lego Technic Bugatti" "Coque iPhone 15"
    python3 marques.py --fichier description.txt

Un produit AliExpress qui cite une marque est presque toujours une copie : le vendre
expose à une saisie, une suppression de la boutique ou un procès pour contrefaçon.
Le mot ne doit apparaître ni dans le titre, ni dans la description, ni dans les
balises, ni dans les vidéos. Ce contrôle est une alerte, pas un avis juridique :
une absence d'alerte ne prouve pas qu'un produit est sans risque (logos, formes et
personnages reconnaissables comptent aussi).
"""
from __future__ import annotations

import argparse
import re
import sys
import unicodedata

MARQUES = [
    # High-tech
    "apple", "iphone", "airpods", "ipad", "macbook", "samsung", "galaxy buds", "sony", "playstation",
    "xbox", "nintendo", "switch oled", "dyson", "bose", "jbl", "beats", "gopro", "marshall",
    # Mode et luxe
    "nike", "adidas", "jordan", "yeezy", "puma", "new balance", "lacoste", "ralph lauren",
    "the north face", "moncler", "gucci", "louis vuitton", "chanel", "dior", "hermes", "prada",
    "balenciaga", "rolex", "cartier", "stanley", "ray-ban", "pandora", "swarovski", "ugg", "crocs",
    # Jouets, licences et personnages
    "lego", "lepin", "duplo", "ninjago", "playmobil", "barbie", "hot wheels", "disney", "marvel",
    "star wars", "harry potter", "pokemon", "pikachu", "minecraft", "hello kitty", "labubu",
    "pop mart", "chiikawa", "sonny angel", "zuru", "sanrio", "super mario", "zelda", "spider-man", "spiderman", "batman", "naruto",
    "dragon ball", "squishmallow", "jellycat", "funko", "nerf", "tamagotchi", "sylvanian",
    # Autres licences vues dans les exports AliExpress (« marval », « naruta » : fautes voulues)
    "joy con", "tiffany", "van cleef", "bulgari", "bvlgari", "versace", "burberry",
    "vivienne westwood", "chrome hearts", "kuromi", "cinnamoroll", "takara tomy", "beyblade",
    "bandai", "gundam", "kayou", "my little pony", "gabby dollhouse", "paw patrol", "peppa pig",
    "bluey", "bubu dudu", "snoopy", "minions", "roblox", "fortnite", "skibidi", "edgerunners",
    "genshin", "lightning mcqueen", "chick hicks", "miss fritter", "marval", "deadpool",
    "iron man", "avengers", "superman", "killer croc", "harried potter", "hogwarts", "gryffindor",
    "slytherin", "hermione", "malfoy", "lord of the rings", "olog hai", "hunger games",
    "vampire diaries", "breaking bad", "stranger things", "squid game", "game of thrones",
    "charizard", "eevee", "mewtwo", "naruta", "akatsuki", "kakashi", "saiyan", "luffy",
    "jujutsu kaisen", "demon slayer", "kimetsu", "sailor moon", "ghibli", "totoro", "hatsune miku",
    "evangelion",
    # Voitures (les maquettes « voiture de sport » copient souvent ces marques)
    "bugatti", "ferrari", "lamborghini", "porsche", "mercedes", "bmw", "audi", "tesla", "mclaren",
    "bentley", "rolls royce",
]


def sans_accents(texte: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", texte)
                   if unicodedata.category(c) != "Mn").lower()


_MOTIF = re.compile(
    r"\b(" + "|".join(re.escape(m).replace(r"\ ", r"[\s-]?").replace(r"\-", r"[\s-]?") for m in MARQUES) + r")s?\b")


def marques_trouvees(texte: str) -> list[str]:
    vues = []
    for m in _MOTIF.finditer(sans_accents(texte)):
        if m.group(1) not in vues:
            vues.append(m.group(1))
    return vues


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("textes", nargs="*")
    ap.add_argument("--fichier")
    a = ap.parse_args()
    textes = list(a.textes)
    if a.fichier:
        textes.append(open(a.fichier, encoding="utf-8").read())
    if not textes:
        textes = [sys.stdin.read()]
    alerte = False
    for t in textes:
        trouve = marques_trouvees(t)
        court = (t[:70] + "…") if len(t) > 70 else t
        if trouve:
            alerte = True
            print(f"⛔ {court!r} → marque(s) : {', '.join(trouve)}")
        else:
            print(f"✅ {court!r} → aucune marque connue")
    sys.exit(1 if alerte else 0)


if __name__ == "__main__":
    main()
