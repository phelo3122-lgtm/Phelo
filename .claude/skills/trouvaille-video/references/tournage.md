# Filmer et monter des vidéos produit (iPhone)

## Sommaire
1. Format qui marche
2. Réglages de l'iPhone (une seule fois)
3. Tourner : lumière, cadre, son
4. Plans à filmer (liste par type de produit)
5. Sans échantillon : vidéo avec les photos
6. Envoyer les clips à Claude
7. Monter soi-même dans TikTok (sans Claude)
8. Personnes filmées et droits

## 1. Format qui marche
- **Vertical 9:16** (1080 × 1920), 30 images/s, **7 à 20 secondes** pour une vidéo
  produit. Les vidéos courtes sont regardées jusqu'au bout, et TikTok les pousse.
- **Les 2 premières secondes décident de tout.** Mets le produit à l'écran tout de
  suite, avec une accroche écrite (voir `accroches-legendes.md`), pas de logo ni
  d'intro.
- Structure type : accroche (0–2 s) → démonstration (2–10 s) → résultat ou détail
  (10–15 s) → appel à l'action (« lien en bio ») sur la dernière image.
- Texte hors des zones cachées par TikTok : pas tout en haut (onglets), pas dans le
  bas (légende et pseudo), pas à droite dans la moitié basse (boutons).
  `apercu.py --zones` les colorie en rouge pour vérifier.

## 2. Réglages de l'iPhone (une seule fois)
Réglages → **Appareil photo** :
- **Formats** → **Le plus compatible**. Les vidéos sont alors en H.264, lisibles
  partout. On peut laisser « Haute efficacité » : les scripts lisent aussi le HEVC.
- **Enregistrement vidéo** → **1080p à 30 i/s**. C'est assez, et les fichiers
  restent légers à envoyer.
- **Vidéo HDR** → **désactivée**. En HDR, les vidéos ressortent délavées dans
  beaucoup d'apps. Les scripts convertissent quand même le HDR si besoin.
- **Grille** → activée, pour garder le produit bien droit et centré.

## 3. Tourner : lumière, cadre, son
- **Lumière** : près d'une fenêtre, en journée, sans soleil direct. Jamais de
  lampe jaune derrière le produit.
- **Fond** simple et rangé : drap ou carton blanc, table en bois, bureau propre.
  Rien de personnel dans le champ (courrier, adresse, photos de famille, écran
  allumé).
- **Stabilité** : téléphone posé (pile de livres, support), ou coudes sur la
  table. Mouvements lents.
- **Mise au point** : appui long sur le produit dans l'appareil photo pour
  bloquer la mise au point et la lumière (« Verrouillage AE/AF »).
- Nettoie l'objectif avec un tissu doux avant de filmer.
- **Son** : pour l'ASMR (déballage, briques qui s'emboîtent), filme dans une pièce
  calme et garde le son (`"garder_son": true`). Sinon on coupe le son et on met
  une musique dans TikTok.
- **Plusieurs prises courtes** (3 à 10 s) valent mieux qu'un long plan : le
  montage est plus facile et plus rythmé.

## 4. Plans à filmer
### Produit à construire (fleurs en briques, maquettes…)
1. La boîte posée, une main qui l'ouvre (2–3 s)
2. Les sachets de briques versés dans un bol (ASMR, son gardé) (2–3 s)
3. **Accéléré de la construction** : iPhone en mode **Accéléré**, posé au-dessus de
   la table pendant toute la construction, puis `"vitesse"` dans le montage
4. Gros plan des mains qui posent les dernières pièces (2–3 s)
5. La cloche posée sur la fleur, révélation lente (3 s)
6. Le résultat dans un vrai décor : étagère, table de nuit, bureau, avec un
   mouvement lent autour (3–4 s)

### Objet déco ou lumineux (lampe, veilleuse…)
1. La pièce dans le noir, puis on allume (effet « avant / après »)
2. Changement de couleurs ou de modes
3. Le produit dans 2 ou 3 pièces différentes
4. Détail : interrupteur, câble, recharge

### Cadeau (tout produit)
1. Paquet cadeau, une personne (avec son accord) qui ouvre
2. Réaction sincère. Ne jamais la jouer ni l'inventer.
3. Le produit mis en place chez la personne

### Toujours utile
- Plan « échelle » : le produit tenu en main ou à côté d'un objet connu (tasse,
  téléphone). Ça évite les déçus (« je le croyais plus grand »).
- Plan « détail » très près (texture, finitions).

## 5. Sans échantillon : vidéo avec les photos
`diaporama.py` fabrique une vidéo avec les photos du produit (fond flou, zoom
lent, textes). C'est utile pour démarrer, mais une vraie vidéo filmée vend souvent
mieux. Reprends la vraie vidéo dès que l'échantillon est arrivé.

Pour un effet « film » sans tournage, prends la disposition `cinema` : gros plan
sur un détail, recul lent jusqu'au produit entier, puis travelling sur les
modèles. Le script prévient au-delà d'un agrandissement de 2,5 fois, mais l'utilisateur
a déjà trouvé floue une photo agrandie 1,4 fois. Pour une vidéo soignée, rends d'abord
la photo nette (`scripts/cartes/nettete.py`), ne l'agrandis jamais à l'écran et
préfère le style « cartes » (`references/style-cartes.md`).

Les photos du fournisseur peuvent être protégées par le droit d'auteur. Avant de
les utiliser en publicité, demande l'accord du vendeur par la messagerie
AliExpress :
> Hello, I would like to sell your product in my online shop. May I use your product
> photos and videos on my website and social media? Thank you!

Garde sa réponse (capture d'écran).

## 6. Envoyer les clips à Claude
- Raccourcis d'abord chaque clip dans l'app Photos : **Modifier**, puis tire les
  bords de la barre en bas. Le fichier est plus léger et l'envoi plus rapide.
- Envoie les clips en pièce jointe dans la conversation, si l'app le permet.
  Sinon, Claude peut écrire le plan de montage complet pour TikTok (voir 7).
- Pour un **TikTok à analyser** :
  - le lien suffit pour les chiffres et la légende (`tiktok_infos.py`) ;
  - pour les images, **Partager** → **Enregistrer la vidéo**, puis l'envoyer ;
  - si l'enregistrement est bloqué par le créateur, utiliser
    **l'enregistrement de l'écran**. Pour l'ajouter : Réglages → Centre de
    contrôle. Puis le lancer depuis le Centre de contrôle pendant que la vidéo
    passe.
- Ne mets **pas** de vidéos brutes (rushes) avec des visages, l'intérieur de la
  maison ou des voix dans un dépôt GitHub public. Seule la vidéo finale peut y
  aller, et seulement si l'utilisateur est d'accord.

## 7. Monter soi-même dans TikTok (sans Claude)
Claude fournit le **plan de montage** : clips dans l'ordre, durée de chaque clip,
texte à l'écran, son conseillé, légende et hashtags. L'utilisateur fait ensuite :
1. TikTok → **+** → **Importer** (ou galerie) → choisir les clips dans l'ordre →
   **Suivant**.
2. Couper chaque clip (outil de découpe ou « Ajuster les clips ») selon le plan.
3. **Texte** (Aa) : écrire l'accroche, choisir le style avec fond, puis la placer
   en haut, hors des zones cachées. Régler la durée du texte pour qu'il reste sur
   le premier clip.
4. **Sons** : choisir un son de la bibliothèque commerciale (voir
   `accroches-legendes.md`).
5. **Suivant** → légende + hashtags → **Publier**.
Les noms des boutons changent selon les versions de TikTok. Adapte-toi aux
captures envoyées par l'utilisateur.

## 8. Personnes filmées et droits
- Filmer quelqu'un, c'est lui demander son accord avant de publier, surtout si on
  voit son visage ou qu'on entend sa voix. Pour un mineur, il faut l'accord de ses
  parents. Le plus simple : filmer seulement les mains.
- Pas de musique d'un artiste ajoutée hors de la bibliothèque commerciale. Pas de
  logo de marque, ni de film ou de jeu visible dans le décor.
- Une vidéo réaliste fabriquée avec l'IA (personne ou scène qui n'existe pas) doit
  porter l'étiquette « contenu généré par l'IA » de TikTok. Un diaporama de vraies
  photos avec du texte n'en a pas besoin.
- **Voix IA** : la voix doit avoir une licence qui permet la pub. Voix préférée depuis
  le 21/12/2026 : **Kokoro, voix ff_siwis** (Apache 2.0), plus naturelle que Piper.
  Écrire dans la description « Voix IA : Kokoro, données SIWIS (CC BY 4.0) ».
  Voix Piper testées le même jour :
  - « siwis » est autorisée avec « Voix IA : Piper, données SIWIS (CC BY 4.0) », mais
    elle sonne robotique ;
  - « miro » est interdite en pub ;
  - « upmc » (partage à l'identique) et « tom » (AGPL) sont à éviter ;
  - « gilles » prononce mal « an », « on », « in ».

  Une voix IA demande l'étiquette « contenu généré par l'IA ». On ne peut pas l'écouter :
  la faire retranscrire par Whisper small, phrase seule puis placée dans la piste
  complète (`scripts/cartes/voix_ia.py`). Écrire les prix en lettres
  (« dix-neuf euros quatre-vingt-dix-neuf »). Pour Piper : sherpa-onnx 1.13.8 (les
  versions 2.x n'ont plus espeak) et les voix « tts-models » publiées sur le GitHub de
  sherpa-onnx. Plus simple pour l'utilisateur : la synthèse vocale de TikTok.
