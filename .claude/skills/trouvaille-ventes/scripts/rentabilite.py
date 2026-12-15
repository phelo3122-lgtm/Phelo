#!/usr/bin/env python3
"""Chiffres de vente de Trouvaille : marge, seuil de pub, objectifs, bilan, test de pub.

    python3 rentabilite.py --prix 19.99 --cout 6.59
        marge par vente, coût de pub maximum par vente (seuil), ROAS minimum
    python3 rentabilite.py --prix 19.99 --cout 6.59 --objectif 300 --conversion 1.5 --cpa 6
        ventes et visites nécessaires pour gagner 300 € par mois
    python3 rentabilite.py --prix 19.99 --cout 6.59 --visites 420 --commandes 3 --depense-pub 45
        bilan réel : taux de conversion, coût par vente, bénéfice
    python3 rentabilite.py --prix 19.99 --cout 6.59 --test-pub 10
        plan de test d'une publicité à 10 € par jour, avec règles d'arrêt

--prix : prix payé par le client TTC (ou panier moyen si lots) ; --cout : achat +
livraison fournisseur pour ce panier. Frais de paiement et cotisations URSSAF
(12,4 %) sont déduits comme dans le skill trouvaille-produit.
"""
from __future__ import annotations

import argparse
import math


def eur(x: float) -> str:
    signe = "-" if x < 0 else ""
    return f"{signe}{abs(x):,.2f} €".replace(",", " ").replace(".", ",")


def nb(x: float, dec=1) -> str:
    return f"{x:.{dec}f}".replace(".", ",")


def ent(n: int) -> str:
    return f"{n:,}".replace(",", " ")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--prix", type=float, required=True)
    ap.add_argument("--cout", type=float, required=True, help="achat + livraison fournisseur")
    ap.add_argument("--frais-pct", type=float, default=3.0)
    ap.add_argument("--frais-fixe", type=float, default=0.30)
    ap.add_argument("--cotisations", type=float, default=12.4)
    ap.add_argument("--objectif", type=float, help="bénéfice voulu par mois (€)")
    ap.add_argument("--conversion", type=float, default=1.5, help="%% de visiteurs qui achètent (défaut 1,5)")
    ap.add_argument("--cpa", type=float, default=0.0, help="coût de pub moyen par vente (0 = sans pub)")
    ap.add_argument("--visites", type=int, help="visiteurs (sessions) sur la période")
    ap.add_argument("--commandes", type=int, help="commandes sur la période")
    ap.add_argument("--depense-pub", type=float, default=0.0, help="dépense pub sur la période")
    ap.add_argument("--test-pub", type=float, metavar="BUDGET_JOUR", help="préparer un test de pub")
    a = ap.parse_args()

    frais = a.prix * a.frais_pct / 100 + a.frais_fixe
    cotis = a.prix * a.cotisations / 100
    marge = a.prix - a.cout - frais - cotis
    print(f"📊 Vente à {eur(a.prix)} (coût fournisseur {eur(a.cout)})")
    print(f"  Frais de paiement -{eur(frais)} · URSSAF -{eur(cotis)}")
    print(f"  = Marge avant pub : {eur(marge)} par vente ({nb(100 * marge / a.prix, 0)} % du prix)")
    if marge <= 0:
        print("  ⚠️ Chaque vente fait perdre de l'argent : augmente le prix ou change de fournisseur.")
        return
    print(f"  Seuil de pub : au-delà de {eur(marge)} de pub par vente, tu perds de l'argent "
          f"(ROAS minimum {nb(a.prix / marge, 2)}).")

    if a.objectif:
        net = marge - a.cpa
        print(f"\n🎯 Objectif : {eur(a.objectif)} de bénéfice par mois")
        if net <= 0:
            print(f"  Impossible avec {eur(a.cpa)} de pub par vente : le coût de pub dépasse la marge.")
        else:
            ventes = math.ceil(a.objectif / net)
            visites = math.ceil(ventes / (a.conversion / 100))
            print(f"  Bénéfice par vente après pub ({eur(a.cpa)}) : {eur(net)}")
            print(f"  Ventes nécessaires : {ent(ventes)} par mois (≈ {nb(ventes / 30)} par jour)")
            print(f"  Visiteurs nécessaires avec {nb(a.conversion)} % de conversion : {ent(visites)} par mois "
                  f"(≈ {math.ceil(visites / 30)} par jour)")
            if a.cpa:
                print(f"  Budget pub correspondant : ≈ {eur(ventes * a.cpa)} par mois")

    if a.visites is not None or a.commandes is not None:
        v, c = a.visites or 0, a.commandes or 0
        print("\n🧾 Bilan de la période")
        if v:
            print(f"  Conversion : {ent(c)} commandes / {ent(v)} visites = {nb(100 * c / v, 2)} %"
                  "  (repère : 1 à 3 % pour une petite boutique en ligne)")
        if c:
            benefice = c * marge - a.depense_pub
            print(f"  Bénéfice : {c} × {eur(marge)} - pub {eur(a.depense_pub)} = {eur(benefice)}")
            if a.depense_pub:
                cpa = a.depense_pub / c
                verdict = "✅ rentable" if cpa <= marge else "❌ trop cher"
                print(f"  Coût de pub par vente : {eur(cpa)} (seuil {eur(marge)}) → {verdict}")
        elif a.depense_pub:
            print(f"  Aucune vente pour {eur(a.depense_pub)} de pub.")

    if a.test_pub:
        b = a.test_pub
        stop = 2 * marge
        jours_stop = max(1, math.ceil(stop / b))
        print(f"\n🧪 Test de pub à {eur(b)} par jour")
        print(f"  1. Lancer sur la vidéo qui marche le mieux sans pub, objectif « visites du site » ou « achats ».")
        print(f"  2. Ne rien toucher pendant 48 h (l'algorithme apprend).")
        print(f"  3. Arrêter si {eur(stop)} sont dépensés sans aucune vente (≈ {jours_stop} jour(s)) ou si "
              "moins de 1 % des gens qui voient la pub cliquent : changer de vidéo, pas de budget.")
        print(f"  4. Garder si le coût par vente reste sous {eur(marge)} ; augmenter de 20 % tous les 2-3 jours "
              "tant que c'est le cas.")
        print(f"  Budget maximum du test : {eur(b * 5)} sur 5 jours.")


if __name__ == "__main__":
    main()
