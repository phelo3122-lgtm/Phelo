# Publicité payante : quand, combien, comment lire les chiffres

## Quand commencer (et quand attendre)
Commence la pub seulement quand ces 3 conditions sont réunies :
1. **La boutique est prête** : SIRET, pages légales, paiements, produit en
   « Actif ».
2. **La page produit a déjà fait des paniers ou des ventes avec les visites
   gratuites.** Sinon la pub paie des visites qui n'achètent pas.
3. **Une vidéo marche déjà sans pub** : les gens la regardent jusqu'au bout et
   commentent. On met de l'argent derrière ce qui fonctionne déjà.

Budget : seulement de l'argent que tu peux perdre sans problème. Un test, c'est
5 à 10 € par jour pendant 3 à 5 jours, pas plus.
`python3 scripts/rentabilite.py --prix … --cout … --test-pub 10` donne le plan
et les règles d'arrêt.

## Le plus simple : « Promouvoir » dans TikTok
Sur la vidéo qui marche : **⋯** ou **Partager** → **Promouvoir**. Choisis
l'objectif « visites du site web », le lien de la page produit, l'audience
automatique, puis le budget et la durée. Les menus et les minimums de budget
changent : suis les captures de l'utilisateur.

## L'étape d'après : gestionnaires de publicités
- **Installe les pixels avant toute pub**, même sans budget, pour accumuler des
  données :
  - l'app **TikTok** pour Shopify (pixel et API) ;
  - l'app **Facebook et Instagram** de Meta (pixel et API de conversion).
- TikTok Ads Manager ou Meta Ads Manager :
  - une campagne « ventes » ou « conversions » ;
  - un groupe d'annonces à audience large (France, âge adapté au produit) ;
  - 2 à 4 vidéos différentes dedans.
- C'est la vidéo qui fait la différence, bien plus que le ciblage. Renouvelle les
  vidéos chaque semaine quand les résultats baissent.

## Les chiffres à suivre
| Chiffre | Ce que c'est | Repère |
|---|---|---|
| CPM | coût pour 1 000 affichages | sert à comparer, pas à juger |
| CTR | % de personnes qui cliquent | ≥ 1 % correct, sous 0,5 % : changer de vidéo |
| CPC | coût par clic | moins de 0,50 € très bien |
| Ajouts au panier | dans Shopify ou le pixel | aucun après 50 clics : problème de page ou de prix |
| **Coût par vente (CPA)** | dépense ÷ ventes | doit rester **sous le seuil** donné par `rentabilite.py` |
| ROAS | chiffre d'affaires ÷ dépense | au-dessus du ROAS minimum de `rentabilite.py` |

## Règles de conduite
- Ne touche à rien pendant 48 h après le lancement ou un changement : la
  plateforme apprend.
- Une seule modification à la fois (vidéo **ou** budget **ou** audience).
- Arrête si la pub a dépensé 2 fois le seuil sans vente.
- Augmente de 20 % tous les 2 ou 3 jours tant que le coût par vente reste sous le
  seuil. Ne double jamais d'un coup.
- Note chaque jour : dépense, clics, paniers, ventes (`boutique/suivi.md`).

## À éviter
- Acheter des abonnés, des likes ou des vues : TikTok le repère, et la portée
  baisse pour toutes les vidéos.
- Les « services de croissance » qui promettent des ventes garanties.
- Les messages privés et commentaires en masse sur d'autres comptes : c'est du
  spam.

## Créateurs et influenceurs
- Ce sont souvent des petits comptes (1 000 à 20 000 abonnés) qui parlent de
  cadeaux ou de déco. On leur envoie le produit contre une vidéo, ou on paie une
  petite somme.
- Écris l'accord, même par e-mail : ce qui est attendu, la date, le droit de
  réutiliser la vidéo en pub et pendant combien de temps.
- La vidéo doit afficher « Publicité » ou « Collaboration commerciale » (loi de
  2023 sur l'influence). La marque est aussi responsable de ce qui est dit sur
  son produit.
