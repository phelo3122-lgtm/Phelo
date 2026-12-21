#!/usr/bin/env python3
"""Monte des clips (iPhone ou autres) en une vidéo verticale TikTok / Reels, style Trouvaille.

    python3 monter_clips.py montage.json [--sortie DOSSIER]

Spec JSON (chemins relatifs au dossier du JSON) :
{
  "sortie": "tiktok-2-montage.mp4",
  "style_texte": "bandeau",
  "clips": [
    {"fichier": "IMG_0001.MOV", "debut": 1.5, "fin": 4,
     "texte": ["POV : tu offres", "*une fleur qui ne fane jamais*"]},
    {"fichier": "IMG_0002.MOV", "fin": 64, "vitesse": 8, "texte": ["*1 h de montage*", "en 8 secondes"]},
    {"fichier": "IMG_0003.MOV", "fin": 3.5, "garder_son": true, "etiquette": "Roses rouges"},
    {"image": "1-roses-rouges.jpg", "duree": 2, "texte": ["Dispo en 3 modèles"]}
  ],
  "fin": {"titre": ["Lien en bio"], "sous_titre": "Livraison suivie", "etiquette": "19,99 €", "duree": 2.5},
  "musique": "son.mp3", "volume_musique": 0.8,
  "bruitages": [["pop", 0.0], ["ding", 7.5, 0.6]]
}

Clip :
  fichier / image   une vidéo, ou une photo (fixe, "duree" secondes)
  debut, fin        morceau gardé, en secondes dans le clip d'origine
  vitesse           2 = deux fois plus vite ; 8 = accéléré façon timelapse
  texte             lignes du titre (*mot* en bleu bébé) ; position haut | centre | bas
  style             ombre | bandeau (sinon "style_texte" général, défaut bandeau)
  etiquette         pastille en bas (prix, nom du modèle) ; style_etiquette bleu | blanc | brun | creme
  garder_son        true pour garder le son du clip (vitesse 0,5 à 2 seulement)
  cadrage           remplir (plein écran, défaut des clips verticaux) | flou (clip
                    entier sur fond flou, défaut des clips horizontaux) ; centre [x, y]
Les vidéos HDR / Dolby Vision de l'iPhone sont converties en couleurs normales.
Le texte du 1er clip est visible dès la 1re image (c'est l'accroche) ; les autres
apparaissent en fondu. Coupes franches entre les clips, comme sur TikTok.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from video_outils import (ENC_AUDIO, FPS, RVB_VERS_VIDEO, H, L, calque_texte, ecran_texte,  # noqa: E402
                          entrees_audio, ffmpeg, filtre_sdr, infos, verifier_ffmpeg)

ENC_SEGMENT = ["-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
               "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
               "-color_range", "tv", "-r", str(FPS)]
EXTENSIONS_IMAGE = {".jpg", ".jpeg", ".png", ".webp", ".heic"}


def virgule(x):
    return f"{x:.1f}".replace(".", ",")


def cadrage(mode, centre):
    if mode == "flou":
        return ("split=2[a][b];[a]scale=270:480:force_original_aspect_ratio=increase,crop=270:480,"
                f"boxblur=10:2,scale={L}:{H},eq=brightness=-0.07[fond];"
                f"[b]scale={L}:{H}:force_original_aspect_ratio=decrease:force_divisible_by=2[avant];"
                "[fond][avant]overlay=(W-w)/2:(H-h)/2")
    cx, cy = centre
    return (f"scale={L}:{H}:force_original_aspect_ratio=increase,"
            f"crop={L}:{H}:(iw-{L})*{cx}:(ih-{H})*{cy}")


def segment(clip, i, base: Path, tmp: Path, style_defaut):
    """Encode un clip en segment 1080x1920 30 i/s avec son stéréo ; renvoie (chemin, durée, son gardé)."""
    est_image = "image" in clip or Path(clip.get("fichier", "")).suffix.lower() in EXTENSIONS_IMAGE
    source = (base / (clip.get("image") or clip.get("fichier") or "")).resolve()
    if not source.is_file():
        raise SystemExit(f"Clip {i + 1} : fichier introuvable ({source})")
    entrees, garde = [], False
    if est_image:
        from PIL import Image
        with Image.open(source) as im:
            w, h = im.size
        duree = float(clip.get("duree", 2.5))
        entrees += ["-loop", "1", "-framerate", str(FPS), "-t", f"{duree:.3f}", "-i", str(source)]
        prep = f"[0:v]{RVB_VERS_VIDEO},format=yuv420p,"
        mode = clip.get("cadrage") or ("remplir" if h > w else "flou")
    else:
        inf = infos(source)
        debut = float(clip.get("debut", 0))
        fin = min(float(clip.get("fin", inf["duree"])), inf["duree"])
        if fin - debut < 0.1:
            raise SystemExit(f"Clip {i + 1} ({source.name}) : début {debut} s / fin {fin} s incohérents "
                             f"(le clip dure {virgule(inf['duree'])} s).")
        vitesse = float(clip.get("vitesse", 1))
        duree = (fin - debut) / vitesse
        entrees += ["-ss", f"{debut:.3f}", "-to", f"{fin:.3f}", "-i", str(source)]
        prep = f"[0:v]{filtre_sdr(inf)}setpts=(PTS-STARTPTS)/{vitesse},fps={FPS},"
        mode = clip.get("cadrage") or ("remplir" if inf["hauteur"] >= inf["largeur"] else "flou")
        if clip.get("garder_son"):
            if not inf["son"]:
                print(f"⚠️  Clip {i + 1} : pas de son à garder.")
            elif not 0.5 <= vitesse <= 2:
                print(f"⚠️  Clip {i + 1} : son coupé (vitesse {vitesse} : le son serait déformé).")
            else:
                garde = True
    duree = round(duree * FPS) / FPS
    filtres = [prep + cadrage(mode, clip.get("centre", (0.5, 0.5))) + ",setsar=1[base]"]
    sortie_v = "[base]"
    texte, etiquette = clip.get("texte"), clip.get("etiquette")
    idx = 1
    if texte or etiquette:
        png = tmp / f"texte{i}.png"
        calque_texte(texte, etiquette, clip.get("position", "haut"), clip.get("style", style_defaut),
                     clip.get("style_etiquette", "bleu")).save(png)
        entrees += ["-loop", "1", "-framerate", str(FPS), "-i", str(png)]
        fondu = "" if i == 0 else "fade=t=in:st=0.1:d=0.3:alpha=1,"
        filtres.append(f"[{idx}:v]format=rgba,{fondu}{RVB_VERS_VIDEO},format=yuva420p[txt]")
        filtres.append("[base][txt]overlay=0:0:shortest=1,format=yuv420p[v]")
        sortie_v = "[v]"
        idx += 1
    if garde:
        tempo = f",atempo={vitesse}" if vitesse != 1 else ""
        filtres.append("[0:a]aresample=44100,aformat=sample_fmts=fltp:channel_layouts=stereo,"
                       f"asetpts=PTS-STARTPTS{tempo},apad[a]")
    else:
        entrees += ["-f", "lavfi", "-t", f"{duree:.3f}", "-i", "anullsrc=r=44100:cl=stereo"]
        filtres.append(f"[{idx}:a]anull[a]")
    chemin = tmp / f"segment{i:02d}.mp4"
    ffmpeg([*entrees, "-filter_complex", ";".join(filtres), "-map", sortie_v, "-map", "[a]",
            *ENC_SEGMENT, *ENC_AUDIO, "-t", f"{duree:.3f}", str(chemin)], f"clip {i + 1} ({source.name})")
    return chemin, duree, garde


def segment_fin(fin, i, tmp: Path, marque):
    duree = round(float(fin.get("duree", 2.5)) * FPS) / FPS
    fond, calque = ecran_texte(fin.get("titre"), fin.get("sous_titre"), fin.get("etiquette"),
                               fin.get("fond", "brun"), fin.get("logo", True), marque,
                               fin.get("style_etiquette"))
    fond.paste(calque, (0, 0), calque)
    png = tmp / "fin.png"
    fond.save(png)
    chemin = tmp / f"segment{i:02d}.mp4"
    ffmpeg(["-loop", "1", "-framerate", str(FPS), "-t", f"{duree:.3f}", "-i", str(png),
            "-f", "lavfi", "-t", f"{duree:.3f}", "-i", "anullsrc=r=44100:cl=stereo",
            "-vf", f"{RVB_VERS_VIDEO},format=yuv420p", *ENC_SEGMENT, *ENC_AUDIO,
            "-t", f"{duree:.3f}", str(chemin)], "écran final")
    return chemin, duree


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec")
    ap.add_argument("--sortie", help="dossier de sortie (défaut : celui du JSON)")
    a = ap.parse_args()
    verifier_ffmpeg()
    chemin_spec = Path(a.spec).resolve()
    spec = json.loads(chemin_spec.read_text(encoding="utf-8"))
    base = chemin_spec.parent
    if not spec.get("clips"):
        raise SystemExit("Le JSON n'a pas de « clips ».")
    dossier = Path(a.sortie).resolve() if a.sortie else base
    dossier.mkdir(parents=True, exist_ok=True)
    sortie = dossier / spec.get("sortie", "montage.mp4")
    style = spec.get("style_texte", "bandeau")

    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        segments, total, son_garde = [], 0.0, False
        for i, clip in enumerate(spec["clips"]):
            chemin, duree, garde = segment(clip, i, base, tmp, style)
            print(f"  clip {i + 1} prêt ({virgule(duree)} s)")
            segments.append(chemin)
            total += duree
            son_garde |= garde
        if spec.get("fin"):
            chemin, duree = segment_fin(spec["fin"], len(segments), tmp, spec.get("marque", "Trouvaille"))
            segments.append(chemin)
            total += duree
        liste = tmp / "liste.txt"
        liste.write_text("".join(f"file '{s}'\n" for s in segments), encoding="utf-8")
        assemble = tmp / "assemble.mp4"
        ffmpeg(["-f", "concat", "-safe", "0", "-i", str(liste), "-c:v", "copy", *ENC_AUDIO,
                "-movflags", "+faststart", str(assemble)], "assemblage")

        bruitages = [(b[0] if b[0] in ("pop", "clic", "ding", "whoosh") else (base / b[0]),
                      float(b[1]), float(b[2]) if len(b) > 2 else 0.7) for b in spec.get("bruitages", [])]
        if spec.get("musique") or bruitages:
            musique = None
            if spec.get("musique"):
                vol = float(spec.get("volume_musique", 0.3 if son_garde else 0.8))
                musique = ((base / spec["musique"]).resolve(), vol)
            args, filtre, etiquette = entrees_audio(total, musique, float(spec.get("debut_musique", 0)),
                                                    bruitages, (0, 1.0) if son_garde else None)
            ffmpeg(["-i", str(assemble), *args, "-filter_complex", filtre, "-map", "0:v", "-map", etiquette,
                    "-c:v", "copy", *ENC_AUDIO, "-t", f"{total:.3f}", "-movflags", "+faststart", str(sortie)],
                   "ajout du son")
        else:
            shutil.copyfile(assemble, sortie)
    print(f"✅ {sortie}  ({virgule(total)} s, {virgule(sortie.stat().st_size / 1e6)} Mo)")


if __name__ == "__main__":
    main()
