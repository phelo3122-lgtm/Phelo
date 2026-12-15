#!/usr/bin/env python3
"""Vidéo verticale (TikTok, Reels, Shorts) à partir de photos, au style Trouvaille.

    python3 diaporama.py spec.json [--sortie DOSSIER]

Spec JSON (chemins relatifs au dossier du JSON) :
{
  "sortie": "tiktok-1.mp4",
  "scenes": [
    {"image": "1-roses-rouges.jpg", "titre": ["Le cadeau qui", "*ne fane jamais*"], "duree": 3},
    {"image": "2-pivoine-rose.jpg", "titre": ["À construire *soi-même*"],
     "etiquette": "Pivoine rose", "bruitage": "pop"},
    {"image": "photo-verticale.jpg", "disposition": "plein", "titre": ["…"], "zoom": "arriere"},
    {"disposition": "texte", "titre": ["Lien en bio"], "sous_titre": "Livraison suivie",
     "etiquette": "19,99 €"}
  ],
  "accroches": [["Le cadeau qui", "*ne fane jamais*"], ["POV : tu cherches", "*un cadeau original*"]],
  "musique": "musique.mp3", "volume_musique": 0.8, "debut_musique": 0
}

Scène :
  image          photo (jpg, png…) ; inutile pour "texte"
  disposition    carte (photo arrondie sur fond flou, idéal pour photos larges ou
                 carrées) | plein (photo plein écran, idéal pour photos verticales) |
                 texte (écran uni : accroche ou écran final)
  titre          lignes ; mots entre *astérisques* en orange
  style_titre    ombre (défaut) | bandeau (cases blanches façon TikTok)
  etiquette      petite pastille sous la photo (nom du modèle, prix, « lien en bio »)
  style_etiquette orange | blanc | marine
  duree          secondes (défaut 2,5)
  zoom           avant (défaut) | arriere | aucun
  centre         [x, y] entre 0 et 1 : partie de la photo à garder au recadrage
  fond, sous_titre, logo   pour "texte" (fond marine | creme | orange ; logo vrai/faux)
  bruitage       pop | clic | ding | whoosh | fichier audio, joué au début de la scène

"accroches" : variantes du titre de la 1re scène -> une vidéo par variante
(-a, -b, -c…) pour tester quelle accroche retient le mieux.
Sans "musique", la piste son est muette : ajoute un son de la Bibliothèque musicale
commerciale dans l'app TikTok au moment de publier.
"""
from __future__ import annotations

import argparse
import copy
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from charte import masque_arrondi, ombre, ouvrir  # noqa: E402
from video_outils import (BAS_LIBRE, ENC_AUDIO, ENC_VIDEO, FPS, HAUT_LIBRE, RVB_VERS_VIDEO, H,  # noqa: E402
                          L, calque_vide, dessiner_etiquette, dessiner_lignes, ecran_texte,
                          entrees_audio, hauteur_etiquette, verifier_ffmpeg)

ZOOMS = {"avant": (1.0, 1.07), "arriere": (1.07, 1.0), "aucun": (1.0, 1.0)}
LARGEUR_CARTE = 1000
RAYON_CARTE = 44


def boite_couvrir(w, h, rapport, centre):
    """Zone de la photo (x0, y0, largeur, hauteur) au rapport largeur/hauteur voulu."""
    if w / h > rapport:
        bh, bw = h, h * rapport
    else:
        bw, bh = w, w / rapport
    return (w - bw) * centre[0], (h - bh) * centre[1], bw, bh


def virgule(x):
    return f"{x:.1f}".replace(".", ",")


def fond_flou(img):
    petit = img.copy()
    petit.thumbnail((540, 960))
    r = max(270 / petit.width, 480 / petit.height)
    petit = petit.resize((max(270, round(petit.width * r)), max(480, round(petit.height * r))))
    x, y = (petit.width - 270) // 2, (petit.height - 480) // 2
    flou = petit.crop((x, y, x + 270, y + 480)).filter(ImageFilter.GaussianBlur(10))
    flou = flou.resize((L, H), Image.BICUBIC)
    return Image.blend(flou, Image.new("RGB", (L, H), (16, 16, 26)), 0.42)


class Scene:
    def __init__(self, sc, base: Path, style_defaut, marque):
        self.duree = float(sc.get("duree", 2.5))
        self.disposition = sc.get("disposition") or ("carte" if sc.get("image") else "texte")
        zoom = sc.get("zoom", "aucun" if self.disposition == "texte" else "avant")
        if zoom not in ZOOMS:
            raise SystemExit(f"zoom inconnu : {zoom} (avant, arriere ou aucun)")
        self.z0, self.z1 = ZOOMS[zoom]
        self.bruitage = sc.get("bruitage")
        self.volume_bruitage = float(sc.get("volume_bruitage", 0.7))
        style = sc.get("style_titre", style_defaut)
        titre = sc.get("titre")
        etiquette = sc.get("etiquette")
        style_et = sc.get("style_etiquette", "orange")
        centre = tuple(sc.get("centre", (0.5, 0.5)))

        if self.disposition == "texte":
            self.fond, self.calque = ecran_texte(titre, sc.get("sous_titre"), etiquette,
                                                 sc.get("fond", "marine"), sc.get("logo", True),
                                                 marque, sc.get("style_etiquette"))
            self.img = None
        else:
            if not sc.get("image"):
                raise SystemExit(f"Scène « {self.disposition} » sans image.")
            chemin = (base / sc["image"]).resolve()
            if not chemin.exists():
                raise SystemExit(f"Image introuvable : {chemin}")
            img = ouvrir(chemin)
            if self.disposition == "plein":
                self._plein(img, titre, style, etiquette, style_et, centre)
            elif self.disposition == "carte":
                self._carte(img, titre, style, etiquette, style_et, centre)
            else:
                raise SystemExit(f"disposition inconnue : {self.disposition}")
        self.alpha = self.calque.getchannel("A")
        self.rvb = self.calque.convert("RGB")

    # -- préparation (une fois par scène)
    def _reduire(self, img, boite, largeur_utile):
        """Réduit la photo une fois pour toutes : chaque image du film va plus vite."""
        x0, y0, bw, bh = boite
        k = min(1.0, largeur_utile * 1.12 / bw)
        if k < 1.0:
            img = img.resize((round(img.width * k), round(img.height * k)), Image.LANCZOS)
            boite = (x0 * k, y0 * k, bw * k, bh * k)
        return img, boite

    def _carte(self, img, titre, style, etiquette, style_et, centre):
        essai = calque_vide()
        h_titre = dessiner_lignes(essai, titre, L // 2, 0, style) if titre else 0
        h_et = hauteur_etiquette() if etiquette else 0
        ecart = 50
        dispo = BAS_LIBRE - HAUT_LIBRE - 40 - h_titre - (ecart if titre else 0) - (ecart + h_et if etiquette else 0)
        cw = LARGEUR_CARTE
        ch = int(min(round(cw * img.height / img.width), dispo, 1150))
        ch -= ch % 2
        total = h_titre + (ecart if titre else 0) + ch + (ecart + h_et if etiquette else 0)
        y = (HAUT_LIBRE + BAS_LIBRE) // 2 - total // 2
        self.calque = calque_vide()
        if titre:
            self.calque.alpha_composite(essai.crop((0, 0, L, H - y)), (0, y))
            y += h_titre + ecart
        self.pos = ((L - cw) // 2, y)
        self.taille = (cw, ch)
        if etiquette:
            dessiner_etiquette(self.calque, etiquette, L // 2, y + ch + ecart, style_et)
        boite = boite_couvrir(img.width, img.height, cw / ch, centre)
        self.img, self.boite = self._reduire(img, boite, cw)
        self.masque = masque_arrondi(self.taille, RAYON_CARTE)
        fond = fond_flou(img).convert("RGBA")
        x0, y0 = self.pos
        ombre(fond, (x0, y0, x0 + cw, y0 + ch), RAYON_CARTE, flou=30, decalage=18, opacite=120)
        self.fond = fond.convert("RGB")

    def _plein(self, img, titre, style, etiquette, style_et, centre):
        boite = boite_couvrir(img.width, img.height, L / H, centre)
        self.img, self.boite = self._reduire(img, boite, L)
        self.pos, self.taille, self.masque = (0, 0), (L, H), None
        self.calque = calque_vide()
        # voile sombre en haut (sous le titre) et en bas (sous l'étiquette) pour la lisibilité
        colonne = Image.new("L", (1, H), 0)
        px = colonne.load()
        for yy in range(H):
            haut = 150 * max(0.0, 1 - yy / 760) if titre else 0
            bas = 170 * max(0.0, (yy - (H - 820)) / 820) if etiquette else 0
            px[0, yy] = int(max(haut, bas))
        self.voile = colonne.resize((L, H))
        if titre:
            dessiner_lignes(self.calque, titre, L // 2, HAUT_LIBRE + 40, style)
        if etiquette:
            dessiner_etiquette(self.calque, etiquette, L // 2, BAS_LIBRE - hauteur_etiquette() - 20, style_et)

    # -- une image du film au temps t (secondes depuis le début de la scène)
    def image(self, t, animer):
        if self.img is None:
            cadre = self.fond.copy()
        else:
            u = t / self.duree
            z = max(1.0, self.z0 + (self.z1 - self.z0) * u)
            x0, y0, bw, bh = self.boite
            nw, nh = bw / z, bh / z
            cx, cy = x0 + bw / 2, y0 + bh / 2
            iw, ih = self.img.size
            bx, by = min(max(0.0, cx - nw / 2), iw - nw), min(max(0.0, cy - nh / 2), ih - nh)
            boite = (max(0.0, bx), max(0.0, by), min(float(iw), bx + nw), min(float(ih), by + nh))
            contenu = self.img.resize(self.taille, Image.BICUBIC, box=boite)
            if self.masque is None:
                cadre = contenu
                cadre.paste((0, 0, 0), (0, 0, L, H), self.voile)
            else:
                cadre = self.fond.copy()
                cadre.paste(contenu, self.pos, self.masque)
        if not animer or t >= 0.4:
            cadre.paste(self.rvb, (0, 0), self.alpha)
        elif t > 0.1:
            e = 1 - (1 - (t - 0.1) / 0.3) ** 3
            alpha = self.alpha.point([int(v * e) for v in range(256)])
            dy = int(40 * (1 - e))
            cadre.paste(self.rvb.crop((0, 0, L, H - dy)), (0, dy), alpha.crop((0, 0, L, H - dy)))
        return cadre


def rendre(spec, base: Path, sortie: Path):
    style = spec.get("style_titre", "ombre")
    marque = spec.get("marque", "Trouvaille")
    scenes = [Scene(sc, base, style, marque) for sc in spec["scenes"]]
    fondu = float(spec.get("fondu", 0.35))
    nb = [max(1, round(s.duree * FPS)) for s in scenes]
    total = sum(nb)
    duree = total / FPS

    bruitages, debut = [], 0
    for s, n in zip(scenes, nb):
        if s.bruitage:
            quoi = s.bruitage if s.bruitage in ("pop", "clic", "ding", "whoosh") else (base / s.bruitage)
            bruitages.append((quoi, debut / FPS + 0.03, s.volume_bruitage))
        debut += n
    musique = None
    if spec.get("musique"):
        musique = ((base / spec["musique"]).resolve(), float(spec.get("volume_musique", 0.8)))
    args_audio, filtre_audio, sortie_audio = entrees_audio(
        duree, musique, float(spec.get("debut_musique", 0)), bruitages)

    sortie.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{L}x{H}", "-r", str(FPS), "-i", "-",
           *map(str, args_audio),
           "-filter_complex", f"[0:v]{RVB_VERS_VIDEO},format=yuv420p[vout];{filtre_audio}",
           "-map", "[vout]", "-map", sortie_audio, *ENC_VIDEO, *ENC_AUDIO,
           "-t", f"{duree:.3f}", "-movflags", "+faststart", str(sortie)]
    with tempfile.TemporaryFile() as erreurs:
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=erreurs)
        try:
            for i, (s, n) in enumerate(zip(scenes, nb)):
                animer = i > 0
                for k in range(n):
                    t = k / FPS
                    cadre = s.image(t, animer)
                    if i > 0 and t < fondu:
                        avant = scenes[i - 1].image(scenes[i - 1].duree + t, True)
                        cadre = Image.blend(avant, cadre, t / fondu)
                    p.stdin.write(cadre.tobytes())
            p.stdin.close()
        except BrokenPipeError:
            pass
        code = p.wait()
        if code:
            erreurs.seek(0)
            raise SystemExit("ffmpeg a échoué :\n" + erreurs.read().decode(errors="replace")[-2500:])
    taille = sortie.stat().st_size / 1e6
    print(f"✅ {sortie}  ({virgule(duree)} s, {virgule(taille)} Mo)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec")
    ap.add_argument("--sortie", help="dossier de sortie (défaut : celui du JSON)")
    a = ap.parse_args()
    verifier_ffmpeg()
    chemin = Path(a.spec).resolve()
    spec = json.loads(chemin.read_text(encoding="utf-8"))
    base = chemin.parent
    dossier = Path(a.sortie).resolve() if a.sortie else base
    nom = Path(spec.get("sortie", "diaporama.mp4"))
    if not spec.get("scenes"):
        raise SystemExit("Le JSON n'a pas de « scenes ».")
    accroches = spec.get("accroches")
    if accroches:
        for i, accroche in enumerate(accroches):
            variante = copy.deepcopy(spec)
            variante["scenes"][0]["titre"] = accroche
            rendre(variante, base, dossier / f"{nom.stem}-{chr(97 + i)}{nom.suffix or '.mp4'}")
    else:
        rendre(spec, base, dossier / nom)


if __name__ == "__main__":
    main()
