# Rédiger une fiche produit Trouvaille

Ton : français simple, chaleureux, phrases courtes, et **« vous »**, comme le thème, la carte
du ciel et les mugs (la fiche fleur dit encore « tu » : à reprendre). La boutique vend des
« trouvailles » : cadeaux et objets déco originaux, pour un public large (pas que des
jeunes : les personnes âgées achètent des cadeaux aussi).

## Titre (≤ 70 caractères)
Formule : **[objet clair] + [ce qui le rend spécial] + [détail utile]**.
- ✅ `Fleur éternelle en briques sous cloche – à construire`
- ✅ `Lampe lune 3D rechargeable – 16 couleurs`
- ❌ Copier le titre AliExpress (« 9 types de jouets de construction en forme de
  fleurs avec housses… ») : illisible et plein de mots-clés.
- ❌ Toute marque ou personnage (Lego, Disney…), même « compatible » ou « style ».
  Lancer `scripts/marques.py` sur le titre, la description et les balises.

## Description (structure qui marche sur mobile)
```
[Accroche émotionnelle d'une ligne + 1 emoji]
[2 phrases : ce que c'est et pourquoi c'est un bon cadeau / utile]

✔️ [Bénéfice 1]
✔️ [Bénéfice 2]
✔️ [Bénéfice 3]
✔️ [Bénéfice 4]

[Les modèles / variantes, et l'offre groupée s'il y en a une 🎁]

📦 [Contenu de la boîte, uniquement ce qui est vérifié]
🚚 [Délai de livraison réaliste, ex. « Livraison suivie en 7 à 12 jours ouvrés »]
```
Exemple réel (fleur éternelle) :
> Une fleur qui ne fane jamais 🌹
> À construire soi-même, puis à exposer sous sa cloche transparente. Le cadeau parfait
> pour un anniversaire, la Saint-Valentin, la fête des mères ou juste pour faire plaisir.
>
> ✔️ Cloche transparente + socle inclus
> ✔️ Activité relaxante à faire seul ou à deux
> ✔️ Décoration élégante pour chambre, salon ou bureau
> ✔️ Aucun entretien, elle reste belle pour toujours
>
> 3 modèles au choix : roses rouges, pivoine rose ou fleurs roses. Ou le trio pour faire 3 heureux 🎁

## Ne jamais inventer
Taille, nombre de pièces, matière, autonomie, certification : **seulement si c'est
lu sur la page fournisseur** (images de description, « Caractéristiques ») ou mesuré
par l'utilisateur. Si une info manque pour un modèle, l'omettre pour tous ou demander
au vendeur (message type en anglais : `Hello, how many pieces for model M3121? And what
is the size (cm)? Thank you`). Exemple vécu : 151 pièces (M3118) et 157 (M3120)
connus, M3121 inconnu → on n'a pas affiché les pièces dans les visuels.

## Variantes et lots
- Nom d'option clair : `Modèle`, `Couleur`, `Taille`.
- Valeurs en français simple (« Roses rouges », pas « M3118 »).
- Lot (« Le trio (les 3 modèles) ») : augmente le panier moyen. Prix calculé avec
  `scripts/prix.py --lot 3`. Réduction réelle par rapport à l'achat séparé : on peut
  l'écrire (« 3 pour 44,99 € au lieu de 59,97 € séparément ») car les deux prix sont
  vraiment pratiqués en même temps.

## Prix : règles légales (France)
- Prix TTC, en euros. Pas de TVA facturée (franchise : « TVA non applicable, article L. 233-3 du CIBS,
  ancien article 293 B du CGI » dans les CGV).
- **Prix barré** uniquement s'il correspond au **prix le plus bas pratiqué sur la
  boutique pendant les 30 jours précédents**. Une nouvelle boutique n'a donc pas de
  prix barré au lancement. Pas de fausse urgence (« plus que 2 ! » inventé, compte à
  rebours qui se relance) : pratique commerciale trompeuse.

## Sécurité du produit (règlement européen GPSR)
Pour un produit vendu en ligne dans l'UE, la fiche doit permettre d'identifier le
produit et afficher les avertissements utiles. Reprendre de la page fournisseur
(section « Déclaration de conformité » / « Informations sur la conformité ») :
fabricant et personne responsable dans l'UE quand ils sont indiqués, référence du
modèle, avertissements. Pour les jouets et briques : âge conseillé (ex. 14 ans et +)
et l'avertissement petits éléments :
> ⚠️ Ne convient pas aux enfants de moins de 3 ans. Petits éléments : risque d'étouffement.

Le marquage CE est obligatoire pour les jouets : s'il n'est pas visible (photos de
la boîte, avis), le signaler à l'utilisateur comme risque.

## Référencement (SEO)
- Titre SEO (≤ 60 car.) : `Fleur éternelle en briques sous cloche | Trouvaille`
- Méta-description (≤ 155 car.) : bénéfice + occasion + livraison.
  Ex. `Une fleur en briques qui ne fane jamais, livrée avec sa cloche. Le cadeau
  original pour la Saint-Valentin ou un anniversaire. Livraison suivie.`
- Texte alternatif des photos : description simple (« Fleur roses rouges en briques
  sous cloche transparente »).
- Balises (tags) : 3 à 6 mots simples (`cadeau`, `saint-valentin`, `décoration`).

## Visuels conseillés pour chaque produit (ordre de la galerie)
1. Photo principale du modèle le plus vendeur (recadrée, sans interface).
2. Une photo par variante.
3. Visuel `accroche` (bénéfice + occasions).
4. Visuel `modeles` si plusieurs variantes ou un lot.
5. Visuel `etapes` si le produit s'utilise ou s'assemble.
6. Visuel `liste` (contenu de la boîte / caractéristiques **vérifiées**).
7. Plus tard : vraies photos de l'utilisateur avec l'échantillon reçu (les plus
   convaincantes).
