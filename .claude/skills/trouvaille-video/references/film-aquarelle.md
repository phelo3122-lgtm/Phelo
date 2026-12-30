# Film « la photo devient une aquarelle » (portrait d'animal)

Un seul plan de 14 s : la vraie photo de l'animal, une goutte d'eau tombe sur le museau, la photo se dilue et laisse
l'aquarelle ; le ciel s'ouvre derrière, les vraies étoiles s'allument, le nom et la phrase s'écrivent ; la caméra recule dans
une pièce au soleil, avec la petite photo d'origine posée contre le cadre ; dernière question : « Et le tien, il s'appelle
comment ? ». Fait ici, gratuit, environ 10 minutes de calcul par animal.

L'affiche du film est **exactement** celle que recevrait le client : la peinture sort de l'outil des commandes
(`boutique/carte-du-ciel/portrait/`), couche par couche.

## Quand s'en servir
- Lancer ou relancer le portrait d'animal : un animal différent par vidéo (chien, chat, pelage clair, pelage sombre).
- L'animal de l'utilisateur, ou celui d'une personne qui donne son accord écrit en commentaire ou par message. Jamais la photo
  d'un client sans son accord, et jamais sa photo dans le dépôt.
- Une photo libre de droits : licence CC BY ou plus libre, auteur cité dans la légende.

## Réglages
Un seul fichier, `film.json`, dans un dossier de travail hors du dépôt (`$FILM_AQUARELLE`). Deux exemples complets :
`boutique/produits/portrait-animal/videos/ruby.json` (chien) et `caramel.json` (chat).

| Réglage | Rôle |
|---|---|
| `affiche` | photo, nom, phrase, ville, date, heure, couleur, comme pour une commande (`cadre` : garder une partie de la photo) |
| `nette` | zone de la photo rendue nette (×4) : la tête et ce qu'on voit au début, en points de la photo |
| `tirage` | x, y et largeur du morceau de photo montré sur le petit tirage |
| `place_tirage`, `taille_tirage` | où il est posé (mètres) et sa taille. Phrase longue : un peu plus à gauche et plus petit (0.84), sans toucher les livres |
| `jouet` | `balle` (chien) ou `pelote` (chat) |
| `goutte` | où tombe l'eau : le museau, en unités de l'affiche (2480 de large) |
| `camera` | temps, largeur vue, centre x, haut de l'affiche à l'écran, puis trois angles |
| `titres`, `voix` | textes à l'écran et phrases, avec leur début |

## Étapes
Trois Python à part : celui du portrait (`PEINTURE`, voir le README du portrait), celui des vidéos « cartes » (`CINE`) et celui
de Blender (`BLENDER`, voir `film-3d.md`). Dans `scripts/aquarelle/` :
1. Mettre `film.json` et la photo dans le dossier. `PEINTURE plan.py` : le nom doit rester au-dessus de 1480 à l'écran, la
   goutte sur le museau.
2. `CINE ../cartes/nettete.py MODELES photo.jpg $FILM_AQUARELLE/photo-x4.png g h d b` (zone `nette`, 1 à 2 min).
3. `PEINTURE couches.py` (1 min, + 40 s et 8 Go de mémoire la première fois pour découper l'animal), puis
   `PEINTURE champs.py` (10 s). Si on change `nette` ou `tirage` : `couches.py photo` puis `champs.py photo` (5 s en tout).
4. La pièce. Le premier film : `BLENDER decor.py couches` puis `decor.py papier` (8 min en tout). Les suivants : copier les
   `.npy` de `decor/`, refaire seulement `couches --quoi tirage`, et si le jouet ou la place du tirage change
   `--quoi tirage,balle,cadre,meuble` et `papier` (5 min). Puis `BLENDER exr_npy.py`. En attendant, on peut déjà regarder le
   début du film avec le dossier `decor/` d'un autre animal.
5. `PEINTURE film.py images ctl 0 1.3 1.6 2.6 4.5 6 8.6 10.5 13.5` : regarder les images en grand.
6. `CINE ../cartes/voix_ia.py dire …` puis `ecouter`, ranger les bonnes prises en `01.wav`, `02.wav`…, et
   `CINE son.py piste VOIX son.wav`.
7. `PEINTURE film.py film image.mp4` (2 min 30), `CINE son.py final image.mp4 son.wav video.mp4`, puis
   `apercu.py --zones` et un essai compressé comme TikTok (`style-cartes.md`).

## Version carrée pour la fiche produit
Même film, sans titres ni voix, cadré pour un carré (`"carre": true`, exemple `ruby-fiche.json`) : une vidéo verticale agrandirait
toute la galerie sur téléphone. Elle réutilise les couches du film vertical (mêmes horaires), donc seulement 2 min 30 de calcul :
un dossier avec des liens vers `couches/`, `niveaux/` et `decor/`, et son propre `film.json`. L'écran visible va de y = 420 à 1500.
Image d'aperçu : 1,4 s, moitié photo, moitié aquarelle. Envoi avec `fiche.py` (skill `trouvaille-boutique`), en 2ᵉ position.

## Ce qui a demandé plusieurs essais
- **L'eau** : une limite nette qui avance est plus belle qu'un fondu. Le bord bombé fait loupe et accroche la lumière, vif sur
  l'animal, discret sur le fond (sinon on voit un fil).
- **La photo d'origine reste à l'image** (petit tirage contre le cadre) : même sans avoir vu le début, on comprend.
- **Titre jamais sur la tête ni sur les oreilles** : commencer plus large, ou laisser la photo se prolonger en haut. Le script le
  fait, en flou, avec le décor seulement (sinon une patte coupée par le bord « coule »).
- **L'animal entier pendant que son nom s'écrit** : le regarder dans les yeux à ce moment-là compte plus qu'un nom très gros.
- **Couleurs** : le logiciel qui rend la photo nette les décale un peu (une ligne se voyait sur le mur) ; `couches.py` les remet.
- Lumière de matin et pièce claire : le blanc du papier ressort mieux que la nuit, et ça change du film des étoiles.
- L'image −1 de Blender doit garder la vue unique des couches : sinon le cadre et le meuble sortent vides.

## Honnêteté
- À l'écran : « Affiche vendue sans cadre ». Toujours « façon aquarelle », jamais « peint à la main ».
- Légende : portrait réalisé par ordinateur à partir de la photo, images de synthèse, nom et date inventés pour l'exemple, auteur
  de la photo, voix IA (Kokoro, données SIWIS, CC BY 4.0). Dans TikTok : **Contenu généré par l'IA** et **Votre marque**.
