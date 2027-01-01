/* Trouvaille : prépare la photo du client avant l'envoi de la commande.
   Elle est remise à l'endroit, réduite à 3000 points au plus et enregistrée en JPEG : l'envoi est rapide, et ce que le
   téléphone cache dans la photo (position GPS, modèle, date) ne part pas. Rien n'est envoyé avant « Ajouter au panier ». */

const GRAND = 3000;                                        // points, sur le plus grand côté
const TROP_PETITE = 400, PETITE = 800;                     // points, sur le plus petit côté
const LIMITE = 20 * 1024 * 1024;                           // au-delà, la boutique refuse le fichier

const lire = (fichier) => new Promise((ok, non) => {
  const adresse = URL.createObjectURL(fichier), image = new Image();
  image.onload = () => ok({ image, adresse });
  image.onerror = () => { URL.revokeObjectURL(adresse); non(new Error('illisible')); };
  image.src = adresse;
});

/** Photo choisie → { fichier JPEG prêt à envoyer, largeur et hauteur d'origine }. */
export async function preparer(fichier) {
  const { image, adresse } = await lire(fichier);
  try {
    const l = image.naturalWidth, h = image.naturalHeight, e = Math.min(1, GRAND / Math.max(l, h));
    if (!l || !h) throw new Error('illisible');
    const toile = document.createElement('canvas');
    toile.width = Math.round(l * e); toile.height = Math.round(h * e);
    const c = toile.getContext('2d');
    c.fillStyle = '#fff'; c.fillRect(0, 0, toile.width, toile.height);       // image détourée : fond blanc, pas noir
    c.imageSmoothingQuality = 'high'; c.drawImage(image, 0, 0, toile.width, toile.height);
    const jpeg = await new Promise((ok) => { toile.toBlob(ok, 'image/jpeg', 0.92); });
    toile.width = toile.height = 0;                                          // rend la mémoire au téléphone
    if (!jpeg) throw new Error('illisible');
    return { fichier: new File([jpeg], 'photo.jpg', { type: 'image/jpeg' }), largeur: l, hauteur: h };
  } finally { URL.revokeObjectURL(adresse); }
}

if (typeof HTMLElement !== 'undefined' && !customElements.get('photo-client')) {
  customElements.define('photo-client', class extends HTMLElement {
    connectedCallback() {
      if (this.case) return;
      const un = (s) => this.querySelector(s);
      this.case = un('input[type="file"]'); this.zone = un('label'); this.etat = un('[data-etat]');
      this.vignette = un('[data-vignette]'); this.cadre = un('[data-image]'); this.icone = un('[data-icone]'); this.action = un('[data-action]');
      this.case.addEventListener('change', () => this.choisie());
      this.case.addEventListener('invalid', () => { if (this.case.validity.valueMissing) this.case.setCustomValidity(this.dataset.manque || ''); });
      this.surveiller();
    }

    disconnectedCallback() { this.arret?.abort(); if (this.apercu) URL.revokeObjectURL(this.apercu); this.apercu = ''; }

    /** Shopify peut mettre l'article au panier sans la photo (coupure du réseau, par exemple) : il faut le dire au client. */
    async surveiller() {
      this.arret = new AbortController(); const { signal } = this.arret;
      try {
        const { StandardEvents } = await import('@shopify/events');           // le signal du thème après un ajout au panier
        document.addEventListener(StandardEvents.cartLinesUpdate, (e) => {
          if (e.action !== 'add' || !this.garde) return;
          e.promise?.then(({ detail }) => {
            const cle = this.case.name.slice(11, -1), produit = String(detail?.productId || '');
            const ligne = detail?.didError ? null : detail?.items?.find((x) => String(x.product_id) === produit);
            if (ligne && !/^(https?:)?\/\//.test(ligne.properties?.[cle] || '')) this.dire('Votre article est dans le panier, mais la photo n’est pas passée. Vous pouvez commander : nous vous la demanderons par e-mail. Ou retirez l’article du panier et recommencez.', true, true);
          }).catch(() => {});
        }, { signal });
      } catch { /* autre thème : la commande marche sans cette vérification */ }
    }

    dire(texte, alerte = false, panier = false) {
      this.etat.textContent = texte; this.etat.toggleAttribute('data-alerte', alerte);
      if (panier) setTimeout(() => {                                         // le panier s'ouvre par-dessus la page : le message y est écrit aussi
        const copie = this.etat.cloneNode(true); copie.classList.add('photo-client__etat--panier'); copie.setAttribute('role', 'alert');
        document.querySelector('.photo-client__etat--panier')?.remove();
        document.querySelector('#cart-drawer .theme-drawer__header')?.after(copie);
      }, 400);
    }

    mettre(fichier) {
      const liste = new DataTransfer();
      if (fichier) liste.items.add(fichier);
      this.case.files = liste.files;
    }

    montrer(fichier) {
      if (this.apercu) URL.revokeObjectURL(this.apercu);
      this.apercu = fichier ? URL.createObjectURL(fichier) : '';
      if (fichier) this.vignette.src = this.apercu; else this.vignette.removeAttribute('src');
      this.cadre.hidden = !fichier; this.icone.style.display = fichier ? 'none' : '';
      this.zone.toggleAttribute('data-pleine', Boolean(fichier));
      this.action.textContent = fichier ? 'Changer de photo' : 'Choisir une photo';
    }

    async choisie() {
      const brut = this.case.files[0];
      if (!brut) { if (this.garde) this.mettre(this.garde); return; }        // fenêtre refermée sans choisir : on garde l'ancienne
      const tour = (this.tour = (this.tour || 0) + 1);
      this.case.setCustomValidity('La photo se prépare, encore un instant.');
      this.dire('On prépare votre photo…');
      let texte = '', alerte = false, prete = null;
      try {
        const p = await preparer(brut), petit = Math.min(p.largeur, p.hauteur);
        if (petit < TROP_PETITE) { texte = `Cette photo est trop petite pour être imprimée (${p.largeur} × ${p.hauteur} points). Prenez l’originale, dans les photos du téléphone.`; alerte = true; }
        else {
          prete = p.fichier;
          if (petit < PETITE) { texte = 'La photo est un peu petite. Si vous avez l’originale, prenez-la : le portrait sera plus précis.'; alerte = true; } else texte = 'Photo ajoutée ✓';
        }
      } catch (e) {
        texte = 'Cette photo ne s’ouvre pas ici. Essayez une photo JPG ou PNG, ou faites-en une capture d’écran.'; alerte = true;
      }
      if (tour !== this.tour) return;                                        // une autre photo a été choisie entre-temps
      if (prete && prete.size > LIMITE) { prete = null; texte = 'Cette photo est trop lourde. Essayez-en une autre.'; alerte = true; }
      this.case.setCustomValidity('');
      if (prete) this.garde = prete; else if (this.garde) texte += ' La photo d’avant est toujours là.';
      this.mettre(this.garde || null); this.montrer(this.garde || null); this.dire(texte, alerte);
      this.dispatchEvent(new CustomEvent('photo:prete', { bubbles: true, detail: { adresse: this.apercu } }));   // la barre d'achat montre la photo (bouton-suivi.js)
    }
  });
}
