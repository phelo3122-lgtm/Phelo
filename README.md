# Bot « produits gagnants » → boutique Trouvaille

Chaque matin, le bot :
1. **cherche** les produits les plus vendus, par les accès officiels dont il a la clé :
   - **CJdropshipping** : les produits que le plus de boutiques vendent, **en stock en Europe** (pas de douane), et ceux qui montent d'une semaine à l'autre. Il tient aussi un **radar** : ce que les boutiques du monde entier vendent le plus, pour savoir quoi chercher chez un fournisseur européen ;
   - **AliExpress** : ce que les clients achètent vraiment le plus, avec les ventes des 30 derniers jours. Ce sont des **idées** à chercher en Europe : AliExpress ne dit pas d'où part le colis, et la plupart viennent de Chine ;
2. **calcule le prix de revente** qui couvre le produit, la livraison, les frais d'import, les frais de paiement, l'URSSAF et la pub, et qui garde ta marge ;
3. **note chaque produit sur 100** (demande, avis, bénéfice, prix « d'achat impulsif » entre 15 et 45 €) ;
4. **signale les risques** et met en bas du classement ce qu'il faut écarter : marques et licences (contrefaçon), santé, cosmétique, produits pas rentables. Les objets de Noël, d'Halloween ou de Pâques disparaissent hors saison ;
5. **varie les rayons** (fleurs, lumière, jeux à monter, bijoux, cuisine, cocooning, souvenirs, déco : 2 objets de chaque au maximum dans le top 10) et **oublie les produits déjà examinés** (`boutique/veille/decisions.json`) pour proposer toujours du nouveau ;
6. **crée ses fichiers** dans `resultats/` :
   - `rapport.html` : le classement avec les liens fournisseurs, à ouvrir dans ton navigateur ;
   - `resultats.csv` : tout le tableau, à ouvrir dans Excel ou Google Sheets ;
   - `shopify_import.csv` : les 20 meilleurs produits, prêts à importer dans Shopify **en brouillon** ;
   - `top.md` : le top 10 en résumé ;
   - `produits.json` : le top 30 avec toutes les photos du vendeur, pour créer les fiches Shopify ;
   - `radar.json` : les 40 objets que le plus de boutiques vendent dans le monde, et les 40 que les clients d'AliExpress achètent le plus. Ce sont des **idées**, pas des produits à importer : la plupart partent de Chine.

Il signale aussi les **catégories réglementées** : électrique (marquage CE + DEEE) et jouet ou enfant (CE jouet) perdent 10 points chacune, parce qu'elles demandent des formalités. Cosmétique, alimentaire, santé et « argent 925 » sont à écarter.

## 1. Tester tout de suite (sans compte)

```bash
python3 bot.py --demo
```

Il faut seulement Python 3.8 ou plus récent, sans rien à installer.

Pour vérifier tout le robot sans clé ni Internet : `python3 -m unittest discover -s tests`.

## 2. Brancher CJdropshipping (gratuit, tout de suite)

1. Crée un compte gratuit sur https://cjdropshipping.com (e-mail ou compte Google).
2. Dans ton espace **My CJ**, ouvre la page **API**, clique sur **Add API**, choisis le type **API Key**, puis **Confirm**. Copie la clé avec l'icône à côté de l'œil.
3. Enregistre-la dans les secrets GitHub sous le nom `CJ_API_KEY` (partie 5). **Ne l'envoie à personne**, pas même dans un chat.

Le bot ne passe aucune commande chez CJ : il lit seulement les listes de produits. Un compte gratuit a droit à 50 000 points par jour et 1 appel par seconde ; une recherche complète en utilise moins de 10 000. **Sans aucun achat pendant 30 jours, CJ met l'accès en pause** ; il se rouvre sur leur site, dans **My CJ** → **API**. Les règles de CJ : https://developers.cjdropshipping.cn/en/api/api2/standard/points.html

CJ ne donne pas le nombre de ventes. Le bot regarde donc combien de boutiques vendent chaque produit, la liste « tendance » de CJ, et l'évolution d'un jour à l'autre.

## 3. Brancher les vraies données AliExpress (gratuit)

1. Inscris-toi au programme **AliExpress Portals** (affiliation) : https://portals.aliexpress.com
2. Va sur **https://openservice.aliexpress.com**, crée une application de type **Affiliates API**, puis note l'**App Key** et l'**App Secret**.
3. Range-les dans les secrets GitHub (partie 5). Sur un ordinateur, tu peux aussi les mettre dans un fichier `config.local.json` à côté de `bot.py` :
   ```json
   { "app_key": "...", "app_secret": "..." }
   ```
   Ce fichier n'est **jamais envoyé sur GitHub** (il est dans `.gitignore`), donc tes clés restent secrètes. Ne les mets pas dans `config.json`.
4. Contrôle les clés : onglet **Actions** → **Contrôler les clés AliExpress** → **Run workflow** (ou `python3 ali.py` sur un ordinateur).

```bash
python3 bot.py --source aliexpress                 # seulement le radar AliExpress
python3 bot.py --mots-cles "coffee mug"            # une recherche en plus, en anglais
```

**Ce que permet l'accès de base** (essayé le 30/12/2026) : chercher par mots-clés, trier par ventes, lire le prix, les avis et les photos. **Ce qu'il refuse** : la liste officielle des meilleures ventes, le détail des variantes, le prix du port et le pays de départ. Pour cela, AliExpress demande une autorisation en plus, « Advanced API ». Le robot essaie la liste officielle à chaque lancement et s'en sert dès qu'elle est ouverte ; le contrôle des clés dit si le pays de départ l'est aussi.

Le robot ne publie jamais tes liens d'affiliation : seulement l'adresse simple du produit.

### Trouver ce qui part d'Europe : un fichier Portals

Le site de Portals a un filtre que les clés n'ont pas : le pays de départ.

1. Sur https://portals.aliexpress.com, ouvre **Centre publicitaire** → **Produits vedettes** et choisis une catégorie. Dans **Expédié depuis**, choisis un pays d'Europe : pas de frais d'import, et une livraison plus rapide.
2. Clique sur **Tout sélectionner**, puis **Exporter la sélection**. Le fichier se télécharge dans **Historique d'exportation**.
3. Lance le bot avec un ou plusieurs fichiers :

```bash
pip install xlrd                                  # une seule fois, pour lire les .xls
python3 bot.py --stock-europe --fichier export1.xls export2.xls
```

Sans `--stock-europe`, le bot ajoute 6 € de frais d'import à chaque produit, comme pour un colis de Chine. Le fichier ne dit pas d'où part le colis : c'est le filtre **Expédié depuis** qui compte.

Le fichier donne les ventes sur 180 jours : le bot les divise par 6 pour estimer les ventes sur 30 jours. Ces exports contiennent tes liens d'affiliation, ils ne sont donc jamais envoyés sur GitHub.

## 4. Régler les prix (`config.json`)

| Réglage | Par défaut | Rôle |
|---|---|---|
| `cout_pub_par_vente` | 6 € | ce que la pub (TikTok/Facebook Ads) te coûte pour 1 vente |
| `cotisations_pct` | 0.124 | URSSAF : 12,4 % du prix de vente en micro-entreprise |
| `marge_nette_cible_pct` | 0.13 | 13 % de bénéfice net sur le prix de vente, une fois tout payé, pub comprise |
| `multiplicateur_min` | 2.5 | le prix de vente vaut au moins 2,5 × le prix d'achat |
| `frais_paiement_pct` / `frais_fixe_commande` | 3 % + 0,30 € | frais Stripe, PayPal ou Shopify Payments |
| `livraison_par_defaut` | 2,50 € | coût de livraison quand l'API ne le donne pas |
| `frais_import` | 6 € | frais ajoutés par AliExpress au paiement quand le colis part de Chine (douane 3 € + traitement 2 € + TVA) ; `--stock-europe` les met à 0 |
| `prix_achat_min` / `max` | 2 € – 40 € | fourchette de prix d'achat retenue |
| `ventes_min` | 100 | ventes minimum sur 30 jours |
| `note_min_pct` | 90 | pourcentage d'avis positifs minimum |
| `recherches_supplementaires` | 12 recherches cadeaux et déco | ce que le bot cherche sur AliExpress (mots-clés en anglais) : fleurs en briques, boîte à musique, puzzle 3D en bois, déco… |
| `prix_barre_shopify` | `false` | mettre le prix barré dans l'export Shopify |
| `cj_recherches` | 28 recherches cadeaux et déco | ce que le bot cherche chez CJ, en plus de la liste « tendance » (mots-clés en anglais) |
| `cj_pays` | vide | vide = tous les pays de l'Union européenne où CJ a un entrepôt ; sinon par exemple `["FR", "DE"]` |
| `cj_stock_min` / `cj_jours_max` | 20 / 12 | pièces en stock au minimum, et jours de livraison en France au maximum |
| `cj_details` | 40 | produits vérifiés un par un (stock, port jusqu'en France, avis) |
| `cj_radar` | `true` | suivre aussi ce que les boutiques du monde entier vendent le plus (`false` = seulement les produits en Europe) |
| `maxi_par_rayon` | 2 | variété : pas plus de 2 objets du même rayon (fleurs, lumière, bijoux, cuisine…) dans le top 10 |
| `prix_maxi_par_rayon` | `{"Bijoux": 35}` | écarte un objet qu'il faudrait vendre plus cher que ce prix : un bijou fantaisie à 45 € ne se vend pas |
| `cj_tva_pct` / `cj_change_pct` | 0.20 / 0.02 | TVA ajoutée par prudence aux prix de CJ, et frais de change de la carte |
| `usd_eur` | 0.95 | valeur d'un dollar en euros si le taux du jour de la BCE est indisponible |

Formule utilisée (la même que `prix.py` du skill fiche produit) :
`prix = (achat + livraison + frais d'import + pub + frais fixe) / (1 − frais % − URSSAF % − marge %)`. Le prix est arrondi en X,99 et ne descend jamais sous 2,5 × le prix d'achat. Le « prix barré » vaut prix × 1,6. Il n'est **pas** mis dans l'export Shopify par défaut : en France, un prix barré doit être le prix le plus bas pratiqué dans les 30 jours avant la promo, sinon c'est une pratique commerciale trompeuse.

Les produits qui citent une marque ou une licence (LEGO, Apple, Bugatti, Disney, Pokémon, One Piece, Harry Potter…) sont signalés, mis en bas du classement, et retirés du top et de l'export Shopify : ce sont presque toujours des contrefaçons. Le bot ne lit que les titres : **regarde toujours la photo**, un vendeur peut appeler « robot mignon » un personnage de film.

## 5. Lancement automatique chaque matin (GitHub, sans ordinateur)

Le dépôt contient `.github/workflows/bot-quotidien.yml`. Chaque matin entre 8 h et 9 h 30, GitHub :
1. vérifie que le bot marche (tests), puis lance la recherche ;
2. publie les résultats dans la branche **`resultats`** du dépôt : Claude les y lit plusieurs fois par semaine, contrôle les photos et crée les meilleures fiches dans ta boutique, **en brouillon** (mode d'emploi : `.claude/skills/trouvaille-produit/references/recherche-continue.md`) ;
3. garde le rapport complet et le fichier `shopify_import.csv` à télécharger pendant 30 jours (onglet **Actions** → le lancement du jour → **Artifacts**) ;

Il n'envoie **aucun message** : sa liste est brute, et sa note sur 100 ne prouve pas qu'un objet se vendra. Seuls les produits qui passent les **4 preuves de vente** arrivent dans ta boutique, en brouillon.

**Combien se vend un genre d'objet ?** Onglet **Actions** → **Contrôler les clés AliExpress** → **Run workflow** → écris les recherches en anglais, séparées par `;` (exemple : `book nook kit; moon lamp`). Les ventes des 30 derniers jours arrivent dans `aliexpress-etude.json` (branche `resultats`).

**Qu'est-ce qui est déjà en stock en Europe sur AliExpress ?** Même bouton : coche **stock_europe** et laisse le reste vide. Le robot lit les listes « stock local » de France, d'Espagne, d'Allemagne et de Pologne (6 à 7 minutes), et écrit `aliexpress-stock-europe.json` (branche `resultats`). Ces listes datent de 2024 : vérifie **Expédié depuis** sur la page du produit avant de le vendre.

Sans aucune clé, il vérifie seulement qu'il marche.

**Ajouter tes clés (une seule fois)** : sur GitHub, dans ton dépôt → **Settings** → **Secrets and variables** → **Actions** → **New repository secret**. Une seule source suffit pour démarrer (CJ, ou les 2 clés AliExpress) :

| Name | Valeur |
|---|---|
| `CJ_API_KEY` | ta clé CJdropshipping (type **API Key**) |
| `ALI_APP_KEY` | ton App Key |
| `ALI_APP_SECRET` | ton App Secret |
| `ALI_TRACKING_ID` | facultatif : ton Tracking ID s'il n'est pas `default` |

Personne ne peut relire ces secrets, même pas toi après les avoir enregistrés.

**Le lancer à la main** : onglet **Actions** → **Produits gagnants du jour** → **Run workflow**. Tu peux y taper des mots-clés, ou contrôler un produit CJ précis (numéro et pays du stock, par exemple `1983480170059292673:RO`) : le bot donne alors son vrai port jusqu'en France, pour 1 et pour 2, dans `verifications.json`.

**Sur un ordinateur**, tu peux aussi le lancer chaque jour avec cron (Linux, Mac) :
```
0 8 * * * cd /chemin/vers/bot-dropshipping && python3 bot.py --pages 3
```

## Temu

Temu n'a **pas d'API publique** pour ses produits, et ses conditions d'utilisation interdisent d'aspirer son site (scraping). Le bot ne le fait donc pas. Pour comparer les prix, regarde Temu à la main pour les produits du top 10.

## À savoir avant de vendre (France / UE)

- **Ne revends jamais de copies de marques** (AirPods, Nike, Disney…). C'est de la contrefaçon, et le bot les signale.
- **Les prix de CJ sont des estimations** : regarde le vrai total (produit, port, taxes) sur la page de paiement avant de fixer un prix.
- **Commande d'abord un échantillon** pour vérifier la qualité et le délai de livraison.
- Affiche des **délais de livraison réalistes**, car AliExpress met souvent 7 à 20 jours.
- Le client a **14 jours pour se rétracter**. Prévois des CGV, des mentions légales et une politique de retour.
- Les produits électriques et les jouets doivent porter le **marquage CE**.
- Déclare ton activité (micro-entreprise par exemple) dès que tu vends régulièrement.
