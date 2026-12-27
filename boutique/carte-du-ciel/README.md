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
- `mise_en_scene.py` fait les photos de la fiche produit : `seule` (une affiche encadrée), `trio` (les 3 couleurs), `tailles` (les 3 formats et leurs prix) `detail` (gros plan sur les étoiles), `legende` (ce qu'il y a sur l'affiche) et `photo` (les mises en page avec une photo).
- La vidéo TikTok se fait avec `.claude/skills/trouvaille-video/scripts/cartes/film_ciel.py`.

Avant d'imprimer : relire les noms, la date, la ville **et le pays** affichés par le programme.
Ne jamais mettre dans ce dépôt les noms ou les fichiers d'un client : il est public.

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

**Pas encore proposé sur la fiche** (27/12/2026). Pour recevoir la photo, il faut un champ fichier
`properties[Photo]` dans le formulaire du produit : Shopify le permet
([page produit](https://shopify.dev/docs/storefronts/themes/architecture/templates/product/overview),
[panier](https://shopify.dev/docs/api/ajax/reference/cart)). Le bloc du thème ne sait faire que du texte
et des cases à cocher : créer un bloc à part. L'article peut entrer au panier même si l'envoi du fichier
échoue : le vérifier, et le tester avec la commande d'essai. À compléter avant : le texte sur la vie privée.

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
- Coordonnées des villes : GeoNames, CC BY 4.0, par le paquet `geonamescache`.
- Polices : Instrument Serif et Inter, SIL Open Font License (`polices/`).
