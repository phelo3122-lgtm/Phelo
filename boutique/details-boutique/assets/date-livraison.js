/* Trouvaille : de vraies dates à la place de « 5 à 10 jours ouvrés ».
   Jours ouvrés : du lundi au vendredi, sans les jours fériés (France métropolitaine). Le jour de la commande ne compte pas.
   Sans JavaScript, le texte écrit par le serveur reste. */

const JOUR = 864e5;

/** Dimanche de Pâques, à minuit en temps universel (calcul de Meeus). */
export function paques(a) {
  const c = a % 19, s = Math.floor(a / 100), r = a % 100;
  const h = (19 * c + s - Math.floor(s / 4) - Math.floor((s - Math.floor((s + 8) / 25) + 1) / 3) + 15) % 30;
  const l = (32 + 2 * (s % 4) + 2 * Math.floor(r / 4) - h - (r % 4)) % 7;
  const n = h + l - 7 * Math.floor((c + 11 * h + 22 * l) / 451) + 114;
  return Date.UTC(a, Math.floor(n / 31) - 1, (n % 31) + 1);
}

const FIXES = ['1/1', '1/5', '8/5', '14/7', '15/8', '1/11', '11/11', '25/12'];

export function ferie(t) {
  const d = new Date(t);
  return FIXES.includes(`${d.getUTCDate()}/${d.getUTCMonth() + 1}`)
    || [1, 39, 50].includes((t - paques(d.getUTCFullYear())) / JOUR);         // lundi de Pâques, Ascension, lundi de Pentecôte
}

/** Le n-ième jour ouvré après `t`. */
export function ouvres(t, n) {
  while (n > 0) { t += JOUR; const j = new Date(t).getUTCDay(); if (j > 0 && j < 6 && !ferie(t)) n -= 1; }
  return t;
}

/** La date du jour en France, quel que soit le réglage du téléphone. */
export function aujourdhui(maintenant = Date.now()) {
  const p = Object.fromEntries(new Intl.DateTimeFormat('en', { timeZone: 'Europe/Paris', year: 'numeric', month: 'numeric', day: 'numeric' })
    .formatToParts(maintenant).map((x) => [x.type, Number(x.value)]));
  return Date.UTC(p.year, p.month - 1, p.day);
}

const ecrire = (t, o) => new Intl.DateTimeFormat('fr-FR', { timeZone: 'UTC', ...o }).format(t).replace(/(^|\s)1(?=\s|$)/, '$11er').replace(/\s/g, '\u00a0');

/** « entre le 8 et le 15 janvier » */
export function periode(t, de, a) {
  const x = ouvres(t, de), y = ouvres(t, a), meme = new Date(x).getUTCMonth() === new Date(y).getUTCMonth();
  return `entre le\u00a0${ecrire(x, { day: 'numeric', ...(meme ? {} : { month: 'long' }) })} et le\u00a0${ecrire(y, { day: 'numeric', month: 'long' })}`;
}

/** « mardi 5 janvier au plus tard » */
export const limite = (t, n) => `${ecrire(ouvres(t, n), { weekday: 'long', day: 'numeric', month: 'long' })} au plus tard`;

if (typeof HTMLElement !== 'undefined' && !customElements.get('date-livraison')) {
  customElements.define('date-livraison', class extends HTMLElement {
    connectedCallback() {
      this.revoir ||= () => { if (!document.hidden) this.maj(); };             // page restée ouverte jusqu'au lendemain
      document.addEventListener('visibilitychange', this.revoir);
      this.maj();
    }

    disconnectedCallback() { document.removeEventListener('visibilitychange', this.revoir); }

    maj() {
      const de = Number(this.getAttribute('de')), a = Number(this.getAttribute('a')), t = aujourdhui();
      const texte = !a ? '' : de ? periode(t, de, a) : limite(t, a);
      if (texte && texte !== this.textContent) this.textContent = texte;
    }
  });
}
