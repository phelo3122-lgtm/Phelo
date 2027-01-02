# Le compte TikTok de Trouvaille

Vérifié le 30/12/2026 dans des extraits de recherche : les pages d'aide de TikTok ne sont pas lisibles depuis ce serveur.
Les noms des boutons changent souvent : demander une capture d'écran dès que l'utilisateur ne trouve pas.
C'est lui qui crée le compte et qui publie. Une étape par message.

**Compte créé par l'utilisateur le 02/01/2027 : `trouvaille.cadeaux`** (page publique vérifiée, aucune vidéo). Le même jour, il demande que Claude
publie lui-même les vidéos, avec les # : « pour tout automatiser c'est toi qui publieras les vidéos ». Règle : annoncer chaque vidéo avant
l'heure prévue, l'envoyer dans la discussion si elle n'a pas encore été vue, et la retirer s'il dit non.

## Créer le compte (gratuit, sur iPhone)
1. TikTok → **Profil** → toucher le nom en haut → **Ajouter un compte** → **S'inscrire**. Vraie date de naissance.
2. **Modifier le profil** :
   - photo : `boutique/marque/trouvaille-carre-brun.png` (lisible en rond, même en petit), à envoyer dans la discussion ;
   - nom : Trouvaille ; nom d'utilisateur conseillé : `trouvaille.cadeaux` (aucun compte à ce nom le 30/12/2026, comme
     `trouvaille.boutique` et `trouvaille.etoiles` ; `trouvaille.shop` est pris). Jamais de date de naissance ni de nom de famille ;
   - bio (80 caractères au plus) : « Donne-moi une date, je te montre le vrai ciel de ce soir-là ✨ ».
3. S'il ne veut pas que ses contacts tombent dessus : **Paramètres et confidentialité** → **Confidentialité** →
   **Suggérer ton compte à d'autres personnes** → tout couper.

## Publier une vidéo
**+** → **Importer** → la vidéo → **Suivant** → coller la légende → **Plus d'options** :
- **Contenu généré par l'IA** : oui (voix IA, images de synthèse) ;
- **Divulguer le contenu** → **Votre marque** : oui, c'est notre propre boutique ;
- pas de musique connue : seulement la bibliothèque commerciale, ou rien.

## Laisser Claude publier : Buffer (gratuit, trouvé le 30/12/2026)
Claude ne peut pas créer le compte TikTok : TikTok envoie un code sur le téléphone ou l'e-mail. Ensuite, il peut publier à la place de
l'utilisateur avec Buffer, un connecteur officiel de Claude, [inclus dans le forfait gratuit](https://buffer.com/mcp). Une étape par
message :
1. Compte TikTok créé, puis passé en compte entreprise (gratuit) : l'[aide de
   Buffer](https://support.buffer.com/articles/using-tiktok-with-buffer-oGEroY9Of2) le demande, [une autre page](https://buffer.com/tiktok)
   dit que non. Essayer d'abord sans.
2. L'utilisateur crée un compte gratuit sur buffer.com et y ajoute TikTok.
3. Il branche Buffer à Claude : carte à toucher dans la discussion (`SuggestConnectors`, `9e536e6c-e8bf-42be-bea4-ef8e02c4d848`) ou
   https://claude.ai/customize/connectors.
4. Claude programme la vidéo **après un « oui »** : légende, heure, case
   [« AI-generated »](https://support.buffer.com/articles/flagging-posts-as-ai-generated-in-buffer-V7jAnzYJ5n) cochée. Jamais de
   publication sans accord, ni de réponse automatique aux commentaires.

Cases TikTok dans Buffer, d'après [sa documentation](https://developers.buffer.com/types/TiktokPostMetadata.html) (extrait du 02/01/2027) :
`isAiGenerated` = « Contenu généré par l'IA » et `isBrandOrganic` = « Votre marque ». **Toujours les deux à oui** ; `isBrandedContent` (partenariat
payé) à non. Légende : 2 200 caractères au plus. La vidéo se donne par une adresse publique (`upload_asset`) ou en pièce jointe.
Attention au moment d'ajouter TikTok : Buffer prend le compte TikTok ouvert à ce moment-là, vérifier que c'est `trouvaille.cadeaux`.

Forfait gratuit, d'après des extraits : 3 réseaux, 10 publications en attente par réseau. La vidéo peut être
[envoyée directement](https://buffer.com/resources/api-media-uploads/) depuis le 15/12/2026. À vérifier au premier essai : la mention
« Votre marque » dans Buffer. Si elle manque, l'ajouter dans TikTok ou publier cette vidéo à la main. Metricool marche aussi
[en gratuit](https://help.metricool.com/en/article/mcp-limits-and-plan-requirements-h72jg/), en secours.

## Le lien vers la boutique (à l'ouverture, pas avant)
- Regarder d'abord dans **Modifier le profil** s'il y a une case **Site web**. Les guides se contredisent :
  [Shopify](https://www.shopify.com/fr/blog/comment-ajouter-un-lien-dans-la-bio-tiktok) parle de 1 000 abonnés,
  [SocialBee](https://socialbee.com/fr/blog/comment-ajouter-un-lien-dans-votre-biographie-sur-tiktok/) dit qu'un justificatif
  d'entreprise suffit avant ce seuil.
- Pas de case : **Paramètres et confidentialité** → **Compte** → **Vérification de l'entreprise**
  ([TikTok](https://ads.tiktok.com/help/article/how-to-register-a-business-account?lang=fr)). Gratuit. Document en couleur, quatre
  coins visibles, en JPG, PNG ou PDF, 10 Mo au plus : extrait du registre ou avis de situation Insee avec le SIRET, même nom et
  même adresse que dans le compte. Réponse en 1 à 5 jours ouvrés. L'utilisateur l'envoie lui-même à TikTok, jamais dans la
  discussion.
- En attendant : écrire l'adresse dans la bio et dans un commentaire épinglé. L'adresse de départ en `.myshopify.com` ne se retient
  pas : Shopify permet de la changer **une seule fois**, gratuitement ([aide](https://help.shopify.com/en/manual/domains) :
  **Paramètres** → **Domaines**). Choisir le nom avec l'utilisateur. L'ancienne adresse sert toujours pour l'administration et pour
  nos outils. Un vrai nom de domaine (10 à 15 € par an) attendra les premières ventes.
