# Carte du ciel personnalisée

Une affiche avec les vraies étoiles au-dessus d'un lieu, à la date et à l'heure choisies par le
client (rencontre, naissance, mariage). Le fichier est imprimé et envoyé par TPOP, en France.

![Exemple encadré](../outils/fournisseurs-sans-douane/cartes-du-ciel.jpg)

## Faire une affiche
```
pip install numpy pillow skia-python geonamescache tzdata
python3 carte_du_ciel.py --ville Paris --date 2025-02-14 --heure 21:30 \
    --noms "Léa & Tom" --phrase "Le soir où tout a commencé" \
    --style brun --format A2 --sortie commande.png
```
- `--style` : `brun`, `creme` ou `bleu`. `--format` : `A4`, `A3` ou `A2`, à 300 points par pouce.
- Une ville introuvable ou trop petite : `--lat 49.076 --lon 1.533 --fuseau Europe/Paris --lieu "Giverny"`.
- Heure inconnue : prendre 22:00 et le dire au client.
- Le programme prévient si l'heure tombe pendant un changement d'heure.
- `mise_en_scene.py` fait les photos de la fiche produit : `seule` (une affiche encadrée), `trio` (les 3 couleurs), `tailles` (les 3 formats et leurs prix) `detail` (gros plan sur les étoiles), `legende` (ce qu'il y a sur l'affiche), `photo` (les mises en page avec une photo) et `fichier` (l'e-mail et ses trois fichiers).
- La vidéo TikTok se fait avec `.claude/skills/trouvaille-video/scripts/cartes/film_ciel.py`.

## Préparer une commande de la boutique
```
python3 commande.py --prenoms "Léa ❤️ Tom" --date "14/02/2025" --heure "21h30" --ville "Paris, France" \
    --phrase "Le soir où tout a commencé" --couleur "Bleu bébé" --taille "30×42 cm" --sortie DOSSIER/1001.png
```
Recopier les cases telles que le client les a écrites. `commande.py` les lit avec **le même code que
l'aperçu** (il faut Node) : l'affiche imprimée est celle que le client a vue. Si une case ne va pas (date
impossible, ville inconnue, emoji, heure sautée au changement d'heure), rien n'est fabriqué et le programme
dit quoi demander. Ville absente de la liste : ajouter `--lat`, `--lon` et `--fuseau`.

**Commande « Fichier à imprimer »** (format de côté depuis le 30/12/2026) : `--taille "Fichier à imprimer" --sortie DOSSIER/1001`. Trois fichiers sortent en 3 secondes :
`1001-carte-du-ciel-A4.pdf`, `1001-carte-du-ciel-A3.pdf` et `1001-carte-du-ciel.jpg` (`fichiers_client.py`), à envoyer avec le
message 13 de `service-client.md`. Tout le reste sur ce format : `../fichier-a-imprimer/README.md`.

Avant d'imprimer : relire les noms, la date, la ville **et le pays** affichés par le programme.
Ne jamais mettre dans ce dépôt les noms ou les fichiers d'un client : il est public.

## L'aperçu en direct sur la fiche (`apercu/`)
Le client voit son affiche se dessiner pendant qu'il remplit les cases, avant de payer.
- `blocks/apercu-ciel.liquid` et `assets/` vont dans le thème, au même endroit. Le bloc se place après les
  cases de la fiche (`../produits/carte-du-ciel/product.carte-du-ciel.json`). Si le script ne se charge pas,
  rien ne s'affiche et la commande marche comme avant.
- Mêmes calculs que `carte_du_ciel.py`. Comparé au fichier d'impression sur 3 affiches (Paris, Sydney,
  Montréal) : écart moyen de moins de 1 sur 255 par point. **Toute retouche du dessin se fait dans les deux
  fichiers**, puis se compare à nouveau.
- Poids une fois compressé : 115 Ko à l'approche de l'aperçu, 214 Ko de villes quand le client commence à
  écrire, 122 Ko de petites communes seulement si la ville n'est pas trouvée.
- Ville sans pays : la France d'abord, sauf si une homonyme est beaucoup plus grande (Vienne = Autriche).
  Le pays et le jour de la semaine sont toujours réécrits sous l'affiche pour que le client vérifie.
- `faire_donnees.py` fabrique les étoiles, les villes et les polices ; `node essai_lecture.mjs` vérifie la
  lecture des dates, des heures et des villes.
- Sur ordinateur, ce thème défile dans `.page-wrapper` et non dans la page : à savoir pour tester.
- `blocks/date-limite.liquid` : une ligne visible seulement entre deux dates, pour une vraie date limite
  (Saint-Valentin : dernier jour le 28 janvier 2027). Elle disparaît toute seule.

## Avec une photo du client
![Sans photo, puis les 3 mises en page](avec-photo.jpg)

```
python3 carte_du_ciel.py … --photo photo.jpg --disposition centre --cadrage 0.5,0.4,1.2
```
- `--disposition` : `centre` (rond au milieu des étoiles), `coeur` (même place, en cœur) ou `haut`
  (photo en grand, ciel plus petit dessous). Les deux premières cachent le milieu du ciel, pas la troisième.
- `--cadrage x,y,zoom` : point de la photo à garder au milieu (de 0 à 1), puis zoom. Toujours regarder
  le résultat : aucun visage coupé, ni caché par le rond.
- `--teinte brun` : photo en tons bruns, utile quand ses couleurs vont mal avec l'affiche.
- Le programme remet la photo dans le bon sens, corrige les couleurs des photos d'iPhone et prévient
  si elle est trop petite (moins de 120 points par pouce). Largeur à garder après recadrage pour 150 :

| Mise en page | A4 | A3 | A2 |
|---|---|---|---|
| `centre`, `coeur` | 500 points | 700 points | 1 000 points |
| `haut` | 1 250 points | 1 750 points | 2 500 points |

- `photo_exemple.py` dessine la fausse photo de couple des exemples : aucune vraie personne.
- Une photo de client est une donnée personnelle : jamais dans ce dépôt, effacée après l'impression.

**La plus belle version** : la photo peinte à l'aquarelle devant le ciel, voir [portrait/](portrait/README.md). Elle est
devenue un produit à part (chien ou chat, en brouillon depuis le 30/12/2026), avec sa case pour envoyer la photo
(`portrait/fiche/`). Une petite carte y mène depuis la page de la carte du ciel : elle reste invisible tant que ce
produit est en brouillon.

**Une vraie photo sur la carte du ciel** n'est pas proposée sur la fiche. Si on le fait un jour (couples), reprendre la
même case photo.

## Précision
Positions comparées à Astropy pour 7 étoiles à 5 dates (Paris, Le Caire, Sydney, Montréal) :
écart maximal 0,008°. L'image montre les étoiles, les constellations et la Voie lactée. Elle ne
montre ni la Lune ni les planètes : ne pas écrire « tout le ciel » sur la fiche. L'est est à
gauche, comme sur toutes les cartes du ciel, parce qu'on regarde vers le haut.

## Prix étudiés (26/12/2026)
| Taille | Coût livré TTC | Prix de vente | Bénéfice sans pub |
|---|---|---|---|
| 21×30 cm (A4) | 10,74 € | 24,90 € | 10,03 € |
| 30×42 cm (A3) | 14,34 € | 34,90 € | 14,89 € |
| 42×59 cm (A2) | 17,34 € | 44,90 € | 20,35 € |

## Licences
- Étoiles, constellations, Voie lactée : [d3-celestial](https://github.com/ofrohn/d3-celestial),
  © Olaf Frohn, BSD 3 clauses (`donnees/LICENCE-d3-celestial.txt`). `etoiles.npz` est tiré de
  `stars.8.json` (étoiles jusqu'à la magnitude 7,4).
- Coordonnées des villes : GeoNames, CC BY 4.0, par le paquet `geonamescache`
  (générateur) et dans `apercu/assets/ciel-villes.js` et `ciel-communes.js` (aperçu et commandes).
- Polices : Instrument Serif et Inter, SIL Open Font License (`polices/`).
