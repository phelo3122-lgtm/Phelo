"""3. Le décor 3D : la pièce du film des étoiles (film3d/scene.py), au soleil du matin, avec un jouet et le petit tirage de la photo.

  python decor.py essai SORTIE t [--ech .3] [--rayons 16]              image complète (SORTIE.exr), pour juger la lumière
  python decor.py couches [--quoi mur,meuble,cadre,…] [--ech 1.5] [--rayons 14]     une couche par objet (EXR), environ 1 min chacune
  python decor.py papier [--ech 1] [--rayons 48]                       la lumière reçue par l'affiche, vue de face

Python de Blender, variable FILM3D (voir references/film-3d.md). La pièce est la même pour tous les films : pour un nouvel
animal, copier decor/ du film précédent et ne refaire que `--quoi tirage` (35 s). Changer de jouet : refaire aussi le meuble.
"""
import argparse
import math
import time
import warnings
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

import reglages as g
import plan                                   # remplace la caméra de prise.py
import prise
import scene

warnings.filterwarnings("ignore")
F, D = g.F, g.F / "decor"
lin = scene.lin


def balle():
    """Balle de tennis : feutre et couture."""
    r = .0335
    m = scene.Mat("feutre")
    co = m.n("TexCoord").outputs["Object"]
    a = m.n("TexNoise", Vector=co, Scale=520.0, Detail=5.0, Roughness=.75).outputs[0]
    b = m.n("TexNoise", Vector=co, Scale=60.0, Detail=3.0).outputs[0]
    c = m.mele(m.rampe(b, (.3, .0), (.75, 1.0)), lin("#C9D24A"), lin("#AEB93A"))
    c = m.mele(m.calc("MULTIPLY", m.rampe(a, (.35, 1.0), (.62, 0.0)), .35), c, lin("#7E8A24"))
    bo = m.n("Bump", Strength=.9, Distance=.0011, Height=a).outputs[0]
    feutre = m.fin(m.n("BsdfPrincipled", Base_Color=c, Roughness=.95, Normal=bo, Sheen_Weight=.9, Sheen_Roughness=.45, Specular_IOR_Level=.1))
    n, k = 64, 128
    s, f = [], []
    for i in range(n + 1):
        th = math.pi * i / n
        for j in range(k):
            ph = 2 * math.pi * j / k
            s.append((r * math.sin(th) * math.cos(ph), r * math.sin(th) * math.sin(ph), r * math.cos(th)))
    for i in range(n):
        for j in range(k):
            f.append((i * k + j, (i + 1) * k + j, (i + 1) * k + (j + 1) % k, i * k + (j + 1) % k))
    o = scene.objet("balle", s, f, feutre, doux=True)
    A, B_ = .75, .25
    pts = []
    for t in np.linspace(0, 2 * math.pi, 241):
        p = np.array([A * math.cos(t) + B_ * math.cos(3 * t), A * math.sin(t) - B_ * math.sin(3 * t), 2 * math.sqrt(A * B_) * math.sin(2 * t)])
        pts.append(p / np.linalg.norm(p) * (r + .0001))
    cou = scene.fusion("couture", [scene.tuyau(pts, [.00115] * len(pts), 8)], scene.simple("couture", "#F3EFE2", .7))
    R = Matrix.Translation((.150, -.318, r)) @ Matrix.Rotation(.75, 4, "Z") @ Matrix.Rotation(.85, 4, "X") @ Matrix.Rotation(.35, 4, "Y")
    o.matrix_world = R
    cou.matrix_world = R


def pelote():
    """Pelote de laine, pour les chats : une boule entourée de tours de fil, un bout qui traîne sur le meuble."""
    r, f = .036, .0042
    rng = np.random.default_rng(5)
    m = scene.Mat("laine")
    co = m.n("TexCoord").outputs["Object"]
    a = m.n("TexNoise", Vector=co, Scale=900.0, Detail=4.0, Roughness=.7).outputs[0]
    c = m.mele(m.rampe(a, (.3, .0), (.7, 1.0)), lin("#8FB6DB"), lin("#A9CBEA"))
    bo = m.n("Bump", Strength=.8, Distance=.0008, Height=a).outputs[0]
    laine = m.fin(m.n("BsdfPrincipled", Base_Color=c, Roughness=.95, Normal=bo, Sheen_Weight=.8, Sheen_Roughness=.5, Specular_IOR_Level=.08))
    fils = []
    for paquet in range(7):                       # chaque paquet : des tours presque parallèles, comme une vraie pelote
        n = rng.standard_normal(3); n /= np.linalg.norm(n)
        u = np.cross(n, (0, 0, 1.0) if abs(n[2]) < .9 else (1.0, 0, 0)); u /= np.linalg.norm(u); v = np.cross(n, u)
        for i in range(11):
            h = (i - 5) / 5 * .62 * r
            q = math.sqrt(r * r - h * h) * (1 + .012 * paquet)
            t = np.linspace(0, 2 * math.pi, 73) + rng.uniform(0, 6)
            pts = [n * (h + .0004 * math.sin(5 * x)) + (u * math.cos(x) + v * math.sin(x)) * q for x in t]
            fils.append(scene.tuyau(pts, [f / 2] * len(pts), 6))
    z0 = r * 1.09
    t = np.linspace(0, 1, 60)                      # le bout de laine, posé sur le bois
    pts = [np.array([.030 + .075 * x + .010 * math.sin(9 * x), -.012 - .035 * math.sin(3.4 * x), -z0 + f / 2 + .0002 + .016 * max(0, 1 - x / .16) ** 2]) for x in t]
    fils.append(scene.tuyau(pts, [f / 2] * len(pts), 6))
    s, faces, k = [], [], 40                       # une boule pleine dessous : aucun trou entre les fils
    for i in range(k // 2 + 1):
        for j in range(k):
            th, ph = math.pi * i / (k // 2), 2 * math.pi * j / k
            s.append((1.012 * r * math.sin(th) * math.cos(ph), 1.012 * r * math.sin(th) * math.sin(ph), 1.012 * r * math.cos(th)))
    for i in range(k // 2):
        for j in range(k):
            faces.append((i * k + j, (i + 1) * k + j, (i + 1) * k + (j + 1) % k, i * k + (j + 1) % k))
    fils.append((s, faces))
    o = scene.fusion("pelote", fils, laine)
    o.matrix_world = Matrix.Translation((.150, -.318, z0))


def tirage():
    """La photo d'origine, tirée sur papier, appuyée contre le cadre."""
    k = g.R.get("taille_tirage", 1)               # 1 : 11 x 14 cm ; 0.8 : la taille d'un Polaroid
    l, h, m, bas = .114 * k, .1372 * k, .0079 * k, .0285 * k
    P = plan.tirage_plan()
    pap = scene.simple("tirage-papier", "#FBFAF6", .5)
    s = [(-l / 2, 0, 0), (l / 2, 0, 0), (l / 2, h, 0), (-l / 2, h, 0)]
    s = s + [(x, y, .0004) for x, y, _ in s]
    a = scene.objet("tirage", s, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], pap)
    M = scene.Mat("tirage-image")
    im = M.n("TexImage", {"image": bpy.data.images.load(str(F / "tirage.png")), "interpolation": "Cubic", "extension": "EXTEND"}, Vector=M.n("TexCoord").outputs["UV"]).outputs[0]
    brillant = M.fin(M.n("BsdfPrincipled", Base_Color=im, Roughness=.38, Specular_IOR_Level=.35))
    b = scene.objet("tirage-photo", [(-l / 2 + m, bas, .0006), (l / 2 - m, bas, .0006), (l / 2 - m, h - m, .0006), (-l / 2 + m, h - m, .0006)], [(0, 1, 2, 3)], brillant, uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
    a.matrix_world = b.matrix_world = Matrix([[*map(float, r)] for r in P])


def monter():
    for n, v in (("blanc", 255), ("noir", 0)):
        p = F / f"papier-{n}.png"
        if not p.exists():
            im = bpy.data.images.new(n, 8, 8); im.pixels = [v / 255, v / 255, v / 255, 1.0] * 64
            im.filepath_raw = str(p); im.file_format = "PNG"; im.save()
    sc = scene.monter(F / "papier-blanc.png", F / "papier-noir.png")
    bpy.context.view_layer.update()
    for o in bpy.data.objects:                  # la tasse laisse sa place à la balle
        if o.type == "MESH":
            c = sum((o.matrix_world @ Vector(q) for q in o.bound_box), Vector()) / 8
            if abs(c.x - .175) < .07 and abs(c.y + .335) < .08 and c.z > -.02 and o.name not in ("plateau", "corps", "chene2", "lames"):
                o.hide_render = True
    {"balle": balle, "pelote": pelote}[g.R.get("jouet", "balle")]()
    tirage()
    L = {o.name: o for o in bpy.data.objects if o.type == "LIGHT"}
    soleil = L["lune"]
    soleil.data.energy, soleil.data.color, soleil.data.angle = 6.4, (1.0, .85, .68), math.radians(1.1)
    for n in L:
        if n not in ("lune",):
            L[n].hide_render = True
    # la clarté du ciel qui entre par la fenêtre, et le rebond de la pièce
    def douce(nom, e, coul, lieu, vers, taille):
        d = bpy.data.lights.new(nom, "AREA"); d.energy, d.color, d.shape, d.size = e, coul, "DISK", taille
        o = bpy.data.objects.new(nom, d); sc.collection.objects.link(o); o.location = lieu
        o.rotation_euler = (Vector(vers) - Vector(lieu)).to_track_quat("-Z", "Y").to_euler(); o.visible_glossy = False
        return o
    douce("ciel", 30.0, (.86, .93, 1.0), (-1.35, -1.9, 1.75), (0, 0, .25), 1.5)
    douce("rebond", 13.0, (1.0, .88, .74), (1.5, -1.9, .9), (0, 0, .3), 1.7)
    fd = sc.world.node_tree.nodes.get("Background") or next(n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND")
    fd.inputs[0].default_value = lin("#EFE3D3"); fd.inputs[1].default_value = .16
    return sc


def sortie_exr(sc, dossier, nom, papier=False, alpha=True):
    """Une image linéaire débruitée, son opacité, et la place du papier."""
    vl = bpy.context.view_layer
    vl.cycles.denoising_store_passes = True
    if not any(x.name == "imprime" for x in vl.aovs):
        x = vl.aovs.add(); x.name, x.type = "imprime", "COLOR"
    g = bpy.data.node_groups.new("rec-" + nom, "CompositorNodeTree")
    rl = g.nodes.new("CompositorNodeRLayers"); fo = g.nodes.new("CompositorNodeOutputFile")
    fo.format.media_type, fo.format.file_format = "MULTI_LAYER_IMAGE", "OPEN_EXR_MULTILAYER"
    fo.format.color_depth, fo.format.exr_codec = "16", "ZIP"
    fo.directory = str(dossier)
    d = g.nodes.new("CompositorNodeDenoise")
    for a, b in (("Image", "Image"), ("Albedo", "Denoising Albedo"), ("Normal", "Denoising Normal")):
        g.links.new(rl.outputs[b], d.inputs[a])
    fo.file_output_items.new("RGBA", "image"); g.links.new(d.outputs[0], fo.inputs[0])
    fo.file_output_items.new("FLOAT", "opaque"); g.links.new(rl.outputs["Alpha"], fo.inputs[1])
    if papier:
        fo.file_output_items.new("RGBA", "imprime"); g.links.new(rl.outputs["imprime"], fo.inputs[2])
    sc.compositing_node_group = g
    fo.file_name = nom
    sc.cycles.use_denoising = False
    sc.render.compositor_denoise_final_quality = "HIGH"


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("mode", choices=("essai", "couches", "papier")); a.add_argument("sortie", nargs="?"); a.add_argument("t", nargs="?", type=float, default=plan.DUREE)
    a.add_argument("--ech", type=float); a.add_argument("--rayons", type=int); a.add_argument("--quoi", default="")
    a = a.parse_args()
    ech, rayons = dict(essai=(.3, 16), couches=(1.5, 14), papier=(1.0, 48))[a.mode]
    a.ech, a.rayons = a.ech or ech, a.rayons or rayons
    if a.mode != "essai":
        a.t = -1
    try:
        bpy.ops.preferences.addon_enable(module="cycles")
    except Exception:
        pass
    prise.camera = lambda t: plan.camera(t if t >= 0 else -1)      # image -1 : la vue unique qui sert à calculer les couches
    sc = monter()
    scene.regler(sc, a.ech, a.rayons, flou=False)
    i = -1 if a.t < 0 else a.t * prise.FPS
    sc.frame_set(int(i), subframe=i % 1)
    carte = bpy.data.materials["papier"].node_tree.nodes["carte"].inputs[0]
    if a.mode == "essai":
        carte.default_value = 1.0
        sc.render.image_settings.file_format = "OPEN_EXR"
        sc.render.filepath = a.sortie + ".exr"
        d = time.time(); bpy.ops.render.render(write_still=True); print(f"essai : {time.time() - d:.1f} s", flush=True)
    if a.mode == "couches":
        noms = lambda *q: [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render and o.name.split(".")[0] in q]
        tout = [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render and o.name.split(".")[0] not in ("fenetre", "branches")]
        G = dict(mur=noms("mur"), meuble=noms("plateau", "corps", "lames"), cadre=noms("affiche", "cadre-bas", "cadre-haut", "cadre-gauche", "cadre-droite", "fond"),
                 vase=noms("vase", "tiges", "disques"), balle=noms("balle", "couture", "pelote"), tirage=noms("tirage", "tirage-photo"))
        pris = {o.name for g in G.values() for o in g}
        G["livres"] = [o for o in tout if o.name not in pris]
        print({k: [o.name for o in v] for k, v in G.items()}, flush=True)
        sc.render.film_transparent = True
        for nom, objets in G.items():
            if a.quoi and nom not in a.quoi.split(","):
                continue
            ici = {o.name for o in objets}
            for o in tout:
                o.visible_camera = o.name in ici
            sortie_exr(sc, D, nom, papier=nom == "cadre")
            d = time.time(); bpy.ops.render.render(); print(f"{nom} : {time.time() - d:.1f} s", flush=True)
    if a.mode == "papier":                     # la lumière reçue par le papier, vue de face, sans ce qui passe devant
        carte.default_value = 1.0
        tout = [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render and o.name.split(".")[0] not in ("fenetre", "branches")]
        for o in tout:
            o.visible_camera = o.name == "affiche"
        cam = bpy.data.cameras.new("face"); oc = bpy.data.objects.new("face", cam); sc.collection.objects.link(oc); sc.camera = oc
        cam.type, cam.ortho_scale, cam.sensor_fit = "ORTHO", prise.HAUT, "VERTICAL"
        c = prise.papier(0, prise.HAUT / 2, .5)
        oc.matrix_world = Matrix([[prise.U[k], prise.V[k], prise.N[k], c[k]] for k in range(3)] + [[0, 0, 0, 1]])
        sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 840, 1188, round(100 * a.ech)
        sortie_exr(sc, D, "lumiere")
        d = time.time(); bpy.ops.render.render(); print(f"papier : {time.time() - d:.1f} s", flush=True)
