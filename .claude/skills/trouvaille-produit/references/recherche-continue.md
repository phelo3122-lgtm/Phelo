# Recherche continue des meilleures ventes

But : trouver sans arrêt des objets qui se vendent, **variés**, et préparer leurs fiches en
**Brouillon**. À lire à chaque passage de la tâche programmée, ou quand l'utilisateur demande
de nouveaux produits.

## Pendant le test (29/12/2026 → mi-mars 2027), à lire en premier
L'utilisateur teste la boutique avec **la carte du ciel seule**, pour dépenser le moins possible
(voir `trouvaille-ventes/references/frais.md`). À chaque passage, dans cet ordre :
1. Ce qui bloque l'ouverture (visée avant le 15 janvier) : avancer ce que Claude peut faire seul, et
   rappeler à l'utilisateur **une seule** chose à faire.
2. Les vidéos TikTok de la carte du ciel (skill `trouvaille-video`) : le test n'a pas de budget pub. L'outil
   `film_dates.mjs` en fait une en une minute à partir d'un petit fichier JSON. Envoyées le 30/12 : le ciel du
   31 décembre et « Donne-moi une date ». À faire ensuite : une naissance, la Saint-Valentin (dernière commande sûre :
   28 janvier), puis des réponses en vidéo aux dates écrites en commentaire.
3. La recherche de produits, avec une règle en plus : **fabriqué et emballé en France d'abord**. Un produit
   qui part d'un autre pays, même d'Europe, ajoute 114 à 132 € par an pour les emballages : il reste en
   Brouillon, et ce coût est dit à l'utilisateur en même temps que le bénéfice.

## Qui fait quoi
| Qui | Quand | Quoi |
|---|---|---|
| Robot GitHub (`bot.py`, gratuit) | tous les matins | cherche les produits en stock en Europe, tient le **radar** (ce que les boutiques vendent le plus dans le monde), publie la branche `resultats` |
| Claude (tâche programmée) | lundi, mercredi, vendredi | contrôle les résultats, crée 2 fiches au plus, note chaque décision |
| L'utilisateur | quand il veut | regarde les brouillons, dit oui ou non, active après le SIRET |

Le robot a deux accès : CJ (branché le 28/12/2026) et AliExpress (branché le 30/12/2026). Si l'un tombe en
panne, l'autre continue ; `bilan.pannes` dans `produits.json` le dit.

## Les 4 preuves de vente, obligatoires avant toute fiche
Demandé par l'utilisateur le 30/12/2026 : « je veux être sûr que ça se vend ; quand t'es sûr, mets directement le produit
en brouillon ». Personne ne peut garantir une vente, mais une fiche n'est créée que si les quatre sont réunies :
1. **De vraies ventes** : au moins 1 000 ventes en 30 jours pour ce genre d'objet sur AliExpress (`aliexpress-etude.json`,
   voir plus bas), ou plusieurs centaines d'avis sur ce produit précis dans une boutique française.
2. **Vendu en France** : au moins 3 boutiques françaises le vendent, à notre prix ou plus cher.
3. **Au moins 8 € de bénéfice** par vente sans publicité, port et TVA compris, avec un prix fournisseur **lu**, pas estimé.
4. **Fiable** : parti de France ou de l'Union européenne, livré en 10 jours au plus, vraies photos utilisables, ni marque
   copiée ni papiers manquants.

La note sur 100 du robot n'est **pas** une preuve : elle mélange le prix, la marge et le nombre de boutiques. Une preuve
manque : pas de fiche, et dire laquelle en une phrase. Dans le message à l'utilisateur, donner les chiffres des preuves.

**Mesurer la demande** (environ 2 minutes, sans toucher à CJ) :
```
gh api -X POST repos/{owner}/{repo}/actions/workflows/controler-aliexpress.yml/dispatches \
  -f ref=main -f "inputs[recherches]=book nook kit; moon lamp; custom photo puzzle"
git fetch origin resultats && git show origin/resultats:aliexpress-etude.json
```

### Mesures du 30/12/2026 (ventes en 30 jours des 50 premiers produits, dans le monde)
| Genre d'objet | Ventes | À savoir |
|---|---|---|
| Bracelets de couple | 92 141 | 1 à 11 € : bénéfice trop petit seul |
| Lampes lune et galaxie | 70 138 | électrique : papiers CE |
| Boîtes à bijoux de voyage | 66 629 | 3 à 4 € : bénéfice trop petit seul |
| **Maisons miniatures à monter** | 38 927 | dont une à 8 779 ; vendues 38 à 50 € en France |
| Lampes champignon | 29 136 | électrique : papiers CE |
| Fleurs en briques | 25 314 | attention aux copies de marques |
| **Décors de bibliothèque (« book nook »)** | 20 959 | dont deux à plus de 1 400 ventes, à 24 et 27 € |
| Plaids | 15 905 | |
| Puzzles avec sa photo | 13 197 | dès 15,95 € en France |
| Plaids avec sa photo | 12 328 | Printful (Lettonie) : environ 42 € livré |
| Mugs avec sa photo | 2 246 | |
| Cartes du ciel, affiches de naissance | presque 0 | vendues par des boutiques spécialisées, pas sur AliExpress |

**Meilleure piste : le décor de bibliothèque à monter.** Preuves 1 et 2 réunies : [Cultura](https://www.cultura.com/jeux-jouets/jeux-de-construction/maquettes/book-nook.html)
et [Nature & Découvertes](https://www.natureetdecouvertes.com/v/maquettes-de-livres-3d) ont un rayon entier, et plusieurs
boutiques françaises ne vendent que cela (Nookette, Book-nook.fr, Entre Deux Livres, Maison Bookette), entre 38 et 50 €
pour un modèle simple. Il manque le fournisseur (preuves 3 et 4). À demander : CuteBee
([page revendeurs](https://www.cutebee.net/pages/wholesales-of-cutebee-book-nook-kit) : stock en Europe et dropshipping
annoncés), le distributeur français de Rokr et Rolife ([Golemites](https://golemites.com/pages/cgv), stock au Mans,
conditions pour les professionnels sur demande), ou AliExpress avec le filtre « Expédié depuis ».

## Deux questions séparées : quoi vendre, et où l'acheter
**Quoi vendre : le radar.** `radar.json` donne deux listes d'idées, avec leur progression sur une semaine :
- `aliexpress` : les 40 objets que les clients **achètent** le plus, avec les vraies ventes des 30 derniers jours,
  le prix et les avis. C'est la meilleure preuve de demande : la regarder en premier ;
- `produits` : les 40 objets repris par le plus de **boutiques** sur CJ (combien de vendeurs y croient).

Un objet présent dans les deux listes, ou qui monte vite, passe devant. La plupart partent de Chine : ne pas les
importer tels quels (voir « Chine » dans `fournisseurs-europe.md`), mais chercher le même genre d'objet fabriqué
en France ou en stock en Europe. L'accès de base d'AliExpress ne dit pas le pays de départ, et son réglage
« livré en 3 jours » ne prouve rien (il renvoie les mêmes produits). Pour savoir si l'autorisation « Advanced API »
est arrivée : lancer `controler-aliexpress.yml`, puis lire `aliexpress-controle.json` dans la branche `resultats`.

**Où l'acheter sans douane**, dans cet ordre :
1. `produits.json` : ce que CJ peut livrer depuis l'Europe avec un vrai bénéfice. Les deux vraies recherches du
   28/12/2026 ont donné 48 produits livrables, dont **1 gardé** (duo de mugs « visage fleuri »). Le second gardé, le
   service à café cactus, a été trouvé en lisant toute la liste du vendeur roumain. Les autres : photos par IA, bijoux trop chers à cause du port, objets ordinaires ou hors sujet.
   Ce catalogue européen de cadeaux est petit et presque épuisé : n'y attendre qu'une nouveauté de temps en temps.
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
3. **Regarder les photos une par une**, en grand. Refuser si une marque, un visage connu, un logo de vendeur ou un
   objet différent apparaît. **Beaucoup de vendeurs mettent des photos faites par IA** : l'objet reçu serait
   différent, donc refuser. Les signes : l'objet change d'une photo à l'autre (forme de l'anse, nombre de fleurs),
   taille exacte 1024×1024, 1536×1024 ou 1024×1536, mot « Grok » ou petite étoile en bas à droite. Garder
   seulement si 2 vraies photos montrent le même objet, et n'utiliser que celles-là. Si l'hébergeur des images est bloqué, demander son ajout avec l'outil
   `update_environment` (adresses exactes lues dans `produits.json`).
4. **Vérifier le prix du marché** avec une recherche web (2 ou 3 boutiques françaises), puis `scripts/prix.py`.
   Le prix conseillé par le robot n'est pas un prix de marché : le 28/12, il conseillait 48,99 € pour un duo de
   mugs à cœurs vendu 13 à 28 € ailleurs.
   Port inconnu, ou prix pour 2 exemplaires : faire **contrôler le produit par le robot** (voir plus bas).
5. **Créer 2 fiches au plus** : dossier `boutique/produits/<nom>/`, texte selon `redaction.md` (on dit « vous »),
   photo principale sur fond de marque avec `studio.py`, visuels avec `visuels.py`, puis `fiche.py` (skill `trouvaille-boutique`) en simulation, puis avec `--appliquer`.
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

## Contrôler un produit précis (port réel, stock, prix pour 2)
Le site de CJ refuse les robots, mais leur accès officiel répond. Le numéro est à la fin du lien du produit
(`…-p-1983480170059292673.html`) ; le pays est celui du stock.
```
gh api -X POST repos/{owner}/{repo}/actions/workflows/bot-quotidien.yml/dispatches \
  -f ref=main -f "inputs[verifier]=1983480170059292673:RO, 1983491573394595842:RO"
git fetch origin resultats && git show origin/resultats:verifications.json      # 2 minutes plus tard
```
Attendre 5 minutes entre deux lancements. Ce contrôle ne touche ni au classement ni à l'historique.

## Papiers à demander avant de vendre
Une fiche peut attendre en Brouillon sans eux, mais **ne jamais proposer d'activer le produit** avant de les avoir :
- **Vaisselle en céramique** : déclaration écrite « contact alimentaire » (plomb et cadmium), qui nomme le
  fabricant et l'objet. Elle est obligatoire à chaque étape de la vente
  ([règles européennes](https://eur-lex.europa.eu/FR/legal-content/summary/ceramic-objects-in-contact-with-foodstuffs.html),
  [DGCCRF](https://www.economie.gouv.fr/dgccrf/materiaux-inorganiques-hors-metaux-et-alliages)).
- **Électrique, jouet** : déclaration de conformité CE.
- **Tout produit** : nom et adresse du fabricant, ou de son responsable dans l'Union européenne.
- « Fait main » : seulement si le vendeur le prouve. Sinon, ne pas l'écrire.

## Sans clé
Ne pas remplir la boutique d'affiches. Un passage utile :
- vérifier si une clé est de nouveau branchée (`gh api repos/{owner}/{repo}/actions/runs`, étape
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
- Les ventes d'AliExpress sont mondiales, pas françaises. Le dire ainsi.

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
