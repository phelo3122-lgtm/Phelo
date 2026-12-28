// node etats.js DOSSIER nom largeur hauteur dpr  étapes...   étape = p@ms (aller à p en glissant pendant ms puis photo) | bas (page entière) | simple | calme
const { chromium } = require('playwright'); const fs = require('fs');
(async () => {
  const [dos, nom, L, H, dpr, ...et] = process.argv.slice(2); fs.mkdirSync(dos, { recursive: true });
  const calme = et.includes('calme'), sans = et.includes('simple'), t0 = Date.now();
  const b = await chromium.launch({ args: sans ? ['--disable-gpu', '--disable-3d-apis'] : ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const c = await b.newContext({ viewport: { width: +L, height: +H }, deviceScaleFactor: +dpr, hasTouch: +L < 900, isMobile: +L < 900, reducedMotion: calme ? 'reduce' : 'no-preference' });
  const p = await c.newPage(), err = []; if (!sans) await p.addInitScript(fs.readFileSync(__dirname + '/horloge.js', 'utf8'));
  p.on('console', m => { if (['error', 'warning'].includes(m.type()) && !/GPU stall/.test(m.text())) err.push(m.type() + ': ' + m.text().slice(0, 300)); }); p.on('pageerror', e => err.push('pageerror ' + e.message));
  await p.goto('http://127.0.0.1:8123/index.html', { waitUntil: 'networkidle', timeout: 40000 });
  if (!sans) { for (let k = 0; k < 40 && !(await p.evaluate(() => { __saute = true; __avance(16.7); return document.querySelector('#hero').classList.contains('pret'); })); k++) await p.waitForTimeout(100);
    await p.evaluate(() => { __avance(1000 / 60, 200); __saute = false; __avance(1000 / 60); }); }
  let pos = 0, n = 0;
  const photo = async (s, o = {}) => p.screenshot({ path: `${dos}/${nom}-${n++}-${s}.png`, ...o });
  for (const e of et) {
    if (e === 'calme' || e === 'simple') continue;
    if (e === 'debut') { await photo('debut'); continue; }
    if (e === 'bas') { await p.evaluate(() => document.querySelectorAll('img').forEach(i => i.loading = 'eager')); await p.waitForTimeout(500); await photo('bas', { fullPage: true }); continue; }
    const [q, ms] = e.split('@').map(Number);
    if (sans) { await p.evaluate(q => { const r = document.querySelector('#rail'); r.style.scrollSnapType = 'none'; r.scrollLeft = q * r.clientWidth; }, q); await p.waitForTimeout(300); }
    else await p.evaluate(([a, q, ms]) => { const r = document.querySelector('#rail'), N = Math.max(1, Math.round(ms / 16.7)); r.style.scrollSnapType = 'none'; r.dispatchEvent(new Event('touchstart')); __saute = true;
      for (let k = 1; k <= N; k++) { const u = Math.min(1, k * 16.7 / 420), v = 1 - Math.pow(1 - u, 3); r.scrollLeft = (a + (q - a) * v) * r.clientWidth; if (k === N) __saute = false; __avance(16.7); } }, [pos, q, ms]);
    pos = q; await photo(`${q}-${ms || 0}`);
  }
  console.log(nom, 'erreurs :', err.length ? [...new Set(err)].slice(0, 6) : 'aucune', JSON.stringify(await p.evaluate(() => ({ classes: document.querySelector('#hero').className, deborde: document.documentElement.scrollWidth - innerWidth, h: document.querySelector('#hero').clientHeight }))), Date.now() - t0, 'ms');
  await b.close();
})();
