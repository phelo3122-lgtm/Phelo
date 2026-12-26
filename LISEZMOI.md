# Bot « produits gagnants » AliExpress → revente

Le bot :
1. **cherche** les produits les plus vendus sur AliExpress (triés par ventes récentes), par mot-clé ou par catégorie ;
2. **calcule le prix de revente** qui couvre le produit, la livraison, les frais d'import, les frais de paiement et la pub, et qui garde ta marge ;
3. **note chaque produit sur 100** (demande, avis, bénéfice, prix « d'achat impulsif » entre 15 et 45 €) ;
4. **signale les risques** et met en bas du classement ce qu'il faut écarter : marques et licences (contrefaçon), santé, cosmétique, produits pas rentables ;
5. **crée 3 fichiers** dans `resultats/` :
   - `rapport.html` : le classement avec les liens fournisseurs, à ouvrir dans ton navigateur ;
   - `resultats.csv` : tout le tableau, à ouvrir dans Excel ou Google Sheets ;
   - `shopify_import.csv` : les 20 meilleurs produits, prêts à importer dans Shopify **en brouillon** ;
   - `top.md` : le top 10 en résumé (sert à la notification quotidienne) ;
   - `produits.json` : le top 30 avec toutes les photos du vendeur, pour créer les fiches Shopify.

Il signale aussi les **catégories réglementées** : électrique (marquage CE + DEEE) et jouet ou enfant (CE jouet) perdent 10 points chacune, parce qu'elles demandent des formalités. Cosmétique, alimentaire, santé et « argent 925 » sont à écarter.

## 1. Tester tout de suite (sans compte)

```bash
python3 bot.py --demo
```

Il faut seulement Python 3.8 ou plus récent, sans rien à installer.

## 2. Brancher les vraies données AliExpress (gratuit)

1. Inscris-toi au programme **AliExpress Portals** (affiliation) : https://portals.aliexpress.com
2. Va sur **https://openservice.aliexpress.com**, crée une application de type **Affiliates API**, puis note l'**App Key** et l'**App Secret**.
3. Dans Portals, crée un **Tracking ID**. Avec lui, les liens générés te rapportent aussi une commission.
4. Crée un fichier `config.local.json` à côté de `bot.py` avec ces 3 valeurs :
   ```json
   { "app_key": "...", "app_secret": "...", "tracking_id": "..." }
   ```
   Ce fichier n'est **jamais envoyé sur GitHub** (il est dans `.gitignore`), donc tes clés restent secrètes. Ne les mets pas dans `config.json`.
5. Lance une recherche :

```bash
python3 bot.py --mots-cles "gadget cuisine" --pages 3
python3 bot.py --mots-cles "accessoire chien" --pays FR --devise EUR
python3 bot.py --pages 5          # meilleures ventes, toutes catégories
```

### En attendant les clés : partir d'un fichier Portals

Avec un compte Portals accepté, le bot peut déjà travailler sans clé API :

1. Sur https://portals.aliexpress.com, ouvre **Centre publicitaire** → **Produits vedettes** et choisis une catégorie. Dans **Expédié depuis**, choisis un pays d'Europe : pas de frais d'import, et une livraison plus rapide.
2. Clique sur **Tout sélectionner**, puis **Exporter la sélection**. Le fichier se télécharge dans **Historique d'exportation**.
3. Lance le bot avec un ou plusieurs fichiers :

```bash
pip install xlrd                                  # une seule fois, pour lire les .xls
python3 bot.py --stock-europe --fichier export1.xls export2.xls
```

Sans `--stock-europe`, le bot ajoute 6 € de frais d'import à chaque produit, comme pour un colis de Chine. Le fichier ne dit pas d'où part le colis : c'est le filtre **Expédié depuis** qui compte.

Le fichier donne les ventes sur 180 jours : le bot les divise par 6 pour estimer les ventes sur 30 jours. Ces exports contiennent tes liens d'affiliation, ils ne sont donc jamais envoyés sur GitHub.

## 3. Régler les prix (`config.json`)

| Réglage | Par défaut | Rôle |
|---|---|---|
| `cout_pub_par_vente` | 6 € | ce que la pub (TikTok/Facebook Ads) te coûte pour 1 vente |
| `marge_nette_cible_pct` | 0.25 | 25 % de bénéfice net sur le prix de vente |
| `multiplicateur_min` | 2.5 | le prix de vente vaut au moins 2,5 × le prix d'achat |
| `frais_paiement_pct` / `frais_fixe_commande` | 3 % + 0,30 € | frais Stripe, PayPal ou Shopify Payments |
| `livraison_par_defaut` | 2,50 € | coût de livraison quand l'API ne le donne pas |
| `frais_import` | 6 € | frais ajoutés par AliExpress au paiement quand le colis part de Chine (douane 3 € + traitement 2 € + TVA) ; `--stock-europe` les met à 0 |
| `prix_achat_min` / `max` | 2 € – 40 € | fourchette de prix d'achat retenue |
| `ventes_min` | 100 | ventes minimum sur 30 jours |
| `note_min_pct` | 90 | pourcentage d'avis positifs minimum |
| `recherche_generale` | `false` | `true` = cherche aussi les meilleures ventes toutes catégories ; `false` = seulement la niche ci-dessous |
| `recherches_supplementaires` | 8 recherches cadeaux et déco | recherches lancées chaque jour (mots-clés en anglais) : fleurs en briques, boîte à musique, puzzle 3D en bois, déco… |
| `prix_barre_shopify` | `false` | mettre le prix barré dans l'export Shopify |

Formule utilisée :
`prix = (achat + livraison + frais d'import + pub + frais fixe) / (1 − frais % − marge %)`. Le prix est arrondi en X,99 et ne descend jamais sous 2,5 × le prix d'achat. Le « prix barré » vaut prix × 1,6. Il n'est **pas** mis dans l'export Shopify par défaut : en France, un prix barré doit être le prix le plus bas pratiqué dans les 30 jours avant la promo, sinon c'est une pratique commerciale trompeuse.

Les produits qui citent une marque ou une licence (LEGO, Apple, Bugatti, Disney, Pokémon, One Piece, Harry Potter…) sont signalés, mis en bas du classement, et retirés du top et de l'export Shopify : ce sont presque toujours des contrefaçons. Le bot ne lit que les titres : **regarde toujours la photo**, un vendeur peut appeler « robot mignon » un personnage de film.

## 4. Lancement automatique chaque matin (GitHub, sans ordinateur)

Le dépôt contient `.github/workflows/bot-quotidien.yml`. Chaque matin vers 8 h, GitHub :
1. lance le bot ;
2. **crée une « issue » avec le top 10 des produits** : tu reçois une notification dans l'appli GitHub et par e-mail ;
3. garde le rapport complet et le fichier `shopify_import.csv` à télécharger pendant 30 jours (onglet **Actions** → le lancement du jour → **Artifacts**) ;
4. avec les vraies clés, publie aussi les résultats dans la branche **`resultats`** du dépôt : Claude les y lit pour créer les meilleures fiches dans ta boutique, en brouillon.

Sans clés AliExpress, il tourne en **mode démo** (produits d'exemple).

**Ajouter tes clés (une seule fois)** : sur GitHub, dans ton dépôt → **Settings** → **Secrets and variables** → **Actions** → **New repository secret**. Crée ces 3 secrets :

| Name | Valeur |
|---|---|
| `ALI_APP_KEY` | ton App Key |
| `ALI_APP_SECRET` | ton App Secret |
| `ALI_TRACKING_ID` | ton Tracking ID |

Personne ne peut relire ces secrets, même pas toi après les avoir enregistrés.

**Le lancer à la main** : onglet **Actions** → **Produits gagnants du jour** → **Run workflow**. Tu peux y taper des mots-clés.

**Sur un ordinateur**, tu peux aussi le lancer chaque jour avec cron (Linux, Mac) :
```
0 8 * * * cd /chemin/vers/bot-dropshipping && python3 bot.py --pages 3
```

## Temu

Temu n'a **pas d'API publique** pour ses produits, et ses conditions d'utilisation interdisent d'aspirer son site (scraping). Le bot ne le fait donc pas. Pour comparer les prix, regarde Temu à la main pour les produits du top 10.

## À savoir avant de vendre (France / UE)

- **Ne revends jamais de copies de marques** (AirPods, Nike, Disney…). C'est de la contrefaçon, et le bot les signale.
- **Commande d'abord un échantillon** pour vérifier la qualité et le délai de livraison.
- Affiche des **délais de livraison réalistes**, car AliExpress met souvent 7 à 20 jours.
- Le client a **14 jours pour se rétracter**. Prévois des CGV, des mentions légales et une politique de retour.
- Les produits électriques et les jouets doivent porter le **marquage CE**.
- Déclare ton activité (micro-entreprise par exemple) dès que tu vends régulièrement.
