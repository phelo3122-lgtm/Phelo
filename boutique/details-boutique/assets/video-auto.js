/* Trouvaille : la vidéo de la galerie se lance toute seule, sans le son, dès qu'on la voit ; elle s'arrête quand on la quitte.
   Tant qu'elle ne bouge pas vraiment (réseau lent, téléphone en économie d'énergie, panne), le bouton ▶ reste visible et un appui la lance.
   Jamais toute seule si le client a réduit les animations ou activé l'économie de données. S'il la met en pause, elle y reste. */

const PATIENCE = 700;                                                            // au-delà, un anneau tourne autour de ▶ : elle arrive

const calme = () => matchMedia('(prefers-reduced-motion: reduce)').matches || navigator.connection?.saveData === true;

// Quelle part de cette case est à l'écran ? (0 = rien, 1 = toute)
const visible = (e) => {
  const { left, right, top, bottom, width, height } = e.getBoundingClientRect();
  if (!width || !height) return 0;
  return (Math.max(0, Math.min(right, innerWidth) - Math.max(left, 0)) * Math.max(0, Math.min(bottom, innerHeight) - Math.max(top, 0))) / (width * height);
};

// La vidéo n'ouvre jamais la vue agrandie : un appui la met en pause ou la relance. Et sur un téléphone, elle n'y figure pas (elle y serait à la même taille).
function ranger(lecteur) {
  const place = lecteur.closest('slideshow-slide, li'), agrandie = lecteur.closest('dialog');
  if (!place) return;
  if (!agrandie) return place.removeAttribute('on:click');
  const rang = [...place.parentElement.children].indexOf(place);
  for (const e of [place, agrandie.querySelectorAll('.dialog-thumbnails-list__thumbnail')[rang]]) e?.setAttribute('data-case-video', '');
}

function suivre(lecteur, modele) {
  if (lecteur.dataset.auto) return;
  lecteur.dataset.auto = 'oui';
  ranger(lecteur);
  modele.removeAttribute('autoplay');                                            // c'est nous qui la lançons : un refus du téléphone se voit, et son propre bouton ne double pas le nôtre
  modele.querySelector('img')?.remove();                                         // image de secours jamais montrée, mais téléchargée en même temps que le film
  modele.preload = 'auto';                                                       // elle n'est copiée dans la page qu'au moment où le client va la voir
  const place = lecteur.closest('slideshow-slide, li') ?? lecteur, galerie = lecteur.closest('media-gallery');
  let film, vue = false, arretee = false, perdue = false, minuterie = 0, apres = 0, instant = -1;

  // « arret » : ▶, il faut appuyer ; « charge » : ▶ et l'anneau, elle arrive ; « joue » : elle bouge, plus rien dessus ; « fin » : petit ▶ dans le coin
  const dire = (etat) => {
    lecteur.dataset.film = etat;
    lecteur.isPlaying = etat === 'joue';
    const icone = () => lecteur.updatePlayPauseHint(lecteur.isPlaying);
    if (lecteur.isPlaying) setTimeout(icone, 300); else icone();                 // ▶ s'efface d'abord, sans se changer en « pause » sous les yeux du client
  };

  const guetter = (delai) => {
    clearTimeout(minuterie);
    minuterie = setTimeout(() => { if (!film.paused && !film.ended) dire('charge'); }, delai);
  };

  const brancher = () => {
    film = [...lecteur.querySelectorAll('video')].at(-1);
    film.defaultMuted = film.muted = film.playsInline = true;                    // sans ces trois-là, un iPhone refuse de la lancer
    film.addEventListener('timeupdate', () => {
      if (film.paused || film.currentTime === instant) return;
      instant = film.currentTime;
      if (lecteur.dataset.film !== 'joue' || !lecteur.isPlaying) dire('joue');
      guetter(1500);
    });
    film.addEventListener('pause', () => { if (!film.ended) dire('arret'); });
    film.addEventListener('ended', () => dire('fin'));
    film.addEventListener('error', () => setTimeout(() => {
      perdue = Boolean(film.error) || film.networkState === HTMLMediaElement.NETWORK_NO_SOURCE;
      if (perdue) { film.pause(); dire('arret'); }
    }, 50), true);
  };

  const lancer = (delai) => {
    if (perdue) { perdue = false; film.load(); }                                 // elle n'était pas arrivée : on la redemande
    dire('arret');
    guetter(delai);
    film.play().catch((e) => { if (e.name !== 'AbortError') dire('arret'); });
  };

  // le thème a déjà traité l'appui (il écoute plus haut dans la page) : isPlaying dit ce que le client veut
  lecteur.addEventListener('click', () => {
    if (!film) brancher();
    arretee = !lecteur.isPlaying;
    if (arretee) dire('arret'); else lancer(250);
  });

  const regarder = () => {
    const part = visible(place), deja = vue;
    vue = part >= 0.5;
    if (!vue && film && !film.paused) film.pause();
    if (part < 0.02 || arretee || calme()) return;
    if (!film) {                                                                 // elle entre dans l'écran : on la prépare, avec l'image déjà affichée
      const image = lecteur.parentElement.querySelector('.product-media__image')?.currentSrc;
      if (image) modele.poster = image;
      lecteur.loadContent(false);
      brancher();
      if (film.networkState === HTMLMediaElement.NETWORK_EMPTY) film.load();     // Safari attendrait l'ordre de lecture pour commencer à télécharger
      dire('arret');
    }
    if (vue && !deja && film.paused) lancer(PATIENCE);                           // une fois par visite : finie ou refusée, elle attend un appui
  };

  // Safari prévient parfois une seule fois, trop tôt, quand la case n'a pas encore de largeur : on regarde donc aussi nous-mêmes, à la fin de chaque glissement
  new IntersectionObserver(regarder, { threshold: [0, 0.02, 0.5] }).observe(place);
  const bouger = () => { clearTimeout(apres); apres = setTimeout(regarder, 200); };
  galerie.addEventListener('scroll', bouger, { capture: true, passive: true });
  galerie.addEventListener('touchend', bouger, { passive: true });
}

// Vu sur un iPhone le 01/01/2027 : la page peut livrer la vidéo comme une simple photo (son image d'attente), sans lecteur.
// On reconnaît cette photo à son nom ou à son texte (« Vidéo en images de synthèse »), et on remet à sa place le lecteur de secours du bloc.
function remettre() {
  const secours = document.querySelector('template[data-film]')?.content;
  if (!secours) return;
  const nom = secours.querySelector('img')?.src.split('/').pop().split(/[.?]|_[\da-f]{8}-/)[0];
  for (const image of document.querySelectorAll('media-gallery .product-media-container--image .product-media__image')) {
    if (!(nom && image.src.includes(`/${nom}`)) && !image.alt.includes('Vidéo en images')) continue;
    const place = image.closest('.product-media-container'), media = image.closest('.product-media');
    place.classList.remove('product-media-container--image', 'product-media-container--zoomable');
    place.classList.add('product-media-container--video');
    place.removeAttribute('on:click');
    place.dataset.remise = 'oui';
    media.closest('drag-zoom-wrapper')?.replaceWith(media);
    media.append(secours.cloneNode(true));
  }
}

const chercher = () => {
  remettre();
  for (const lecteur of document.querySelectorAll('media-gallery deferred-media')) {
    const modele = lecteur.querySelector('template')?.content.querySelector('video');
    if (modele) suivre(lecteur, modele);
  }
};

customElements.whenDefined('deferred-media').then(() => {
  chercher();
  const place = document.querySelector('media-gallery')?.parentElement;
  if (place) new MutationObserver(chercher).observe(place, { childList: true }); // à chaque changement de couleur ou de format, le thème remplace toute la galerie
});
