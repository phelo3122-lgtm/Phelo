// cas particuliers : animations réduites en plein glissement, chargement lent, 3D coupée puis rendue
const { chromium } = require('playwright'); const fs = require('fs');
fs.mkdirSync('images', { recursive: true });
(async () => {
  const cas = process.argv[2], t0 = Date.now(), b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const c = await b.newContext({ viewport: { width: 390, height: 700 }, deviceScaleFactor: 1, hasTouch: true, isMobile: true, reducedMotion: cas === 'calme' ? 'reduce' : 'no-preference' }), p = await c.newPage(), err = [];
  p.on('pageerror', e => err.push(e.message)); p.on('console', m => { if (m.type() === 'error' || (m.type() === 'warning' && !/GPU stall/.test(m.text()))) err.push(m.text().slice(0, 200)); });
  const pret = () => p.waitForFunction(() => document.querySelector('#hero').classList.contains('pret'), null, { timeout: 30000 });
  if (cas === 'lent') {
    await p.route('**/*.webp', async r => { await new Promise(f => setTimeout(f, 2500)); r.continue(); }); await p.goto('http://127.0.0.1:8123/index.html', { waitUntil: 'commit' });
    for (const ms of [250, 900, 2200]) { await p.waitForTimeout(ms === 250 ? 250 : 700); await p.screenshot({ path: `images/lent-${ms}.png` }); }
  } else if (cas === 'calme') {
    await p.addInitScript(fs.readFileSync(__dirname + '/horloge.js', 'utf8')); await p.goto('http://127.0.0.1:8123/index.html', { waitUntil: 'networkidle' });
    for (let k = 0; k < 40 && !(await p.evaluate(() => { __avance(16.7); return document.querySelector('#hero').classList.contains('pret'); })); k++) await p.waitForTimeout(80);
    await p.evaluate(() => { const r = document.querySelector('#rail'); r.style.scrollSnapType = 'none'; __avance(16.7, 5); for (let k = 1; k <= 9; k++) { r.scrollLeft = k * .06 * r.clientWidth; __avance(16.7); } }); await p.screenshot({ path: 'images/calme.png' });
  } else {
    await p.goto('http://127.0.0.1:8123/index.html'); await pret(); await p.waitForTimeout(3000);
    await p.evaluate(() => { document.querySelector('#rail').scrollLeft = 390; window.__x = ['#fond', '#ciel'].map(s => document.querySelector(s).getContext('webgl2').getExtension('WEBGL_lose_context')); }); await p.waitForTimeout(900);
    await p.evaluate(() => __x.forEach(x => x.loseContext())); await p.waitForTimeout(700); await p.screenshot({ path: 'images/' + cas + '-1.png' });
    if (cas === 'perdue') await p.waitForTimeout(2600); else { await p.evaluate(() => __x.forEach(x => x.restoreContext())); await p.waitForTimeout(4500); } await p.screenshot({ path: 'images/' + cas + '-2.png' });
  }
  console.log(cas, 'erreurs :', err.length ? err.slice(0, 5) : 'aucune', Date.now() - t0, 'ms'); await b.close();
})();
