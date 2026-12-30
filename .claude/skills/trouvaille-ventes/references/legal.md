# Rappels légaux pour vendre en ligne en micro-entreprise (France)

Ce n'est pas un avis juridique : c'est une liste pour ne rien oublier. En cas de
doute, vérifier sur service-public.fr, economie.gouv.fr (DGCCRF) et
autoentrepreneur.urssaf.fr. Les seuils changent chaque année.

## Avant d'ouvrir la boutique
- [ ] **Attestations du dossier de création** (non-condamnation et filiation,
      hébergement) : signées **au stylo sur papier**, puis scannées en couleur.
      Ne jamais conseiller de signer au doigt sur l'iPhone : le greffe refuse
      (« signés manuscritement en original »). Sans imprimante, une feuille
      blanche écrite à la main suffit : le
      [code de commerce](https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000033258093)
      accepte le « papier libre » pour la non-condamnation. L'attestation
      d'hébergement est signée par la personne qui héberge.
- [x] SIRET reçu le 30/12/2026 (ne jamais l'écrire ici : dépôt public). Début
      d'activité le 01/01/2027 : aucune vente avant.
- [ ] Compte créé sur autoentrepreneur.urssaf.fr.
- [ ] **Textes légaux** : `boutique/pages/*.md`, avec des repères `[NOM]`, `[ADRESSE]`…
      L'utilisateur les remplit et les copie avec la page privée « Tes pages légales »
      (source : `boutique/outils/pages-legales/`), puis les colle dans Shopify :
      **☰** → **Paramètres** → **Politiques**. La connexion du Shopify CLI ne donne pas
      le droit de le faire à sa place. Après un changement dans `boutique/pages/`,
      mettre à jour les `textes/*.txt` de la page.
  - **Mentions légales** ([LCEN, article 1-1](https://www.legifrance.gouv.fr/loda/article_lc/LEGIARTI000049568614)) :
    nom avec « EI », adresse, **téléphone**, e-mail, RCS, SIRET, et l'hébergeur avec son
    adresse et son téléphone. Le téléphone est visible : le dire avant.
  - **TVA** : à partir du 1er janvier 2027, la règle passe du CGI au CIBS. Écrire
    « TVA non applicable, article L. 233-3 du CIBS (ancien article 293 B du CGI) ».
    L'ancienne mention seule est tolérée jusqu'au 30 juin 2028
    ([Bpifrance](https://bpifrance-creation.fr/entrepreneur/actualites/entrepreneurs-petite-mise-a-jour-a-prevoir-vos-factures),
    [Weblex](https://www.weblex.fr/weblex-actualite/tva-et-cibs-rendez-vous-en-2027)).
  - **Garanties** : [encadré officiel](https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000045981314)
    obligatoire dans les CGV, mot pour mot. Ne pas le raccourcir ni le réécrire.
  - **Rétractation** : 14 jours et formulaire type ; exclue pour la carte du ciel
    (article L221-28), à condition de le dire avant l'achat.
  - **Médiateur** : nom, adresse et site, seulement une fois la convention signée.
  - **Fichier à imprimer** (contenu numérique ; **de côté** depuis le 30/12/2026, donc retiré des pages légales) :
    - Pas de rétractation seulement si les trois conditions de l'article L221-28, 13° sont réunies : le client demande avant
      de payer que ça commence tout de suite, il reconnaît perdre son droit, et on le lui **confirme par e-mail**. Les deux
      cases de la page (`boutique/fichier-a-imprimer/`) écrivent « Accord » dans la commande, les messages 13 et 14 de
      `service-client.md` confirment. Une commande sans « Accord » : ne rien envoyer avant d'avoir écrit au client.
    - Deuxième [encadré officiel](https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000045981318) dans les CGV (annexe à
      l'article D. 211-3), mot pour mot, à côté de celui des objets.
    - La notice européenne parle seulement des biens : la page la cache quand le format « Fichier » est choisi.
- [ ] **Notice européenne sur la garantie légale** : obligatoire depuis le 27/09/2026 pour
      tous les vendeurs, en ligne aussi
      ([économie.gouv.fr](https://www.economie.gouv.fr/node/3243617)). Fichier officiel français
      et bloc du thème dans `boutique/garantie-legale/` : ligne « Vos droits de garantie
      légale » sur les pages produit. Ne jamais modifier le fichier. Reste à la mettre
      aussi dans l'**e-mail de confirmation** (**Paramètres** → **Notifications**), en PNG ou
      JPG officiel : les e-mails n'affichent pas le SVG.
- [ ] **Médiateur de la consommation** : l'adhésion est obligatoire et payante
      (30 à 48 € pour 3 ans chez les moins chers, voir `frais.md`). SMP est sur la
      [liste officielle](https://www.economie.gouv.fr/files/files/directions_services/mediation-conso/Liste_par_secteurs_d_activit%C3%A9__M%C3%A9diateurs_conso.pdf)
      (version du 26/10/2026, vérifiée le 30/12/2026).
- [ ] **Règle de retour par défaut de Shopify** (en haut de **Politiques**) : elle affiche
      « Retours sous 14 jours ». Vérifier qu'elle ne le promet pas pour la carte du ciel.
- [ ] **Avant d'activer un produit non personnalisé** (mug, fleur, service à café) :
      bouton « renoncer au contrat ici » en deux étapes avec accusé de réception,
      obligatoire depuis le 19/06/2026 (articles L221-21 et D221-5). Pas nécessaire tant
      que seule la carte du ciel est en vente.
- [ ] **Emballages** : cotisation Citeo ou Léko si un produit vient d'un autre pays,
      confirmation écrite du fournisseur s'il est français (voir `frais.md`).
- [ ] **Plateforme agréée** choisie pour recevoir les factures électroniques (gratuit).
- [ ] Politique de confidentialité (RGPD) et bandeau cookies (réglages de
      confidentialité de Shopify).
- [ ] Politiques de remboursement et d'expédition cohérentes avec les CGV.
- [ ] Produits sans marque ni contrefaçon, nom et contact du fabricant ou du vendeur
      responsable sur la fiche et avertissements de sécurité (GPSR), marquage CE pour
      les jouets et l'électrique.

## Prix, promotions, soldes
- Prix affichés TTC (pas de TVA facturée en franchise).
- **Prix barré** = prix de référence vrai, c'est-à-dire le plus bas pratiqué sur
  la boutique pendant les 30 jours avant la réduction.
- **Soldes** : seulement pendant les périodes officielles, sur des produits en
  vente depuis au moins un mois. Le reste du temps, on parle de promotion.
- Pas de fausse urgence ni de faux stock limité.

## Avis clients
- Uniquement de vrais avis de clients. Dire si et comment ils sont vérifiés.
- Interdit d'acheter, d'inventer ou de trier les avis pour ne garder que les bons.

## Publicité et influence
- Un partenariat payé (ou un produit offert) avec un créateur doit porter la
  mention « Publicité » ou « Collaboration commerciale ».
- Une image de personne retouchée ou générée par IA, utilisée pour la pub, doit
  être signalée.
- Les e-mails de prospection seulement aux personnes qui ont accepté, avec un
  lien de désinscription (Shopify Email le gère).

## Douane sur les petits colis (depuis 2026)
- Un colis envoyé de Chine à un client paie **3 € de droit de douane par type de
  produit** (depuis le 1er juillet 2026, colis jusqu'à 150 €) **+ 2 € de frais de
  traitement** (depuis le 1er novembre 2026). Source : douane.gouv.fr, « Petits
  colis : ce qui change pour vos achats en ligne ». À revérifier : mesure transitoire.
- AliExpress l'ajoute **au paiement**, ligne « Frais d'import estimés », avec la TVA :
  environ **6 € par type de produit**. Vérifié le 26/12/2026 : un bracelet affiché 3,39 €
  + 1,99 € de livraison + 6,01 € d'import = 11,39 €. Un petit article envoyé de Chine
  n'est donc presque plus rentable.
- Ces frais visent les ventes faites avant l'arrivée du produit dans l'UE. Un produit
  **déjà stocké en Europe** n'en a pas et arrive plus vite. Vérifié en décembre 2026 : la
  fleur en briques, livrée en 4 à 8 jours, était à 13,28 € les deux, sans rien de plus.
- En pratique : filtre **« Expédié depuis »** un pays d'Europe, puis toujours prendre
  comme coût le **total de la page de paiement** pour une livraison en France.

## Produits à éviter quand on débute
Cosmétiques, compléments alimentaires, produits pour bébés de moins de 3 ans,
appareils médicaux, objets ressemblant à des armes, électrique et batteries sans
documentation CE claire, bijoux annoncés « argent 925 » (souvent faux à petit prix, et
vendre de l'argent demande une déclaration au bureau de garantie de la douane). Ces produits sont très réglementés, souvent bloqués par
les plateformes publicitaires, et risquent une saisie en douane.

## URSSAF et comptabilité
- Déclarer le chiffre d'affaires chaque mois ou chaque trimestre, **même s'il est
  à 0 €**. Pas de déclaration, c'est une pénalité.
- Cotisations vente de marchandises : environ 12,3 % du chiffre d'affaires, plus
  0,1 % de formation professionnelle. L'ACRE réduit ce taux la 1re année : elle se
  demande dans les 60 jours après le début d'activité (01/01/2027, donc avant fin février).
- **Fichier vendu par e-mail** : sans doute une prestation de services, donc environ 21,2 % au lieu de 12,4 % (15,9 % avec
  l'ACRE), d'après un [guide](https://copeps.fr/actualites/vente-produit-numerique-urssaf/). Pas de position officielle
  trouvée : poser la question à l'Urssaf (messagerie du compte, gratuit) en même temps que l'ACRE. Les marges affichées
  prennent déjà le taux le plus cher.
- Le chiffre d'affaires, c'est ce que paient les clients, pas le bénéfice. Le
  prix d'achat AliExpress n'est pas déduit.
- Tenir un **livre des recettes** (export mensuel des commandes Shopify) et un
  **registre des achats** (factures AliExpress). Garder les factures.
- La CFE (taxe locale) n'est pas due l'année de création. Ensuite, les
  micro-entreprises qui font moins de 5 000 € de chiffre d'affaires par an en
  sont exonérées (à vérifier chaque année).
- Un compte bancaire séparé est obligatoire si le chiffre d'affaires dépasse
  10 000 € deux années de suite. Il est conseillé dès le début.
- Les seuils de la micro-entreprise et de la franchise de TVA changent : les
  vérifier chaque année. Prévenir si le chiffre d'affaires s'en approche.
