# Film 3D réaliste (images de synthèse)

Pour un plan « cinéma » autour d'un produit : vraie lumière, flou d'objectif, caméra qui
se déplace dans une pièce. Tout est gratuit et fait ici, avec Blender (Cycles) sur le
processeur. Exemple complet : `scripts/film3d/`, la carte du ciel dont les étoiles sortent
de l'affiche.

## Quand s'en servir
- **Oui** : affiches, cadres, boîtes, lampes, vases, bougies, objets simples. Le produit
  reste exact, car on pose dessus le vrai visuel.
- **Non** : personnes, animaux, tissus qui bougent, produits compliqués sans modèle 3D
  (une fleur en briques, par exemple). Pour cela, il faut un générateur vidéo IA payant.
- **Animaux** : pas en 3D, mais le portrait d'animal a son propre film, fait à partir d'une vraie
  photo et de cette pièce en 3D : `film-aquarelle.md`.
- Compte plusieurs heures entre l'idée et le film, dont environ une heure de calcul. Une
  vidéo « cartes » (`style-cartes.md`) se fait beaucoup plus vite : la 3D est à garder pour
  les produits phares.

## Générateurs vidéo IA (prix relevés le 27/12/2026)
- Runway, sans abonnement : crédits prépayés à 0,01 $, achat minimum 10 $
  (https://docs.dev.runwayml.com/guides/pricing/). 5 s coûtent environ 0,45 $ avec
  Kling 3.0 standard, et 3,40 $ avec Seedance 2.5 en 1080p.
- Higgsfield, abonnements de 19 à 129 $ par mois
  (https://higgsfield.ai/blog/higgsfield-pricing-explained).
- Risque pour la vente : l'IA déforme souvent le produit (texte, forme, couleur). À garder
  pour des plans d'ambiance, jamais pour montrer le produit exact. Rien à payer sans
  l'accord de l'utilisateur.

## Installation
Python 3.13 et `pip install bpy numpy opencv-python-headless pillow OpenEXR opencolorio
skia-python scipy soundfile` dans un environnement à part (testé avec bpy 5.3.1). Pas besoin
de carte graphique.

Dossier de travail (variable `FILM3D`), hors du dépôt :
```
affiche-a2.png        l'affiche réelle (carte_du_ciel.py, format A2)
affiche-vide-a2.png   la même sans étoiles (affiche_vide.py)
mur-relief.png, mur-couleur.png        (textures.py)
objets/DiffuseTransmissionTeacup/      tasse CC0, dépôt KhronosGroup/glTF-Sample-Assets
```

## Étapes
1. `prise.py` : la prise de vue, sans Blender (taille réelle de l'affiche, chemin de la
   caméra, netteté). On peut tout y mesurer avant de calculer.
2. Un essai : `scene.py image essai-%t.png 6.0 --ech .4 --rayons 48`.
3. Un brouillon de tout le film, en petit : `scene.py suite DOSSIER $(python cles.py 4 10 21)
   --ech .25 --rayons 12 --vite` (environ 10 s par image).
4. `film.py planche DOSSIER planche.png 0 1 2.5 5 8`, puis `film.py film DOSSIER film.mp4
   --l 540`. Corriger ici : c'est rapide.
5. Le calcul final, en tâche de fond : `scene.py suite FINAL $(python cles.py) --ech 1
   --rayons 7 --vite`, soit environ 1 min par image sur 4 cœurs (7 rayons débruités
   donnent la même image que 16). Pendant le recul rapide, `--ech .7` suffit et va deux
   fois plus vite. S'il s'arrête, relancer la même commande : les images déjà faites sont
   gardées. Ne jamais en lancer deux à la fois, et supprimer les images si `prise.py` ou
   `scene.py` a changé.
6. Les passages rapides où un objet proche passe devant (feuilles, branches, anse) :
   `scene.py direct FINAL/direct 96 97 98 … --ech .75 --rayons 9 --vite`, une image calculée
   par image du film, flou de bougé compris (environ 38 s chacune). Reconstruits, ces objets
   ont des bords déchirés. `film.py` prend ces images tout seul quand elles existent.
7. `film.py film FINAL film.mp4 --carre carre.mp4 --l 1080` (environ 10 min), `son.py piste
   son.wav`, `son.py final film.mp4 son.wav sortie.mp4`, puis `mouvement.py` et
   `apercu.py --zones`.

## Version pour la fiche Shopify
- `--carre` fait en même temps un film carré, sans titres, avec seulement « Affiche vendue
  sans cadre » à la fin. Carré comme les photos : sur téléphone, la galerie prend la hauteur
  du média le plus haut, donc une vidéo verticale repousserait le titre et le prix.
- **Environ 3 Mbit/s, pas plus** : `ffmpeg -i carre.mp4 -c:v libx264 -preset slow -crf 24 -an -movflags +faststart leger.mp4`.
  Shopify suit le débit du fichier envoyé : à 16 Mbit/s il servait 9,2 Mo aux téléphones, à 3 Mbit/s il sert 4,4 Mo, sans
  différence visible à 100 % (SSIM 0,972 contre 0,981). Avec le gros fichier, un iPhone ne montrait qu'une photo.
- La vidéo se lance seule et sans le son quand on la voit (`boutique/details-boutique/`) ; en attendant, le client voit
  l'image d'attente : en choisir une belle (les étoiles autour de l'affiche).
- Envoi avec `fiche.py` (skill trouvaille-boutique) : `{"source": "film.mp4", "alt": "…",
  "apercu": "film.jpg"}` dans `images`, avec `FICHE_MEDIAS` = dossier des vidéos, qui
  restent hors du dépôt.

## Version pour la page d'accueil
1. `film.py film FINAL nu.mp4 --nu --l 1080 --crf 12` : le film vertical sans aucun titre (environ 7 min).
2. `accueil.py mobile nu.mp4 telephone.mp4` et `accueil.py carre carre.mp4 ordinateur.mp4` : boucles sans coupure
   et sans son. Sur téléphone, le bas de l'image est réservé au titre et au bouton de la page.
3. Suite dans le skill trouvaille-boutique, « Accueil avec un film ».

## Ce qui fait gagner du temps (et du réalisme)
- **Une couche par lumière** (lune, bougie, lampe, halo des étoiles…). On règle les
  intensités et les couleurs au montage, sans recalculer.
- **Peu d'images calculées** : une sur trois pendant le recul, une sur douze quand la
  caméra bouge à peine. Les autres sont reconstruites avec la carte de profondeur et le
  chemin connu de la caméra. Hors de l'image clé, la confiance doit être nulle, sinon le
  bord s'étire en rayures.
- **L'encre à part** (couche « imprime ») : les étoiles peuvent quitter le papier, puis
  revenir.
- Étoiles, flamme et poussières sont dessinées au montage, avec le même flou d'objectif.
  Un point rapide est tracé comme une seule traînée, pas comme une suite de points ni de
  morceaux (sinon on voit des pointillés ou des ronds superposés).
- Étalonnage AgX « Medium High Contrast », grain léger, vignettage léger.
- Nuit : lune bleue faible, bougie chaude. Une nuit trop claire efface les étoiles.
- La lumière d'une bougie doit avoir un rayon d'au moins 1,5 cm, sinon le cadre fait une
  ombre dure sur le mur.
- Titre crème sur les plans sombres, brun quand le mur est clair.

## Honnêteté
- L'affiche montrée est la vraie (même fichier que pour l'impression). Écrire « Affiche
  vendue sans cadre » quand un cadre est visible.
- Préciser « images de synthèse » dans la légende : la pièce n'existe pas, et les étoiles ne
  sortent pas du papier.
