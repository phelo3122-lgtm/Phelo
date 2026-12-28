---
name: trouvaille-produit
description: Crée ou améliore une fiche produit pour la boutique Shopify Trouvaille (dropshipping AliExpress ou Temu) à partir de captures d'écran iPhone. Recadre les photos, fabrique des visuels de vente aux couleurs de la marque, calcule un prix rentable (frais, URSSAF, pub), écrit titre et description en français, repère les marques déposées, juge le fournisseur et guide pas à pas dans l'app Shopify iPhone. Utilise ce skill dès que l'utilisateur veut ajouter, mettre en ligne, photographier, décrire ou fixer le prix d'un produit, envoie des captures d'un produit AliExpress, Temu ou Shopify, demande « je mets combien ? », « tu peux faire les photos ? », « c'est bon la fiche ? », « ce produit est rentable ? », ou parle de variantes, de lot, de stock ou de fournisseur, même sans dire « fiche produit ».
---

# Fiche produit Trouvaille

Trouvaille est une petite boutique Shopify de cadeaux et d'objets déco originaux,
tenue par un débutant qui travaille surtout sur iPhone. Le vendeur est une
micro-entreprise en franchise de TVA, et les produits viennent d'AliExpress
(dropshipping). Le but de ce skill : passer de quelques captures d'écran à une
fiche prête à vendre, avec des photos propres, un prix qui rapporte, un texte
honnête et des visuels qui donnent envie. L'utilisateur clique, Claude prépare tout.

Couleurs de la marque (depuis le 21/12/2026) : brun `#3B2418`, crème `#F6EEE3`,
sable `#EADDCB`, et le bleu bébé `#9CC4E8` comme **seule couleur vive** (mot clé, prix,
bouton). Le bleu est trop clair pour du texte sur le crème : il y sert de surligneur
derrière un texte brun. Jamais de texte blanc sur le bleu. Le détail est dans `scripts/charte.py`.
Polices : Inter pour les textes, Poppins Bold pour le logo, fournies dans `assets/polices`.

## Parler avec l'utilisateur
- Réponds en français simple, avec des phrases courtes et des étapes numérotées.
  Mets les boutons en **gras** et donne **une étape à la fois** quand il est dans
  une app. Il répond par une capture, et tu adaptes la suite à ce que tu vois.
- Donne le texte à copier dans un bloc par champ (titre, description, valeurs de
  variantes), parce qu'il copie-colle sur iPhone.
- Ses captures montrent parfois son adresse, son téléphone, son e-mail ou ses
  papiers. Ne recopie jamais ces informations, ni dans le chat ni dans un fichier.
  Rappelle-lui gentiment de les cacher la prochaine fois.

## Déroulé
Suis cet ordre. Saute une étape seulement si elle est déjà faite.

### 1. Rassembler les captures
Il te faut, depuis la page AliExpress : les photos des modèles, le prix de chaque
variante, la livraison (prix et délai), la note, le nombre de ventes et d'avis, les
caractéristiques (taille, nombre de pièces) et, si possible, la section
« Déclaration de conformité ». Demande seulement ce qui manque.

Les images envoyées dans le chat sont des fichiers sur le disque. Dans Claude Code,
elles sont dans `~/.claude/uploads/<session>/…-image.png` : utilise `ls -t` pour
trouver les plus récentes.

### 2. Vérifier le fournisseur et les marques
- Juge le vendeur avec `references/fournisseur.md` : note, avis, délai, stock et
  vendeur de secours.
- Passe le titre AliExpress, puis ton futur titre et ta description dans le
  détecteur :
  `python3 scripts/marques.py "titre AliExpress" "ton titre"`.
  Une marque ou un personnage (Lego, Disney, Stanley…) veut dire contrefaçon : il
  faut changer de produit, pas seulement enlever le mot.

### 3. Calculer le prix
```
python3 scripts/prix.py --achat 6.59                    # prix conseillé
python3 scripts/prix.py --achat 6.59 --livraison 1.99 --prix 19.99 --lot 3 --livraison-lot 0 --prix-lot 44.99
```
Les chiffres se lisent sur la **page de paiement** AliExpress (livraison en France), pas sur
une liste ni un export Portals. Dans `--livraison`, additionne « Frais de livraison » et
« Frais d'import estimés » : environ 6 € de plus si le colis part de Chine, 0 s'il est déjà
en Europe. Si l'import apparaît, cherche d'abord le même produit expédié depuis l'Europe.
Les fournisseurs européens déjà comparés (prix, port, conditions, bénéfices) sont dans
`references/fournisseurs-europe.md` : lis-le avant de chercher un nouveau produit.

Résume en 3 lignes : prix conseillé, bénéfice par vente sans pub et avec pub, et
coût de pub maximum par vente. Les réglages par défaut sont prudents (frais de
paiement 3 % + 0,30 €, URSSAF 12,4 %, pub 6 € par vente). Change-les avec les
options si la situation est différente, par exemple `--pub 0` pour des ventes qui
viennent seulement de vidéos gratuites.

### 4. Faire des photos propres à partir des captures
La visionneuse plein écran d'AliExpress donne un écran noir en capture. On
recadre donc la photo directement depuis la page produit.

Attention : l'image que tu vois est souvent réduite (par exemple 924 px de large
pour une vraie capture de 1170 px). Des coordonnées « à l'œil » couperaient donc
au mauvais endroit.
```
python3 scripts/recadrer.py info capture.png
python3 scripts/recadrer.py grille capture.png --sortie grille.png      # puis regarde grille.png
python3 scripts/recadrer.py couper capture.png --boite 0,255,1170,1020 --sortie 1-roses-rouges.jpg
python3 scripts/recadrer.py couper capture.png --boite … --sortie carre.jpg --carre flou
```
Regarde toujours le résultat avant de l'envoyer. Il ne doit rester ni barre
d'interface, ni texte AliExpress, ni prix, ni logo de vendeur. Nomme les fichiers
dans l'ordre de la galerie : `1-…jpg`, `2-…jpg`…

**Photos données par un fournisseur** (fichiers, pas captures) : `scripts/studio.py` découpe l'objet et le pose sur
un fond de la marque, avec son ombre. Toutes les fiches se ressemblent alors, et un lot peut être montré en entier à
partir de vraies photos du même objet. Le haut du script donne un exemple et l'adresse du modèle à télécharger (hors
du dépôt).
```
python3 scripts/studio.py produit/studio.json --modele isnet-general-use.onnx --sortie produit/
```
Donner la photo entière, pas un recadrage (une anse coupée disparaît), puis regarder les bords et l'intérieur des
anses en grand. Avant cela, vérifier que la photo n'est pas faite par IA (signes dans `references/recherche-continue.md`).

### 5. Fabriquer les visuels de vente
`scripts/visuels.py` dessine des visuels carrés de 1200 px à partir d'un fichier
JSON. Le haut du script donne un exemple complet. Il y a 4 types :

| Type | Sert à | Champs |
|---|---|---|
| `accroche` | bénéfice et occasions | `photo`, `titre`, `etiquettes` |
| `etapes` | comment ça marche (1 à 5 étapes) | `titre`, `etapes: [[titre, texte], …]` |
| `modeles` | choisir une variante, offre groupée | `modeles: [{photo, nom, prix}]` (1 à 6), `offre` |
| `liste` | contenu de la boîte, points forts vérifiés | `photo`, `titre`, `points` |

```
python3 scripts/visuels.py produit/visuels.json --sortie produit/
```
Dans un titre, les mots entre `*astérisques*` sont surlignés en bleu bébé. Un titre fait 2
lignes au plus, et chaque étiquette ou point fait 3 à 6 mots. Ouvre chaque visuel
pour vérifier le texte et le cadrage. Si une photo est mal coupée, règle
`"centre": [x, y]`. Écris seulement des informations vérifiées, sans prix barré
ni faux avis.

### 6. Écrire la fiche
Suis `references/redaction.md` : titre, description pour mobile, variantes, SEO,
avertissements de sécurité (GPSR) et règles sur les prix. Le plus important :
n'invente aucune caractéristique. Si une info manque, laisse-la de côté ou
propose le message à envoyer au vendeur.

### 7. Guider dans l'app Shopify iPhone
Suis `references/shopify-mobile.md`, une étape par message. Ce guide évite les
pièges déjà rencontrés : statut Actif par défaut, stock à 0 qui affiche
« Épuisé », option de variante liée à un « champ méta », prix barré.

### 8. Ranger et envoyer
- Si la session a le dépôt `bot-dropshipping`, range tout dans
  `boutique/produits/<nom-du-produit>/` : photos, visuels, `visuels.json` et
  `fiche.md` (titre, description, prix, coût, fournisseur, lien du vendeur de
  secours). Fais un commit et un push si c'est l'usage de la session.
- Envoie les images finales avec l'outil d'envoi de fichiers, pour qu'il les
  enregistre dans Photos et les ajoute dans Shopify.

## Règles à ne jamais oublier, et pourquoi
- **Pas de faux prix barré, pas de faux avis, pas de fausse urgence.** En France,
  ce sont des pratiques commerciales trompeuses (amendes, et boutique bloquée par
  Shopify ou les réseaux). Un prix barré doit être un vrai prix pratiqué avant,
  le plus bas des 30 derniers jours.
- **Aucune marque ni aucun personnage**, ni dans le texte, ni dans les photos.
- **Prix TTC, sans TVA facturée** : « Facturer la taxe » doit être décoché dans
  Shopify.
- **Produit en Brouillon** tant que la boutique n'a pas de SIRET, de pages
  légales et de paiements activés.
- **Jouets et petites pièces** : âge conseillé et avertissement d'étouffement dans
  la description.

## Pour aller plus loin
- Trouver de nouveaux produits sans arrêt (robot du matin, tâche programmée, variété des
  rayons, décisions déjà prises) : `references/recherche-continue.md`.
- Vidéos TikTok ou Reels du produit : skill `trouvaille-video`.
- Faire vendre (calendrier, publicité, conversion, service client) : skill
  `trouvaille-ventes`.

Les scripts ont besoin de Python 3 et de Pillow : `pip install pillow` s'il
manque. Ils marchent depuis n'importe quel dossier.
