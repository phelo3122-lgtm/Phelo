/* Trouvaille : une affiche imprimée et un fichier à imprimer n'ont ni la même livraison, ni les mêmes droits.
   Montre les textes et les cases à cocher du format choisi. Au chargement, le serveur a déjà choisi les bons. */

const FICHIER = /^fichier/i;                               // nom du format sans livraison : « Fichier à imprimer »

if (!customElements.get('selon-format')) {
  customElements.define('selon-format', class extends HTMLElement {
    connectedCallback() {
      this.zone = this.closest('.shopify-section') || document;
      this.arret = new AbortController(); const o = { signal: this.arret.signal };
      this.zone.addEventListener('change', (e) => { if (e.target.closest?.('variant-picker')) this.maj(); }, o);
      window.addEventListener('pageshow', () => this.maj(), o);                // retour en arrière : le choix est déjà fait
      this.maj();
    }

    disconnectedCallback() { this.arret?.abort(); }

    maj() {
      const choix = [...this.zone.querySelectorAll('variant-picker input, variant-picker option')];
      if (!choix.some((c) => FICHIER.test(c.value))) return;                   // un seul format en vente : rien à changer
      const format = choix.some((c) => (c.checked || c.selected) && FICHIER.test(c.value)) ? 'fichier' : 'affiche';
      for (const e of this.querySelectorAll('[data-pour]')) {
        e.hidden = ![format, 'tous'].includes(e.dataset.pour);
        for (const c of e.querySelectorAll('input')) {                         // une case cachée ne bloque pas et ne part pas avec la commande
          c.disabled = e.hidden;
          c.closest('.checkbox')?.classList.toggle('checkbox--disabled', e.hidden);
        }
      }
    }
  });
}
