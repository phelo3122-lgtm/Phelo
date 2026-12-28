# Recherche continue des meilleures ventes

But : trouver sans arrêt des objets qui se vendent, **variés**, et préparer leurs fiches en
**Brouillon**. À lire à chaque passage de la tâche programmée, ou quand l'utilisateur demande
de nouveaux produits.

## Qui fait quoi
| Qui | Quand | Quoi |
|---|---|---|
| Robot GitHub (`bot.py`, gratuit) | tous les matins | cherche les produits en stock en Europe, tient le **radar** (ce que les boutiques vendent le plus dans le monde), publie la branche `resultats` |
| Claude (tâche programmée) | lundi, mercredi, vendredi | contrôle les résultats, crée 2 fiches au plus, note chaque décision |
| L'utilisateur | quand il veut | regarde les brouillons, dit oui ou non, active après le SIRET |

Le robot a besoin d'une clé : `CJ_API_KEY` (branchée le 28/12/2026) ou les clés AliExpress. Sans clé,
il ne fait rien et n'invente rien.

## Deux questions séparées : quoi vendre, et où l'acheter
**Quoi vendre : le radar.** `radar.json` donne les 40 objets repris par le plus de boutiques sur CJ, avec leur
progression sur une semaine. Ce sont des idées. La plupart partent de Chine : ne pas les importer tels quels
(voir « Chine » dans `fournisseurs-europe.md`).

**Où l'acheter sans douane**, dans cet ordre :
1. `produits.json` : ce que CJ peut livrer depuis l'Europe avec un vrai bénéfice. Vide le 28/12/2026 (7 395
   produits lus), mais relu chaque jour.
2. **AliExpress, stock en Europe** : le coût le plus bas. Le site refuse les robots, donc deux chemins :
   l'ordinateur de l'utilisateur s'il est relié (`list_computer_folders`), ou un export Portals fait par lui avec
   le filtre **Expédié depuis** réglé sur un pays d'Europe, puis `bot.py --stock-europe --fichier FICHIER.xls`.
3. **Hertwill**, pour quelques beaux cadeaux à plus de 60 € (le port y coûte 7 à 15 € HT).
4. Après le SIRET : AW Dropship EU, Globiz, Ikonka.

### Demander un export à l'utilisateur (sur l'ordinateur, 5 minutes)
Boutons relus sur ses captures du 26/12/2026, à donner un par un :
[portals.aliexpress.com](https://portals.aliexpress.com) → **Centre publicitaire** → **Produits vedettes** →
**Expédié depuis** : France (sinon Espagne, Allemagne, Pologne) → **Toutes les catégories** : Maison et jardin →
**Tout sélectionner** sur les premières pages → **Exporter la sélection** → **Historique d'exportation** →
télécharger, puis envoyer le fichier ici. Le fichier ne dit pas d'où part le colis : seul le filtre le dit, donc
lui faire confirmer le pays choisi. Ses deux exports du 26/12 étaient sans ce filtre (Chine).

## La variété d'abord
L'utilisateur l'a demandé le 28/12/2026 : pas seulement des affiches. La boutique a 8 rayons, les
mêmes que dans `bot.py` (`RAYONS`) :

**Fleurs · Lumière · À monter et à jouer · Cocooning · Bijoux · Cuisine et café · Souvenirs · Déco**

- Avant de choisir, compter les produits de la boutique par rayon. Commencer par le rayon le plus vide.
- Jamais plus de 3 produits dans un rayon tant que les autres n'en ont pas au moins 1.
- Les affiches personnalisées (carte du ciel, affiche de naissance) comptent dans « Souvenirs » :
  2 au maximum. La boutique vise 15 à 20 produits à l'ouverture, pas davantage.

## Un passage, étape par étape
1. **Lire les résultats.** `git fetch origin resultats` puis `git show origin/resultats:produits.json` et
   `git show origin/resultats:radar.json`.
   - Aucun produit prêt : partir du radar, choisir 3 à 5 objets des rayons les plus vides et les chercher aux
     endroits listés ci-dessus.
   - Branche absente : aucune clé n'est branchée, aller à « Sans clé ».
   - Date de plus de 2 jours : regarder le dernier lancement avec
     `gh api repos/{owner}/{repo}/actions/runs?per_page=3` et le dire.
2. **Choisir** les 4 ou 5 meilleurs produits des rayons les plus vides. Garder si :
   - stock dans l'Union européenne et livraison en France sous 12 jours ;
   - au moins 8 € de bénéfice sans publicité, avec un prix de vente comparable au marché ;
   - 90 % d'avis positifs ou plus quand la note existe ;
   - aucune marque, aucun personnage (`scripts/marques.py`), rien qui touche à la santé.
     Électrique ou jouet : seulement si le vendeur montre les documents CE.
3. **Regarder les photos une par une.** Refuser si une marque, un visage connu, un logo de vendeur ou un
   objet différent apparaît. Si l'hébergeur des images est bloqué, demander son ajout avec l'outil
   `update_environment` (adresses exactes lues dans `produits.json`).
4. **Vérifier le prix du marché** avec une recherche web (2 ou 3 boutiques françaises), puis `scripts/prix.py`.
5. **Créer 2 fiches au plus** : dossier `boutique/produits/<nom>/`, texte selon `redaction.md`, visuels avec
   `visuels.py`, puis `fiche.py` (skill `trouvaille-boutique`) en simulation, puis avec `--appliquer`.
   Toujours en **Brouillon**.
6. **Noter chaque décision** dans `boutique/veille/decisions.json`, gardé ou refusé, pour que le robot ne
   repropose plus le produit :
   ```json
   {"<id>": {"date": "2027-01-04", "decision": "refusé", "raison": "logo du vendeur sur les photos",
             "titre": "…", "jusqu_au": "2027-03-01"}}
   ```
   `jusqu_au` est facultatif : refus provisoire (rupture de stock, port trop cher).
7. **Enregistrer** (commit et push), puis écrire à l'utilisateur 5 lignes au plus : ce qui est nouveau en
   Brouillon, le prix, le bénéfice, une image. Rien de nouveau : une seule ligne, sans détour. Si tout est
   bloqué par une chose qu'il doit faire (relier l'ordinateur, envoyer un export), la rappeler en une phrase,
   une fois par semaine au plus.

## Sans clé
Ne pas remplir la boutique d'affiches. Un passage utile :
- vérifier si la clé CJ ou AliExpress est arrivée (`gh api repos/{owner}/{repo}/actions/runs`, étape
  « Chercher les meilleures ventes ») ;
- améliorer une fiche déjà créée ou préparer un visuel ;
- rappeler la clé manquante **une fois par semaine au plus**, en une phrase.

## Accès CJ en pause
Compte CJ de l'utilisateur créé le 28/12/2026. Sans aucun achat pendant 30 jours, CJ met l'accès en pause
([règles de CJ](https://developers.cjdropshipping.cn/en/api/api2/standard/points.html)) : le robot affiche alors
« accès en pause » et ne publie rien. L'accès se rouvre dans **My CJ** → **API** ; refaire la clé n'y change rien.
La pause ne coupe que le radar : ce n'est pas urgent, et cela ne vaut pas un achat inutile. Le jour où un produit
CJ est retenu, une petite commande d'essai suffit à garder l'accès. C'est l'utilisateur qui commande, jamais Claude.

## Limites
- Ne jamais activer un produit, commander, payer ou s'abonner : c'est à l'utilisateur de le faire.
- Ne jamais publier le thème sans un « oui » écrit.
- Ne pas contourner un site qui refuse les robots (pages AliExpress, pages CJ).
- Ne pas écrire « meilleure vente » sur une fiche sans chiffre qui le prouve.
- CJ ne donne pas les ventes : seulement le nombre de boutiques qui vendent le produit. Le dire ainsi.

## Ce que montrent les boutiques de cadeaux (28/12/2026)
Aucun classement indépendant n'a été trouvé : ces pages disent ce que chaque boutique met en avant.
- [Amikado, meilleures ventes](https://www.amikado.com/meilleures-ventes-cadeaux.html) : fauteuil, porte-clés
  photo gravé, journal du jour de naissance.
- [L'Avant-Gardiste, tendances](https://www.lavantgardiste.com/blogs/blog/les-cadeaux-de-noel-tendances-2025) :
  lampes champignon et disco, plaids à manches, bougies.
- [Cadeau Maestro](https://www.cadeau-maestro.com/meilleur/57-cadeau-noel) : pendule de Newton, plante qui
  danse, carte à gratter.
- [L'Art de l'Affiche](https://lartdelaffiche.fr/collections/nos-best-sellers) : affiche de naissance.

Saint-Valentin 2027 : dimanche 14 février. Fiches prêtes avant le 20 janvier.
