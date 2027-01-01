# Transformer les visites en commandes

## Sommaire
1. Lire l'entonnoir Shopify
2. Page produit : la liste de contrôle
   2 bis. Panier et paiement
3. Confiance
4. Panier moyen : lots, livraison offerte, ventes additionnelles
5. Paniers abandonnés et e-mails
6. À ne jamais faire

## 1. Lire l'entonnoir Shopify
App Shopify → **Statistiques** (ou **Analyses**). Le rapport de conversion montre :
sessions → sessions avec ajout au panier → sessions arrivées au paiement →
sessions converties (commandes). Ordres de grandeur pour une petite boutique :

| Étape | Repère | Si c'est plus bas, regarde… |
|---|---|---|
| Ajout au panier / visites | 3 à 8 % | photos, vidéo, prix, clarté de l'offre, la vidéo TikTok attire-t-elle les bonnes personnes ? |
| Arrivées au paiement / paniers | 40 à 60 % | frais de port découverts trop tard, délai de livraison, confiance |
| Commandes / arrivées au paiement | 40 à 60 % | moyens de paiement (Apple Pay, PayPal), compte obligatoire, mauvaise surprise au total |
| Commandes / visites | 1 à 3 % | tout ce qui précède |

Avec moins de 100 à 200 visites, les pourcentages ne veulent presque rien dire.
Il faut d'abord plus de visiteurs (vidéos).

## 2. Page produit : la liste de contrôle
- [ ] 5 photos ou plus : produit seul, chaque modèle, en situation, à l'échelle
      (dans une main, à côté d'un objet connu), plus les visuels Trouvaille.
- [ ] La vidéo TikTok ajoutée dans les médias du produit : Shopify accepte les MP4.
- [ ] Titre clair, prix bien visible, variantes nommées simplement.
- [ ] Juste sous le bouton : « Livraison suivie · 7 à 12 jours ouvrés » et
      « 14 jours pour changer d'avis » (vrais délais, vraies conditions).
- [ ] Description courte et vraie (skill `trouvaille-produit`) : bénéfices,
      contenu, avertissements de sécurité.
- [ ] Blocs repliables (« Contenu réductible » dans le thème) : Livraison,
      Retours, Contenu de la boîte, Entretien.
- [ ] Détails en place dans la copie du thème depuis le 01/01/2027 (barre qui suit, prix dans le bouton, vraie date de
      livraison, vidéo qui se lance seule) : `boutique/details-boutique/README.md`.
- [ ] Aucun prix qui semble barré sur les photos, une fois la page réduite à la taille d'un téléphone.
- [ ] Vérifiée sur iPhone (**⋯** → **Aperçu**) : tout se lit sans zoomer, le
      bouton d'achat se voit sans descendre trop bas.

## 2 bis. Panier et paiement
Le panier est la dernière étape. Un doute à ce moment fait perdre une vente
presque gagnée : le client a déjà choisi.
- [ ] Délai de livraison rappelé dans le panier (« Livraison estimée : 7 à 12
      jours ouvrés »). Une date précise, calculée par une appli, seulement si
      elle est fiable.
- [ ] Boutons de paiement express : Apple Pay, Google Pay, Shop Pay (avec Shopify
      Payments, après le SIRET) et PayPal. Dans le thème, active les boutons de
      paiement accéléré dans le panier et sur la page produit.
- [ ] « Payer » visible sans descendre dès le premier ajout, sur un petit téléphone (corrigé le 01/01/2027).
- [ ] Pas de champ « code de réduction » tant qu'aucun code n'existe : le client part en chercher un.
- [ ] 3 phrases rassurantes et vraies sous le bouton : livraison (offerte si
      c'est vrai), retours sous 14 jours, paiement sécurisé avec les icônes.
- [ ] L'économie réelle affichée, par exemple pour un lot : « 3 pour 44,99 € au
      lieu de 59,97 € ».
- [ ] Plus tard, avec plusieurs produits : un petit article à ajouter dans le
      panier (« produits complémentaires » de l'app gratuite Search & Discovery).
- [ ] Logo de la boutique sur la page de paiement (Paramètres → Paiement →
      personnaliser).

Ne copie pas ce que montrent certains « coachs » e-commerce : faux compte à
rebours (« panier réservé 10 minutes »), « stock limité » ou « offre qui se
termine » si c'est faux, « +20 000 clients satisfaits » inventé. Ce sont des
pratiques commerciales trompeuses en France.

## 3. Confiance
- Pages légales complètes : mentions légales, CGV, confidentialité,
  remboursement, expédition. Un client qui doute va lire ces pages.
- Adresse e-mail de contact visible. Réponse en moins de 24 h.
- Paiements reconnus : Shopify Payments avec Apple Pay et Google Pay, plus
  PayPal. Sur iPhone, Apple Pay fait gagner beaucoup de commandes.
- **Avis clients vrais seulement**. Une appli d'avis (par exemple Judge.me, qui a
  une version gratuite) envoie une demande d'avis après la livraison. N'importe
  jamais les avis AliExpress : ils parlent du vendeur chinois, pas de ta boutique,
  et c'est trompeur. Indique comment les avis sont vérifiés, c'est obligatoire.
- Les réseaux sociaux en lien dans le pied de page : un compte TikTok actif
  rassure.

## 4. Panier moyen
- **Lot** (« le trio ») : une vraie économie par rapport à l'achat séparé.
- **Livraison offerte à partir de 2 articles**, ou dès un montant juste au-dessus
  du prix d'un article. Vérifie la marge avec `scripts/rentabilite.py`.
- **Produits complémentaires** dans le même univers (cadeau + petite carte, déco
  qui va ensemble), proposés sur la page produit ou dans le panier.
- **Trouvaille : la 2e affiche dans la même commande est le meilleur levier.** Chez TPOP le port passe de 3,95 à
  1,20 € HT, donc elle rapporte presque autant qu'une vente entière (calcul du 30/12/2026, sans publicité) :

  | Commande | Prix payé | Bénéfice |
  |---|---|---|
  | Carte du ciel 21×30 | 24,90 € | 10,03 € |
  | Portrait d'animal 21×30 | 29,90 € | 14,26 € |
  | Les deux en 21×30 | 54,80 € | 27,88 € |
  | Les deux en 30×42 | 74,80 € | 37,60 € |
  | Les deux en 21×30, avec 10 % de remise | 49,32 € | 23,24 € |

  Déjà en place dans la copie du thème : chaque page montre l'autre produit, et conseille le 30×42 cm pour un mur (environ
  5 € de plus par vente que le 21×30). La remise « 10 % dès 2 affiches » (réduction automatique, gratuite dans Shopify) est à
  proposer après les premières ventes, pas avant : sans chiffres, on ne sait pas si elle est utile.
- Code de bienvenue (-10 %) contre l'e-mail, avec Shopify Forms : seulement si
  la marge le permet, et avec l'accord explicite pour recevoir des e-mails.

## 5. Paniers abandonnés et e-mails
- Shopify → **Marketing** → **Automatisations** : active la récupération des
  paniers et des paiements abandonnés. C'est un e-mail automatique quelques
  heures après l'abandon (le nom exact du modèle peut varier). C'est souvent la
  1re source de ventes « gratuites ».
- E-mail de bienvenue pour les inscrits, puis 1 à 2 e-mails par mois au maximum
  (nouveautés, occasions du calendrier). Uniquement aux personnes qui ont
  accepté.

## 6. À ne jamais faire
Faux compte à rebours, faux « 12 personnes regardent ce produit », faux stock
« plus que 2 », faux prix barrés, faux avis, pop-ups qui empêchent de quitter.
C'est illégal en France (pratiques commerciales trompeuses), et ça fait fuir les
clients méfiants.
