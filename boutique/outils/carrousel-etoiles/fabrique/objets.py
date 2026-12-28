"""Objets 3D du carrousel : formes douces, modelées par distance puis rendues avec Blender, sur fond transparent.
   Il faut : pip install bpy scikit-image scipy (gratuits)
   python objets.py [--taille 600] [--rayons 72] [--fils 2] SORTIE nom [nom ...]     (tout = tous les objets, environ 40 s par objet sur un cœur)
   python objets.py webp SORTIE ../page                                              (compresse les PNG pour la page)"""
import argparse, math, sys, time, warnings
from pathlib import Path
warnings.filterwarnings("ignore")
import bpy
import numpy as np
from scipy.ndimage import gaussian_filter
from skimage.measure import marching_cubes

BRUN, CREME, SABLE, BLEU = "#3B2418", "#F6EEE3", "#EADDCB", "#9CC4E8"
CARAMEL, OR, BLANC = "#B5753F", "#FFD27A", "#FFFBF4"


def lin(h):
    n = int(h[1:], 16); c = [(n >> d & 255) / 255 for d in (16, 8, 0)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c) + (1.,)


# ---------- distances ----------
class G:
    def __init__(s, lx, ly, lz, n=170, c=(0, 0, 0)):
        s.h = 2 * max(lx, ly, lz) / n
        s.o = np.array([c[0] - lx, c[1] - ly, c[2] - lz], np.float32)
        s.x, s.y, s.z = np.meshgrid(*[np.arange(o - 0, o + 2 * l + s.h / 2, s.h, dtype=np.float32) for o, l in zip(s.o, (lx, ly, lz))], indexing="ij")


def smin(a, b, k):
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)
def smax(a, b, k): return -smin(-a, -b, k)
def boule(x, y, z, c, r): return np.sqrt((x - c[0]) ** 2 + (y - c[1]) ** 2 + (z - c[2]) ** 2) - r
def ovale(x, y, z, c, r):
    q = [(v - o) / a for v, o, a in zip((x, y, z), c, r)]
    k0 = np.sqrt(sum(v * v for v in q)); k1 = np.sqrt(sum((v / a) ** 2 for v, a in zip(q, r))) + 1e-6
    return k0 * (k0 - 1) / k1
def boite(x, y, z, c, d, r):
    q = [np.abs(v - o) - (a - r) for v, o, a in zip((x, y, z), c, d)]
    return np.sqrt(sum(np.maximum(v, 0) ** 2 for v in q)) + np.minimum(np.maximum(np.maximum(q[0], q[1]), q[2]), 0) - r
def trait2(x, z, pts):                                             # distance à une ligne brisée, vue de face
    d = np.full_like(x, 9.)
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        ux, uz = bx - ax, bz - az; t = np.clip(((x - ax) * ux + (z - az) * uz) / (ux * ux + uz * uz + 1e-9), 0, 1)
        d = np.minimum(d, np.hypot(x - ax - t * ux, z - az - t * uz))
    return d
def tube(x, y, z, pts, r):
    d = np.full_like(x, 9.)
    for a, b in zip(pts, pts[1:]):
        a, b = np.array(a, float), np.array(b, float); u = b - a
        t = np.clip(((x - a[0]) * u[0] + (y - a[1]) * u[1] + (z - a[2]) * u[2]) / (u @ u + 1e-9), 0, 1)
        d = np.minimum(d, np.sqrt((x - a[0] - t * u[0]) ** 2 + (y - a[1] - t * u[1]) ** 2 + (z - a[2] - t * u[2]) ** 2))
    return d - r
def coeur2(x, z, e):
    x, z = np.abs(x) / e, z / e + .56
    haut = np.hypot(x - .25, z - .75) - math.sqrt(2) / 4
    m = .5 * np.maximum(x + z, 0)
    bas = np.sqrt(np.minimum(x ** 2 + (z - 1) ** 2, (x - m) ** 2 + (z - m) ** 2)) * np.sign(x - z)
    return np.where(z + x > 1, haut, bas) * e
def etoile2(x, z, r, creux, rond):
    k1 = (.809016994375, -.587785252292); k2 = (-k1[0], k1[1]); x = np.abs(x)
    for k in (k1, k2):
        m = 2 * np.maximum(k[0] * x + k[1] * z, 0); x, z = x - m * k[0], z - m * k[1]
    x = np.abs(x); z = z - r; bx, bz = -creux * k1[1], creux * k1[0] - 1
    h = np.clip((x * bx + z * bz) / (bx * bx + bz * bz), 0, r)
    return np.hypot(x - bx * h, z - bz * h) * np.sign(z * bx - x * bz) - rond
def gonfler(d, y, dm, ep): return np.sqrt(np.maximum(d + dm, 0) ** 2 + (y * dm / ep) ** 2) - dm


# ---------- Blender ----------
def matiere(coul, rug=.42, metal=0., sss=.12, vernis=.25, transp=0., velours=0.):
    m = bpy.data.materials.new("m"); m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); e = b.inputs
    e["Base Color"].default_value = lin(coul); e["Roughness"].default_value = rug; e["Metallic"].default_value = metal
    e["Subsurface Weight"].default_value = 0 if metal else sss; e["Subsurface Radius"].default_value = (1, .55, .35); e["Subsurface Scale"].default_value = .16
    e["Coat Weight"].default_value = vernis; e["Coat Roughness"].default_value = .18; e["Transmission Weight"].default_value = transp
    e["Sheen Weight"].default_value = velours; e["Sheen Roughness"].default_value = .4
    return m


PIVOT = None
def solide(f, g, mat, lisse=1.2):
    if lisse: f = gaussian_filter(f, lisse)
    v, t, _, _ = marching_cubes(f, 0, spacing=(g.h,) * 3, gradient_direction="ascent")
    v = v + g.o; me = bpy.data.meshes.new("o")
    me.vertices.add(len(v)); me.vertices.foreach_set("co", v.astype(np.float32).ravel())
    me.loops.add(t.size); me.loops.foreach_set("vertex_index", t.astype(np.int32).ravel())
    me.polygons.add(len(t)); me.polygons.foreach_set("loop_start", np.arange(0, t.size, 3, dtype=np.int32))
    me.update(calc_edges=True); me.polygons.foreach_set("use_smooth", np.ones(len(t), bool)); me.materials.append(mat)
    o = bpy.data.objects.new("o", me); bpy.context.scene.collection.objects.link(o); o.parent = PIVOT
    return o


def coeur(c, **k):
    g = G(1.12, .62, 1.08); d = coeur2(g.x, g.z, 1.66); solide(gonfler(d, g.y, .62, .46), g, matiere(c, **k), 3.4); return (6, -12, 16)
def etoile(c, **k):
    g = G(1.15, .5, 1.15); d = etoile2(g.x, g.z + .06, .84, .52, .15); solide(gonfler(d, g.y, .50, .36), g, matiere(c, **k), 3); return (8, 13, -20)
def lune():
    g = G(1.1, .45, 1.1); d = smax(np.hypot(g.x, g.z) - .98, -(np.hypot(g.x - .47, g.z - .2) - .80), .10) - .02
    solide(gonfler(d, g.y, .30, .30), g, matiere("#EFC98C", .5, sss=.2, vernis=.12), 2.4)
    g = G(.34, .2, .34, 110, (.30, 0, -.02)); d = etoile2(g.x - .30, g.z + .02, .235, .5, .055); solide(gonfler(d, g.y, .14, .12), g, matiere(BLEU, .3, vernis=.6), 1.6)
    g = G(.12, .06, .40, 190, (.255, 0, .56)); solide(tube(g.x, g.y, g.z, [(.215, 0, .92), (.29, 0, .22)], .0115), g, matiere(BRUN, .6), 0)
    return (5, 6, 10)
def nuage():
    g = G(1.25, .7, .8); f = np.full_like(g.x, 9.)
    for cx, cy, cz, r in ((-.70, .02, -.16, .33), (-.27, -.05, .15, .50), (.29, .03, .08, .45), (.73, -.02, -.17, .31), (.0, -.12, -.17, .42), (.48, -.16, -.2, .3), (-.46, -.18, -.2, .29)):
        f = smin(f, boule(g.x, g.y, g.z, (cx, cy, cz), r), .07)
    solide(smax(f, -(g.z + .42), .16), g, matiere(BLANC, .62, sss=.28, vernis=0, velours=.25), 1.4); return (4, 0, 14)
def tetine():
    g = G(1.1, .5, .75); y = g.y - .22 * g.x ** 2; d = smin(np.hypot(g.x - .43, g.z) - .47, np.hypot(g.x + .43, g.z) - .47, .42)
    f = smax(d, np.abs(y) - .075, .09)
    for s in (-1, 1): f = smax(f, -(np.hypot((g.x - s * .56) * 1.5, g.z) - .12), .05)
    solide(f, g, matiere(CARAMEL, .36, vernis=.5), 1)
    g = G(.42, .25, .42, 120, (0, -.13, 0)); solide(smax(np.hypot(g.x, g.z) - .30, np.abs(g.y + .13) - .10, .09), g, matiere(CREME, .36, vernis=.5), .8)
    g = G(.62, .62, .62, 150, (0, -.27, -.36)); u, w = g.z + .36, g.y + .27; w2 = w * .94 + u * .34; u2 = u * .94 - w * .34
    solide(np.hypot(np.hypot(g.x, u2) - .43, w2) - .068, g, matiere(CREME, .3, vernis=.6), .6)
    g = G(.4, .6, .4, 130, (0, .48, 0)); f = smin(ovale(g.x, g.y, g.z, (0, .66, 0), (.24, .30, .24)), smax(np.hypot(g.x, g.z) - .13, np.abs(g.y - .3) - .3, .04), .14)
    solide(f, g, matiere("#EFCB95", .22, sss=.3, transp=.35, vernis=.6), 1); return (12, -24, -34)
def ballon():
    g = G(.95, .95, 1.1, 170, (0, 0, .30)); r = np.sqrt(g.x ** 2 + g.y ** 2); e = 1 + .16 * np.clip((g.z - .3) / .9, -1, 1)
    f = ovale(g.x / e, g.y / e, g.z, (0, 0, .34), (.74, .74, .90)); f = smin(f, smax(r - .05 - .5 * np.maximum(-.56 - g.z, 0), np.abs(g.z + .61) - .06, .02), .05)
    solide(f, g, matiere(BLEU, .16, sss=.2, vernis=1.), 1)
    p = [(.10 * math.sin(k / 26 * 7.2) * min(k / 8, 1), .03 * math.sin(k / 4), -.66 - k / 26 * .92) for k in range(27)]
    g = G(.2, .12, .56, 200, (0, 0, -1.12)); solide(tube(g.x, g.y, g.z, p, .0125), g, matiere(BRUN, .6), 0); return (3, 9, 0)
def tasse():
    g = G(1.35, .9, .8, 220); r = np.hypot(g.x, g.y); rz = .72 + .13 * g.z / .55
    f = smax((r - rz) * .985, np.abs(g.z) - .56, .09); f = smin(f, smax(np.hypot(np.hypot((g.x - .86) * .92, g.z * .86 - .02) - .30, g.y * .9) - .075, -(r - rz + .03), .03), .05)
    f = smax(f, -smax(r - rz + .075, -(g.z + .42), .06), .035); solide(f, g, matiere(CREME, .28, vernis=.7), .9)
    g = G(.86, .86, .1, 200, (0, 0, .33)); r = np.hypot(g.x, g.y); solide(smax(r - .735, np.abs(g.z - .33) - .03, .01), g, matiere("#7A4A2A", .3, sss=.05, vernis=.4), .4)
    g = G(.5, .5, .06, 200, (0, 0, .365)); a = math.radians(-22); u, v = g.x * math.cos(a) - g.y * math.sin(a), g.x * math.sin(a) + g.y * math.cos(a)
    solide(smax(coeur2(u, v, .82), np.abs(g.z - .362) - .016, .012), g, matiere("#F7E3C6", .5), .6)
    g = G(1.32, 1.32, .16, 200, (0, 0, -.60)); r = np.hypot(g.x, g.y); s = -.66 + .13 * np.clip((r - .55) / .72, 0, 1) ** 1.7
    solide(smax(r - 1.24, np.abs(g.z - s) - .034, .05), g, matiere(CREME, .28, vernis=.7), .8); return (31, 0, -22)
def lettre():
    g = G(1.2, .2, .86, 220); f = boite(g.x, g.y, g.z, (0, 0, 0), (1.08, .075, .74), .05)
    for s in (-1, 1): f = smax(f, -(np.sqrt(trait2(g.x, g.z, [(s * 1.05, -.71), (s * .10, .0)]) ** 2 + (g.y + .075) ** 2) - .016), .012)
    solide(f, g, matiere("#F1E3CF", .58, vernis=.05), .7)
    g = G(1.2, .1, .8, 220, (0, -.095, .3)); d = np.maximum(.80 * np.abs(g.x) - .60 * g.z * -1 - .60 * .70 - .055, g.z - .73)
    d = smax((np.abs(g.x) * .62 - (g.z + .13) * .785), g.z - .735, .06); solide(smax(d, np.abs(g.y + .095) - .026, .022), g, matiere(BLANC, .55, vernis=.05), .8)
    g = G(.34, .2, .34, 120, (0, -.15, -.02)); d = coeur2(g.x, g.z + .02, .44); solide(gonfler(d, g.y + .13, .165, .11), g, matiere(BLEU, .3, vernis=.6), 1.8); return (10, -9, 24)
def boucle(s, e=1.):                                               # une coque du nœud, vue de face
    return [(s * e * (.98 * math.sin(math.pi * t) ** .9 * (.55 + .45 * math.cos(2.2 * (t - .5)))), e * (.10 + .47 * math.sin(2 * math.pi * t) * (1 if t < .5 else .82) + .16 * math.sin(math.pi * t))) for t in np.linspace(0, 1, 30)]
def noeud(g, c, e, z0, larg=.2):
    f = np.full_like(g.x, 9.); z = g.z - z0
    for s in (-1, 1):
        f = np.minimum(f, smax(trait2(g.x, z, boucle(s, e)) - .036 * e - .01, np.abs(g.y) - larg * e, .04))
        f = np.minimum(f, smax(trait2(g.x, z, [(0, .06 * e), (s * .30 * e, -.05 * e), (s * .62 * e, -.03 * e), (s * .84 * e, -.16 * e)]) - .032 * e - .008, np.abs(g.y + .02) - larg * .9 * e, .04))
    f = np.minimum(f, boite(g.x, g.y, z, (0, 0, .09 * e), (.15 * e, larg * 1.12 * e, .15 * e), .08 * e)); solide(f, g, matiere(c, .34, sss=.1, vernis=.35), 1)
def cadeau():
    g = G(.86, .86, 1.05, 190, (0, 0, -.2)); solide(boite(g.x, g.y, g.z, (0, 0, -.36), (.70, .70, .60), .05), g, matiere("#6E432B", .5, vernis=.15), .7)
    solide(boite(g.x, g.y, g.z, (0, 0, .28), (.78, .78, .15), .05), g, matiere("#7D4E33", .5, vernis=.15), .7)
    m = matiere(CREME, .34, vernis=.35); r = np.minimum(np.minimum(boite(g.x, g.y, g.z, (0, 0, -.36), (.13, .722, .60), .02), boite(g.x, g.y, g.z, (0, 0, -.36), (.722, .13, .60), .02)),
                                                        np.minimum(boite(g.x, g.y, g.z, (0, 0, .28), (.13, .803, .172), .02), boite(g.x, g.y, g.z, (0, 0, .28), (.803, .13, .172), .02)))
    solide(r, g, m, .5); noeud(G(.95, .3, .55, 230, (0, 0, .72)), CREME, .82, .46); return (22, 0, 33)
def fleur():
    g = G(1.15, .5, 1.15, 200); f = np.full_like(g.x, 9.)
    for couche, (n, l, r0, dec, yy) in enumerate(((9, .47, .60, 0, .10), (9, .37, .46, .5, -.05))):
        for k in range(n):
            a = 2 * math.pi * (k + dec) / n; u = g.x * math.cos(a) - g.z * math.sin(a); v = g.x * math.sin(a) + g.z * math.cos(a)
            y = g.y - yy + .34 * np.clip(v, 0, 2) ** 2 - .30 * np.abs(u) * (u != 0) * .5
            f = np.minimum(f, ovale(u, y, v, (0, 0, r0), (.215 - .03 * couche, .055, l)))
    solide(f, g, matiere("#FFF4E6", .55, sss=.3, vernis=.05, velours=.2), 1)
    g = G(.42, .4, .42, 170, (0, -.16, 0)); f = ovale(g.x, g.y, g.z, (0, -.10, 0), (.27, .17, .27))
    for k in range(70):
        r, a = .262 * math.sqrt((k + .5) / 70), k * 2.39996; f = smin(f, boule(g.x, g.y, g.z, (r * math.cos(a), -.10 - .175 * math.sqrt(max(1 - (r / .275) ** 2, 0)), r * math.sin(a)), .030), .012)
    solide(f, g, matiere("#D9963F", .5, sss=.15, vernis=.1), .5); return (-12, 8, 26)
def perle(c, **k):
    g = G(.8, .8, .8, 140); solide(boule(g.x, g.y, g.z, (0, 0, 0), .74), g, matiere(c, **k), 0); return (0, 0, 0)


OBJETS = {
    "coeur-bleu": lambda: coeur(BLEU, rug=.24, vernis=.9), "coeur-brun": lambda: coeur("#70432A", rug=.24, vernis=.9), "coeur-caramel": lambda: coeur("#C98B52", rug=.26, vernis=.8),
    "etoile-or": lambda: etoile(OR, rug=.22, metal=1., vernis=0.), "etoile-brune": lambda: etoile("#8A5638", rug=.3, vernis=.8), "lune": lune, "nuage": nuage, "tetine": tetine, "ballon": ballon,
    "tasse": tasse, "lettre": lettre, "cadeau": cadeau, "fleur": fleur,
    "perle-creme": lambda: perle(CREME, rug=.2, vernis=1.), "perle-bleue": lambda: perle(BLEU, rug=.2, vernis=1.), "perle-caramel": lambda: perle(CARAMEL, rug=.2, vernis=1.)}


def scene(taille, rayons, fils):
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene
    s.render.engine = "CYCLES"; c = s.cycles; c.device = "CPU"; c.samples = rayons; c.use_adaptive_sampling = True; c.adaptive_threshold = .02
    c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.max_bounces = 6; c.sample_clamp_indirect = 4
    s.render.threads_mode, s.render.threads = "FIXED", fils; s.render.film_transparent = True; s.render.resolution_x = s.render.resolution_y = taille
    s.render.image_settings.file_format = "PNG"; s.render.image_settings.color_mode = "RGBA"
    for v in ("Khronos PBR Neutral", "Standard"):
        try: s.view_settings.view_transform = v; break
        except TypeError: pass
    w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; f = w.node_tree.nodes.get("Background") or w.node_tree.nodes.new("ShaderNodeBackground")
    f.inputs[0].default_value = (.95, .90, .86, 1); f.inputs[1].default_value = .62
    for pos, t, e, coul in (((-3.0, -3.6, 3.9), 3.0, 330, (1, .95, .88)), ((4.2, -2.6, .2), 4.0, 95, (.90, .95, 1)), ((1.8, 3.4, 3.2), 2.2, 260, (1, .97, .93))):
        l = bpy.data.lights.new("l", "AREA"); l.shape = "DISK"; l.size = t; l.energy = e; l.color = coul; o = bpy.data.objects.new("l", l); s.collection.objects.link(o)
        o.location = pos; o.rotation_euler = (-__import__("mathutils").Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); s.collection.objects.link(cam); s.camera = cam; cam.location = (0, -10, 0); cam.rotation_euler = (math.pi / 2, 0, 0); cam.data.lens = 104
    return s


def webp(source, page):
    from PIL import Image
    for f in sorted(Path(source).glob("*.png")):
        i = Image.open(f).convert("RGBA")
        if f.stem.startswith("perle"): i = i.resize((256, 256), Image.LANCZOS)
        i.save(Path(page, f.stem + ".webp"), quality=86, method=6)


if __name__ == "__main__":
    if sys.argv[1:2] == ["webp"]: sys.exit(webp(*sys.argv[2:4]))
    a = argparse.ArgumentParser(); a.add_argument("--taille", type=int, default=600); a.add_argument("--rayons", type=int, default=72); a.add_argument("--fils", type=int, default=2)
    a.add_argument("sortie"); a.add_argument("noms", nargs="+"); a = a.parse_args(); Path(a.sortie).mkdir(parents=True, exist_ok=True)
    for nom in (OBJETS if a.noms == ["tout"] else a.noms):
        t = time.time(); s = scene(a.taille, a.rayons, a.fils); PIVOT = bpy.data.objects.new("p", None); s.collection.objects.link(PIVOT)
        rx, ry, rz = OBJETS[nom](); PIVOT.rotation_mode = "ZXY"; PIVOT.rotation_euler = tuple(math.radians(v) for v in (rx, ry, rz))
        t1 = time.time(); s.render.filepath = str(Path(a.sortie, nom + ".png").resolve()); bpy.ops.render.render(write_still=True)
        print(f"{nom} : forme {t1 - t:.1f} s, rendu {time.time() - t1:.1f} s", s.view_settings.view_transform, flush=True)
