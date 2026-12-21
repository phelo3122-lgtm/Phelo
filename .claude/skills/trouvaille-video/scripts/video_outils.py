"""Briques communes des scripts vidéo Trouvaille (module, pas à lancer seul).

- infos() : ce que contient une vidéo (taille affichée, durée, HDR, son…)
- filtre_sdr() : conversion des vidéos HDR / Dolby Vision de l'iPhone en couleurs
  normales (sinon elles sortent délavées ou grises après montage)
- textes au style Trouvaille pour la vidéo (titre, bandeau, étiquette, écran final)
- audio() : silence, musique, son d'origine et bruitages mélangés en une piste
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from charte import (BLANC, BLEU, BRUN, CREME, SABLE, carte, dessiner_titre,  # noqa: E402
                    est_clair, largeur_segments, lignes_titre, mesurer_pilule, pilule, police,
                    taille_qui_tient, texte_sur)

L, H, FPS = 1080, 1920, 30            # vertical 9:16, le format de TikTok, Reels, Shorts

# Zones couvertes par l'interface de TikTok / Reels (écran 1080 x 1920) : aucun
# texte important dedans.
HAUT_LIBRE = 230                      # au-dessus : onglets « Pour toi », heure, batterie
BAS_LIBRE = H - 440                   # en dessous : pseudo, légende, nom du son
DROITE_LIBRE = L - 150                # à droite (moitié basse) : j'aime, commentaires, partage
LARGEUR_TEXTE = 880                   # texte centré, loin des bords et des boutons

# Charte du 21/12/2026 : brun, crème, sable, et le bleu bébé comme seule couleur vive (prix, mot
# clé). Jamais de texte blanc sur le bleu. Anciens noms acceptés : marine = brun, orange = bleu.
COULEURS = {"brun": BRUN, "creme": CREME, "sable": SABLE, "bleu": BLEU, "blanc": BLANC,
            "marine": BRUN, "orange": BLEU}
ETIQUETTES = {"bleu": (BLEU, BRUN), "blanc": (BLANC, BRUN), "brun": (BRUN, CREME), "creme": (CREME, BRUN),
              "orange": (BLEU, BRUN), "marine": (BRUN, CREME)}

# Encodage accepté partout (TikTok, Instagram, YouTube, WhatsApp, iPhone).
ENC_VIDEO = ["-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
             "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
             "-color_range", "tv", "-r", str(FPS)]
ENC_AUDIO = ["-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-ac", "2"]
# Image RVB (Pillow) -> vidéo : matrice BT.709, sinon les couleurs de la marque virent.
RVB_VERS_VIDEO = "scale=out_color_matrix=bt709:out_range=tv"


# ----------------------------------------------------------------------- ffmpeg

def verifier_ffmpeg():
    manque = [p for p in ("ffmpeg", "ffprobe") if not shutil.which(p)]
    if manque:
        raise SystemExit(f"Introuvable : {', '.join(manque)}. Installe ffmpeg "
                         "(Linux : apt-get install -y ffmpeg ; Mac : brew install ffmpeg).")


def ffmpeg(args, quoi="ffmpeg"):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *map(str, args)],
                       capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f"Échec ({quoi}) :\n{r.stderr.strip()[-2500:]}")
    return r


def infos(chemin) -> dict:
    """Infos utiles d'une vidéo, avec la taille telle qu'elle s'affiche (rotation comprise)."""
    r = subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format",
                        "-show_streams", str(chemin)], capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f"Impossible de lire {chemin} : {r.stderr.strip()}")
    d = json.loads(r.stdout)
    v = next((s for s in d.get("streams", []) if s.get("codec_type") == "video"), None)
    a = next((s for s in d.get("streams", []) if s.get("codec_type") == "audio"), None)
    if v is None:
        raise SystemExit(f"{chemin} : pas de piste vidéo.")
    rotation = 0
    for sd in v.get("side_data_list") or []:
        if "rotation" in sd:
            rotation = int(float(sd["rotation"]))
    if not rotation and "rotate" in (v.get("tags") or {}):
        rotation = int(v["tags"]["rotate"])
    w, h = int(v["width"]), int(v["height"])
    if abs(rotation) % 180 == 90:
        w, h = h, w
    duree = float(v.get("duration") or d.get("format", {}).get("duration") or 0)
    num, _, den = (v.get("avg_frame_rate") or "0/1").partition("/")
    fps = float(num) / float(den or 1) if float(den or 1) else 0.0
    transfert = v.get("color_transfer") or ""
    return {"chemin": str(chemin), "largeur": w, "hauteur": h, "duree": duree, "fps": fps,
            "codec": v.get("codec_name", "?"), "rotation": rotation, "son": a is not None,
            "hdr": transfert in ("arib-std-b67", "smpte2084"), "transfert": transfert,
            "primaires": v.get("color_primaries") or "", "matrice": v.get("color_space") or "",
            "pix_fmt": v.get("pix_fmt", "")}


def filtre_sdr(inf: dict) -> str:
    """Filtres HDR (HLG ou PQ) -> SDR BT.709, terminés par une virgule ; vide si SDR."""
    if not inf["hdr"]:
        return ""
    pin = inf["primaires"] if inf["primaires"] in ("bt2020", "bt709") else "bt2020"
    mat = inf["matrice"] if inf["matrice"] in ("bt2020nc", "bt2020c", "bt709") else "bt2020nc"
    return (f"zscale=tin={inf['transfert']}:pin={pin}:min={mat}:t=linear:npl=100,"
            "format=gbrpf32le,zscale=p=bt709,tonemap=tonemap=hable:desat=0,"
            "zscale=t=bt709:m=bt709:r=tv,format=yuv420p,")


def decrire(inf: dict) -> str:
    forme = "vertical" if inf["hauteur"] > inf["largeur"] else (
        "carré" if inf["hauteur"] == inf["largeur"] else "horizontal")
    hdr = f", HDR ({'HLG' if inf['transfert'] == 'arib-std-b67' else 'PQ'}) converti automatiquement" \
        if inf["hdr"] else ""
    duree = f"{inf['duree']:.1f}".replace(".", ",")
    return (f"{Path(inf['chemin']).name} : {inf['largeur']}x{inf['hauteur']} ({forme}), "
            f"{duree} s, {inf['fps']:.0f} i/s, {inf['codec']}{hdr}, "
            f"son : {'oui' if inf['son'] else 'non'}")


# ----------------------------------------------------------------------- textes

def dessiner_lignes(calque, lignes, cx, y, style="ombre", taille=None, largeur_max=LARGEUR_TEXTE,
                    accent=BLEU):
    """Titre centré sur cx à partir de y ; renvoie le y du bas.
    style : ombre (blanc + ombre, sur photo ou vidéo ; mots clés surlignés en bleu bébé),
    bandeau (cases blanches façon TikTok, lisible sur tout), brun (sur fond clair),
    creme (sur fond foncé uni : mots clés écrits en bleu bébé).
    Anciens noms acceptés : marine = brun, blanc = creme."""
    if not lignes:
        return y
    if style == "bandeau":
        return _bandeau(calque, lignes, cx, y, taille or 80, largeur_max, accent)
    couleur = {"brun": BRUN, "marine": BRUN, "creme": CREME, "blanc": CREME}.get(style, BLANC)
    return dessiner_titre(calque, cx, y, lignes, taille or 104, largeur_max,
                          couleur=couleur, accent=accent, centre=True, ombre_texte=(style == "ombre"),
                          surligne=True if style == "ombre" else None)


def _bandeau(calque, lignes, cx, y, taille, largeur_max, accent=BLEU):
    d = ImageDraw.Draw(calque)
    segs = lignes_titre(lignes)
    f = taille_qui_tient(d, segs, "titre", taille, largeur_max - taille)
    px, py = int(f.size * 0.42), int(f.size * 0.24)
    h_case = int(f.size * 1.12) + 2 * py
    for s in segs:
        w = largeur_segments(d, s, f)
        x0 = cx - w / 2 - px
        carte(calque, (x0, y, x0 + w + 2 * px, y + h_case), int(f.size * 0.3), BLANC)
        lx = cx - w / 2
        for texte, acc in s:
            if acc and texte.strip():          # mot clé : surligné en bleu bébé dans la case blanche
                g = len(texte) - len(texte.lstrip())
                x0 = lx + d.textlength(texte[:g], font=f) - 0.1 * f.size
                x1 = lx + d.textlength(texte.rstrip(), font=f) + 0.1 * f.size
                carte(calque, (x0, y + py * 0.55, x1, y + h_case - py * 0.55), int(f.size * 0.22), accent)
            d.text((lx, y + h_case / 2), texte, font=f, fill=texte_sur(accent) if acc else BRUN, anchor="lm")
            lx += d.textlength(texte, font=f)
        y += h_case - 4
    return y + 4


def dessiner_etiquette(calque, texte, cx, y, style="bleu", taille=54):
    """Pastille arrondie centrée sur cx ; renvoie (largeur, hauteur)."""
    f = police("gras", taille)
    d = ImageDraw.Draw(calque)
    w, h = mesurer_pilule(d, texte, f, pad=(40, 20))
    fond, couleur = ETIQUETTES.get(style, ETIQUETTES["bleu"])
    pilule(calque, cx - w / 2, y, texte, f, fond_couleur=fond, couleur=couleur, pad=(40, 20))
    return w, h


def hauteur_etiquette(taille=54):
    return taille + 40


def calque_vide():
    return Image.new("RGBA", (L, H), (0, 0, 0, 0))


def calque_texte(lignes=None, etiquette=None, position="haut", style="ombre",
                 style_etiquette="bleu", taille=None):
    """Calque transparent 1080x1920 : titre en haut, au centre ou en bas, et étiquette
    en bas, toujours dans les zones visibles de TikTok."""
    calque = calque_vide()
    if lignes:
        essai = calque_vide()
        h_titre = dessiner_lignes(essai, lignes, L // 2, 0, style, taille)
        if position == "bas":
            bas = BAS_LIBRE - (hauteur_etiquette() + 40 if etiquette else 0) - 20
            y = bas - h_titre
        elif position == "centre":
            y = (HAUT_LIBRE + BAS_LIBRE) // 2 - h_titre // 2
        else:
            y = HAUT_LIBRE + 40
        calque.alpha_composite(essai.crop((0, 0, L, H - max(0, y))), (0, max(0, y)))
    if etiquette:
        dessiner_etiquette(calque, etiquette, L // 2, BAS_LIBRE - hauteur_etiquette() - 20,
                           style_etiquette)
    return calque


def ecran_texte(titre=None, sous_titre=None, etiquette=None, fond="brun", avec_logo=True,
                marque="Trouvaille", style_etiquette=None):
    """Écran uni (accroche texte ou écran final) : renvoie (fond RVB, calque RGBA).
    fond : brun | creme | sable | bleu | blanc (anciens noms : marine, orange)."""
    couleur = COULEURS.get(fond, BRUN)
    clair = est_clair(couleur)
    texte_couleur = texte_sur(couleur)
    accent = CREME if couleur == BLEU else BLEU      # sur fond bleu, le mot clé est surligné en crème
    calque = calque_vide()
    d = ImageDraw.Draw(calque)
    y = 0
    if avec_logo:
        f = police("logo", 150)
        w = d.textlength(marque, font=f) + d.textlength(".", font=f)
        d.text((L / 2 - w / 2, y + 150), marque, font=f, fill=texte_couleur, anchor="ls")
        d.text((L / 2 - w / 2 + d.textlength(marque, font=f), y + 150), ".", font=f,
               fill=texte_couleur if clair else BLEU, anchor="ls")     # point bleu sur fond foncé
        y += 150 + 70
    if titre:
        y = dessiner_lignes(calque, titre, L // 2, y, "brun" if clair else "creme", 112, accent=accent) + 34
    if sous_titre:
        f = police("gras", 56)
        for ligne in _couper(d, sous_titre, f, LARGEUR_TEXTE):
            d.text((L / 2, y), ligne, font=f, fill=(*texte_couleur, 210), anchor="ma")
            y += int(f.size * 1.3)
        y += 30
    if etiquette:
        style = style_etiquette or ("brun" if couleur == BLEU else "bleu")
        _, h = dessiner_etiquette(calque, etiquette, L // 2, y + 20, style, taille=64)
        y += 20 + h
    haut = (HAUT_LIBRE + BAS_LIBRE) // 2 - y // 2
    final = calque_vide()
    final.alpha_composite(calque.crop((0, 0, L, H - haut)), (0, haut))
    return Image.new("RGB", (L, H), couleur), final


def _couper(d, texte, f, largeur_max):
    """Coupe en lignes ; si le texte est trop long et contient des « · », coupe d'abord là."""
    from charte import couper_lignes, sans_emoji
    if d.textlength(sans_emoji(texte), font=f) > largeur_max and "·" in texte:
        return [l for bout in texte.split("·") if bout.strip()
                for l in couper_lignes(d, bout.strip(), f, largeur_max)]
    return couper_lignes(d, texte, f, largeur_max)


# ----------------------------------------------------------------------- audio

# Bruitages fabriqués ici (aucun droit d'auteur) : nom -> source ffmpeg.
BRUITAGES = {
    "pop": "aevalsrc=exprs='0.8*sin(2*PI*(260*t+940*(1-exp(-55*t))/55))*exp(-24*t)':s=44100:d=0.22",
    "clic": "aevalsrc=exprs='0.9*sin(2*PI*2400*t)*exp(-260*t)':s=44100:d=0.06",
    "ding": ("aevalsrc=exprs='0.45*sin(2*PI*1568*t)*exp(-3.5*t)+0.22*sin(2*PI*3136*t)*exp(-5*t)"
             "+0.1*sin(2*PI*4704*t)*exp(-8*t)':s=44100:d=1.4"),
    "whoosh": ("anoisesrc=color=pink:amplitude=0.6:duration=0.7:sample_rate=44100,"
               "bandpass=f=1400:width_type=o:w=1.6,afade=t=in:d=0.35:curve=qsin,"
               "afade=t=out:st=0.35:d=0.35:curve=qsin,volume=3.5"),
}


def entrees_audio(duree, musique=None, debut_musique=0.0, bruitages=(), video_avec_son=None):
    """Prépare les entrées et le filtre d'une piste audio de `duree` secondes.

    musique : fichier (boucle si trop court) ; bruitages : liste de (nom ou fichier,
    instant en s, volume) ; video_avec_son : (index d'entrée, volume) pour garder le
    son d'une vidéo déjà fournie en entrée 0. Renvoie (args d'entrée, filtre, étiquette)
    sachant que la vidéo est l'entrée 0 et que ces entrées commencent à l'index 1."""
    args, morceaux, noms = [], [], []
    idx = 1
    args += ["-f", "lavfi", "-t", f"{duree:.3f}", "-i", "anullsrc=r=44100:cl=stereo"]
    noms.append(f"[{idx}:a]")
    idx += 1
    norm = "aresample=44100,aformat=sample_fmts=fltp:channel_layouts=stereo"
    if video_avec_son:
        i, vol = video_avec_son
        morceaux.append(f"[{i}:a]{norm},volume={vol}[av]")
        noms.append("[av]")
    if musique:
        vol = musique[1]
        args += ["-stream_loop", "-1", "-ss", f"{debut_musique:.3f}", "-i", str(musique[0])]
        fin = max(0.0, duree - 1.5)
        morceaux.append(f"[{idx}:a]{norm},atrim=0:{duree:.3f},asetpts=N/SR/TB,"
                        f"afade=t=in:d=0.4,afade=t=out:st={fin:.3f}:d=1.5,volume={vol}[mu]")
        noms.append("[mu]")
        idx += 1
    for k, (quoi, instant, vol) in enumerate(bruitages):
        if quoi in BRUITAGES:
            args += ["-f", "lavfi", "-i", BRUITAGES[quoi]]
        else:
            args += ["-i", str(quoi)]
        ms = int(max(0.0, float(instant)) * 1000)
        morceaux.append(f"[{idx}:a]{norm},adelay=delays={ms}:all=1,volume={vol}[b{k}]")
        noms.append(f"[b{k}]")
        idx += 1
    if len(noms) == 1:
        filtre = f"{noms[0]}anull[aout]"
    else:
        morceaux.append(f"{''.join(noms)}amix=inputs={len(noms)}:duration=first:normalize=0,"
                        "alimiter=limit=0.95[aout]")
        filtre = ";".join(morceaux)
    return args, filtre, "[aout]"
