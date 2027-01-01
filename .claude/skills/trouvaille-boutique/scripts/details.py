"""Les petits détails qui aident à commander (repérés dans un TikTok le 01/01/2027), à poser sur une COPIE du thème.

Usage :
    python3 scripts/details.py <dossier du thème>

- copie les fichiers de boutique/details-boutique/ : barre qui suit le client, vraies dates de livraison, vidéo qui se lance
  toute seule, ligne « livraison offerte » ;
- le panier s'ouvre tout seul après un ajout ;
- écrit « livraison offerte » en haut du panier (une ligne dans snippets/cart-drawer.liquid, à remettre après une mise à jour d'Horizon) ;
- sous le total : « Livraison suivie offerte. TVA non applicable. » (Horizon écrivait « Droits de douane et taxes inclus. L'expédition
  est calculée lors du paiement. ») ;
- retire le champ « Réduction » du panier tant qu'aucun code n'existe : un champ vide envoie le client chercher un code ailleurs.
  À remettre (show_add_discount_code) le jour où un code est créé. Le client peut toujours en taper un à l'étape du paiement.

À lancer après optimiser.py, accueil_film.py et textes_ouverture.py. Peut être relancé sans risque.
Les pages des produits (boutique/produits/*/product.*.json) contiennent déjà la barre et les dates.
"""
import os, shutil, sys

from sjson import ecrire, lire

ICI = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.normpath(os.path.join(ICI, "../../../../boutique/details-boutique"))
REPERE = "title_append: cart_badge_html\n            %}\n"
APPEL = "            {% render 'livraison-offerte' %}\n"
PHRASE = "Livraison suivie offerte. TVA non applicable."
LIEN = '<a href="{{ link }}">Livraison suivie offerte</a>. TVA non applicable.'
# Les deux dernières clés servent quand le champ « Réduction » est affiché : Horizon prend alors les phrases « douane », même sans douane.
TEXTES = {
    "taxes_included_shipping_at_checkout_with_policy_html": LIEN,
    "taxes_included_shipping_at_checkout_without_policy": PHRASE,
    "duties_and_taxes_included_shipping_at_checkout_with_policy_without_discounts_html": LIEN,
    "duties_and_taxes_included_shipping_at_checkout_without_policy_without_discounts": PHRASE,
}


def main(theme):
    for dossier in ("assets", "blocks", "snippets"):
        for f in sorted(os.listdir(os.path.join(SOURCE, dossier))):
            shutil.copy(os.path.join(SOURCE, dossier, f), os.path.join(theme, dossier, f))

    chemin = os.path.join(theme, "snippets/cart-drawer.liquid")
    t = open(chemin, encoding="utf-8").read()
    if APPEL not in t:
        assert t.count(REPERE) == 1, "L'en-tête du panier a changé dans le thème : placer la ligne à la main."
        open(chemin, "w", encoding="utf-8").write(t.replace(REPERE, REPERE + APPEL))

    chemin = os.path.join(theme, "config/settings_data.json")
    entete, d = lire(chemin)
    d["current"].update({"auto_open_cart_drawer": True, "show_add_discount_code": False})
    ecrire(chemin, entete, d)

    chemin = os.path.join(theme, "locales/fr.json")
    entete, d = lire(chemin)
    for cle, texte in TEXTES.items():
        assert cle in d["content"], cle
        d["content"][cle] = texte
    ecrire(chemin, entete, d)
    print("Détails posés dans", theme)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
