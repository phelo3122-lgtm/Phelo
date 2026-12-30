#!/usr/bin/env python3
"""Calcule un prix de vente rentable pour Trouvaille et détaille la marge.

    python3 prix.py --achat 6.59
    python3 prix.py --achat 6.59 --prix 19.99
    python3 prix.py --achat 6.59 --livraison 1.99 --prix 19.99 --lot 3 --livraison-lot 0 --prix-lot 44.99

Formule (même logique que le bot de recherche, avec les cotisations à part) :
    prix minimum = (achat + livraison + pub + frais fixes)
                   / (1 - frais de paiement % - cotisations % - marge visée %)
puis au moins --mult-min x le prix d'achat, arrondi au X,99 supérieur.

Valeurs par défaut (modifiables) :
  frais de paiement 3 % + 0,30 € (prudent : Shopify Payments/PayPal) ;
  cotisations URSSAF 12,4 % du prix de vente (micro-entreprise, vente de
  marchandises : 12,3 % + 0,1 % formation ; plus bas la 1re année avec l'ACRE,
  à vérifier sur autoentrepreneur.urssaf.fr) ;
  pub 6 € par vente (mettre 0 pour du contenu TikTok gratuit) ;
  marge nette visée 13 % (après tout) ; multiplicateur minimum 2,5.
"""
from __future__ import annotations

import argparse
import math


def eur(x: float) -> str:
    return f"{x:,.2f} €".replace(",", " ").replace(".", ",")


def nb(x: float) -> str:
    return f"{x:g}".replace(".", ",")


def arrondi_99(prix: float) -> float:
    """18,02 -> 18,99 ; 23,10 -> 23,99 ; au-dessus de 50 € : 57 -> 59,99."""
    if prix >= 50:
        return math.ceil((prix + 0.01) / 10) * 10 - 0.01
    return math.ceil(prix + 0.01) - 0.01


def prix_minimum(cout, a):
    denom = 1 - a.frais_pct / 100 - a.cotisations / 100 - a.marge / 100
    if denom <= 0.05:
        raise SystemExit("Pourcentages trop élevés : frais + cotisations + marge doivent rester sous 95 %.")
    return (cout + a.pub + a.frais_fixe) / denom


def detail(titre, prix, cout, a):
    frais = prix * a.frais_pct / 100 + a.frais_fixe
    cotis = prix * a.cotisations / 100
    avant_pub = prix - cout - frais - cotis
    print(f"\n{titre} — vendu {eur(prix)}")
    print(f"  Produit + livraison fournisseur  -{eur(cout)}")
    print(f"  Frais de paiement ({nb(a.frais_pct)} % + {eur(a.frais_fixe)})  -{eur(frais)}")
    print(f"  Cotisations URSSAF ({nb(a.cotisations)} %)  -{eur(cotis)}")
    print(f"  = Marge avant publicité  {eur(avant_pub)}  ({100 * avant_pub / prix:.0f} % du prix)")
    print(f"  Sans pub (vidéos gratuites) : bénéfice {eur(avant_pub)} par vente")
    if a.pub > 0:
        apres = avant_pub - a.pub
        print(f"  Avec {eur(a.pub)} de pub par vente : bénéfice {eur(apres)} ({100 * apres / prix:.0f} %)")
    if avant_pub > 0:
        print(f"  Publicité : coût maximum par vente (seuil) = {eur(avant_pub)} ; ROAS minimum = {nb(round(prix / avant_pub, 2))}")
        print(f"  (au-delà de {eur(avant_pub)} de pub par vente, tu perds de l'argent)")
    else:
        print("  ⚠️ Ce prix ne couvre même pas les coûts : ne le mets pas en vente.")
    return avant_pub


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--achat", type=float, required=True, help="prix d'achat TTC chez le fournisseur (1 pièce)")
    ap.add_argument("--livraison", type=float, default=0.0, help="frais de livraison fournisseur (0 si gratuite)")
    ap.add_argument("--prix", type=float, help="prix de vente que tu envisages (pour voir le détail)")
    ap.add_argument("--pub", type=float, default=6.0, help="coût de pub par vente (0 = pas de pub)")
    ap.add_argument("--frais-pct", type=float, default=3.0)
    ap.add_argument("--frais-fixe", type=float, default=0.30)
    ap.add_argument("--cotisations", type=float, default=12.4, help="%% URSSAF sur le prix de vente")
    ap.add_argument("--marge", type=float, default=13.0, help="%% de bénéfice net visé")
    ap.add_argument("--mult-min", type=float, default=2.5)
    ap.add_argument("--lot", type=int, help="nombre d'articles dans une offre groupée (ex. 3)")
    ap.add_argument("--prix-lot", type=float, help="prix envisagé pour le lot")
    ap.add_argument("--livraison-lot", type=float, help="livraison fournisseur du lot (défaut : celle d'1 article)")
    a = ap.parse_args()

    cout = a.achat + a.livraison
    mini = prix_minimum(cout, a)
    conseil = arrondi_99(max(mini, a.achat * a.mult_min))
    print("💰 Calcul de prix — Trouvaille")
    print(f"Achat {eur(a.achat)} + livraison {eur(a.livraison)} = {eur(cout)}")
    print(f"Prix minimum rentable (pub {eur(a.pub)}, marge visée {nb(a.marge)} %) : {eur(mini)}")
    print(f"👉 Prix conseillé : {eur(conseil)}  (un prix rond plus haut, ex. {eur(arrondi_99(conseil + 0.5))}, "
          "peut mieux passer pour un cadeau)")
    detail("Détail", a.prix or conseil, cout, a)

    if a.lot:
        cout_lot = a.lot * a.achat + (a.livraison_lot if a.livraison_lot is not None else a.livraison)
        mini_lot = prix_minimum(cout_lot, a)
        unitaire = a.prix or conseil
        separe = a.lot * unitaire
        print(f"\n🎁 Lot de {a.lot} : coût {eur(cout_lot)} ; prix minimum rentable {eur(mini_lot)} ; "
              f"acheté séparément : {eur(separe)}")
        prix_lot = a.prix_lot or arrondi_99(max(mini_lot, separe * 0.7))
        print(f"   Prix du lot étudié : {eur(prix_lot)} (soit {100 * (1 - prix_lot / separe):.0f} % de moins que séparément)")
        detail(f"Détail du lot de {a.lot}", prix_lot, cout_lot, a)

    print("\nRappels : pas de faux « prix barré » (seulement un vrai prix pratiqué avant, "
          "le plus bas des 30 derniers jours) ; prix TTC, mention « TVA non applicable, article L. 233-3 du CIBS (ancien 293 B du CGI) ».")


if __name__ == "__main__":
    main()
