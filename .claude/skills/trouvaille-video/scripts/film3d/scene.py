"""Scène Blender (Cycles, processeur) : l'affiche sur un meuble en chêne, la nuit.

  python scene.py image SORTIE.png t [--ech 0.5] [--rayons 64] [--groupes lune=1,bougie=1,...]
  python scene.py suite DOSSIER i0 i1 ... [--vite]         images clés EXR (une couche par lumière + profondeur)
  python scene.py direct DOSSIER/direct i0 i1 ... [--vite] images complètes, flou de bougé compris
"""
import argparse
import math
import os
import random
import sys
import time
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import prise  # noqa: E402

RACINE = Path(os.environ.get("FILM3D", "film3d")).resolve()    # dossier de travail (textures, objets, affiches)
GROUPES = ("lune", "bougie", "lampe", "halo", "piece", "nuit")


def lin(hexa, a=1.0):
    n = int(hexa[1:], 16)
    c = [((n >> d & 255) / 255) for d in (16, 8, 0)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c) + (a,)


# ---------- petites aides ----------
class Mat:
    """Construit un matériau : m.n("TexNoise", Vector=..., Scale=3) crée un nœud, relie ou règle ses entrées."""
    def __init__(self, nom):
        self.m = bpy.data.materials.new(nom)
        self.m.use_nodes = True
        self.t = self.m.node_tree
        self.t.nodes.clear()
        self.sortie = self.t.nodes.new("ShaderNodeOutputMaterial")

    def n(self, genre, props=None, **entrees):
        x = self.t.nodes.new("ShaderNode" + genre)
        for k, v in (props or {}).items():
            setattr(x, k, v)
        for k, v in entrees.items():
            k = k.replace("_", " ")
            e = x.inputs[int(k[1:])] if k[0] == "i" and k[1:].isdigit() else x.inputs[k]
            if isinstance(v, bpy.types.NodeSocket):
                self.t.links.new(v, e)
            else:
                e.default_value = v
        return x

    def calc(self, op, a, b=0.0, c=0.0):
        return self.n("Math", {"operation": op}, i0=a, i1=b, i2=c).outputs[0]

    def rampe(self, f, *points):
        r = self.n("ValToRGB", Fac=f)
        e = r.color_ramp.elements
        while len(e) < len(points):
            e.new(.5)
        for x, (p, c) in zip(e, points):
            x.position, x.color = p, c if isinstance(c, tuple) else (c, c, c, 1)
        return r.outputs[0]

    def mele(self, f, a, b, mode="MIX"):
        x = self.n("Mix", {"data_type": "RGBA", "blend_type": mode})
        for e, v in ((x.inputs[0], f), (x.inputs[6], a), (x.inputs[7], b)):
            if isinstance(v, bpy.types.NodeSocket):
                self.t.links.new(v, e)
            else:
                e.default_value = v
        return x.outputs[2]

    def fin(self, bsdf):
        self.t.links.new(bsdf.outputs[0], self.sortie.inputs[0])
        return self.m


def objet(nom, sommets, faces, mat=None, uv=None, doux=False):
    me = bpy.data.meshes.new(nom)
    me.from_pydata([tuple(map(float, s)) for s in sommets], [], faces)
    me.update()
    if uv is not None:
        c = me.uv_layers.new(name="uv")
        for lo in me.loops:
            c.data[lo.index].uv = uv[lo.vertex_index]
    if doux:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    o = bpy.data.objects.new(nom, me)
    bpy.context.scene.collection.objects.link(o)
    if mat:
        me.materials.append(mat)
    return o


def boite(nom, l, p, h, mat, chanfrein=.002, seg=3):
    x, y, z = l / 2, p / 2, h / 2
    s = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    o = objet(nom, s, f, mat, doux=True)
    if chanfrein:
        b = o.modifiers.new("b", "BEVEL")
        b.width, b.segments, b.harden_normals = chanfrein, seg, True
    return o


def tour_potier(nom, profil, mat, n=96, ovale=1.0):
    """Révolution d'un profil [(rayon, hauteur)] lissé."""
    p = np.array(profil, float)
    s, f = [], []
    for r, z in p:
        for k in range(n):
            a = 2 * math.pi * k / n
            s.append((r * math.cos(a), r * ovale * math.sin(a), z))
    for i in range(len(p) - 1):
        for k in range(n):
            k2 = (k + 1) % n
            f.append((i * n + k, i * n + k2, (i + 1) * n + k2, (i + 1) * n + k))
    return objet(nom, s, f, mat, doux=True)


def courbe_lisse(points, n):
    """Catmull-Rom : n points réguliers le long d'une ligne brisée."""
    p = np.array(points, float)
    q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for t in np.linspace(0, len(p) - 1 - 1e-9, n):
        i = int(t); u = t - i
        a, b, c, d = q[i:i + 4]
        out.append(.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3))
    return np.array(out)


def tuyau(points, rayons, n=8):
    """Sommets et faces d'une tige qui suit des points."""
    P = np.array(points, float); s, f = [], []
    haut = np.array([.13, .21, .97])
    for i, p in enumerate(P):
        d = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]
        d /= np.linalg.norm(d) + 1e-9
        a = np.cross(d, haut); a /= np.linalg.norm(a) + 1e-9
        b = np.cross(d, a)
        for k in range(n):
            w = 2 * math.pi * k / n
            s.append(p + rayons[i] * (a * math.cos(w) + b * math.sin(w)))
    for i in range(len(P) - 1):
        for k in range(n):
            k2 = (k + 1) % n
            f.append((i * n + k, i * n + k2, (i + 1) * n + k2, (i + 1) * n + k))
    return s, f


def fusion(nom, morceaux, mat, doux=True, uv=False):
    S, F, UV = [], [], []
    for m in morceaux:
        d = len(S)
        S += list(m[0]); F += [tuple(i + d for i in g) for g in m[1]]
        if uv:
            UV += list(m[2])
    return objet(nom, S, F, mat, uv=UV if uv else None, doux=doux)


# ---------- matières ----------
def bois(nom, clair, moyen, fonce, graine=0.0, mat_=.42, relief=.12, debout=False):
    m = Mat(nom)
    co = m.n("TexCoord").outputs["Object"]
    if debout:                                 # fil du bois vertical
        q = m.n("SeparateXYZ", Vector=co).outputs
        co = m.n("CombineXYZ", i0=q[2], i1=q[0], i2=q[1]).outputs[0]
    rnd = m.n("ObjectInfo").outputs["Random"]
    dec = m.n("CombineXYZ", i0=m.calc("MULTIPLY", rnd, 13.7), i1=m.calc("MULTIPLY", rnd, 5.1), i2=graine).outputs[0]
    co = m.n("VectorMath", {"operation": "ADD"}, i0=co, i1=dec).outputs[0]
    veine = m.n("Mapping", Vector=co, Scale=(1.1, 9, 9)).outputs[0]
    n1 = m.n("TexNoise", Vector=veine, Scale=1.6, Detail=5.0, Roughness=.52, Distortion=.55).outputs[0]
    cernes = m.calc("PINGPONG", m.calc("MULTIPLY", n1, 11.0), 1.0)
    cernes = m.calc("POWER", cernes, 1.6)
    fibre = m.n("TexNoise", Vector=m.n("Mapping", Vector=co, Scale=(5, 330, 330)).outputs[0], Scale=1.0, Detail=5.0, Roughness=.62).outputs[0]
    pore = m.n("TexNoise", Vector=m.n("Mapping", Vector=co, Scale=(26, 900, 900)).outputs[0], Scale=1.0, Detail=2.0).outputs[0]
    pore = m.rampe(pore, (.58, 0.0), (.70, 1.0))
    grand = m.n("TexNoise", Vector=m.n("Mapping", Vector=co, Scale=(1.5, 4, 4)).outputs[0], Scale=1.2, Detail=3.0).outputs[0]
    f = m.calc("ADD", m.calc("MULTIPLY", cernes, .42), m.calc("MULTIPLY", fibre, .58))
    f = m.calc("ADD", f, m.calc("MULTIPLY", m.calc("SUBTRACT", grand, .5), .5))
    c = m.rampe(f, (.20, lin(clair)), (.52, lin(moyen)), (.88, lin(fonce)))
    c = m.mele(m.calc("MULTIPLY", pore, .55), c, lin("#2B180D"))
    h = m.calc("SUBTRACT", m.calc("MULTIPLY", fibre, .5), m.calc("MULTIPLY", pore, .9))
    bump = m.n("Bump", Strength=relief, Distance=.0006, Height=h).outputs[0]
    r = m.calc("ADD", mat_ - .08, m.calc("MULTIPLY", fibre, .22))
    return m.fin(m.n("BsdfPrincipled", Base_Color=c, Roughness=r, Normal=bump, Specular_IOR_Level=.42))


def enduit():
    m = Mat("mur")
    uv = m.n("TexCoord").outputs["UV"]
    def im(nom, coul):
        x = m.n("TexImage", {"image": bpy.data.images.load(str(RACINE / nom)), "interpolation": "Linear"}, Vector=uv)
        x.image.colorspace_settings.name = coul
        return x.outputs[0]
    b = m.n("Bump", Strength=.55, Distance=.0032, Height=im("mur-relief.png", "Non-Color")).outputs[0]
    return m.fin(m.n("BsdfPrincipled", Base_Color=im("mur-couleur.png", "sRGB"), Roughness=.88, Normal=b, Specular_IOR_Level=.25))


def papier(image, vide):
    """Papier mat. L'affiche est rendue sans étoiles ; ce qui est imprimé en plus sort dans une couche à part
    (« imprime »), pour pouvoir le faire disparaître et revenir au montage. « carte » = papier blanc de mesure."""
    m = Mat("papier")
    uv = m.n("TexCoord").outputs["UV"]
    def im(f):
        return m.n("TexImage", {"image": bpy.data.images.load(str(f)), "interpolation": "Cubic", "extension": "EXTEND"}, Vector=uv).outputs[0]
    a, b = im(image), im(vide)
    co = m.n("TexCoord").outputs["Object"]
    g = m.n("TexNoise", Vector=co, Scale=2600.0, Detail=3.0, Roughness=.6).outputs[0]
    g2 = m.n("TexNoise", Vector=co, Scale=520.0, Detail=3.0, Roughness=.6).outputs[0]
    bo = m.n("Bump", Strength=.20, Distance=.00012, Height=m.calc("ADD", g, m.calc("MULTIPLY", g2, .8))).outputs[0]
    c = m.mele(.10, b, m.rampe(g, (.35, .55), (.65, 1.0)), "MULTIPLY")
    d = m.n("VectorMath", {"operation": "SUBTRACT"}, i0=a, i1=b).outputs[0]
    d = m.n("VectorMath", {"operation": "MAXIMUM"}, i0=d, i1=(0, 0, 0)).outputs[0]
    m.n("OutputAOV", {"aov_name": "imprime"}, Color=d)
    encre = m.n("BsdfPrincipled", Base_Color=c, Roughness=.58, Normal=bo, Specular_IOR_Level=.38)
    blanc = m.n("BsdfDiffuse", Color=(.8, .8, .8, 1))
    choix = m.n("MixShader", {"name": "carte"}, Fac=0.0, i1=encre.outputs[0], i2=blanc.outputs[0])
    return m.fin(choix)


def simple(nom, couleur, rug=.6, **k):
    m = Mat(nom)
    return m.fin(m.n("BsdfPrincipled", Base_Color=lin(couleur) if isinstance(couleur, str) else couleur, Roughness=rug, **k))


def gres():
    """Grès émaillé crème, moucheté de brun."""
    m = Mat("gres")
    co = m.n("TexCoord").outputs["Object"]
    p = m.n("TexNoise", Vector=co, Scale=240.0, Detail=1.0).outputs[0]
    p2 = m.n("TexNoise", Vector=co, Scale=95.0, Detail=1.0).outputs[0]
    pt = m.calc("MAXIMUM", m.rampe(p, (.68, 0.0), (.72, 1.0)), m.rampe(p2, (.72, 0.0), (.75, 1.0)))
    t = m.n("TexNoise", Vector=co, Scale=9.0, Detail=4.0).outputs[0]
    c = m.mele(m.calc("MULTIPLY", pt, .8), m.rampe(t, (.3, lin("#D9CBB6")), (.7, lin("#EDE3D2"))), lin("#5A3A22"))
    b = m.n("Bump", Strength=.25, Distance=.0015, Height=m.n("TexNoise", Vector=m.n("Mapping", Vector=co, Scale=(1, 1, 7)).outputs[0], Scale=14.0, Detail=3.0).outputs[0]).outputs[0]
    return m.fin(m.n("BsdfPrincipled", Base_Color=c, Roughness=.34, Normal=b, Coat_Weight=.35, Coat_Roughness=.18))


def toile(nom, couleur):
    m = Mat(nom)
    co = m.n("TexCoord").outputs["Object"]
    a = m.n("TexWave", {"bands_direction": "X"}, Vector=co, Scale=420.0, Distortion=1.0, Detail=1.0).outputs[1]
    d = m.n("TexWave", {"bands_direction": "Y"}, Vector=co, Scale=420.0, Distortion=1.0, Detail=1.0).outputs[1]
    h = m.calc("MULTIPLY", a, d)
    n = m.n("TexNoise", Vector=co, Scale=30.0, Detail=5.0).outputs[0]
    c = m.mele(m.calc("MULTIPLY", n, .35), lin(couleur), (0.0, 0.0, 0.0, 1), "MIX")
    return m.fin(m.n("BsdfPrincipled", Base_Color=c, Roughness=.8, Normal=m.n("Bump", Strength=.3, Distance=.0004, Height=h).outputs[0], Sheen_Weight=.25))


def tranche_pages():
    m = Mat("pages")
    co = m.n("TexCoord").outputs["Object"]
    n = m.n("TexNoise", Vector=m.n("Mapping", Vector=co, Scale=(3, 3, 1500)).outputs[0], Scale=1.0, Detail=2.0).outputs[0]
    return m.fin(m.n("BsdfPrincipled", Base_Color=m.rampe(n, (.3, lin("#B9A68A")), (.7, lin("#EFE6D4"))), Roughness=.85))


def lunaire():
    """Disques nacrés de monnaie-du-pape : translucides, bord plus foncé."""
    m = Mat("lunaire")
    uv = m.n("TexCoord").outputs["UV"]
    s = m.n("SeparateXYZ", Vector=uv)
    r = s.outputs[0]
    v = m.n("TexNoise", Vector=m.n("TexCoord").outputs["Object"], Scale=160.0, Detail=4.0, Distortion=1.5).outputs[0]
    c = m.rampe(m.calc("ADD", r, m.calc("MULTIPLY", m.calc("SUBTRACT", v, .5), .10)), (.0, lin("#FBF6EC")), (.88, lin("#F3E9D6")), (.97, lin("#C2A67C")))
    dif = m.n("BsdfDiffuse", Color=c)
    tra = m.n("BsdfTranslucent", Color=c)
    bri = m.n("BsdfGlossy", Color=(1, 1, 1, 1), Roughness=.32)
    a = m.n("MixShader", Fac=.58, i1=dif.outputs[0], i2=tra.outputs[0])
    b = m.n("MixShader", Fac=.07, i1=a.outputs[0], i2=bri.outputs[0])
    return m.fin(b)


# ---------- scène ----------
def monter(affiche, vide):
    alea = random.Random(7)
    sc = bpy.context.scene
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    chene = bois("chene", "#C79C6B", "#A87A4B", "#6E4829")
    cadre = bois("cadre", "#D2AC7C", "#B98D5C", "#85603A", graine=4.0, relief=.10)

    # mur et meuble
    c4 = [(-3, 0, -1.5), (3, 0, -1.5), (3, 0, 2.6), (-3, 0, 2.6)]
    objet("mur", c4, [(0, 1, 2, 3)], enduit(), uv=[(x / 2.6 + .5, z / 2.6 + .3) for x, _, z in c4])
    pl = boite("plateau", 2.2, .44, .028, chene, .004, 4); pl.location = (0, -.22, -.014)
    corps = boite("corps", 2.14, .39, .62, chene, .002); corps.location = (0, -.20, -.028 - .31)
    lame = [(.0105 * math.cos(a), -.0105 * math.sin(a)) for a in np.linspace(0, math.pi, 11)]
    mor = []
    for k in range(-46, 47):
        x0 = k * .0228
        s = [(x0 + x, -.395 + y, z) for z in (-.032, -.62) for x, y in lame]
        n = len(lame)
        mor.append((s, [(i, i + n, i + n + 1, i + 1) for i in range(n - 1)]))
    fusion("lames", mor, bois("chene2", "#B78A59", "#946840", "#5E3D22", graine=9.0, debout=True))

    # affiche et cadre : posés droits, puis placés par la matrice de l'affiche
    P = Matrix([[*map(float, (prise.U[i], prise.V[i], prise.N[i], prise.PIED[i]))] for i in range(3)] + [[0, 0, 0, 1]])
    L, H, b, p = prise.LARG, prise.HAUT, prise.CADRE, prise.PROF
    n = 60
    s, uv, f = [], [], []
    for j in range(n + 1):
        for i in range(n + 1):
            u, v = i / n, j / n
            onde = .0007 * math.sin(5.1 * u + 1.3) * math.sin(3.7 * v + .4) + .0004 * math.sin(11 * v + 2 * u)
            s.append(((u - .5) * L, b + v * H, p - prise.RETRAIT + onde * min(1, 9 * min(u, 1 - u, v, 1 - v))))
            uv.append((u, v))
    for j in range(n):
        for i in range(n):
            a = j * (n + 1) + i
            f.append((a, a + 1, a + n + 2, a + n + 1))
    o = objet("affiche", s, f, papier(affiche, vide), uv=uv, doux=True)
    o.matrix_world = P
    for nom, lon, c, rot in (("bas", L + 2 * b, (0, b / 2), 0), ("haut", L + 2 * b, (0, H + 1.5 * b), math.pi),
                             ("gauche", H + 2 * b, (-(L + b) / 2, H / 2 + b), -math.pi / 2), ("droite", H + 2 * b, ((L + b) / 2, H / 2 + b), math.pi / 2)):
        g = b * .5
        # onglet : le côté intérieur est plus court
        s = [(-lon / 2, -g, 0), (lon / 2, -g, 0), (lon / 2 - b, g, 0), (-lon / 2 + b, g, 0)]
        s = s + [(x, y, p) for x, y, _ in s]
        o = objet("cadre-" + nom, s, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], cadre, doux=True)
        m = o.modifiers.new("b", "BEVEL"); m.width, m.segments, m.harden_normals = .0012, 3, True
        o.matrix_world = P @ Matrix.Translation((c[0], c[1], 0)) @ Matrix.Rotation(rot, 4, "Z")
    fond = boite("fond", L + b, H + b, .004, simple("carton", "#5b4632", .9), 0)
    fond.matrix_world = P @ Matrix.Translation((0, H / 2 + b, .006))

    # vase et monnaie-du-pape
    prof = courbe_lisse([(.001, .0), (.046, .0), (.054, .008), (.074, .055), (.080, .100), (.066, .150), (.036, .186), (.028, .208), (.031, .226), (.0335, .231),
                         (.030, .230), (.025, .208), (.030, .186), (.058, .150), (.070, .100), (.060, .040), (.001, .012)], 110)
    vase = tour_potier("vase", prof, gres(), 128)
    vase.location = (.315, -.165, 0)
    col = np.array([.315, -.165, .215])
    tiges, disques = [], []
    for k, (dx, dy, dz, pl_) in enumerate([(-.055, -.02, .42, .9), (.02, .01, .53, 1.0), (.105, -.05, .39, .85), (-.115, -.055, .29, .7), (.05, -.09, .30, .7)]):
        pts = [col + np.array([0, 0, -.12]) + np.array([-dx, -dy, 0]) * .10, col + np.array([dx, dy, 0]) * .08,
               col + np.array([dx * .45, dy * .45, dz * .45]), col + np.array([dx * 1.05, dy, dz])]
        c = courbe_lisse(pts, 46)
        tiges.append(tuyau(c, np.linspace(.0021, .0007, len(c)), 8))
        nb = int(15 * pl_)
        for j in range(nb):
            u = .36 + .64 * (j + alea.random() * .6) / nb
            i = min(int(u * 45), 44)
            base = c[i]
            axe = c[i + 1] - c[i]; axe /= np.linalg.norm(axe)
            a = j * 2.39996 + alea.uniform(-.4, .4)
            cote = np.cross(axe, [math.cos(a), math.sin(a), .1]); cote /= np.linalg.norm(cote)
            lon = alea.uniform(.014, .030) * (1.25 - .5 * u)
            att = base + (cote * .86 + axe * .5) * lon
            tiges.append(tuyau(courbe_lisse([base, base + (cote * .5 + axe * .42) * lon, att], 6), np.linspace(.0007, .0004, 6), 5))
            r = alea.uniform(.0135, .0195) * (1.12 - .3 * u)
            dirv = cote * .75 + axe * .55 + np.array([alea.uniform(-.3, .3), alea.uniform(-.3, .3), alea.uniform(-.25, .1)])
            dirv /= np.linalg.norm(dirv)
            q = np.cross(dirv, [alea.uniform(-1, 1), alea.uniform(-1, 1), alea.uniform(-.6, .6)]); q /= np.linalg.norm(q)
            z = np.cross(dirv, q)
            ce = att + dirv * r * 1.18
            S_, F_, U_ = [ce + z * r * .05], [], [(0, 0)]
            nr, na = 5, 30
            ga, gb = alea.uniform(0, 6), alea.uniform(.03, .10)
            for e in range(1, nr + 1):
                rr = (e / nr) ** .8
                for w in range(na):
                    th = 2 * math.pi * w / na
                    pointe = 1 + .10 * max(0, math.cos(th - math.pi)) ** 8
                    bomb = .05 * (1 - rr * rr) + gb * rr * rr * math.sin(2 * th + ga)
                    S_.append(ce + dirv * r * 1.18 * rr * math.cos(th) * pointe + q * r * .93 * rr * math.sin(th) + z * r * bomb)
                    U_.append((rr, w / na))
            for w in range(na):
                F_.append((0, 1 + w, 1 + (w + 1) % na))
                for e in range(nr - 1):
                    a0 = 1 + e * na
                    F_.append((a0 + w, a0 + na + w, a0 + na + (w + 1) % na, a0 + (w + 1) % na))
            disques.append((S_, F_, U_))
            bord = [ce + dirv * r * 1.18 * math.cos(t) * (1 + .10 * max(0, math.cos(t - math.pi)) ** 8) + q * r * .93 * math.sin(t) + z * r * gb * math.sin(2 * t + ga) for t in np.linspace(0, 2 * math.pi, 31)]
            tiges.append(tuyau(bord, [.00035] * 31, 5))
    fusion("tiges", tiges, simple("tige", "#8A6A43", .75))
    fusion("disques", disques, lunaire(), uv=True)

    # livres et bougie
    pile = [(.215, .150, .026, "#4A2E1E", .10), (.190, .135, .021, "#9CC4E8", -.16)]
    z = 0
    ici = np.array([-.318, -.175])
    pages = tranche_pages()
    for k, (l, p_, h, coul, rot) in enumerate(pile):
        t = toile(f"toile{k}", coul)
        ep = .0024
        for zz in (z + ep / 2, z + h - ep / 2):
            o = boite("couv", l, p_, ep, t, .0008, 2); o.location = (*ici, zz); o.rotation_euler[2] = rot
        dos = boite("dos", l, ep * 1.6, h, t, .0011, 3)
        dos.location = (ici[0] + math.sin(rot) * p_ / 2 * 1, ici[1] - math.cos(rot) * p_ / 2, z + h / 2); dos.rotation_euler[2] = rot
        o = boite("pages", l - .008, p_ - .008, h - 2 * ep, pages, 0); o.location = (*ici, z + h / 2); o.rotation_euler[2] = rot
        z += h
    pot = tour_potier("pot", courbe_lisse([(.001, 0), (.030, 0), (.0345, .004), (.0365, .030), (.0365, .062), (.0355, .0655), (.0335, .0645), (.0332, .040), (.001, .040)], 60), gres(), 96)
    centre = tuple(prise.BOUGIE[:2])
    pot.location = (*centre, z)
    cire = Mat("cire")
    cire = cire.fin(cire.n("BsdfPrincipled", Base_Color=lin("#F4E7CF"), Roughness=.42, Subsurface_Weight=1.0, Subsurface_Radius=(1.0, .45, .18), Subsurface_Scale=.012))
    o = tour_potier("cire", courbe_lisse([(.0005, .0515), (.010, .0512), (.022, .0522), (.0322, .0545), (.0330, .053), (.0330, .040)], 30), cire, 64)
    o.location = (*centre, z)
    fusion("meche", [tuyau([(0, 0, .050), (.0004, 0, .056), (.0016, .0003, .0615)], [.0008, .0008, .0006], 8)], simple("meche", "#1a100a", .9)).location = (*centre, z)
    fl = Mat("flamme")
    sz = fl.n("SeparateXYZ", Vector=fl.n("TexCoord").outputs["Generated"]).outputs[2]
    coul = fl.rampe(sz, (.0, (.05, .12, .9, 1)), (.14, (.9, .32, .06, 1)), (.45, (1.0, .52, .14, 1)), (1.0, (1.0, .30, .05, 1)))
    force = fl.rampe(sz, (.0, .10), (.22, .45), (.55, 1.0), (1.0, .35))
    fl = fl.fin(fl.n("Emission", Color=coul, Strength=fl.calc("MULTIPLY", force, 46.0)))
    flamme = tour_potier("flamme", courbe_lisse([(.0002, .0), (.0026, .0028), (.0041, .0075), (.0036, .0150), (.0018, .0235), (.0002, .0310)], 34), fl, 28)
    flamme.location = (centre[0] + .0012, centre[1], z + .0585)
    flamme.visible_diffuse = flamme.visible_glossy = flamme.visible_shadow = False
    flamme.hide_render = True                  # dessinée au montage, pour qu'elle bouge

    # tasse (Poly Haven, CC0)
    avant = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(RACINE / "objets/DiffuseTransmissionTeacup/DiffuseTransmissionTeacup.glb"))
    neufs = [o for o in bpy.data.objects if o not in avant]
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in neufs if o.type == "MESH" for c in o.bound_box]
    if pts:
        mi, ma = Vector(map(min, zip(*pts))), Vector(map(max, zip(*pts)))
        k = .142 / max(ma.x - mi.x, ma.y - mi.y)
        T = Matrix.Translation((.175, -.335, 0)) @ Matrix.Rotation(.7, 4, "Z") @ Matrix.Scale(k, 4) @ Matrix.Translation((-(mi.x + ma.x) / 2, -(mi.y + ma.y) / 2, -mi.z))
        for o in neufs:
            if o.parent is None:
                o.matrix_world = T @ o.matrix_world

    # ---------- lumières ----------
    vl = bpy.context.view_layer
    for g in GROUPES:
        vl.lightgroups.add(name=g)

    def lumiere(nom, genre, groupe, energie, couleur, lieu, vers=None, **k):
        d = bpy.data.lights.new(nom, genre)
        d.energy, d.color = energie, couleur[:3]
        for a, v in k.items():
            setattr(d, a, v)
        o = bpy.data.objects.new(nom, d)
        sc.collection.objects.link(o)
        o.location = lieu
        if vers is not None:
            o.rotation_euler = (Vector(vers) - Vector(lieu)).to_track_quat("-Z", "Y").to_euler()
        o.lightgroup = groupe
        return o

    lumiere("lune", "SUN", "lune", 3.2, lin("#8DB6E6"), (-2, -4, 4), (-2 + 1.05, -4 + 2.05, 4 - 1.62), angle=math.radians(.75))
    lumiere("bougie", "POINT", "bougie", 2.3, (1.0, .47, .15), (centre[0] + .001, centre[1], z + .084), shadow_soft_size=.026)
    lumiere("lampe", "AREA", "lampe", 26.0, (1.0, .70, .42), (1.05, -1.35, 1.35), (0, 0, .25), shape="DISK", size=.55)
    lumiere("lampe2", "AREA", "lampe", 9.0, (1.0, .78, .55), (-1.3, -1.7, .9), (0, 0, .3), shape="DISK", size=1.2)
    h = prise.ciel(0, 0, .10)
    lumiere("halo", "AREA", "halo", 3.0, lin("#BFDDF7"), tuple(h), tuple(prise.ciel(0, 0, 1.0)), shape="DISK", size=.30)
    lumiere("halo2", "AREA", "halo", 1.6, lin("#CFE4F8"), tuple(prise.ciel(0, 0, .34)), tuple(prise.ciel(0, 0, 0)), shape="DISK", size=.36)
    for k, (x, y, w) in enumerate(((0, 0, .42), (-.36, .12, .14), (.36, .12, .14), (-.2, .42, .14), (.2, .42, .14))):
        o = lumiere(f"piece{k}", "POINT", "piece", 1.0, lin("#BFDDF7"), tuple(prise.papier(x, prise.V_CARTE + y, w)), shadow_soft_size=.06)
    mo = bpy.data.worlds.new("nuit"); sc.world = mo
    mo.use_nodes = True
    fd = mo.node_tree.nodes.get("Background") or mo.node_tree.nodes.new("ShaderNodeBackground")
    fd.inputs[0].default_value = lin("#54708F"); fd.inputs[1].default_value = .035
    mo.lightgroup = "nuit"

    # fenêtre (elle ne sert qu'à faire l'ombre) : 2 x 3 carreaux, et une branche devant
    noir = simple("noir", "#000000", 1.0)
    fen = []
    def plaque(x0, x1, z0, z1):
        fen.append(([(x0, -2.75, z0), (x1, -2.75, z0), (x1, -2.75, z1), (x0, -2.75, z1)], [(0, 1, 2, 3)]))
    X0, X1, Z0, Z1 = -1.788, -.488, 1.588, 3.448
    plaque(-9, X0, -4, 9); plaque(X1, 9, -4, 9); plaque(X0, X1, -4, Z0); plaque(X0, X1, Z1, 9)
    plaque((X0 + X1) / 2 - .022, (X0 + X1) / 2 + .022, Z0, Z1)
    for q in (1, 2):
        zz = Z0 + (Z1 - Z0) * q / 3
        plaque(X0, X1, zz - .016, zz + .016)
    ombres = [fusion("fenetre", fen, noir, doux=False)]
    feu = []
    for b_ in range(5):
        x, zz = X0 - .12 + .33 * b_, Z1 + .16
        c = courbe_lisse([(x, -2.45, zz), (x + .06, -2.42, zz - .35), (x + .20, -2.40, zz - .72 - .10 * (b_ % 3)), (x + .27, -2.38, zz - 1.02 - .16 * (b_ % 2))], 24)
        feu.append(tuyau(c, np.linspace(.007, .002, 24), 6))
        for j in range(3, 24):
            for cote in (-1, 1):
                if alea.random() < .28:
                    continue
                an = cote * alea.uniform(.5, 1.2) - 1.35
                lo, la = alea.uniform(.055, .105), alea.uniform(.011, .018)
                d = np.array([math.cos(an), alea.uniform(-.3, .3), math.sin(an)]); e = np.array([-math.sin(an), .2, math.cos(an)])
                pts = [c[j] + d * lo * u + e * la * w for u, w in ((0, 0), (.3, 1), (.65, .8), (1, 0), (.65, -.8), (.3, -1))]
                feu.append((pts, [(0, 1, 2, 3, 4, 5)]))
    ombres.append(fusion("branches", feu, noir, doux=False))
    for o in ombres:
        o.visible_camera = o.visible_diffuse = o.visible_glossy = o.visible_transmission = o.visible_volume_scatter = False
    br = ombres[1]
    br.location = (0, 0, 0)
    # la branche bouge un peu
    for i in range(0, int(prise.DUREE * prise.FPS) + 3, 4):
        t = i / prise.FPS
        br.rotation_euler = (0, .013 * math.sin(1.5 * t) + .006 * math.sin(3.1 * t + 1), 0)
        br.keyframe_insert("rotation_euler", frame=i)

    # caméra
    cam = bpy.data.cameras.new("cam"); oc = bpy.data.objects.new("cam", cam)
    sc.collection.objects.link(oc); sc.camera = oc
    cam.sensor_fit, cam.sensor_height, cam.lens = "VERTICAL", 36.0, 50.0
    cam.clip_start, cam.clip_end = .005, 60
    cam.dof.use_dof = True
    cam.dof.aperture_blades, cam.dof.aperture_rotation = 9, .3
    for i in range(-1, int(prise.DUREE * prise.FPS) + 3):
        t = i / prise.FPS
        pos, dr, ha, av = prise.base(t)
        _, _, _, foc, net, ouv = prise.camera(t)
        oc.matrix_world = Matrix([[dr[k], ha[k], -av[k], pos[k]] for k in range(3)] + [[0, 0, 0, 1]])
        oc.rotation_mode = "QUATERNION"
        oc.keyframe_insert("location", frame=i); oc.keyframe_insert("rotation_quaternion", frame=i)
        cam.dof.focus_distance, cam.dof.aperture_fstop = net, ouv
        cam.dof.keyframe_insert("focus_distance", frame=i); cam.dof.keyframe_insert("aperture_fstop", frame=i)
    return sc


def regler(sc, ech, rayons, flou=True):
    sc.render.engine = "CYCLES"
    r, c = sc.render, sc.cycles
    r.resolution_x, r.resolution_y, r.resolution_percentage = prise.W, prise.H, round(100 * ech)
    r.fps = prise.FPS
    c.device = "CPU"
    c.samples = rayons
    c.use_adaptive_sampling, c.adaptive_threshold = True, .03
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.transparent_max_bounces = 5, 3, 2, 4, 6
    c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect, c.blur_glossy = 4.0, .5
    c.use_light_tree = True
    r.use_motion_blur, r.motion_blur_shutter = flou, .5
    r.use_persistent_data = True
    r.film_transparent = False
    c.use_denoising = True
    c.denoiser = "OPENIMAGEDENOISE"


def couches(sc, dossier, ech):
    """Trois recettes : une image par lumière (débruitée) + l'encre ; la profondeur nette ; le papier blanc de mesure."""
    vl = bpy.context.view_layer
    vl.cycles.denoising_store_passes = True
    vl.use_pass_z = True
    x = vl.aovs.add(); x.name, x.type = "imprime", "COLOR"
    sc.cycles.use_denoising = False
    sc.render.use_motion_blur = False
    sc.render.compositor_denoise_final_quality = "FAST" if ech < .35 else "BALANCED"

    def recette(nom):
        g = bpy.data.node_groups.new(nom, "CompositorNodeTree")
        rl = g.nodes.new("CompositorNodeRLayers")
        fo = g.nodes.new("CompositorNodeOutputFile")
        fo.format.media_type, fo.format.file_format = "MULTI_LAYER_IMAGE", "OPEN_EXR_MULTILAYER"
        fo.format.color_depth, fo.format.exr_codec = "32" if nom == "z" else "16", "ZIP"
        fo.directory = str(dossier)
        if nom == "z":
            fo.file_output_items.new("FLOAT", "prof")
            g.links.new(rl.outputs["Depth"], fo.inputs[0])
            return g, fo
        for k, gr in enumerate(GROUPES + (("imprime",) if nom == "l" else ())):
            d = g.nodes.new("CompositorNodeDenoise")
            liens = [("Image", "imprime" if gr == "imprime" else "Combined_" + gr)]
            if gr != "imprime":
                liens += [("Albedo", "Denoising Albedo"), ("Normal", "Denoising Normal")]
            for a, b in liens:
                g.links.new(rl.outputs[b], d.inputs[a])
            fo.file_output_items.new("RGBA", gr)
            g.links.new(d.outputs[0], fo.inputs[k])
        return g, fo
    return {n: recette(n) for n in "lze"}


def suite(sc, dossier, images, ech, rayons):
    dossier = Path(dossier); dossier.mkdir(parents=True, exist_ok=True)
    rec = couches(sc, dossier, ech)
    cam, c = sc.camera.data, sc.cycles
    carte = bpy.data.materials["papier"].node_tree.nodes["carte"].inputs[0]
    sc.render.image_settings.file_format = "PNG"

    def passe(nom, fichier, ech_, ray, dof=True, blanc=0.0):
        sc.compositing_node_group = rec[nom][0]
        rec[nom][1].file_name = fichier
        sc.render.resolution_percentage = round(100 * ech_)
        cam.dof.use_dof, c.samples, c.use_adaptive_sampling = dof, ray, ray > 1
        carte.default_value = blanc
        d = time.time()
        bpy.ops.render.render()
        return time.time() - d
    for i in images:
        nom = f"{i:07.2f}"
        if (dossier / (nom + "-z.exr")).exists():
            continue
        sc.frame_set(int(i), subframe=i % 1)
        a = passe("l", nom, ech, rayons)
        b = passe("e", nom + "-e", min(ech, .25), max(12, rayons // 2), blanc=1.0)
        z = passe("z", nom + "-z", ech, 1, dof=False)
        print(f"image {nom} : {a:.1f} + {b:.1f} + {z:.1f} s", flush=True)


def direct(sc, dossier, images, ech, rayons):
    """Images complètes, avec le vrai flou de bougé : pour les passages rapides où des objets passent devant."""
    dossier = Path(dossier); dossier.mkdir(parents=True, exist_ok=True)
    g, fo = couches(sc, dossier, ech)["l"]
    sc.compositing_node_group = g
    r = sc.render
    r.use_motion_blur, r.motion_blur_shutter = True, .5
    (r if hasattr(r, "motion_blur_position") else sc.cycles).motion_blur_position = "START"
    r.resolution_percentage = round(100 * ech)
    sc.cycles.samples = rayons
    for i in images:
        nom = f"{i:07.2f}"
        if (dossier / (nom + ".exr")).exists():
            continue
        sc.frame_set(int(i), subframe=i % 1)
        fo.file_name = nom
        d = time.time()
        bpy.ops.render.render()
        print(f"image {nom} : {time.time() - d:.1f} s", flush=True)


if __name__ == "__main__":
    try:
        bpy.ops.preferences.addon_enable(module="cycles")
    except Exception:
        pass
    a = argparse.ArgumentParser()
    a.add_argument("mode"); a.add_argument("sortie"); a.add_argument("args", nargs="*", type=float)
    a.add_argument("--ech", type=float, default=.5); a.add_argument("--rayons", type=int, default=64)
    a.add_argument("--groupes", default=""); a.add_argument("--vite", action="store_true")
    a = a.parse_args()
    sc = monter(RACINE / "affiche-a2.png", RACINE / "affiche-vide-a2.png")
    regler(sc, a.ech, a.rayons)
    if a.mode == "image":
        reg = dict(x.split("=") for x in a.groupes.split(",") if x)
        for o in bpy.data.objects:
            if o.type == "LIGHT" and o.lightgroup in reg:
                o.data.energy *= float(reg[o.lightgroup])
                o.hide_render = float(reg[o.lightgroup]) == 0
        for t in a.args:
            i = t * prise.FPS
            sc.frame_set(int(i), subframe=i % 1)
            sc.render.image_settings.file_format = "PNG"
            sc.view_settings.view_transform = "AgX"
            try:
                sc.view_settings.look = "AgX - Medium High Contrast"
            except Exception as e:
                print(e)
            sc.render.filepath = a.sortie.replace("%t", f"{t:.2f}")
            d = time.time()
            bpy.ops.render.render(write_still=True)
            print(f"image {t:.2f} s : {time.time() - d:.1f} s", flush=True)
    if a.mode == "suite":
        if a.vite:
            sc.cycles.max_bounces, sc.cycles.diffuse_bounces = 3, 2
        suite(sc, a.sortie, a.args, a.ech, a.rayons)
        print("fini", flush=True)
    if a.mode == "direct":
        if a.vite:
            sc.cycles.max_bounces, sc.cycles.diffuse_bounces = 3, 2
        direct(sc, a.sortie, a.args, a.ech, a.rayons)
        print("fini", flush=True)
