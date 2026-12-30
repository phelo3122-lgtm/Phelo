"""Réglages communs du film « la photo devient une aquarelle ».

Tout ce qui change d'un animal à l'autre est dans $FILM_AQUARELLE/film.json (exemple complet :
boutique/produits/portrait-animal/videos/ruby.json). Le mode d'emploi : references/film-aquarelle.md.
"""
import json
import os
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
DEPOT = ICI.parents[4]
PORTRAIT = DEPOT / "boutique/carte-du-ciel/portrait"
F = Path(os.environ.get("FILM_AQUARELLE", ".")).resolve()         # dossier de travail, hors du dépôt
R = json.loads((F / "film.json").read_text())
sys.path[:0] = [str(ICI), str(ICI.parent / "film3d"), str(ICI.parent / "cartes")]
for _d in ("couches", "niveaux", "decor"):
    (F / _d).mkdir(parents=True, exist_ok=True)
