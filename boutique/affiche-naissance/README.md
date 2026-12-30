# Affiche de naissance : la Lune de ce jour-là

La vraie Lune à la date et à l'heure de la naissance (phase, cratères et lumière du Soleil calculés), entourée
des 30 étapes de son cycle, avec le prénom, la date, l'heure, le poids et la taille. Imprimée par TPOP.

```
pip install numpy pillow skia-python ephem geonamescache tzdata
python3 affiche_naissance.py --prenom Jade --ville Lyon --date 2024-08-15 --heure 6:42 \
    --poids "3,280 kg" --taille "49 cm" --style brun --format A2 --sortie commande.png
```
- `--style` : `brun`, `creme` ou `bleu`. `--format` : `A4`, `A3` ou `A2`, à 300 points par pouce.
- Heure, poids, taille et phrase sont facultatifs. Sans heure, le calcul se fait à midi et rien n'est inventé
  sur l'affiche.
- Village introuvable : `--fuseau Europe/Paris --lieu "Nom du village"`.
- `python3 photos.py DOSSIER_DES_AFFICHES DOSSIER_DE_SORTIE` refait les photos de la fiche (sauf « Comment ça marche »,
  faite par `visuels.py`). Prix écrits sur la photo des tailles : à changer dans `FORMATS` si les prix changent.

## Préparer une commande de la boutique
```
python3 commande.py --prenom "Jade" --date "15/08/2024" --heure "6h42" --ville "Lyon, France" \
    --poids "3,280 kg" --taille-bebe "49 cm" --couleur "Brun" --taille "30×42 cm" --sortie DOSSIER/1001.png
```
Recopier les cases telles que le client les a écrites. Le programme lit la date, l'heure et la ville avec le même
code que la carte du ciel (il faut Node). Si une case ne va pas, rien n'est fabriqué et il dit quoi demander. Il
prévient aussi quand l'affiche sera très sombre (nouvelle Lune) et quand la date est dans le futur.
- La grande Lune a son nord en haut, comme on la voit depuis la France quand elle est au plus haut.

## Vérifié
- Phases comparées à 6 instants connus (pleines Lunes, nouvelles Lunes, éclipses de 1999 à 2026) : écart
  inférieur à 0,02° sur un cycle de 360°.
- Prénom long, heure absente, pleine Lune, nouvelle Lune (Lune sombre mais visible), jumeaux (« Louis & Alma »),
  cœur dans le prénom : lisible dans les 3 couleurs. Une lettre impossible à imprimer arrête le programme.

## Avant de vendre
- **En brouillon dans Shopify depuis le 30/12/2026** (`../produits/affiche-naissance/`) : 22,90, 32,90 et 42,90 €, mêmes
  coûts que la carte du ciel. Preuves de vente : `recherche-continue.md` du skill `trouvaille-produit`.
- La page avec les cases à remplir est dans la **copie** du thème : elle arrive en ligne avec elle.
- Attendre la fin du test (mi-mars 2027) et un « oui » avant de l'activer. Bon moment : la fête des mères.
- La fiche dit déjà que ce n'est pas une photo, et que l'affiche est sombre à la nouvelle Lune.
- À ajouter ensuite : l'aperçu en direct, comme pour la carte du ciel.
- Jamais de nom ni de fichier de client dans ce dépôt : il est public.
