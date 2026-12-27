"""Page d'accueil avec le film des étoiles : transforme templates/index.json du thème.

Usage :
    python3 scripts/accueil_film.py <index.json du thème> <sortie.json>

- Téléphone : le film vertical remplit le premier écran, titre et bouton en bas sur un dégradé.
- Ordinateur : texte à gauche sur un fond brun étoilé, film carré à droite.
- Délais de livraison : ceux de la carte du ciel (5 à 10 jours ouvrés) sont ajoutés aux deux endroits de l'accueil
  qui n'annonçaient que ceux des autres articles. Le reste de l'accueil ne change pas.

Fichiers attendus dans Contenu → Fichiers (envoyés avec scripts/fichier.py) :
    accueil-ciel-brun.jpg, accueil-etoiles-carre.mp4, accueil-etoiles-telephone.mp4
Le bouton mène à la carte du ciel : ne publier cette page qu'avec le produit activé.
"""
import json, re, sys

FOND = "#1d110b"                                    # visible avant le chargement du film
# Shopify refuse la propriété « content » dans le CSS d'une section : on reprend le dégradé du thème (.overlay).
# Dégradé en points et non en % : le texte a la même hauteur sur tous les téléphones, il reste lisible sur les petits.
CSS = [
    "@media (max-width:749px){.hero__media{object-position:bottom}"
    ".overlay{background:linear-gradient(to top,#180d07f0,#180d07cc 146px,#180d0780 202px,#180d0700 280px)}"
    "h1{font-size:28px;line-height:1.15}p{font-size:min(16px,4.1vw)}}",
    "@media (min-width:750px){.overlay{display:none}p{font-size:18px}"
    ".hero{min-height:min(100svh - var(--hero-height-offset),56vw)}"
    ".hero__content-wrapper{justify-content:center;padding-inline-end:52%}}",
]


DELAIS = {                                          # texte de chaque bloc (identifiant → nouveau texte)
    "reassurance_livraison_detail": "<p>Carte du ciel : chez vous en 5 à 10 jours ouvrés. Autres articles : expédition sous 1 à 3 jours "
        "ouvrés, puis livraison en 7 à 15 jours ouvrés. En France métropolitaine, avec un numéro de suivi envoyé par e-mail.</p>",
    "faq_q_1_texte": "<p>Une carte du ciel est dessinée puis imprimée pour vous : comptez 5 à 10 jours ouvrés. Les autres articles sont "
        "préparés sous 1 à 3 jours ouvrés, puis livrés en 7 à 15 jours ouvrés en moyenne. Ces délais valent pour la France métropolitaine. "
        "Dès l'expédition, vous recevez un e-mail avec votre numéro de suivi.</p>",
}


def remplacer_textes(blocs, textes):
    """Remplace le texte des blocs nommés, à tous les niveaux ; renvoie les identifiants trouvés."""
    faits = []
    for cle, b in blocs.items():
        if cle in textes:
            b["settings"]["text"] = textes[cle]
            faits.append(cle)
        faits += remplacer_textes(b.get("blocks", {}), textes)
    return faits


def lire(chemin):
    s = open(chemin, encoding="utf-8").read()
    m = re.match(r"\s*/\*.*?\*/", s, re.S)
    return (m.group(0) if m else ""), json.loads(s[m.end():] if m else s)


def transformer(d):
    cle = next(k for k in d["order"] if d["sections"][k]["type"] == "hero")
    h = d["sections"][cle]
    clair = "{{ settings.color_palette.background }}"
    textes = [b for b in h["block_order"] if h["blocks"][b]["type"] == "text"]
    bouton = next(b for b in h["block_order"] if h["blocks"][b]["type"] == "button")
    for b, t in zip(textes, ("<h1>Le vrai ciel de votre plus beau soir</h1>", "<p>Affiche personnalisée dès 24,90 €, sans cadre</p>")):
        h["blocks"][b]["settings"].update({"text": t, "text_color": clair})
    h["blocks"][bouton]["settings"].update({"label": "Créer mon affiche", "link": "shopify://products/carte-du-ciel-personnalisee"})
    h["settings"].update({
        "media_type_1": "image", "image_1": "shopify://shop_images/accueil-ciel-brun.jpg",
        "media_type_2": "video", "video_2": "shopify://files/videos/accueil-etoiles-carre.mp4",
        "custom_mobile_media": True, "stack_media_on_mobile": False,
        "media_type_1_mobile": "video", "video_1_mobile": "shopify://files/videos/accueil-etoiles-telephone.mp4",
        "media_type_2_mobile": "image",
        "horizontal_alignment_flex_direction_column": "flex-start", "vertical_alignment_flex_direction_column": "flex-end",
        "gap": 16, "section_height": "full-screen", "background_color": FOND,
        "toggle_overlay": True, "overlay_style": "gradient", "overlay_color": "#180d07eb", "gradient_direction": "to top",
        "padding-block-start": 24, "padding-block-end": 24,
    })
    h["custom_css"] = CSS
    assert sum(map(len, CSS)) <= 500, f"CSS de section trop long : {sum(map(len, CSS))}"
    faits = [c for x in d["sections"].values() for c in remplacer_textes(x.get("blocks", {}), DELAIS)]
    assert sorted(faits) == sorted(DELAIS), f"textes de livraison introuvables : {set(DELAIS) - set(faits)}"
    return d


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    entete, d = lire(sys.argv[1])
    with open(sys.argv[2], "w", encoding="utf-8") as f:
        f.write(entete + json.dumps(transformer(d), ensure_ascii=False, indent=2) + "\n")
    print("écrit :", sys.argv[2])
