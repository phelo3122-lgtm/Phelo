/* Trouvaille : aperçu en direct de la carte du ciel, sur la fiche produit.
   Même calcul et même dessin que carte_du_ciel.py : le client voit ce qui sera imprimé.
   Les fonctions de lecture (date, heure, ville) servent aussi à préparer le fichier d'impression (commande.py). */

const RAD = Math.PI / 180;
const MOIS = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre'];
const JOURS = ['dimanche', 'lundi', 'mardi', 'mercredi', 'jeudi', 'vendredi', 'samedi'];
const EXEMPLE = { noms: 'Léa & Tom', phrase: 'Le soir où tout a commencé', date: '14 février 2025', heure: '21 h 30', ville: 'Paris, France' };
const PARIS = { lieu: 'Paris', lat: 175872 / 3600, lon: 8456 / 3600, fuseau: 'Europe/Paris', pays: 'FR' };
export const STYLES = {
  brun: { fond: '#3B2418', ciel: '#2A180F', bord: '#F6EEE3', etoile: '255,249,239', ligne: '156,196,232', texte: '#F6EEE3', second: '#CDB9A3', trait: '#9CC4E8' },
  creme: { fond: '#F6EEE3', ciel: '#3B2418', bord: '#3B2418', etoile: '255,249,239', ligne: '156,196,232', texte: '#3B2418', second: '#6B4F3A', trait: '#3B2418' },
  bleu: { fond: '#9CC4E8', ciel: '#3B2418', bord: '#3B2418', etoile: '255,249,239', ligne: '156,196,232', texte: '#3B2418', second: '#4A3022', trait: '#3B2418' },
};

/* ---------- lire ce que le client écrit ---------- */
export const simple = (s) => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase()
  .replace(/œ/g, 'oe').replace(/[-'’‘.`]/g, ' ').replace(/\s+/g, ' ').trim();

function numeroMois(mot) {
  const n = MOIS.map((m) => simple(m)).map((m, i) => (m.startsWith(mot) ? i + 1 : 0)).filter(Boolean);
  return n.length === 1 ? n[0] : 0;
}

/** « 14 février 2025 », « 14/02/2025 », « 14.02.25 », « 2025-02-14 »… → { a, m, j } ou null. */
export function lireDate(texte) {
  const t = simple(texte).replace(/\b(lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche)\b/g, ' ')
    .replace(/^\s*(le|du)\s+/, '').replace(/\b1er\b/, '1').replace(/,/g, ' ').replace(/\s+/g, ' ').trim();
  let a, m, j, r;
  if ((r = t.match(/^(\d{4})[ /]+(\d{1,2})[ /]+(\d{1,2})$/))) [a, m, j] = r.slice(1).map(Number);
  else if ((r = t.match(/^(\d{1,2})[ /]+(\d{1,2})[ /]+(\d{4}|\d{2})$/)) || (r = t.match(/^(\d{2})(\d{2})(\d{4})$/))) [j, m, a] = r.slice(1).map(Number);
  else if ((r = t.match(/^(\d{1,2}) ?([a-z]{3,}) ?(\d{4}|\d{2})$/))) { j = +r[1]; m = numeroMois(r[2]); a = +r[3]; } else return null;
  if (a < 100) a += a <= (new Date().getFullYear() % 100) + 2 ? 2000 : 1900;
  if (m > 12 && j <= 12) [j, m] = [m, j];
  if (!m || m > 12 || a < 1850 || a > 2100 || j < 1 || j > new Date(Date.UTC(a, m, 0)).getUTCDate()) return null;
  return { a, m, j };
}

/** « 21 h 30 », « 21:30 », « 9h du soir », « minuit »… → { h, min } ; vide → 22 h ; illisible → null. */
export function lireHeure(texte) {
  const t = simple(texte).replace(/^(a|vers)\s+/, '');
  if (!t) return { h: 22, min: 0, defaut: true };
  let r = t.match(/^(minuit|midi)(?: ?(et demie?|et quart|\d{1,2}))?$/);
  if (r) return { h: r[1] === 'midi' ? 12 : 0, min: !r[2] ? 0 : r[2].startsWith('et d') ? 30 : r[2].startsWith('et q') ? 15 : +r[2] };
  r = t.match(/^(\d{1,2}) ?(?:h|heures?|:)? ?(\d{2})? ?(?:min|minutes?|mn)?(?: ?(du matin|du soir|de l apres midi|am|pm))?$/) || t.match(/^(\d{2})(\d{2})$/);
  if (!r) return null;
  let h = +r[1]; const min = +(r[2] || 0);
  if (/soir|apres|pm/.test(r[3] || '') && h < 12) h += 12;
  if (r[3] === 'am' && h === 12) h = 0;
  if (h === 24 && !min) h = 0;
  return h < 24 && min < 60 ? { h, min } : null;
}

export const dateCourte = ({ a, m, j }) => `${j === 1 ? '1er' : j} ${MOIS[m - 1]} ${a}`;
export const heureCourte = ({ h, min }) => `${h} h ${String(min).padStart(2, '0')}`;

const AUTRES_PAYS = {
  angleterre: 'GB', ecosse: 'GB', 'pays de galles': 'GB', 'grande bretagne': 'GB', uk: 'GB', usa: 'US', 'etats unis d amerique': 'US', amerique: 'US',
  hollande: 'NL', reunion: 'RE', 'la reunion': 'RE', 'ile de la reunion': 'RE', guyane: 'GF', 'republique tcheque': 'CZ', tchequie: 'CZ', emirats: 'AE',
  'emirats arabes unis': 'AE', 'coree du sud': 'KR', coree: 'KR', vietnam: 'VN', congo: 'CD', 'cote d ivoire': 'CI', birmanie: 'MM', macedoine: 'MK', palestine: 'PS',
  'ile maurice': 'MU', maurice: 'MU', corse: 'FR', bretagne: 'FR', normandie: 'FR', provence: 'FR', alsace: 'FR',
};

/** Transforme le texte des villes en index { nom simplifié → villes, de la plus grande à la plus petite }. */
export function indexer(texte, index = { noms: new Map(), pays: new Map() }) {
  for (const l of texte.split('\n')) {
    const [pays, fuseau, liste] = l.split('|');
    if (!liste) continue;
    if (!index.pays.has(pays)) index.pays.set(pays, true);
    for (const v of liste.split(';')) {
      const [nom, lat, lon, pop] = v.split(',');
      const ville = { nom, lat: parseInt(lat, 36) / 3600, lon: parseInt(lon, 36) / 3600, pop: parseInt(pop, 36), pays, fuseau };
      for (const cle of new Set(nom.split('/').map(simple).concat(simple(nom)))) {
        const deja = index.noms.get(cle);
        if (deja) deja.push(ville); else index.noms.set(cle, [ville]);
      }
    }
  }
  return index;
}

let nomsPays;
export function nomPays(code) {
  nomsPays ||= new Intl.DisplayNames(['fr'], { type: 'region' });
  return nomsPays.of(code);
}

function codePays(mot, index) {
  if (AUTRES_PAYS[mot]) return AUTRES_PAYS[mot];
  if (!index.codes) index.codes = new Map([...index.pays.keys()].map((c) => [simple(nomPays(c)), c]));
  return index.codes.get(mot) || '';
}

function chercher(nom, pays, index) {
  let n = simple(nom).replace(/^st /, 'saint ').replace(/^ste /, 'sainte ').replace(/ s\/ /, ' sur ').replace(/^(l|d) /, '$1 ');
  n = n.replace(/\bst\b/g, 'saint').replace(/\bste\b/g, 'sainte').replace(/\d+/g, '').replace(/\b(er|e|eme|cedex)\b$/, '').trim();
  let ok = index.noms.get(n) || [];
  if (pays) ok = ok.filter((v) => v.pays === pays);
  if (!ok.length) return null;
  const grande = ok.reduce((x, y) => (y.pop > x.pop ? y : x));
  const fr = ok.filter((v) => v.pays === 'FR').reduce((x, y) => (!x || y.pop > x.pop ? y : x), null);
  const v = fr && fr.pop * 25 >= grande.pop ? fr : grande;                 // sans pays : la France d'abord, sauf très petite homonyme
  return { lieu: v.nom.split('/').map((x) => x.trim()).find((x) => simple(x) === n) || v.nom, lat: v.lat, lon: v.lon, fuseau: v.fuseau, pays: v.pays };
}

/** « Paris, France », « 69003 Lyon », « Londres »… → { lieu, lat, lon, fuseau, pays } ou null. */
export function lireLieu(texte, index) {
  const morceaux = texte.split(/[,;()\n]+| [-–—] /).map((x) => x.trim()).filter((x) => simple(x).replace(/\d/g, '').trim());
  if (!morceaux.length) return null;
  const fin = morceaux.length > 1 ? codePays(simple(morceaux.at(-1)), index) : '';
  let v = (!fin && morceaux.length > 1 && chercher(morceaux[0], 'FR', index)) || chercher(morceaux[0], fin, index);   // « Vienne, Isère » : un département, donc la France
  if (!v) {                                                                  // « Rome Italie », sans virgule
    const mots = simple(morceaux[0]).split(' ');
    for (let k = 1; k < mots.length && !v; k++) {
      const p = codePays(mots.slice(k).join(' '), index);
      if (p) v = chercher(mots.slice(0, k).join(' '), p, index);
    }
  }
  return v;
}

/** Heure locale du lieu → instant réel. Heure d'hiver qui existe deux fois : la première ; heure sautée : signalée. */
export function instant({ a, m, j }, { h, min }, fuseau) {
  const local = Date.UTC(a, m - 1, j, h, min);
  const f = new Intl.DateTimeFormat('en-US', { timeZone: fuseau, hourCycle: 'h23', year: 'numeric', month: 'numeric', day: 'numeric', hour: 'numeric', minute: 'numeric', second: 'numeric' });
  const decalage = (utc) => {
    const p = Object.fromEntries(f.formatToParts(utc).map((x) => [x.type, +x.value]));
    return Date.UTC(p.year, p.month - 1, p.day, p.hour, p.minute, p.second) - utc;
  };
  const avant = decalage(local - 864e5), apres = decalage(local + 864e5);
  const ok = [avant, apres].map((d) => local - d).filter((u) => u + decalage(u) === local);
  return ok.length ? { utc: Math.min(...ok), existe: true } : { utc: local - avant, existe: false };
}

/* ---------- caractères imprimables ---------- */
const COEURS = /[\u2665\u2764\u{1F493}-\u{1F49F}\u{1F90D}\u{1F90E}\u{1F5A4}\u{1F9E1}\u{1FA75}-\u{1FA77}\u{1F48C}]\uFE0F?/gu;
/** Apostrophes d'imprimerie, tous les cœurs → un cœur imprimable, espaces propres. */
export const propre = (s) => s.replace(/'/g, '’').replace(COEURS, '❤').replace(/[\uFE0F\u200D]/g, '').replace(/\s+/g, ' ').trim();
/** Caractères que les polices de l'affiche n'ont pas (emojis, autres alphabets). */
export const imprimables = /[\u0020-\u007e\u00a0-\u017f\u0218-\u021b\u2013\u2014\u2018-\u201e\u2022\u2026\u20ac\u2661\u2665\u2764\u2605\u221e]/;
const ABSENTS = /[¤¦¬\u00ad±²³µ¹¼½¾ĈĉĔĕĜĝĤĥĨĩĬĭĴĵĸĿŀŉŎŏŜŝŢţŦŧŨũſ‛]/;                 // absents de la police des prénoms
export const interdits = (noms, phrase = '') => [...new Set([...[...propre(noms)].filter((c) => !imprimables.test(c) || ABSENTS.test(c)), ...[...propre(phrase)].filter((c) => !imprimables.test(c))])];

/* ---------- astronomie (voir carte_du_ciel.py) ---------- */
export const jourJulien = (utc) => utc / 864e5 + 2440587.5;

function precession(jj) {
  const t = (jj - 2451545) / 36525, s = RAD / 3600;
  return {
    zeta: (2306.2181 * t + 0.30188 * t * t + 0.017998 * t ** 3) * s,
    z: (2306.2181 * t + 1.09468 * t * t + 0.018203 * t ** 3) * s,
    theta: (2004.3109 * t - 0.42665 * t * t - 0.041833 * t ** 3) * s,
  };
}

function tempsSideral(jj, lon) {
  const t = (jj - 2451545) / 36525;
  const g = 280.46061837 + 360.98564736629 * (jj - 2451545) + 0.000387933 * t * t - t ** 3 / 38710000;
  return ((((g + lon) % 360) + 360) % 360) * RAD;
}

/** Renvoie une fonction (ascension droite, déclinaison en radians, J2000) → [x, y, hauteur], rayon 1 = horizon. */
export function projection(jj, lat, lon) {
  const { zeta, z, theta } = precession(jj), ts = tempsSideral(jj, lon), phi = lat * RAD;
  const ct = Math.cos(theta), st = Math.sin(theta), cp = Math.cos(phi), sp = Math.sin(phi);
  return (ra, dec) => {
    const cd = Math.cos(dec), sd = Math.sin(dec), u = ra + zeta, cu = Math.cos(u);
    const r2 = Math.atan2(cd * Math.sin(u), ct * cd * cu - st * sd) + z, s2 = Math.max(-1, Math.min(1, st * cd * cu + ct * sd)), c2 = Math.sqrt(1 - s2 * s2);
    const h = ts - r2, ch = Math.cos(h), sinAlt = Math.max(-1, Math.min(1, s2 * sp + c2 * cp * ch));
    const est = -Math.sin(h) * c2, nord = s2 * cp - c2 * ch * sp;             // direction horizontale, non normée
    const r = Math.sqrt((1 - sinAlt) / (1 + sinAlt)) || 0, n = Math.hypot(est, nord) || 1;
    return [-r * est / n, -r * nord / n, sinAlt];
  };
}

const octets = (b64) => Uint8Array.from(atob(b64), (c) => c.charCodeAt(0));

export function ouvrirCiel(d) {
  const o = octets(d.etoiles), n = d.nombre, ra = new Float64Array(n), dec = new Float64Array(n), mag = new Float32Array(n);
  for (let i = 0; i < n; i++) {
    ra[i] = ((o[i] << 8) | o[n + i]) / 65536 * 2 * Math.PI;
    dec[i] = (((o[2 * n + i] << 8) | o[3 * n + i]) / 65535 * 180 - 90) * RAD;
    mag[i] = o[4 * n + i] / 25 - 2;
  }
  const lignes = d.lignes.map((l) => l.map((v) => v / 100 * RAD));
  return { n, ra, dec, mag, lignes, lactee: { l: d.lactee.l, h: d.lactee.h, d: octets(d.lactee.d) } };
}

/* ---------- dessin, en millimètres sur un A3 (297 × 420) ---------- */
export const CX = 148.5, CY = 158, R = 122;

export function voieLactee(ciel, jj, lat, lon, n) {
  const { l: L, h: H, d } = ciel.lactee, ts = tempsSideral(jj, lon), phi = lat * RAD, cp = Math.cos(phi), sp = Math.sin(phi);
  const toile = document.createElement('canvas'); toile.width = toile.height = n;
  const c = toile.getContext('2d'), im = c.createImageData(n, n), px = im.data;
  for (let i = 0; i < n; i++) {
    const y = (i + 0.5) / n * 2 - 1;
    for (let k = 0; k < n; k++) {
      const x = (k + 0.5) / n * 2 - 1, r2 = x * x + y * y;
      if (r2 > 1.02) continue;
      const sa = (1 - r2) / (1 + r2), f = 2 / (1 + r2), est = -x * f, nord = -y * f;       // vecteur du point du ciel : est, nord, zénith
      const sd = Math.max(-1, Math.min(1, sa * sp + nord * cp)), h = Math.atan2(-est, sa * cp - nord * sp);
      let u = (ts - h) / (2 * Math.PI) * L - 0.5; u = ((u % L) + L) % L;
      const v = Math.max(0, Math.min(H - 1.001, (90 - Math.asin(sd) / RAD) * H / 180 - 0.5));
      const i0 = v | 0, k0 = u | 0, k1 = (k0 + 1) % L, fv = v - i0, fu = u - k0, a = i0 * L, b = a + L;
      const t = (d[a + k0] * (1 - fu) + d[a + k1] * fu) * (1 - fv) + (d[b + k0] * (1 - fu) + d[b + k1] * fu) * fv, q = (i * n + k) * 4;
      px[q] = 185; px[q + 1] = 143; px[q + 2] = 107; px[q + 3] = t * 105 / 255;
    }
  }
  c.putImageData(im, 0, 0);
  return toile;
}

/** Le disque du ciel seul, sur une toile transparente de largeur W. Gardé en mémoire : il ne change qu'avec la date, l'heure ou le lieu. */
export function dessinerCiel(ciel, W, { jj, lat, lon }, style) {
  const s = STYLES[style], toile = document.createElement('canvas'), e = W / 297; toile.width = W; toile.height = Math.round(W * 1.0909);
  const c = toile.getContext('2d'); c.scale(e, e);
  c.beginPath(); c.arc(CX, CY, R, 0, 7); c.fillStyle = s.ciel; c.fill(); c.save(); c.clip();
  c.imageSmoothingQuality = 'high'; c.drawImage(voieLactee(ciel, jj, lat, lon, Math.min(420, Math.round(W * 0.42))), CX - R, CY - R, 2 * R, 2 * R);
  c.strokeStyle = 'rgba(246,238,227,.13)'; c.lineWidth = 0.18;
  for (const h of [30, 60]) { c.beginPath(); c.arc(CX, CY, R * Math.tan((90 - h) / 2 * RAD), 0, 7); c.stroke(); }
  for (let a = 0; a < 180; a += 45) { const x = Math.sin(a * RAD) * R, y = Math.cos(a * RAD) * R; c.beginPath(); c.moveTo(CX - x, CY - y); c.lineTo(CX + x, CY + y); c.stroke(); }
  const p = projection(jj, lat, lon);
  c.strokeStyle = `rgba(${s.ligne},.72)`; c.lineWidth = 0.33; c.lineCap = c.lineJoin = 'round';
  for (const l of ciel.lignes) for (let i = 0; i + 3 < l.length; i += 2) {
    const r0 = l[i], d0 = l[i + 1], ecart = ((l[i + 2] - r0 + Math.PI) % (2 * Math.PI) + 2 * Math.PI) % (2 * Math.PI) - Math.PI, dd = l[i + 3] - d0;
    let trace = false; c.beginPath();
    for (let k = 0; k <= 24; k++) { const [x, y, alt] = p(r0 + ecart * k / 24, d0 + dd * k / 24); if (alt > 0) c[trace ? 'lineTo' : 'moveTo'](CX + x * R, CY + y * R); trace = alt > 0; }
    c.stroke();
  }
  const seaux = new Map();                                                   // étoiles groupées par transparence : un seul remplissage par groupe
  for (let i = 0; i < ciel.n; i++) {
    const [x, y, alt] = p(ciel.ra[i], ciel.dec[i]); if (alt <= 0) continue;
    const m = ciel.mag[i], r = Math.max(0.085, 1.15 * 10 ** (-0.15 * (m + 1))), X = CX + x * R, Y = CY + y * R;
    if (m < 2.2) { const g = c.createRadialGradient(X, Y, 0, X, Y, r * 3.2); g.addColorStop(0, `rgba(${s.etoile},.34)`); g.addColorStop(1, `rgba(${s.etoile},0)`); c.fillStyle = g; c.beginPath(); c.arc(X, Y, r * 3.2, 0, 7); c.fill(); }
    const a = m <= 4.5 ? 20 : Math.round((1 - (m - 4.5) / 2.9 * 0.55) * 20);
    if (!seaux.has(a)) seaux.set(a, new Path2D());
    const ch = seaux.get(a); ch.moveTo(X + r, Y); ch.arc(X, Y, r, 0, 7);
  }
  for (const [a, ch] of seaux) { c.fillStyle = `rgba(${s.etoile},${a / 20})`; c.fill(ch); }
  c.restore();
  return toile;
}

const SERIF = 'TrouvailleSerif, "Instrument Serif", serif', INTER = 'TrouvailleInter, Inter, sans-serif';

/** Texte centré. Un cœur au milieu des prénoms est pris dans l'autre police, comme à l'impression. */
function texte(c, t, y, taille, serif, couleur, max, x = CX) {
  const parts = serif ? t.split(/([❤♥♡★∞])/).filter(Boolean) : [t];
  const police = (q) => (serif && !/^[❤♥♡★∞]$/.test(q) ? `italic ${taille}px ${SERIF}` : `500 ${taille * (serif ? 0.62 : 1)}px ${INTER}`);
  c.fontKerning = 'none';                                                    // comme le fichier d'impression
  const larg = () => parts.reduce((n, q) => { c.font = police(q); return n + c.measureText(q).width; }, 0);
  while (max && larg() > max) taille *= 0.97;
  c.fillStyle = couleur; c.textAlign = 'left'; c.textBaseline = 'alphabetic';
  let px = x - larg() / 2;
  for (const q of parts) { c.font = police(q); c.fillText(q, px, y); px += c.measureText(q).width; }
}

const dms = (x) => { const s = Math.round(Math.abs(x) * 3600); return `${Math.floor(s / 3600)}° ${String(Math.floor(s % 3600 / 60)).padStart(2, '0')}′ ${String(s % 60).padStart(2, '0')}″`; };
export const coordonnees = (lat, lon) => `${dms(lat)} ${lat >= 0 ? 'N' : 'S'}   ${dms(lon)} ${lon >= 0 ? 'E' : 'O'}`;

/** L'affiche entière. `ciels` : une ou deux toiles de ciel, avec leur opacité (fondu quand le ciel change).
    `filigrane` : un mot en travers du ciel, quand c'est le fichier lui-même qui est à vendre. */
export function dessinerAffiche(toile, ciels, { noms, phrase, ligne, coord }, style, filigrane = '') {
  const s = STYLES[style], c = toile.getContext('2d'), e = toile.width / 297;
  c.setTransform(1, 0, 0, 1, 0, 0); c.fillStyle = s.fond; c.fillRect(0, 0, toile.width, toile.height);
  for (const [t, a] of ciels) { c.globalAlpha = a; c.drawImage(t, 0, 0); } c.globalAlpha = 1;
  c.scale(e, e); c.strokeStyle = s.bord;
  c.lineWidth = 0.55; c.beginPath(); c.arc(CX, CY, R, 0, 7); c.stroke();
  c.lineWidth = 0.22; c.beginPath(); c.arc(CX, CY, R + 5.2, 0, 7); c.stroke(); c.beginPath();
  for (let a = 0; a < 360; a += 5) {
    if (a % 90 === 0) continue;
    const l = a % 45 === 0 ? 2.6 : a % 15 === 0 ? 1.9 : 1.1, x = Math.sin(a * RAD), y = Math.cos(a * RAD);
    c.moveTo(CX + x * (R + 5.2), CY + y * (R + 5.2)); c.lineTo(CX + x * (R + 5.2 - l), CY + y * (R + 5.2 - l));
  }
  c.stroke();
  for (const [n, dx, dy] of [['N', 0, -1], ['S', 0, 1], ['E', -1, 0], ['O', 1, 0]]) {
    const x = CX + dx * (R + 2.6), y = CY + dy * (R + 2.6); c.fillStyle = s.fond; c.beginPath(); c.arc(x, y, 4.1, 0, 7); c.fill(); texte(c, n, y + 1.75, 4.9, false, s.texte, 0, x);
  }
  const d = phrase ? 0 : 7;
  texte(c, noms, 330 + d, 31, true, s.texte, 240);
  if (phrase) texte(c, phrase, 348, 8.2, false, s.texte, 230);
  c.strokeStyle = s.trait; c.lineWidth = 0.6; c.beginPath(); c.moveTo(CX - 9, 359.5 - d); c.lineTo(CX + 9, 359.5 - d); c.stroke();
  texte(c, ligne, 373 - d, 6, false, s.texte, 230);
  if (coord) texte(c, coord, 384 - d, 4.6, false, s.second, 230);
  if (filigrane) {
    c.save(); c.translate(CX, CY); c.rotate(-Math.PI / 7); c.globalAlpha = 0.2;
    for (const y of [-52, 10, 72]) texte(c, filigrane, y, 40, true, '#F6EEE3', 0, 0);
    c.restore();
  }
}

/* ---------- la fiche produit ---------- */
const enListe = (l) => (l.length < 2 ? l.join('') : `${l.slice(0, -1).join(', ')} et ${l.at(-1)}`);

if (typeof HTMLElement !== 'undefined') {
  class ApercuCiel extends HTMLElement {
    connectedCallback() {
      if (this.pret) return;
      this.pret = true;
      this.toile = this.querySelector('canvas'); this.etat = this.querySelector('[data-etat]'); this.titre = this.querySelector('[data-titre]');
      this.zone = this.closest('.shopify-section') || document;
      this.stop = new AbortController(); const o = { signal: this.stop.signal };
      const case_ = (e) => e.target.name?.startsWith('properties[');
      this.zone.addEventListener('focusin', (e) => { if (case_(e)) { this.demarrer(); this.chargerVilles(); } }, o);
      this.zone.addEventListener('input', (e) => { if (case_(e)) { this.demarrer(); this.chargerVilles(); this.bientot(160); } }, o);
      this.zone.addEventListener('change', (e) => { if (case_(e)) this.ranger(e.target); this.bientot(0); }, o);
      window.addEventListener('pageshow', () => this.bientot(0), o);           // retour en arrière : les cases sont déjà remplies
      new ResizeObserver(() => this.bientot(120)).observe(this);
      // Se prépare un peu avant d'être visible. Sur ordinateur le thème défile dans un cadre interne : c'est scrollMargin qui compte.
      this.vue = new IntersectionObserver((v) => { if (v.some((x) => x.isIntersecting)) this.demarrer(); }, { rootMargin: '1200px', scrollMargin: '1200px' });
      this.vue.observe(this);
    }

    disconnectedCallback() { this.stop?.abort(); this.vue?.disconnect(); this.pret = false; }

    case(cle) { return this.zone.querySelector(`[name="properties[${cle}]"]`); }

    lire(cle) { return this.case(cle)?.value.trim() || ''; }

    /** Le client a choisi le fichier à imprimer : les textes de ce format sont affichés (selon-format.js). */
    get fichier() { return Boolean(this.zone.querySelector('[data-pour="fichier"]:not([hidden])')); }

    get style_() {
      const c = [...this.zone.querySelectorAll('variant-picker input:checked, variant-picker option:checked')].map((e) => simple(e.value)).find((v) => /^(brun|creme|bleu)/.test(v)) || 'brun';
      return c.startsWith('creme') ? 'creme' : c.startsWith('bleu') ? 'bleu' : 'brun';
    }

    /** Réécrit proprement la date et l'heure : la commande est sans ambiguïté. */
    ranger(champ) {
      if (champ === this.case('Date')) { const d = lireDate(champ.value); if (d) champ.value = dateCourte(d); }
      if (champ === this.case('Heure') && champ.value.trim()) { const h = lireHeure(champ.value); if (h) champ.value = heureCourte(h); }
    }

    demarrer() { this.vue?.disconnect(); return (this.lance ||= this.ouvrir()); }

    async ouvrir() {
      try {
        const { serif, inter, etoiles } = this.dataset;
        const polices = [new FontFace('TrouvailleSerif', `url("${serif}") format("woff2")`, { style: 'italic' }), new FontFace('TrouvailleInter', `url("${inter}") format("woff2")`, { weight: '500' })];
        const [d] = await Promise.all([import(etoiles), ...polices.map((p) => p.load().then((x) => document.fonts.add(x)))]);
        this.ciel = ouvrirCiel(d); this.bientot(0);
        if (['Prénoms', 'Date', 'Ville et pays'].some((k) => this.lire(k))) this.chargerVilles();
      } catch (e) { this.hidden = true; console.warn('Aperçu indisponible', e); }        // la commande marche sans l'aperçu
    }

    chargerVilles() {
      this.villes ||= import(this.dataset.villes).then((m) => { this.index = indexer(m.default); this.bientot(0); }).catch(() => { this.index = { noms: new Map(), pays: new Map() }; this.bientot(0); });
    }

    chargerCommunes() {
      this.communes ||= import(this.dataset.communes).then((m) => { indexer(m.default, this.index); this.communesLues = true; this.bientot(0); }).catch(() => { this.communesLues = true; this.bientot(0); });
    }

    bientot(ms) { clearTimeout(this.minuterie); this.minuterie = setTimeout(() => this.maj(), ms); }

    /** Lit les cases et prépare le texte de l'affiche, ce qui manque et ce qui bloque. */
    analyser() {
      const v = { noms: this.lire('Prénoms'), date: this.lire('Date'), heure: this.lire('Heure'), ville: this.lire('Ville et pays'), phrase: this.lire('Phrase') };
      const vide = !Object.values(v).some(Boolean), manque = [], soucis = [];
      if (vide) Object.assign(v, EXEMPLE);
      let date = lireDate(v.date || EXEMPLE.date), heure = lireHeure(v.heure), lieu = PARIS, connu = true;
      const attente = v.ville && !vide && !this.index;
      if (!v.noms) manque.push('les prénoms');
      if (!v.date) manque.push('la date'); else if (!date) { soucis.push('Écrivez la date comme ceci : 14 février 2025.'); date = lireDate(EXEMPLE.date); }
      if (!heure) { soucis.push('Écrivez l’heure comme ceci : 21 h 30.'); heure = { h: 22, min: 0 }; }
      if (!v.ville) manque.push('la ville');
      else if (!vide && this.index) {
        const t = lireLieu(v.ville, this.index);
        if (t) lieu = t;
        else {
          connu = false; const nom = v.ville.split(/[,;(]/)[0].trim(); lieu = { ...PARIS, lieu: nom };
          if (!this.communesLues) this.chargerCommunes();
          else soucis.push(`«\u00a0${nom}\u00a0» n’est pas dans notre liste : nous placerons le bon ciel à la main. L’aperçu montre celui de Paris.`);
        }
      }
      const refus = interdits(v.noms, v.phrase);
      if (refus.length) soucis.push(`${enListe(refus.map((c) => `«\u00a0${c}\u00a0»`))} ne peut pas être imprimé : utilisez des lettres, ou un cœur ❤.`);
      const i = instant(date, heure, lieu.fuseau);
      if (!i.existe) soucis.push('Cette heure n’existe pas ce jour-là (passage à l’heure d’été) : choisissez une heure plus tard.');
      return { v, vide, manque, soucis, attente, date, heure, lieu, connu, jj: jourJulien(i.utc) };
    }

    maj() {
      if (!this.ciel) return;
      const larg = this.toile.clientWidth; if (!larg) return;
      const W = Math.min(1200, Math.round(larg * Math.min(3, window.devicePixelRatio || 1))), H = Math.round(W * 1.41414);
      if (this.toile.width !== W || this.toile.height !== H) { this.toile.width = W; this.toile.height = H; this.cle = ''; this.fond = null; }
      const r = this.analyser(), style = this.style_, cle = [W, r.jj.toFixed(5), r.lieu.lat, r.lieu.lon, style].join();
      const fichier = this.fichier, mot = fichier ? 'aperçu' : '';
      const t = { noms: propre(r.v.noms || EXEMPLE.noms), phrase: propre(r.v.phrase), ligne: propre(`${r.lieu.lieu} · ${dateCourte(r.date)}, ${heureCourte(r.heure)}`), coord: r.connu ? coordonnees(r.lieu.lat, r.lieu.lon) : '' };
      cancelAnimationFrame(this.image);
      if (cle !== this.cle) {
        const ancien = this.fond; this.fond = dessinerCiel(this.ciel, W, { jj: r.jj, lat: r.lieu.lat, lon: r.lieu.lon }, style); this.cle = cle;
        if (ancien && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
          const debut = performance.now(), pas = (n) => { const k = Math.min(1, (n - debut) / 450); dessinerAffiche(this.toile, [[ancien, 1], [this.fond, k * k * (3 - 2 * k)]], t, style, mot); if (k < 1) this.image = requestAnimationFrame(pas); };
          this.image = requestAnimationFrame(pas);
        } else dessinerAffiche(this.toile, [[this.fond, 1]], t, style, mot);
      } else dessinerAffiche(this.toile, [[this.fond, 1]], t, style, mot);
      const jour = JOURS[new Date(Date.UTC(r.date.a, r.date.m - 1, r.date.j)).getUTCDay()];
      const resume = `le ciel de ${r.lieu.lieu.replace(/ /g, '\u00a0')}${r.connu ? ` (${nomPays(r.lieu.pays)})` : ''}, ${jour} ${dateCourte(r.date)} à ${heureCourte(r.heure).replace(/ /g, '\u00a0')}`;
      this.titre.textContent = r.vide ? 'Votre affiche se dessine ici' : 'Votre affiche';
      this.etat.textContent = r.soucis.length ? r.soucis.join(' ') : r.vide ? 'Exemple. Remplissez les cases au-dessus et regardez-la changer.'
        : r.manque.length ? `Il manque encore ${enListe(r.manque)}.` : r.attente ? 'Un instant, on cherche votre ville…' : `C’est ${resume}. Relisez bien : ${fichier ? 'votre fichier sera comme ça, sans le mot « aperçu ».' : 'elle sera imprimée comme ça.'}`;
      this.etat.toggleAttribute('data-alerte', r.soucis.length > 0);
      this.toile.setAttribute('aria-label', `Aperçu de l’affiche pour ${t.noms} : ${resume}`);
      this.dispatchEvent(new CustomEvent('apercu:pret', { detail: { ...t, style, lat: r.lieu.lat, lon: r.lieu.lon, jj: r.jj } }));
    }
  }
  if (!customElements.get('apercu-ciel')) customElements.define('apercu-ciel', ApercuCiel);
}
