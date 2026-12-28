// vrais gestes, horloge normale, petite définition
const { chromium } = require('playwright');
require('fs').mkdirSync('images', { recursive: true });
(async () => {
  const mode = process.argv[2], tel = mode === 'tel', t0 = Date.now();
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const c = await b.newContext({ viewport: tel ? { width: 390, height: 700 } : { width: 1000, height: 640 }, deviceScaleFactor: 1, hasTouch: tel, isMobile: tel }), p = await c.newPage(), err = [];
  p.on('pageerror', e => err.push(e.message)); p.on('console', m => m.type() === 'error' && err.push(m.text()));
  await p.goto('http://127.0.0.1:8123/index.html'); await p.waitForFunction(() => document.querySelector('#hero').classList.contains('pret'), null, { timeout: 30000 });
  const etat = () => p.evaluate(() => { const r = document.querySelector('#rail'); return { p: +(r.scrollLeft / r.clientWidth).toFixed(3), actif: [...document.querySelectorAll('.rond')].findIndex(x => x.getAttribute('aria-current') === 'true'), titre: [...document.querySelectorAll('#titres > div')].filter(d => getComputedStyle(d).visibility === 'visible').map(d => d.querySelector('h2').textContent).join('+'), prix: document.querySelector('#prix').textContent, y: Math.round(scrollY), encre: getComputedStyle(document.querySelector('#prix')).color, aide: document.querySelector('#aide').className }; });
  const dit = async n => console.log(mode, '|', n, JSON.stringify(await etat())), att = ms => p.waitForTimeout(ms);
  await dit('au départ');
  if (tel) {
    const cdp = await c.newCDPSession(p), geste = async (x0, y0, x1, y1, pas = 10) => { await cdp.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x: x0, y: y0 }] }); for (let k = 1; k <= pas; k++) { await cdp.send('Input.dispatchTouchEvent', { type: 'touchMove', touchPoints: [{ x: x0 + (x1 - x0) * k / pas, y: y0 + (y1 - y0) * k / pas }] }); await att(16); } await cdp.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] }); };
    await geste(320, 330, 60, 335); await att(1800); await dit('glisser à gauche');
    await geste(320, 330, 60, 325); await att(1800); await dit('encore à gauche');
    await geste(320, 330, 60, 325); await att(1200); await dit('au bout, encore à gauche');
    await geste(60, 330, 330, 335); await att(1800); await dit('glisser à droite');
    await geste(200, 420, 205, 120); await att(900); await dit('glisser vers le haut (la page défile)');
    await geste(200, 120, 205, 560); await att(900); await dit('revenir en haut');
    await p.tap('#choix .rond >> nth=0'); await att(1800); await dit('vignette 1');
    await p.tap('label:has(#t3)'); await att(500); await dit('taille 42×59');
    await p.tap('#creer'); await att(500); console.log(mode, '| message :', await p.textContent('#mot')); await p.screenshot({ path: 'images/message.png' });
    await p.evaluate(() => document.querySelectorAll('#cartes button')[2].scrollIntoView({ block: 'center' })); await att(900); await p.tap('#cartes button >> nth=2'); await att(2500); await dit('bouton de la 3e carte');
  } else {
    await p.mouse.move(700, 300); await p.mouse.down(); await p.mouse.move(560, 305, { steps: 8 }); await p.mouse.up(); await att(1800); await dit('tirer à la souris');
    await p.keyboard.press('ArrowRight'); await att(1500); await dit('flèche droite');
    await p.keyboard.press('ArrowLeft'); await att(1500); await dit('flèche gauche');
    await p.click('#avant'); await att(1500); await dit('bouton précédent');
    await p.click('#apres'); await att(1500); await dit('bouton suivant');
    await p.focus('#t1'); await p.keyboard.press('ArrowRight'); await att(400); await dit('taille au clavier');
    await p.mouse.move(700, 300); await p.mouse.wheel(0, 500); await att(900); await dit('molette');
    await p.evaluate(() => scrollTo(0, 0)); await att(600); await p.setViewportSize({ width: 390, height: 700 }); await att(1500); await dit('fenêtre rétrécie');
  }
  console.log(mode, '| erreurs :', err.length ? err : 'aucune', Date.now() - t0, 'ms'); await b.close();
})();
