/* Trouvaille : la vidéo de la galerie se lance toute seule, sans le son, dès qu'on la voit ; elle s'arrête quand on la quitte.
   Jamais si le client a réduit les animations ou activé l'économie de données. S'il la met en pause, elle y reste. */

const calme = () => matchMedia('(prefers-reduced-motion: reduce)').matches || navigator.connection?.saveData === true;

function suivre(lecteur) {
  if (lecteur.dataset.auto) return;
  lecteur.dataset.auto = 'oui';
  let arretee = false, vue = false;
  lecteur.addEventListener('click', () => { requestAnimationFrame(() => { arretee = !lecteur.isPlaying; }); });
  new IntersectionObserver((v) => {
    vue = v.at(-1).intersectionRatio >= 0.6;
    if (!vue) { if (lecteur.isPlaying) lecteur.pauseMedia(); return; }
    if (arretee || lecteur.isPlaying || calme()) return;
    if (lecteur.hasAttribute('data-media-loaded')) lecteur.playMedia();
    else { lecteur.loadContent(false); lecteur.isPlaying = true; lecteur.updatePlayPauseHint(true); }
    setTimeout(() => {                                                         // téléphone en économie d'énergie : il refuse, le bouton « lecture » revient
      const video = [...lecteur.querySelectorAll('video')].at(-1);
      if (vue && video?.paused && !video.ended) lecteur.pauseMedia();
    }, 1500);
  }, { threshold: [0, 0.6] }).observe(lecteur);
}

customElements.whenDefined('deferred-media').then(() => {
  for (const lecteur of document.querySelectorAll('media-gallery deferred-media')) if (lecteur.querySelector('template')?.content.querySelector('video')) suivre(lecteur);
});
