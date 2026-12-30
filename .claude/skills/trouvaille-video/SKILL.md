---
name: trouvaille-video
description: Crée des vidéos verticales TikTok, Reels et Shorts pour vendre les produits de la boutique Shopify Trouvaille (dropshipping). Fait des diaporamas animés à partir des photos produit et monte les clips filmés à l'iPhone (accéléré, textes, coupes, écran final « lien en bio », conversion HDR). Ajoute voix off IA, musique et bruitages libres de droits, propose accroches, légendes et hashtags, et prépare le tournage et le plan de publication. Analyse aussi les TikToks envoyés (lien, vidéo ou captures) pour s'en inspirer ou améliorer les résultats. Utilise ce skill dès que l'utilisateur parle de vidéo, TikTok, Reels, Shorts, montage, accroche, légende, hashtag, filmer ou publier un produit, envoie des clips ou un lien TikTok, ou demande comment faire des vues, percer sur les réseaux ou faire connaître la boutique, même sans dire « vidéo ».
---

# Vidéos Trouvaille

Trouvaille vend des cadeaux et objets déco sur Shopify. Les vidéos courtes
(TikTok d'abord, puis Reels et Shorts) sont sa principale source de visiteurs
gratuits. L'utilisateur est débutant et filme à l'iPhone. Claude fabrique la
vidéo finale et l'utilisateur n'a plus qu'à la publier.

À livrer chaque fois :
- un **MP4 vertical prêt à publier** ;
- une **légende avec hashtags** à copier ;
- les **conseils pour la publier**.

## Parler avec l'utilisateur
Français simple, étapes courtes et numérotées, une action à la fois quand il est
dans une app. Mets en **gras** les boutons à toucher. Il ne peut pas juger une
vidéo technique : vérifie-la toi-même (étape 5) avant de l'envoyer. Rappelle-lui
de ne filmer ni son adresse, ni ses papiers, ni des personnes sans leur accord.

## Choisir le bon chemin
| Situation | Outil |
|---|---|
| Pas encore le produit en main, seulement des photos | `diaporama.py` (photos + textes + zoom), avec 3 accroches à tester |
| Vidéo soignée avec les photos du fournisseur (style préféré de l'utilisateur) | `scripts/cartes/` : photos rendues nettes, voix IA, cartes sur fond brun chocolat (`references/style-cartes.md`) |
| Carte du ciel personnalisée (ciel animé, puis affiche au mur) | `scripts/cartes/film_ciel.py` (`references/style-cartes.md`, partie « Vidéo de la carte du ciel ») |
| Carte du ciel, une date tapée à l'écran : accroche, date du calendrier, réponse à un commentaire | `scripts/cartes/film_dates.mjs` et `film_dates.py` (`references/style-cartes.md`, partie « Une date, un ciel ») : 30 s de calcul, sans rien installer |
| Plan « cinéma » en 3D réaliste d'un produit simple (affiche, cadre, bougie, vase) | `scripts/film3d/` (`references/film-3d.md`) : gratuit, mais environ une heure de calcul |
| Portrait d'animal : la vraie photo devient une aquarelle, puis l'affiche au mur | `scripts/aquarelle/` (`references/film-aquarelle.md`) : gratuit, environ 10 minutes de calcul par animal |
| Clips filmés et envoyés | `monter_clips.py` |
| Impossible d'envoyer les clips | plan de montage à faire dans TikTok (`references/tournage.md`, partie 7) |
| Vidéo finie, il manque le son | `audio.py` |
| Rien n'est filmé | liste de plans et réglages iPhone (`references/tournage.md`) |
| Un TikTok à analyser (le sien ou un modèle) | `tiktok_infos.py` + `apercu.py` (voir « Analyser un TikTok ») |

## Déroulé
1. **Trouver l'angle.** Pour qui est le produit ? Pour quelle occasion ? Quel est
   son plus beau moment à l'image ? Choisis 3 accroches dans
   `references/accroches-legendes.md` et adapte-les.
2. **Rassembler les images.** Prends les photos dans
   `boutique/produits/<produit>/` (faites avec le skill `trouvaille-produit`) ou
   les clips envoyés. Pour chaque clip :
   - `python3 scripts/apercu.py --infos clip.mov` donne la durée, l'orientation et
     le HDR ;
   - `python3 scripts/apercu.py clip.mov` donne une planche d'images, pour
     choisir `debut` et `fin` sans regarder la vidéo.
3. **Écrire la spec JSON.** Un exemple complet est en haut de chaque script.
   Règles :
   - la **1re scène ou le 1er clip est l'accroche** : le produit est visible et le
     texte affiché dès la première image ;
   - texte de 2 lignes au plus, environ 20 caractères par ligne, un mot-clé en
     `*bleu bébé*` (surligné sur une photo) ;
   - durée totale de **7 à 20 s** ;
   - la dernière image appelle à l'action (écran `texte` ou `fin` : « Lien en
     bio », prix, modèles).
4. **Générer** la vidéo (15 s de vidéo prennent environ 15 à 30 s de calcul) :
   ```
   python3 scripts/diaporama.py produit/videos/diaporama.json      # photos -> vidéo
   python3 scripts/monter_clips.py produit/videos/montage.json     # clips -> vidéo
   python3 scripts/audio.py video.mp4 --sortie finale.mp4 --bruitage pop@0 --bruitage ding@9.5
   ```
5. **Vérifier avant d'envoyer.**
   `python3 scripts/apercu.py video.mp4 --zones`, puis regarde la planche.
   Contrôle :
   - le texte est lisible, sans faute, et hors des zones rouges (cachées par
     TikTok) ;
   - le produit est net dès la première image ;
   - aucun écran noir, aucun cadrage raté, aucune marque visible.

   Corrige la spec et régénère si besoin. Pour voir un moment précis :
   `--temps 0,2.5,6`.
6. **Livrer.** Envoie le MP4 avec l'outil d'envoi de fichiers. Sur iPhone, il
   l'ouvre, touche **Partager** puis **Enregistrer la vidéo** pour l'avoir dans
   Photos. Donne ensuite, dans un bloc à copier, la légende et les hashtags, puis
   trois rappels :
   - ajouter un son de la Bibliothèque musicale commerciale dans TikTok ;
   - activer la divulgation « Votre marque » ;
   - publier vers 12 h ou entre 18 h et 22 h.
7. **Ranger.** Si la session a le dépôt, mets le JSON et le MP4 dans
   `boutique/produits/<produit>/videos/`. Ne mets jamais les clips bruts
   personnels dans le dépôt public.

## Analyser un TikTok (pour s'améliorer)
Ce que l'utilisateur peut envoyer, du plus utile au moins utile :
1. **Le lien** (dans TikTok : **Partager** → **Copier le lien**).
   `python3 scripts/tiktok_infos.py LIEN` donne la légende, le son, la durée et
   les chiffres : vues, j'aime, partages, enregistrements, en % des vues.
2. **La vidéo elle-même**, envoyée en pièce jointe. Dans TikTok : **Partager** →
   **Enregistrer la vidéo**. Si c'est bloqué, il fait un enregistrement de
   l'écran. Ensuite, `apercu.py VIDEO --images 16` montre chaque plan.
3. **Des captures** : 1re image (avec le texte), milieu, fin, puis la légende avec
   les chiffres.

Pour ses propres vidéos, demande aussi la capture des **statistiques** de la
vidéo (durée moyenne de visionnage, % regardé en entier, sources du trafic). Le
lien public ne les donne pas.

Réponds en 5 lignes au plus, une par point :
- **Accroche** : ce qu'on voit et ce qu'on lit dans les 2 premières secondes.
- **Rythme** : durée, nombre de plans, moment où le produit apparaît.
- **Texte et son** : style du texte, voix, son tendance ou son original.
- **Appel à l'action** : légende, commentaire demandé, lien.
- **Chiffres** : beaucoup de partages et d'enregistrements = un contenu qui donne
  vraiment envie. Ça sert à comparer les vidéos entre elles.

Termine par ce que Trouvaille peut **reprendre** : la structure, l'angle, le
rythme. Jamais la vidéo, la voix ou le texte mot pour mot d'un autre créateur.
Note chaque leçon en une ligne dans `references/ce-qui-marche.md` : les
prochaines vidéos partent de là.

## Styles disponibles
- Disposition des scènes de diaporama :
  - `carte` : photo arrondie sur fond flou, pour les photos larges ou carrées ;
  - `plein` : photo plein écran, pour les photos verticales ;
  - `cinema` : photo en bande entre deux bandes noires, titre sur le noir (effet
    film). Une photo large y est moins agrandie, donc plus nette, qu'en plein
    écran. `"zoom": [2.2, 1]` avec `"foyer"` fait un gros plan sur un détail puis
    un recul lent. `"centre_fin"` fait un travelling sur une photo large (le
    trio par exemple). Exemple : `boutique/produits/fleur-eternelle/videos/tiktok-3-accroches.json` ;
  - `texte` : écran uni brun, crème, sable ou bleu bébé, pour une accroche ou
    l'écran final.
- Texte :
  - `ombre` : blanc avec une ombre, pour les photos ;
  - `bandeau` : cases blanches façon TikTok, pour les vraies vidéos.
- Étiquette : pastille `bleu` (défaut, texte brun), `blanc`, `brun` ou `creme` (prix,
  nom du modèle). Les anciens noms `orange` et `marine` marchent encore (bleu et brun).
- Couleurs de la marque depuis le 21/12/2026 : brun, crème, sable et bleu bébé
  (`scripts/charte.py`, copie de celle de trouvaille-produit).
- Bruitages fabriqués par le script, libres de droits : `pop`, `clic`, `ding`,
  `whoosh`. Pour les écouter : `audio.py --essai-bruitages DOSSIER`.
- Accéléré : `"vitesse": 8` sur un clip de construction ou de déballage.

## Règles, et pourquoi
- **Rien de faux.** Pas de faux avis, de fausse réaction, de fausse urgence ni de
  caractéristique inventée. C'est une pratique commerciale trompeuse en France,
  et TikTok retire ces vidéos.
- **Musique** : seulement la bibliothèque commerciale de TikTok, ou un fichier dont
  la licence autorise l'usage commercial. Sinon la vidéo est rendue muette ou
  bloquée.
- **Pas de marques ni de personnages** dans l'image, le texte ou le son.
- **Personnes filmées** : avec leur accord, et l'accord des parents pour un
  mineur. **Contenu réaliste fait par IA** : l'étiqueter comme tel dans TikTok.
- **Photos du fournisseur** : demander l'accord du vendeur (message type dans
  `references/tournage.md`). Une vraie vidéo filmée avec l'échantillon vend
  souvent mieux.
- Tant que la boutique n'est pas ouverte, prépare les vidéos et garde-les en
  brouillon. Une vidéo qui marche sans boutique ouverte, ce sont des ventes
  perdues.

## Références
- `references/tournage.md` : format, réglages iPhone, lumière, plans par type de
  produit, diaporama sans échantillon, envoi des clips, montage dans TikTok,
  droits.
- `references/accroches-legendes.md` : accroches par angle, texte à l'écran,
  légende et hashtags, son, rythme de publication, lecture des statistiques,
  interdits.
- `references/compte-tiktok.md` : créer le compte, publier, et mettre le lien vers la
  boutique (règles vérifiées le 30/12/2026).
- `references/ce-qui-marche.md` : journal des leçons tirées des TikToks analysés.
  Lis-le avant de choisir les accroches d'une nouvelle vidéo.
- `references/style-cartes.md` : recette du style « cartes » (installation, étapes,
  règles de mise en scène, voix IA).
- `references/film-3d.md` : film en 3D réaliste d'un produit simple (Blender).
- `references/film-aquarelle.md` : film « la photo devient une aquarelle », un animal par vidéo.
- Fiche produit et photos : skill `trouvaille-produit`. Vendre plus : skill
  `trouvaille-ventes`.

Besoins : Python 3, Pillow et ffmpeg (`apt-get install -y ffmpeg` s'il manque).
Le style « cartes » demande davantage : voir `references/style-cartes.md`.
La police Inter est fournie dans `assets/polices`.
