/* Trouvaille : la vidéo de la galerie se lance toute seule, sans le son, dès qu'on la voit ; elle s'arrête quand on la quitte.
   Tant qu'elle ne bouge pas vraiment (réseau lent, téléphone en économie d'énergie, panne), le bouton ▶ reste visible et un appui la lance.
   Jamais toute seule si le client a réduit les animations ou activé l'économie de données. S'il la met en pause, elle y reste. */

const PATIENCE = 700;                                                            // au-delà, un anneau tourne autour de ▶ : elle arrive

const calme = () => matchMedia('(prefers-reduced-motion: reduce)').matches || navigator.connection?.saveData === true;

function suivre(lecteur, modele) {
  if (lecteur.dataset.auto) return;
  lecteur.dataset.auto = 'oui';
  modele.removeAttribute('autoplay');                                            // c'est nous qui la lançons : un refus du téléphone se voit, et son propre bouton ne double pas le nôtre
  modele.querySelector('img')?.remove();                                         // image de secours jamais montrée, mais téléchargée en même temps que le film
  modele.preload = 'auto';                                                       // elle n'est copiée dans la page qu'au moment où le client va la voir
  let film, vue = false, arretee = false, perdue = false, minuterie = 0, instant = -1;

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

  new IntersectionObserver((v) => {
    const { intersectionRatio, boundingClientRect } = v.at(-1);
    const part = boundingClientRect.width ? intersectionRatio : 0;               // pendant le chargement, Safari compte une case sans largeur comme vue en entier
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
    if (vue && film.paused) lancer(PATIENCE);
  }, { threshold: [0, 0.02, 0.5] }).observe(lecteur);
}

customElements.whenDefined('deferred-media').then(() => {
  for (const lecteur of document.querySelectorAll('media-gallery deferred-media')) {
    const modele = lecteur.querySelector('template')?.content.querySelector('video');
    if (modele) suivre(lecteur, modele);
  }
});
