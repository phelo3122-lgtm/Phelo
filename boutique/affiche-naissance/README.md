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
- La grande Lune a son nord en haut, comme on la voit depuis la France quand elle est au plus haut.

## Vérifié
- Phases comparées à 6 instants connus (pleines Lunes, nouvelles Lunes, éclipses de 1999 à 2026) : écart
  inférieur à 0,02° sur un cycle de 360°.
- Prénom long, heure absente, pleine Lune, nouvelle Lune (Lune sombre mais visible) : lisible dans les 3 couleurs.

## Avant de vendre
- Fiche pas encore créée (28/12/2026) : l'utilisateur veut d'abord des objets plus variés. Coûts et prix : les
  mêmes que la carte du ciel. Marché : 23,90 € en A3 chez Mes Petits Souvenirs, 36,99 € en 30×40 chez
  L'Art de l'Affiche.
- La partie dans l'ombre est éclaircie pour l'impression : ne pas écrire « photo » sur la fiche.
- Dire au client né à la nouvelle Lune que son affiche sera sombre.
- Relire la licence du relief (`donnees/SOURCES.txt`).
- Jamais de nom ni de fichier de client dans ce dépôt : il est public.
