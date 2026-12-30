#!/usr/bin/env node
/* Vidéo « Donne-moi une date » : on écrit une date, le ciel tourne jusqu'à elle (références : references/style-cartes.md).

   node film_dates.mjs FILM.json images DOSSIER 0 2.5 4.3      images de contrôle
   node film_dates.mjs FILM.json film IMAGE.mp4                image seule, calculée en 4 morceaux à la fois

Le ciel, la lecture des dates et l'affiche viennent de l'aperçu de la boutique (boutique/carte-du-ciel/apercu/assets) :
rien n'est truqué, chaque date donne son vrai ciel. Le son se fait ensuite avec film_dates.py. */
import { createRequire } from 'node:module';
import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { readFileSync, writeFileSync, mkdirSync, mkdtempSync, rmSync } from 'node:fs';
import { dirname, join, resolve, basename } from 'node:path';
import { fileURLToPath } from 'node:url';
const { chromium } = createRequire(import.meta.url)('playwright');
const ICI = dirname(fileURLToPath(import.meta.url)), RACINE = resolve(ICI, '../../../../..'), [, , spec, mode, ...args] = process.argv, FPS = 30;
const film = JSON.parse(readFileSync(spec, 'utf8')), HOTE = 'http://film.local/';
const TYPES = { js: 'text/javascript', html: 'text/html; charset=utf-8', json: 'application/json', woff2: 'font/woff2', png: 'image/png' };

async function ouvrir(nav) {
  const p = await nav.newPage({ viewport: { width: 1080, height: 1920 } }); p.on('pageerror', (e) => { console.error('ERREUR', e.message); process.exit(1); });
  await p.route('**/*', (r) => { const u = new URL(r.request().url()).pathname.slice(1), f = basename(u), t = TYPES[f.split('.').pop()];
    const chemin = u === 'film.json' ? resolve(spec) : u.startsWith('apercu/') ? join(RACINE, 'boutique/carte-du-ciel/apercu/assets', f) : u.startsWith('marque/') ? join(RACINE, 'boutique/marque', f) : join(ICI, 'film_dates.html');
    return r.fulfill({ body: readFileSync(chemin), contentType: t }); });
  await p.goto(HOTE + 'film_dates.html'); await p.waitForFunction('window.pret', null, { timeout: 30000 }); return p;
}
const image = async (p, t, type = 'image/jpeg') => Buffer.from(await p.evaluate(([t, type]) => { dessiner(t); return document.getElementById('toile').toDataURL(type, 1).split(',')[1]; }, [t, type]), 'base64');

const nav = await chromium.launch();
if (mode === 'images') {
  const p = await ouvrir(nav); console.log(await p.evaluate('infos')); mkdirSync(args[0], { recursive: true });
  for (const t of args.slice(1)) writeFileSync(join(args[0], `t${Number(t).toFixed(2).padStart(5, '0')}.png`), await image(p, Number(t), 'image/png'));
} else if (mode === 'film') {
  const total = Math.round(film.duree * FPS), n = 4, tmp = mkdtempSync(join(dirname(resolve(args[0])), 'morceaux-')), debut = Date.now();
  await Promise.all(Array.from({ length: n }, async (_, k) => {
    const p = await ouvrir(nav), a = Math.round(total * k / n), b = Math.round(total * (k + 1) / n);
    const f = spawn('ffmpeg', ['-hide_banner', '-v', 'error', '-y', '-f', 'image2pipe', '-c:v', 'mjpeg', '-r', String(FPS), '-i', '-', '-vf', 'scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p', '-c:v', 'libx264', '-preset', 'slow', '-crf', '15', '-refs', '4', '-level', '4.2', '-r', String(FPS),
      '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-threads', '1', join(tmp, `${k}.mp4`)], { stdio: ['pipe', 'inherit', 'inherit'] });
    for (let i = a; i < b; i++) if (!f.stdin.write(await image(p, i / FPS))) await once(f.stdin, 'drain');
    f.stdin.end(); const [code] = await once(f, 'close'); if (code) throw new Error('ffmpeg a échoué');
  }));
  writeFileSync(join(tmp, 'liste.txt'), Array.from({ length: n }, (_, k) => `file '${k}.mp4'\n`).join(''));
  const f = spawn('ffmpeg', ['-hide_banner', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', join(tmp, 'liste.txt'), '-c', 'copy', args[0]], { stdio: 'inherit' }); await once(f, 'close');
  rmSync(tmp, { recursive: true }); console.log(`${args[0]} : ${total} images en ${((Date.now() - debut) / 1000).toFixed(0)} s`);
} else console.log(readFileSync(fileURLToPath(import.meta.url), 'utf8').split('*/')[0]);
await nav.close();
