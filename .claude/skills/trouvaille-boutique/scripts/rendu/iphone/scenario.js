// Dans la page : raconte l'état de la vidéo, et joue un petit scénario tout seul quand l'adresse contient ?scenario=…
(() => {
  const debut = performance.now(), nom = new URLSearchParams(location.search).get('scenario'), prefixe = location.pathname.split('/').slice(2).join('-');
  const dire = (quoi, x = {}) => fetch('/rapport', { method: 'POST', body: JSON.stringify({ page: prefixe, scenario: nom, ms: Math.round(performance.now() - debut), quoi, ...x }) }).catch(() => {});
  const attendre = (ms) => new Promise((f) => setTimeout(f, ms)), rect = (e) => { const b = e.getBoundingClientRect(); return [b.x, b.y, b.width, b.height].map(Math.round); };
  const essais = (window.__essais = []), jouer = HTMLMediaElement.prototype.play;
  HTMLMediaElement.prototype.play = function (...a) { const n = { ms: Math.round(performance.now() - debut), ou: this.closest('dialog') ? 'zoom' : 'page', visible: this.getBoundingClientRect().width > 0 }; essais.push(n); const p = jouer.apply(this, a); p?.then(() => (n.issue = 'ok'), (e) => (n.issue = `${e.name} : ${e.message}`.slice(0, 160))); return p; };
  addEventListener('error', (e) => e.message && dire('erreur', { message: e.message.slice(0, 200), fichier: (e.filename || '').split('/').pop().slice(0, 40), ligne: e.lineno }));
  addEventListener('unhandledrejection', (e) => dire('rejet', { message: String(e.reason).slice(0, 200) }));
  window.__etat = () => ({ fenetre: [innerWidth, innerHeight], hauteurPage: document.documentElement.scrollHeight, defile: Math.round(scrollY), dialogue: !!document.querySelector('dialog[open]'), transitions: typeof document.startViewTransition, coeurs: navigator.hardwareConcurrency, mouvementReduit: matchMedia('(prefers-reduced-motion: reduce)').matches, essais: essais.slice(-6),
    lecteurs: [...document.querySelectorAll('media-gallery deferred-media')].map((d) => { const v = d.querySelector('video'), li = d.closest('slideshow-slide, li'), im = li?.querySelector('img.product-media__image'), b = d.querySelector('button'), c = (e) => getComputedStyle(e);
      return { ou: d.closest('dialog') ? 'zoom' : d.closest('slideshow-component') ? 'diapo' : 'grille', film: d.dataset.film ?? null, lance: d.classList.contains('deferred-media__playing'), case: li && rect(li), lecteur: rect(d), video: v && { r: rect(v), pause: v.paused, t: +v.currentTime.toFixed(2), pret: v.readyState, reseau: v.networkState, erreur: v.error?.code ?? null, muet: v.muted, opacite: c(v).opacity }, image: im && { r: rect(im), opacite: c(im).opacity, transform: c(im).transform, px: im.naturalWidth }, bouton: b && { r: rect(b), opacite: c(b).opacity, visibilite: c(b).visibility } }; }) });
  const photo = async (n) => { const e = await (await fetch(`/photo?nom=${prefixe}-${nom}-${n}`)).text(); await dire(n, { photo: e, ...window.__etat() }); };
  const boite = () => { let c = document.querySelector('media-gallery slideshow-slide'); while (c && !(c.scrollWidth > c.clientWidth + 5 && /auto|scroll|hidden/.test(getComputedStyle(c).overflowX))) c = c.parentElement; return c; };
  const scenarios = {
    async galerie() { await photo('1-page'); const c = boite(); c?.scrollTo({ left: c.clientWidth, behavior: 'smooth' }); await attendre(2500); await photo('2-film'); await attendre(2000); await photo('3-film-plus-tard'); },
    async zoom() { const s = document.querySelector('media-gallery slideshow-slide'); (s.querySelector('img') || s).click(); await attendre(1800); await photo('1-ouvert'); document.querySelectorAll('zoom-dialog dialog button[role="tab"], zoom-dialog .dialog-thumbnails-list button, zoom-dialog [ref="thumbnails"] button')[1]?.click(); await attendre(2500); await photo('2-film'); await attendre(2000); await photo('3-film-plus-tard'); },
  };
  if (scenarios[nom]) addEventListener('load', async () => { await attendre(1500); try { await scenarios[nom](); } catch (e) { await dire('panne', { message: String(e.stack || e).slice(0, 400) }); } await fetch(`/fin?nom=${prefixe}-${nom}`); });
})();
