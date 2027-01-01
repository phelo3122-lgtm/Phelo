#!/usr/bin/env python3
"""Ouvre une page de la boutique dans WebKit, le moteur de Safari. Les clients arrivent surtout avec un iPhone,
et Chrome ne montre pas tous ses défauts.

Une fois par conteneur :
  apt-get install -y --no-install-recommends webkit2gtk-driver libwebkit2gtk-4.1-0 xvfb locales dbus-x11 \\
      gstreamer1.0-libav gstreamer1.0-plugins-base gstreamer1.0-plugins-good gstreamer1.0-plugins-bad
  localedef -i fr_FR -f UTF-8 fr_FR.UTF-8

  python3 -I safari.py ADRESSE [--image 2] [--duree 4] [--largeur 400] [--photo page.png] [--port 4551]

ADRESSE  une page locale, ou le chemin d'un fichier texte qui contient l'adresse. L'aperçu d'un brouillon
         (onlineStorePreviewUrl) est privé : toujours dans un fichier, hors du dépôt, et 3 visites au plus à la suite.
--image  glisse jusqu'à cette place de la galerie et dit quand la vidéo se met vraiment à bouger.

Ce n'est pas un iPhone : un refus de lecture (économie d'énergie) n'arrive jamais ici, il faut le simuler.
"""
import argparse, base64, json, os, re, shutil, subprocess, sys, tempfile, time, urllib.error, urllib.request

MOTEUR = "/usr/lib/x86_64-linux-gnu/webkit2gtk-4.1/MiniBrowser"
PAGE = """return {titre: document.title, pays: window.Shopify?.country || '', theme: window.Shopify?.theme?.name || '',
  barre: !!document.querySelector('bouton-suivi'), epuise: !!document.querySelector('.add-to-cart-button[disabled]'),
  deborde: document.documentElement.scrollWidth - innerWidth}"""
LECTEUR = """window.__l ??= [...document.querySelectorAll('media-gallery deferred-media')].find((e) => e.getBoundingClientRect().width);
  const l = window.__l, film = () => l && [...l.querySelectorAll('video')].at(-1);"""
GLISSER = LECTEUR + """if (!l) return false; window.__avant = !!film(); window.__m = []; const debut = performance.now();
  setInterval(() => { const f = film(); window.__m.push([performance.now() - debut, f ? f.currentTime : 0]); }, 50);
  let c = l; while (c && !(c.scrollWidth > c.clientWidth + 5 && /auto|scroll/.test(getComputedStyle(c).overflowX))) c = c.parentElement;
  c ? c.scrollTo({left: c.clientWidth * (arguments[0] - 1), behavior: 'smooth'}) : l.scrollIntoView({block: 'center'}); return true;"""
BILAN = LECTEUR + """const f = film(), depart = window.__m.find((m) => m[1] > 0.05), b = l.getBoundingClientRect();
  return {avant: window.__avant, depart: depart ? depart[0] / 1000 : null, temps: f?.currentTime ?? null, pause: f?.paused ?? null,
    etat: l.dataset.film || '', film: (f?.querySelector('source')?.src || f?.currentSrc || '').split('/').pop().split('?')[0], vue: b.left > -5 && b.left < innerWidth}"""


def adresse(texte):
    if os.path.isfile(texte):
        texte = open(texte, encoding="utf-8").read().strip()
    if "shopifypreview.com" in texte and "country=" not in texte:                # sans pays, un visiteur hors de France voit « Épuisé »
        texte += ("&" if "?" in texte else "?") + "country=FR"
    return texte


def main():
    o = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    o.add_argument("adresse"); o.add_argument("--image", type=int, default=0); o.add_argument("--duree", type=float, default=4)
    o.add_argument("--largeur", type=int, default=400); o.add_argument("--photo"); o.add_argument("--port", type=int, default=4551)
    o = o.parse_args()
    if not (os.path.exists(MOTEUR) and shutil.which("WebKitWebDriver") and shutil.which("Xvfb")):
        sys.exit("WebKit n'est pas installé ici : voir l'en-tête de ce fichier.")
    ouvrir = urllib.request.build_opener(urllib.request.ProxyHandler({}))        # le pilote est sur cette machine
    def pilote(methode, chemin, corps=None):
        q = urllib.request.Request(f"http://127.0.0.1:{o.port}{chemin}", method=methode, headers={"Content-Type": "application/json"},
                                   data=None if corps is None else json.dumps(corps).encode())
        try:
            return json.load(ouvrir.open(q, timeout=50))["value"]
        except urllib.error.HTTPError as e:
            sys.exit("WebKit : " + re.sub(r"https?://\S+", "<adresse>", e.read().decode(errors="replace"))[:300])

    with tempfile.TemporaryDirectory() as maison:                                # profil neuf : pas de souvenir de la visite d'avant
        os.chmod(maison, 0o700)
        ecran, rien = f":{o.port % 1000 + 50}", subprocess.DEVNULL
        env = dict(os.environ, DISPLAY=ecran, HOME=maison, XDG_RUNTIME_DIR=maison, LANG="fr_FR.UTF-8", LC_ALL="fr_FR.UTF-8", LANGUAGE="fr_FR:fr",
                   NO_AT_BRIDGE="1", LIBGL_ALWAYS_SOFTWARE="1", WEBKIT_DISABLE_DMABUF_RENDERER="1", WEBKIT_GST_DISABLE_GL_SINK="1")
        lances, session = [subprocess.Popen(["Xvfb", ecran, "-screen", "0", "1400x1000x24", "-nolisten", "tcp"], stdout=rien, stderr=rien)], None
        try:
            time.sleep(0.8); lances.append(subprocess.Popen(["WebKitWebDriver", "-p", str(o.port)], env=env, stdout=rien, stderr=rien)); time.sleep(0.8)
            session = "/session/" + pilote("POST", "/session", {"capabilities": {"alwaysMatch": {"webkitgtk:browserOptions": {
                "binary": MOTEUR, "args": ["--automation"]}}}})["sessionId"]
            js = lambda code, *a: pilote("POST", session + "/execute/sync", {"script": code, "args": list(a)})
            pilote("POST", session + "/window/rect", {"x": 0, "y": 0, "width": o.largeur, "height": 900})
            debut = time.time(); pilote("POST", session + "/url", {"url": adresse(o.adresse)}); print(f"page ouverte en {time.time() - debut:.1f} s"); time.sleep(1.5)
            p = js(PAGE); print(f"« {p['titre']} » | pays {p['pays'] or '?'} | thème {p['theme'] or '?'} | barre : {'oui' if p['barre'] else 'non'} | "
                                f"épuisé : {'OUI' if p['epuise'] else 'non'} | trop large de {max(0, p['deborde'])} px")
            if o.image:
                if not js(GLISSER, o.image): sys.exit("Pas de vidéo dans la galerie de cette page.")
                time.sleep(o.duree); b = js(BILAN)
                print("film téléchargé avant d'être vu : " + ("OUI, à corriger" if b["avant"] else "non"))
                print(("la vidéo bouge %.1f s après le glissement" % b["depart"] if b["depart"] is not None else "LA VIDÉO NE BOUGE PAS")
                      + f" | elle en est à {b['temps'] or 0:.1f} s | état « {b['etat']} » | à l'écran : {'oui' if b['vue'] else 'non'} | {b['film']}")
            if o.photo:
                open(o.photo, "wb").write(base64.b64decode(pilote("GET", session + "/screenshot"))); print("photo :", o.photo)
        finally:
            try:
                if session: pilote("DELETE", session)
            except (Exception, SystemExit): pass
            for x in reversed(lances): x.terminate(); x.wait()


main()
