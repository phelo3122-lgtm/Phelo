# Bot « produits gagnants » AliExpress → revente

Le bot :
1. **cherche** les produits les plus vendus sur AliExpress (triés par ventes récentes), par mot-clé ou par catégorie ;
2. **calcule le prix de revente** qui couvre le produit, la livraison, les frais de paiement et la pub, et qui garde ta marge ;
3. **note chaque produit sur 100** (demande, avis, bénéfice, prix « d'achat impulsif » entre 15 et 45 €) ;
4. **signale les risques** : marques déposées (contrefaçon), avis moyens, produits pas rentables ;
5. **crée 3 fichiers** dans `resultats/` :
   - `rapport.html` : le classement avec les liens fournisseurs, à ouvrir dans ton navigateur ;
   - `resultats.csv` : tout le tableau, à ouvrir dans Excel ou Google Sheets ;
   - `shopify_import.csv` : les 20 meilleurs produits, prêts à importer dans Shopify **en brouillon**.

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

## 3. Régler les prix (`config.json`)

| Réglage | Par défaut | Rôle |
|---|---|---|
| `cout_pub_par_vente` | 6 € | ce que la pub (TikTok/Facebook Ads) te coûte pour 1 vente |
| `marge_nette_cible_pct` | 0.25 | 25 % de bénéfice net sur le prix de vente |
| `multiplicateur_min` | 2.5 | le prix de vente vaut au moins 2,5 × le prix d'achat |
| `frais_paiement_pct` / `frais_fixe_commande` | 3 % + 0,30 € | frais Stripe, PayPal ou Shopify Payments |
| `livraison_par_defaut` | 2,50 € | coût de livraison quand l'API ne le donne pas |
| `prix_achat_min` / `max` | 2 € – 40 € | fourchette de prix d'achat retenue |
| `ventes_min` | 100 | ventes minimum sur 30 jours |
| `note_min_pct` | 90 | pourcentage d'avis positifs minimum |

Formule utilisée :
`prix = (achat + livraison + pub + frais fixe) / (1 − frais % − marge %)`. Le prix est arrondi en X,99 et ne descend jamais sous 2,5 × le prix d'achat. Le « prix barré » vaut prix × 1,6.

## 4. Le lancer automatiquement chaque jour (optionnel)

Linux ou Mac (`crontab -e`), tous les jours à 8 h :
```
0 8 * * * cd /chemin/vers/bot-dropshipping && python3 bot.py --pages 3
```
Sous Windows, utilise le Planificateur de tâches.

## Temu

Temu n'a **pas d'API publique** pour ses produits, et ses conditions d'utilisation interdisent d'aspirer son site (scraping). Le bot ne le fait donc pas. Pour comparer les prix, regarde Temu à la main pour les produits du top 10.

## À savoir avant de vendre (France / UE)

- **Ne revends jamais de copies de marques** (AirPods, Nike, Disney…). C'est de la contrefaçon, et le bot les signale.
- **Commande d'abord un échantillon** pour vérifier la qualité et le délai de livraison.
- Affiche des **délais de livraison réalistes**, car AliExpress met souvent 7 à 20 jours.
- Le client a **14 jours pour se rétracter**. Prévois des CGV, des mentions légales et une politique de retour.
- Les produits électriques et les jouets doivent porter le **marquage CE**.
- Déclare ton activité (micro-entreprise par exemple) dès que tu vends régulièrement.
