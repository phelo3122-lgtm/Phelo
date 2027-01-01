// Sert une page enregistrée de la boutique à l'iPhone virtuel, photographie son écran et note ce que la page raconte.
// node serveur.mjs DOSSIER PORT SORTIE [UDID]      (sans UDID : essai à blanc, pas de photo)
// DOSSIER : pages/VERSION-NOM.html, t/VERSION/ (fichiers du thème), cache/ (images et styles), films/NOM.mp4
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import { execFile } from 'node:child_process';
const [, , D, PORT, SORTIE, UDID] = process.argv, ICI = path.dirname(new URL(import.meta.url).pathname); fs.mkdirSync(SORTIE, { recursive: true });
const TYPES = { '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.jpg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp', '.json': 'application/json' };
const note = (ligne) => { fs.appendFileSync(`${SORTIE}/rapport.jsonl`, JSON.stringify(ligne) + '\n'); };
const donner = (r, f, type) => { if (!fs.existsSync(f)) { note({ manque: f.slice(D.length) }); r.writeHead(404); return r.end(); } r.writeHead(200, { 'Content-Type': type || TYPES[path.extname(f)] || 'application/octet-stream', 'Cache-Control': 'no-store', 'Access-Control-Allow-Origin': '*' }); r.end(fs.readFileSync(f)); };
const enReserve = (url) => `${D}/cache/` + Buffer.from(url).toString('base64url').slice(-150);
function film(q, r, cas, nom) { if (cas === 'erreur') { r.writeHead(403); return r.end(); } const f = `${D}/films/${nom}.mp4`, n = fs.statSync(f).size, m = (q.headers.range || '').match(/bytes=(\d+)-(\d*)/), a = m ? +m[1] : 0, z = m && m[2] ? Math.min(+m[2], n - 1) : n - 1;
  note({ film: nom, demande: q.headers.range || 'tout' }); r.writeHead(m ? 206 : 200, { 'Content-Type': 'video/mp4', 'Accept-Ranges': 'bytes', 'Content-Length': z - a + 1, 'Cache-Control': 'no-store', ...(m && { 'Content-Range': `bytes ${a}-${z}/${n}` }) }); if (q.method === 'HEAD') return r.end(); const flux = fs.createReadStream(f, { start: a, end: z }); r.on('close', () => flux.destroy()); flux.pipe(r); }
const photo = (nom) => new Promise((fini) => (UDID ? execFile('xcrun', ['simctl', 'io', UDID, 'screenshot', '--type=jpeg', `${SORTIE}/${nom}.jpg`], { timeout: 20000 }, (e) => fini(e ? String(e.message).slice(0, 200) : 'ok')) : fini('à blanc')));
http.createServer(async (q, r) => { const u = new URL(q.url, 'http://x'), p = u.pathname; let m;
  if ((m = p.match(/^\/page\/(\w+)-(\w+)\/(\w+)$/))) { let h = fs.readFileSync(`${D}/pages/${m[1]}-${m[2]}.html`, 'utf8').replaceAll('/v/normal/', `/v/${m[3]}/${m[2]}/`); const script = fs.readFileSync(`${ICI}/scenario.js`, 'utf8'); h = h.replace(/<head[^>]*>/, (t) => `${t}<script>${script}</script>`); r.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-store' }); return r.end(h); }
  if (p === '/photo') { const nom = u.searchParams.get('nom').replace(/[^\w-]/g, ''), e = await photo(nom); r.writeHead(200); return r.end(e); }
  if (p === '/rapport') { let c = ''; for await (const x of q) c += x; note(JSON.parse(c)); r.writeHead(204); return r.end(); }
  if (p === '/fin') { fs.writeFileSync(`${SORTIE}/.fini`, u.searchParams.get('nom') || ''); r.writeHead(204); return r.end(); }
  if ((m = p.match(/^\/t\/(\w+)\/([\w.@-]+)$/))) return donner(r, `${D}/t/${m[1]}/${m[2]}`);
  if ((m = p.match(/^\/v\/(\w+)\/(\w+)\//))) return film(q, r, m[1], m[2]);
  if (p.startsWith('/compile/') || p.startsWith('/s/cdn/')) { const f = enReserve(p.startsWith('/s/') ? p.slice(2) + u.search : p + u.search); return donner(r, f, fs.existsSync(f + '.type') ? fs.readFileSync(f + '.type', 'utf8') : ''); }
  r.writeHead(404); r.end(); }).listen(+PORT, () => console.log('prêt', PORT));
