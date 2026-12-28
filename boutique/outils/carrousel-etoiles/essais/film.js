// node film.js DOSSIER debut fin [largeur hauteur dpr ips]  : images du film de démonstration, une par une (doigt simulé)
const { chromium } = require('playwright'); const fs = require('fs');
(async () => {
  const [dos, d, f, L = 390, H = 780, dpr = 2, ips = 60] = process.argv.slice(2).map((v, i) => i ? +v : v), t0 = Date.now(); fs.mkdirSync(dos, { recursive: true });
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const c = await b.newContext({ viewport: { width: L, height: H }, deviceScaleFactor: dpr, hasTouch: true, isMobile: true }), p = await c.newPage(), err = [];
  p.on('pageerror', e => err.push(e.message)); await p.addInitScript(fs.readFileSync(__dirname + '/horloge.js', 'utf8'));
  await p.goto('http://127.0.0.1:8123/index.html', { waitUntil: 'networkidle' }); await p.evaluate(() => { __saute = true; });
  for (let k = 0; k < 60 && !(await p.evaluate(() => { __avance(.001); return document.querySelector('#hero').classList.contains('pret'); })); k++) await p.waitForTimeout(100);
  await p.evaluate(({ ips }) => {
    const r = document.querySelector('#rail'), W = r.clientWidth, doigt = document.body.appendChild(Object.assign(document.createElement('div'), { style: 'position:fixed;z-index:99;width:46px;height:46px;margin:-23px;border-radius:50%;background:#fffc;box-shadow:0 0 0 1.5px #3b241855,0 6px 18px #2a180f55;opacity:0;left:0;top:0;pointer-events:none' }));
    r.style.scrollSnapType = 'none';
    // glissements : [instant, de, à] ; le doigt tire la moitié du chemin puis la page finit toute seule
    const G = [[3.0, 0, 1], [5.5, 1, 2], [10.1, 2, 1]], T = [[7.7, 't2'], [8.7, 't3']], A = .24, fait = {};
    window.__image = n => { const t = n / ips; let dx = 0, vu = 0, x = 0, y = 0, ech = 1;
      for (const [t1, a, z] of G) { const u = t - t1; if (u < 0) continue; if (!fait[t1]) { fait[t1] = 1; r.dispatchEvent(new Event('touchstart')); }
        const q = u < A ? .5 * Math.pow(u / A, 1.5) : 1 - .5 * Math.exp(-(u - A) * 3 / (2 * A)); r.scrollLeft = (a + (z - a) * (q > .9985 ? 1 : q)) * W; }
      for (const [t1, a, z] of G) { const u = t - t1, s = Math.sign(z - a); if (u > -.3 && u < A + .22) { const q = u < 0 ? 0 : u < A ? .5 * Math.pow(u / A, 1.5) : .5 + (u - A) * .5; vu = Math.min(1, (u + .3) / .14, (A + .22 - u) / .2); x = (s > 0 ? 312 : 78) - s * q * W; y = 452; ech = u < -.1 ? 1.25 : 1; } }
      for (const [t1, id] of T) { const u = t - t1, q = document.querySelector(`label:has(#${id})`).getBoundingClientRect(); if (u > -.42 && u < .3) { vu = Math.min(1, (u + .42) / .16, (.3 - u) / .16); x = q.left + q.width / 2; y = q.top + q.height / 2 + 4; ech = 1.2 - .3 * Math.exp(-Math.pow(u / .07, 2)); } if (u >= 0 && !fait[id]) { fait[id] = 1; document.getElementById(id).click(); } }
      doigt.style.opacity = Math.max(0, vu) * .92; doigt.style.transform = `translate(${x}px,${y}px) scale(${ech})`; __avance(1000 / ips); };
  }, { ips });
  const deb = Math.round(d * ips), fin = Math.round(f * ips);
  await p.evaluate(n => { for (let k = 0; k < n; k++) { __saute = k < n - 2; __image(k); } __saute = false; }, deb);
  for (let n = deb; n < fin; n++) { await p.evaluate(n => __image(n), n); await p.screenshot({ path: `${dos}/${String(n).padStart(4, '0')}.jpg`, type: 'jpeg', quality: 97 }); }
  console.log(`${d} à ${f} s : ${fin - deb} images, ${((Date.now() - t0) / 1000).toFixed(0)} s`, err.length ? err : ''); await b.close();
})();
