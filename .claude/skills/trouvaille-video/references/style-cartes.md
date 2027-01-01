# Style « cartes » : vidéo soignée avec les photos du fournisseur

Style validé par l'utilisateur le 21/12/2026 : la version 2 de la fleur éternelle est
« beaucoup mieux » que la version 1. Utilise-le quand il n'y a que les photos du
fournisseur et qu'on veut mieux qu'un diaporama. Une vraie vidéo filmée avec
l'échantillon reste la meilleure option.

Exemple de référence : `scripts/cartes/film_cartes.py` (fleur éternelle, 3 modèles et un
trio, 15 s, 6 phrases de voix).

## Ce qui a changé entre la v1 et la v2
| Problème de la v1 (jugée « mauvaise qualité ») | Correction de la v2 |
|---|---|
| Voix Piper robotique | Kokoro, voix ff_siwis, vérifiée par Whisper small |
| Photos agrandies 1,37 fois : floues | Real-ESRGAN ×4 (`nettete.py`), puis photos toujours réduites à l'affichage |
| Effets pixel et briques : on dirait un bug | Mouvements doux : carrousel, éventail, cadre qui se dessine autour du trio |
| Fond crème, photo en bande pleine largeur | Fond foncé, cartes arrondies avec ombre, texte crème, prix en couleur vive |
| Boîte du fournisseur visible, avec sa marque | Recadrage sur le produit (zone `CROP`) |

## Couleurs (depuis le 21/12/2026)
La v2 était en bleu nuit et orange. Depuis le passage de la marque en brun, crème et bleu bébé :
- fond brun chocolat `#3B2418` avec un halo caramel derrière les cartes ;
- texte crème `#F6EEE3` ;
- bleu bébé `#9CC4E8` pour les prix, le soulignement, le cadre du trio et le point de « Trouvaille. ».
  Sur le brun, il se lit bien (environ 8:1).

Les couleurs sont en haut de `film_cartes.py` (`BRUN`, `BLEU`, `CREME`, `LUEUR`). Seule l'image change : le son de la v2 sert tel quel.

## Installation (une fois par session)
```
apt-get install -y ffmpeg libegl1 libgl1          # skia a besoin de libEGL
python3 -m venv venv-cartes
venv-cartes/bin/pip install numpy scipy opencv-python-headless skia-python uharfbuzz \
    soundfile ncnn kokoro-onnx "sherpa-onnx==1.13.8"
```
Téléchargements, chacun décompressé dans son propre dossier :

| Quoi | Adresse | Licence |
|---|---|---|
| Cinetic v3 (outils de mise en scène) | `https://github.com/Leonxlnx/cinetic/releases/download/v3.0.0/cinetic-studio.zip` | MIT |
| Real-ESRGAN (netteté), dossier `models/` | `https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesrgan-ncnn-vulkan-20220424-ubuntu.zip` | BSD-3 |
| Kokoro (voix) | `https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx` et `voices-v1.0.bin` | Apache 2.0 (voix : données SIWIS, CC BY 4.0) |
| Whisper small (vérification de la voix, 640 Mo) | `https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-whisper-small.tar.bz2` | MIT |

Lance les scripts avec `python -I`. Les outils `tempo.py` et `review.py` de Cinetic
importent leurs voisins : lance-les avec
`python -I -c "import sys, runpy; sys.path.insert(0, 'DOSSIER'); sys.argv = ['tempo.py', ...]; runpy.run_path('DOSSIER/tempo.py', run_name='__main__')"`.

## Étapes
1. **Photos nettes.** Pour chaque modèle :
   `nettete.py MODELS photo.jpg photos/<nom>-x4.png x0 y0 x1 y1`. Compte environ 70 s par
   photo. Choisis une zone qui garde le produit mais pas la boîte ni le logo du
   fournisseur.
2. **Voix.**
   - Écris 6 phrases courtes, de 2,6 s au plus chacune, avec les prix en lettres.
   - Génère-les : `voix_ia.py dire KOKORO voix "phrase 1" ...`.
   - Vérifie chaque phrase seule : `voix_ia.py ecouter WHISPER voix/*-pad.wav`.
   - Vérifie-les ensemble : `voix_ia.py piste voix 0.25,2.25,... piste.wav` puis `ecouter`.
   - Un mot mal compris ? Reformule, ajoute une pause (« ... ») ou donne les phonèmes entre
     barres. Exemple : « Une fleur... qui ne se fane jamais. »
3. **Réglages.** Dans `film_cartes.py`, adapte :
   - `MODELES`, `REGION` et `CROP` (photos et zone gardée) ;
   - `LIGNES` : environ 20 caractères au plus, une ligne à la fois ;
   - `PRIX` : le prix s'affiche en bleu bébé ;
   - `VOIX` : l'instant où commence chaque phrase ;
   - le calendrier.

   Garde les instants des mouvements juste avant chaque phrase.
4. **Contrôle.** Lance
   `CINETIC_SCRIPTS=.../cinetic-studio/scripts CARTES_PHOTOS=photos film_cartes.py images ctrl 0 2.2 7.1 10.5 14.8`,
   puis regarde les images.
5. **Fabrication.** Trois commandes :
   - `film_cartes.py film image.mp4` (1 à 2 min de calcul) ;
   - `film_cartes.py son voix son.wav` ;
   - `film_cartes.py final image.mp4 son.wav video.mp4` : son à -14 LUFS, crête vraie
     sous -1,5 dBTP.
6. **Vérification.**
   - `apercu.py video.mp4 --zones` : textes hors des zones cachées.
   - `review.py` (Cinetic) : aucune erreur.
   - `tempo.py` (Cinetic) : pas de passage immobile de plus de 1,5 s, sauf la fin.
   - Whisper sur le son final : toutes les phrases sont comprises.

## Règles de mise en scène
- **Début.** Le produit et le texte sont visibles dès la 1re image.
- **Lecture.** Un seul endroit où lire : une ligne centrée en haut (y ≈ 330), en Inter
  Medium. Cinetic refuse le demi-gras.
- **Une seule idée visuelle.** Ici, c'est un jeu de cartes : pas d'effet en plus.
- **Netteté.**
  - Une photo n'est jamais agrandie à l'écran.
  - Le flou de bougé reste court (obturateur 0,3) et n'apparaît que pendant les
    mouvements.
- **Rythme.**
  - Pendant les tenues, garde un léger mouvement : rapprochement lent ou reflet sur le
    verre.
  - La fin reste immobile 1 à 1,5 s.
- **Son.**
  - Bruitages discrets (souffles, clochettes), aucun pendant le premier mot.
  - Pas de musique dans le fichier : l'utilisateur ajoute un son de la Bibliothèque
    musicale commerciale de TikTok, avec un volume bas.
- **Publication.**
  - Active l'étiquette « Contenu généré par l'IA ».
  - Écris dans la description : « Voix IA : Kokoro, données SIWIS (CC BY 4.0) ».
  - Demande l'accord du vendeur pour ses photos (message type dans `tournage.md`).

## Vidéo de la carte du ciel (`film_ciel.py`, 26/12/2026)
Validée par l'utilisateur dès la première version envoyée : « Tout est bien ».

Même marque et mêmes règles, mais sans photo : tout est dessiné à partir de
`boutique/carte-du-ciel`. Une seule idée, un long recul sans coupe de 17 s :

1. La roue des mois recule et les étoiles tournent. À chaque « 14 » du mois, elles sont à
   leur vraie place.
2. La date se verrouille et les constellations se dessinent.
3. Les prénoms et la phrase s'écrivent.
4. L'affiche apparaît au mur, puis une naissance, puis un cadeau pour maman.
5. Les 3 affiches, le prix avec sa taille, la question, la marque.

```
export CINETIC_SCRIPTS=.../cinetic-studio/scripts
film_ciel.py images ctrl 0 2.5 4.3 6.5 8.2 13 17   # contrôle
film_ciel.py film image.mp4                        # environ 2 min avec 4 cœurs
film_ciel.py son voix son.wav                      # 6 phrases, voir plus bas
film_ciel.py final image.mp4 son.wav video.mp4
```

Phrases de voix (Kokoro, toutes comprises par Whisper) :
« Tu te souviens du soir où tout a commencé ? », « Voici le vrai ciel de ce soir-là. »,
« Avec vos prénoms, et votre phrase. », « Une rencontre... une naissance... ou un cadeau pour
maman. », « Imprimée en France, dès vingt-quatre euros quatre-vingt-dix. », « Et toi, ce serait
quelle date ? ».

- **Autre date ou autres prénoms** : changer `AFFICHES`, la date de la roue (`DATE`, `mois`,
  `tour`) et vider le dossier `CIEL_AFFICHES`. Toujours des prénoms inventés, jamais ceux d'un client.
- **À garder** : la taille sous le prix (« dès 24,90 € » est le prix du petit format) et la mention
  « Affiche vendue sans cadre ». Ne pas écrire « tout le ciel » : la Lune et les planètes n'y sont pas.
- **Titres** : ils s'effacent avant chaque mouvement de caméra, sinon ils passent devant les affiches.
- **Compression de TikTok** : à tester avant d'envoyer, surtout les 2 premières secondes :
  `ffmpeg -i video.mp4 -b:v 2200k -maxrate 3000k -bufsize 4000k essai.mp4`, puis regarder. Le premier
  filé d'étoiles (traînées courtes, étoiles fines, un ciel qui tourne à 360° par seconde) devenait
  pixelisé. Peu d'étoiles, des traînées longues d'un éclat constant et un ciel deux fois plus lent
  restent nets (écart de 30 à 35 dB).
- **Flou de bougé** : au plus 2,5 px entre deux copies de l'image. Avec 5 copies fixes, les textes
  des affiches se dédoublaient pendant les glissements.

## Une date, un ciel (`film_dates.mjs`, 30/12/2026)
On tape une date, les étoiles filent jusqu'à elle, l'affiche s'écrit. L'image vient du même code que
l'aperçu de la boutique (`boutique/carte-du-ciel/apercu/assets`) : chaque ciel est exact, et la vidéo
montre ce que le client vivra sur la fiche. 14 s de film = 30 s de calcul, sans Cinetic.

```
node film_dates.mjs FILM.json images ctrl 0 1.5 3 8        # contrôle
node film_dates.mjs FILM.json film image.mp4
python voix_ia.py dire kokoro voix "phrase 1" "phrase 2"   # « phrases » du JSON, dans l'ordre
python film_dates.py son FILM.json voix son.wav
python film_dates.py final image.mp4 son.wav video.mp4
```

Réglages et légendes dans `boutique/produits/carte-du-ciel/videos/` :

| Fichier | Pour |
|---|---|
| `donne-moi-une-date.json` | l'accroche générale : 3 dates, 3 couleurs d'affiche, 14 s |
| `ciel-du-31-decembre.json` | une date du calendrier : l'horloge avance avec le ciel, 10 s |
| `nouvel-an.json` | la même, au passé (« Tu étais avec qui ? »), pour les premiers jours de janvier |
| `saint-valentin.json` | un jeu à envoyer à son amour : une mauvaise date, « Raté… », puis la bonne, 14 s. À publier entre mi-janvier et le 28 |
| `reponse-commentaire.json` | répondre en vidéo à une date écrite en commentaire, 9 s, sans voix |

- **Une à trois étapes.** `frappe` : la date s'écrit ; `tourne` : le ciel file ; `textes` : l'affiche
  s'écrit ; `recul` : retour au mur ; `vide` : le champ se vide pour inviter à répondre.
- **Autres dates pour la même recette** : fête des grands-mères (7 mars), solstice, 14 juillet, une naissance,
  un mariage. Ne jamais nommer un événement protégé (compétition, marque) : la date suffit.
- **Réponse à un commentaire** : seulement la date et la ville que la personne a écrites. Jamais son pseudo ni
  son prénom, ni dans la vidéo ni dans ce dépôt public. Sans voix, l'étiquette « IA » n'est pas nécessaire.
- **Textes** : titre à y = 296, champ de 336 à 440, prénoms et phrase au-dessus de 1480, appel de 750 px de
  large au plus. Au-delà, TikTok les cache.
- **Changement de couleur** : une onde part du ciel. Un simple fondu rendait le titre illisible au milieu.
- **Voix** : une phrase de trois mots, seule, est mal articulée (« Donne-moi une date. » n'était pas
  comprise). La relier à la suivante par « ... », puis faire réécouter par Whisper, bruitages compris.
- **Bruit des touches** : faire écrire la date après la fin du mot important. Posé sur « la date », il rendait la phrase
  incompréhensible (Whisper entendait « l'adacte »).
- **Encodage** : `-refs 4 -level 4.2`, lisible par tous les iPhone.
- **Après l'ouverture** : remplacer le dernier titre par le prix (« Dès 24,90 € ») et l'appel par « Lien en bio ».
