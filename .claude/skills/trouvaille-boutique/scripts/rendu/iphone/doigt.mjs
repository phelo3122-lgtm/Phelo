// Comme un vrai doigt, dans le Safari de l'iPhone virtuel (pilote officiel d'Apple) : glisser, appuyer, puis raconter.
// node doigt.mjs UDID PORT_PAGE SORTIE VERSION-NOM/CAS…      (safaridriver doit écouter sur 4444)
import fs from 'node:fs'; import { execFileSync } from 'node:child_process';
const [, , UDID, PORT, SORTIE, ...pages] = process.argv, attendre = (ms) => new Promise((f) => setTimeout(f, ms)); let session;
const appel = async (methode, chemin, corps) => { const c = new AbortController(), t = setTimeout(() => c.abort(), 90000); try { const r = await fetch(`http://127.0.0.1:4444${chemin}`, { method: methode, headers: { 'Content-Type': 'application/json' }, body: corps ? JSON.stringify(corps) : undefined, signal: c.signal }), j = await r.json(); if (j.value?.error) throw new Error(`${j.value.error} : ${j.value.message}`.slice(0, 300)); return j.value; } finally { clearTimeout(t); } };
const s = (methode, chemin, corps) => appel(methode, `/session/${session}${chemin}`, corps), js = (script, ...args) => s('POST', '/execute/sync', { script, args });
const photo = (nom) => { try { execFileSync('xcrun', ['simctl', 'io', UDID, 'screenshot', '--type=jpeg', `${SORTIE}/${nom}.jpg`], { timeout: 20000, stdio: 'ignore' }); } catch (e) { console.log('photo ratée', nom); } };
const note = (x) => fs.appendFileSync(`${SORTIE}/doigt.jsonl`, JSON.stringify(x) + '\n');
const geste = (actions) => s('POST', '/actions', { actions: [{ type: 'pointer', id: 'doigt', parameters: { pointerType: 'touch' }, actions }] });
const appuyer = (x, y) => geste([{ type: 'pointerMove', duration: 0, x, y }, { type: 'pointerDown', button: 0 }, { type: 'pause', duration: 60 }, { type: 'pointerUp', button: 0 }]);
const glisser = (x1, x2, y) => geste([{ type: 'pointerMove', duration: 0, x: x1, y }, { type: 'pointerDown', button: 0 }, { type: 'pointerMove', duration: 180, x: x2, y }, { type: 'pointerUp', button: 0 }]);
const milieu = (sel, i = 0) => js(`const e=[...document.querySelectorAll(arguments[0])].filter(x=>x.getBoundingClientRect().width>0)[arguments[1]];if(!e)return null;const r=e.getBoundingClientRect();return [Math.round(r.x+r.width/2),Math.round(r.y+r.height/2)]`, sel, i);
const voir = async (nom) => { photo(nom); note({ nom, ...(await js('return window.__etat()')) }); };
try {
  const v = await appel('POST', '/session', { capabilities: { alwaysMatch: { browserName: 'Safari', platformName: 'iOS', 'safari:useSimulator': true, 'safari:deviceUDID': UDID } } }); session = v.sessionId; note({ session: v.capabilities });
  for (const p of pages) { const nom = `doigt-${p.replace('/', '-')}`;
    try { await s('POST', '/url', { url: `http://localhost:${PORT}/page/${p}` }); await attendre(2500); await voir(`${nom}-1-page`);
      const g = await milieu('media-gallery slideshow-slide'); await glisser(330, 40, g[1]); await attendre(3000); await voir(`${nom}-2-glisse`);
      await appuyer(g[0], g[1]); await attendre(2500); await voir(`${nom}-3-appui-sur-le-film`);
      await s('POST', '/url', { url: `http://localhost:${PORT}/page/${p}?2` }); await attendre(2500); await appuyer(g[0], g[1]); await attendre(2500); await voir(`${nom}-4-agrandi`);
      const t = await milieu('zoom-dialog .dialog-thumbnails-list button', 1); if (t) { await appuyer(t[0], t[1]); await attendre(3000); await voir(`${nom}-5-agrandi-film`); await attendre(2000); await voir(`${nom}-6-agrandi-film-plus-tard`); } else note({ nom, vignettes: 'absentes' });
    } catch (e) { note({ nom, panne: e.message }); photo(`${nom}-panne`); } }
} catch (e) { note({ panne: e.message }); } finally { if (session) await appel('DELETE', `/session/${session}`).catch(() => {}); }
