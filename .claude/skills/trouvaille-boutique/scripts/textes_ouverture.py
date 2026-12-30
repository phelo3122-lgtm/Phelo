"""Textes de la boutique quand TOUT ce qui est en vente est personnalisé (ouverture : carte du ciel et portrait d'animal).

Usage :
    python3 scripts/textes_ouverture.py <dossier du thème>        # modifie templates/index.json et sections/header-group.json

Pourquoi : une affiche personnalisée ne se retourne pas pour un simple changement d'avis (art. L221-28). Écrire « 14 jours
pour changer d'avis » sur l'accueil alors qu'aucun article en vente n'y a droit serait trompeur. On met à la place ce qui
est vrai et qui rassure : le client voit le résultat avant l'impression.

À DÉFAIRE avant d'activer un article non personnalisé (mug, fleur, lampe) : remettre les textes de `optimiser.py` et
`accueil_film.py` sur la rétractation et les délais, et ajouter le bouton « renoncer au contrat ici ».
"""
import json, os, re, sys

FICHIER = "--fichier" in sys.argv                   # le format « Fichier à imprimer » est en vente (de côté depuis le 30/12/2026)
TEXTES = {                                          # bloc → texte
    "annonce_retours": "Vous voyez votre affiche avant l'impression ✨",
    "hero_sous_titre": "<p>Affiche sans cadre dès 24,90 €, ou fichier à imprimer dès 12,90 €</p>" if FICHIER else
        "<p>Affiche personnalisée dès 24,90 €, sans cadre</p>",
    "reassurance_livraison_detail": "<p>Nos affiches sont imprimées en France et livrées en 5 à 10 jours ouvrés en France métropolitaine, "
        "avec un numéro de suivi. Pour un portrait, ce délai commence à votre accord."
        + (" Un fichier à imprimer arrive par e-mail." if FICHIER else "") + "</p>",
    "reassurance_retours_titre": "<h3>Vous voyez le résultat avant</h3>",
    "reassurance_retours_detail": "<p>Votre carte du ciel se dessine en direct sur la page. Votre portrait d'animal vous est envoyé par "
        "e-mail : rien n'est imprimé sans votre accord.</p>",
    "faq_q_1_texte": "<p>Une carte du ciel est dessinée puis imprimée pour vous : comptez 5 à 10 jours ouvrés. Un portrait d'animal vous "
        "est d'abord envoyé par e-mail, sous 2 jours ouvrés ; une fois votre accord donné, comptez 5 à 10 jours ouvrés. Ces délais valent "
        "pour la France métropolitaine. Dès l'expédition, vous recevez un e-mail avec votre numéro de suivi.</p>"
        + ("<p>Un fichier à imprimer arrive par e-mail : sous 48 h pour une carte du ciel, et sous 48 h après votre accord pour un "
           "portrait.</p>" if FICHIER else ""),
    "faq_q_3_texte": "<p>Nos affiches sont fabriquées avec vos informations"
        + (", et nos fichiers à imprimer sont préparés tout de suite, à votre demande : ils ne sont pas repris" if FICHIER else
           " : elles ne sont pas reprises")
        + " pour un simple changement d'avis (article L221-28 du Code de la consommation). C'est pour cela que vous voyez le résultat "
        "avant l'impression.</p><p>Votre affiche arrive abîmée, ou il y a une erreur de notre part ? Écrivez-nous avec une photo : on la "
        "remplace" + (", ou on vous renvoie un bon fichier" if FICHIER else "") + ", sans frais.</p>",
}
ICONES = {"reassurance_retours_icone": "eye"}
COLONNES = 2                                        # deux produits : deux grandes cartes au lieu de deux petites et du vide


def lire(chemin):
    s = open(chemin, encoding="utf-8").read()
    m = re.match(r"\s*/\*.*?\*/", s, re.S)
    return (m.group(0) + "\n" if m else ""), json.loads(s[m.end():] if m else s)


def parcourir(blocs, faits):
    for cle, b in blocs.items():
        if cle in TEXTES:
            b["settings"]["text"] = TEXTES[cle]
            faits.add(cle)
        if cle in ICONES:
            b["settings"]["icon"] = ICONES[cle]
            faits.add(cle)
        parcourir(b.get("blocks", {}), faits)


def main(dossier):
    faits, pages = set(), {}
    for f in ("templates/index.json", "sections/header-group.json"):
        chemin = os.path.join(dossier, f)
        entete, d = lire(chemin)
        for s in d["sections"].values():
            parcourir(s.get("blocks", {}), faits)
            if s["type"] == "product-list":
                s["settings"]["columns"] = COLONNES
        pages[chemin] = entete + json.dumps(d, ensure_ascii=False, indent=2) + "\n"
    manque = (set(TEXTES) | set(ICONES)) - faits
    if manque:                                      # rien n'est écrit si un bloc a changé de nom
        raise SystemExit(f"Blocs introuvables, rien n'a été modifié : {sorted(manque)}")
    for chemin, contenu in pages.items():
        open(chemin, "w", encoding="utf-8").write(contenu)
        print("écrit :", chemin)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
