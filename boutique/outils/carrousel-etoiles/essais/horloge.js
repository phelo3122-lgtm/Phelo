// horloge truquée : les images avancent une par une, quelle que soit la vitesse de la machine
(() => {
  let t = 0, id = 0; const f = new Map(), vues = new Map();
  window.requestAnimationFrame = g => { f.set(++id, g); return id; }; window.cancelAnimationFrame = i => f.delete(i); performance.now = () => t;
  const P = WebGL2RenderingContext.prototype;
  for (const n of ['drawArrays', 'drawArraysInstanced']) { const o = P[n]; P[n] = function (...a) { if (!window.__saute) o.apply(this, a); }; }
  window.__avance = (ms, n = 1) => { for (let k = 0; k < n; k++) { t += ms; const l = [...f.values()]; f.clear(); l.forEach(g => g(t)); }
    document.getAnimations().forEach(a => { if (!vues.has(a)) { vues.set(a, t); a.pause(); } const d = t - vues.get(a), fin = a.effect.getComputedTiming().endTime; if (d >= fin) a.finish(); else a.currentTime = d; }); return t; };
})();
