/* Trouvaille : un petit cadre qui dit ce que fait la vidéo de la galerie, pour comprendre un téléphone à partir d'une simple capture.
   Ne se charge que si l'adresse contient « essai-video » : aucun client ne le voit. */

const cadre = document.createElement('div');
cadre.style.cssText =
  'position:fixed;inset:0 0 auto;z-index:2147483647;padding:6px 12px;background:#9cc4e8;color:#3b2418;font:600 13px/1.35 system-ui;white-space:pre-line;pointer-events:none';
document.body.append(cadre);

const notes = [], debut = performance.now(), jouer = HTMLMediaElement.prototype.play;
HTMLMediaElement.prototype.play = function () {
  const note = { ou: this.closest('dialog') ? 'agrandie' : 'galerie', quand: Math.round((performance.now() - debut) / 100) / 10, issue: 'attend' };
  notes.push(note);
  const promesse = jouer.call(this);
  promesse?.then(() => (note.issue = 'acceptée'), (e) => (note.issue = e.name));
  return promesse;
};

const systeme = navigator.userAgent.match(/Version\/([\d.]+)/)?.[1] ?? navigator.userAgent.match(/Chrome\/(\d+)/)?.[1] ?? '?';
const heure = new Date().toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit' });

const decrire = (place) => {
  const lecteur = place?.querySelector('deferred-media'), film = place?.querySelector('video');
  if (!place) return 'absente';
  if (!lecteur) return `PHOTO ${place.querySelector('img')?.currentSrc.match(/\/([\w-]+)\.\w+\?/)?.[1].slice(0, 24) ?? ''}`;
  const recu = film ? `${film.currentTime.toFixed(1)} s, prêt ${film.readyState}, réseau ${film.networkState}, erreur ${film.error?.code ?? 0}` : 'pas encore demandée';
  return `${place.dataset.remise ? 'photo REMISE en vidéo' : 'vidéo'}, ${lecteur.dataset.film ?? 'pas lancée'} (${recu})`;
};

setInterval(() => {
  const dialogue = document.querySelector('media-gallery dialog[open]');
  cadre.textContent = [
    `Essai vidéo · page ouverte à ${heure} · Safari ${systeme}`,
    `2e image : ${decrire(document.querySelectorAll('media-gallery slideshow-slide')[1])}`,
    dialogue ? `Agrandie : ${decrire(dialogue.querySelectorAll('ul > li')[1])}` : '',
    `Lecture : ${notes.slice(-3).map((n) => `${n.ou} à ${n.quand} s ${n.issue}`).join(' ; ') || 'jamais demandée'}`,
    `Animations réduites : ${matchMedia('(prefers-reduced-motion: reduce)').matches ? 'OUI' : 'non'} · écran ${innerWidth}×${innerHeight}`,
    `Thème : ${window.Shopify?.theme?.name ?? '?'} (${window.Shopify?.theme?.role ?? '?'}) · secours : ${document.querySelector('template[data-film]') ? 'oui' : 'NON'}`,
  ].filter(Boolean).join('\n');
  if (dialogue && cadre.parentElement !== dialogue) dialogue.append(cadre);
  else if (!dialogue && cadre.parentElement !== document.body) document.body.append(cadre);
}, 400);
