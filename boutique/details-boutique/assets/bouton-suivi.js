/* Trouvaille : la barre d'achat qui suit le client.
   - Une étoile s'allume par case obligatoire remplie ; tant qu'il en manque une, le bouton mène à la suivante.
   - Quand tout est rempli, il appuie sur le vrai bouton « Ajouter au panier » : mêmes contrôles, même commande.
   - La petite image est l'affiche du client (aperçu en direct) ou la photo de son animal : c'est elle qui vole vers le panier.
   - Le prix de la version choisie est écrit ici et dans le vrai bouton.
   - Un seul ajout à la fois : pendant l'envoi (photo lourde, réseau lent), les deux boutons attendent. Sinon, deux appuis
     font deux affiches au panier. Si l'ajout échoue, le client le lit là où il a appuyé. */

const HAUTEURS = [19, 9, 17, 6, 18, 8];                                       // la forme de la petite constellation
const ETOILE = 'M0-9C.9-2.9 2.9-.9 9 0 2.9.9.9 2.9 0 9-.9 2.9-2.9.9-9 0-2.9-.9-.9-2.9 0-9Z';
const calme = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
const DELAI_ATTENTE = 700, DELAI_SECOURS = 8000;                               // ms : avant « Envoi… », et avant de rendre la main si rien n'est parti
const remplie = (c) => c.validity.valid && (c.type === 'checkbox' || c.type === 'file' || c.value.trim() !== '');

function constellation(n) {
  const x = (i) => 9 + i * 25, y = (i) => HAUTEURS[i % HAUTEURS.length];
  const traits = Array.from({ length: n - 1 }, (_, i) => `<line x1="${x(i)}" y1="${y(i)}" x2="${x(i + 1)}" y2="${y(i + 1)}"/>`);
  const etoiles = Array.from({ length: n }, (_, i) => `<g transform="translate(${x(i)} ${y(i)})"><circle r="2.2"/><path d="${ETOILE}"/></g>`);
  return `<svg viewBox="0 0 ${18 + (n - 1) * 25} 26" width="${18 + (n - 1) * 25}" height="26">${traits.join('')}${etoiles.join('')}</svg>`;
}

if (!customElements.get('bouton-suivi')) {
  customElements.define('bouton-suivi', class extends HTMLElement {
    connectedCallback() {
      const un = (s) => this.querySelector(s);
      this.zone = this.closest('.shopify-section'); this.achat = this.zone?.querySelector('.buy-buttons-block');
      if (!this.achat) return;
      this.versions = JSON.parse(un('[data-versions]').textContent);
      this.image = un('[data-image]'); this.etoiles = un('[data-etoiles]'); this.texte = un('[data-texte]');
      this.action = un('[data-action]'); this.prix = un('[data-prix]'); this.message = un('[data-message]');
      this.arret = new AbortController(); const o = { signal: this.arret.signal };

      un('button').addEventListener('click', () => this.appuyer(), o);
      for (const e of ['input', 'change']) this.zone.addEventListener(e, () => { this.dire(''); this.maj(); }, o);
      window.addEventListener('pageshow', (e) => { if (e.persisted) this.finir(); this.maj(); }, o);   // retour en arrière : les cases sont déjà remplies
      this.zone.addEventListener('photo:prete', (e) => { this.photo = e.detail.adresse; this.maj(); }, o);
      this.zone.addEventListener('apercu:pret', (e) => { clearTimeout(this.pose); this.pose = setTimeout(() => this.photographier(e.target), 520); }, { ...o, capture: true });  // après le fondu de l'aperçu
      window.addEventListener('click', (e) => this.avantLeTheme(e), { ...o, capture: true });
      this.suivreAjout(o);

      this.vus = new Map();                                                    // la barre s'efface devant le vrai bouton et devant le pied de page
      this.yeux = new IntersectionObserver((v) => { for (const x of v) this.vus.set(x.target, x.isIntersecting); this.montrer(); });
      for (const e of [this.achat, document.querySelector('footer') ?? document.querySelector('[class*="footer-group"]')]) if (e) this.yeux.observe(e);
      this.maj();
    }

    disconnectedCallback() { this.arret?.abort(); this.yeux?.disconnect(); for (const t of [this.pose, this.patience, this.secours]) clearTimeout(t); }

    get principal() { return this.achat.querySelector('add-to-cart-component button'); }

    /** Les cases obligatoires de la page, dans l'ordre. */
    get cases() { return [...this.zone.querySelectorAll('[name^="properties["][required]')].filter((c) => !c.disabled); }

    montrer() {
      const bouton = this.principal;
      this.toggleAttribute('data-visible', Boolean(bouton && !bouton.disabled) && this.vus.size > 0 && ![...this.vus.values()].some(Boolean));
    }

    maj() {
      const cases = this.cases, faites = cases.map(remplie), manque = faites.filter((f) => !f).length;
      if (this.nombre !== cases.length) { this.nombre = cases.length; this.etoiles.innerHTML = cases.length ? constellation(cases.length) : ''; }
      const points = this.etoiles.querySelectorAll('g'), traits = this.etoiles.querySelectorAll('line');
      faites.forEach((f, i) => { points[i].toggleAttribute('data-allumee', f); if (i) traits[i - 1].toggleAttribute('data-allumee', f && faites[i - 1]); });
      const etape = !manque ? 'fin' : manque === cases.length ? 'debut' : 'suite';
      this.dataset.etape = etape;
      const ecrire = (e, t) => { if (e.textContent !== t) e.textContent = t; };
      ecrire(this.action, this.attente || this.dataset[etape]);
      ecrire(this.texte, this.attente ? this.attente : etape === 'fin' ? 'Tout est prêt' : etape === 'debut' ? `${manque} cases à remplir` : manque > 1 ? `Encore ${manque} cases` : 'Dernière case');

      const choix = [...this.zone.querySelectorAll('variant-picker input:checked, variant-picker option:checked')].map((e) => e.value);
      this.version = this.versions.find((v) => v.choix.every((c) => choix.includes(c))) || this.version || this.versions[0];
      ecrire(this.prix, this.version.prix);
      this.achat.querySelector('product-form-component')?.style.setProperty('--prix-bouton', JSON.stringify(this.attente ? '' : `·\u00a0${this.version.prix}`));
      this.illustrer(); this.montrer();
    }

    /** La petite image : la photo du client, sinon son affiche, sinon la photo de la version choisie. */
    illustrer() {
      const ecrit = [...this.zone.querySelectorAll('[name^="properties["]')].some((c) => !['checkbox', 'file'].includes(c.type) && c.value.trim());
      this.sienne = this.photo || (ecrit && this.affiche) || '';
      const source = this.sienne || this.version.image, forme = this.sienne && !this.photo ? this.forme : 1;
      if (!this.image || !source || source === this.montree) return;
      this.montree = source; this.image.src = source; this.image.style.setProperty('--forme', forme);
      const racine = document.documentElement.style;
      racine.setProperty('--vol-hauteur', forme < 1 ? '84px' : '60px'); racine.setProperty('--vol-largeur', `${Math.round((forme < 1 ? 84 : 60) * forme)}px`);
    }

    /** Une copie en petit de l'affiche dessinée dans l'aperçu. */
    photographier(apercu) {
      const toile = apercu.querySelector?.('canvas'); if (!toile?.width) return;
      const petite = document.createElement('canvas'); petite.width = 180; petite.height = Math.round(180 * toile.height / toile.width);
      const c = petite.getContext('2d'); c.imageSmoothingQuality = 'high'; c.drawImage(toile, 0, 0, petite.width, petite.height);
      this.affiche = petite.toDataURL('image/jpeg', 0.88); this.forme = petite.width / petite.height; this.illustrer();
    }

    appuyer() {
      const manque = this.cases.find((c) => !remplie(c)), bouton = this.principal;
      if (this.enCours) return;
      if (manque) { this.mener(manque); return; }
      if (!bouton || bouton.disabled) return;
      bouton.dataset.puppet = 'true'; bouton.click(); bouton.dataset.puppet = 'false';        // « puppet » : le thème sait que l'animation part d'ici
      if (bouton.form?.checkValidity()) this.voler();
    }

    /** Un appui sur le vrai bouton (du doigt, au clavier ou par la barre), vu avant le thème. */
    avantLeTheme(e) {
      const c = e.target.closest?.('add-to-cart-component');
      if (!c || !this.zone.contains(c)) return;
      if (this.enCours) { e.preventDefault(); e.stopImmediatePropagation(); return; }
      if (this.sienne) c.dataset.productVariantMedia = this.sienne;            // l'image qu'il fait voler vers le panier est celle du client
      if (this.suivi && this.principal?.form?.checkValidity()) this.commencer();
    }

    /** Les signaux du thème : l'envoi est parti, il est arrivé, ou il a échoué. */
    async suivreAjout({ signal }) {
      try {
        const { StandardEvents } = await import('@shopify/events');
        document.addEventListener(StandardEvents.cartLinesUpdate, (e) => {
          if (e.action !== 'add' || !this.zone.contains(e.target)) return;
          this.parti = true; if (!this.enCours) this.commencer();
          e.promise?.then(({ detail }) => (detail?.didError ? this.rater(true) : this.finir())).catch(() => this.rater(false));
        }, { signal });
        document.addEventListener(StandardEvents.cartError, (e) => { if (this.zone.contains(e.target)) this.rater(e.code === 'INVALID'); }, { signal });
        this.suivi = true;
      } catch { /* autre thème : pas d'attente ni de message, la commande marche comme avant */ }
    }

    get avecPhoto() { return this.cases.some((c) => c.type === 'file'); }

    commencer() {
      this.finir(); this.dire(''); this.enCours = true;
      this.patience = setTimeout(() => this.attendre(this.avecPhoto ? 'Envoi de la photo…' : 'Ajout au panier…'), DELAI_ATTENTE);
      this.secours = setTimeout(() => { if (!this.parti) this.finir(); }, DELAI_SECOURS);
    }

    finir() {
      clearTimeout(this.patience); clearTimeout(this.secours);
      this.enCours = this.parti = false; if (this.attente) this.attendre('');
    }

    rater(refuse) {
      if (!this.enCours) return;                                               // déjà dit
      const photo = this.avecPhoto; this.finir();
      this.dire(refuse ? 'L’ajout au panier n’a pas marché. Réessayez dans un instant, ou écrivez-nous.' : `${photo ? 'La photo n’est pas partie' : 'L’ajout au panier n’a pas marché'}. Vérifiez votre connexion, puis réessayez.`);
    }

    /** Écrit l'attente dans la barre et dans le vrai bouton ; vide, tout redevient normal. */
    attendre(texte) {
      this.attente = texte;
      for (const e of [this, this.achat]) e.toggleAttribute('data-attente', Boolean(texte));
      const mot = [...(this.principal?.childNodes ?? [])].find((n) => n.nodeType === Node.TEXT_NODE && n.data.trim());
      if (mot && texte) { this.mot ??= mot.data; mot.data = texte; } else if (mot && this.mot) mot.data = this.mot;
      if (texte) this.principal?.removeAttribute('data-added'); else this.mot = undefined;   // pas de « ✓ » du thème tant que ce n'est pas arrivé
      this.maj();
    }

    /** Un message là où le client a appuyé : au-dessus de la barre, et à la place du message du thème près du vrai bouton. */
    dire(texte) {
      if (!texte && !this.message.textContent) return;
      this.message.textContent = texte; this.message.hidden = !texte;
      setTimeout(() => {                                                       // après le thème, qui écrit seulement « Erreur panier »
        const place = this.achat.querySelector('.product-form-text__error'); if (!place || this.message.textContent !== texte) return;
        place.classList.toggle('hidden', !texte); if (place.childNodes[2]) place.childNodes[2].textContent = texte; else place.append(texte);
      });
    }

    /** Mène à la case qui manque. Le curseur y est mis pendant le clic : c'est ce qui ouvre le clavier du téléphone. */
    mener(c) {
      const cible = c.closest('product-custom-property-component, photo-client, .accord-client') || c, aEcrire = !['checkbox', 'file'].includes(c.type);
      c.focus({ preventScroll: true });
      cible.scrollIntoView({ behavior: calme() ? 'auto' : 'smooth', block: aEcrire ? 'start' : 'center' });
      cible.classList.remove('bouton-suivi-ici'); void cible.offsetWidth; cible.classList.add('bouton-suivi-ici');
      cible.addEventListener('animationend', () => cible.classList.remove('bouton-suivi-ici'), { once: true });
    }

    voler() {
      const panier = document.querySelector('.header-actions__cart-icon');
      if (!panier || !this.image || calme()) return;
      const vol = document.createElement('fly-to-cart');
      vol.className = 'fly-to-cart--sticky'; vol.style.backgroundImage = `url("${this.image.src}")`;
      vol.useSourceSize = 'true'; vol.source = this.image; vol.destination = panier;
      document.body.append(vol);
    }
  });
}
