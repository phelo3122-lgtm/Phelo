// la page dans un cadre protégé (origine opaque), comme chez Claude ; et avec des images manquantes
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path');
fs.mkdirSync('images', { recursive: true });
(async () => {
  const cas = process.argv[2], dos = path.join(__dirname, '../page'), T = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.webp': 'image/webp', '.png': 'image/png' };
  const csp = "default-src 'none'; script-src 'self' 'unsafe-inline' http://127.0.0.1:*; style-src 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; img-src http://127.0.0.1:* data: blob:; connect-src http://127.0.0.1:*";
  const a = http.createServer((q, r) => { const f = path.join(dos, q.url === '/' ? 'index.html' : q.url.slice(1)); if (!fs.existsSync(f) || (cas === 'manque' && /vide-creme/.test(f))) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': T[path.extname(f)], 'access-control-allow-origin': '*', 'content-security-policy': csp }); r.end(fs.readFileSync(f)); }).listen(0);
  const pa = a.address().port, h = http.createServer((q, r) => { r.writeHead(200, { 'content-type': 'text/html' }); r.end(`<body style="margin:0"><iframe sandbox="allow-scripts" src="http://127.0.0.1:${pa}/index.html" style="border:0;width:100%;height:100vh;display:block"></iframe>`); }).listen(0);
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), p = await (await b.newContext({ viewport: { width: 390, height: 700 }, hasTouch: true, isMobile: true })).newPage(), err = [];
  p.on('pageerror', e => err.push(e.message)); p.on('console', m => { if (m.type() === 'error') err.push(m.text().slice(0, 220)); });
  await p.goto(`http://127.0.0.1:${h.address().port}/`); const f = p.frames()[1]; await f.waitForFunction(() => /pret|simple/.test(document.querySelector('#hero').className), null, { timeout: 25000 }).catch(() => err.push('pas prêt')); await p.waitForTimeout(3500);
  await p.screenshot({ path: `images/cadre-${cas}.png` }); console.log(cas, '| origine', await f.evaluate(() => self.origin), '| état', await f.evaluate(() => document.querySelector('#hero').className), '| erreurs', err.length ? [...new Set(err)] : 'aucune'); await b.close(); a.close(); h.close(); process.exit();
})();
