"""Famille KIT_Nature (lot B2) : petite végétation et éléments naturels de décor de plateau.

  ~/opt/blender-4.5.17-linux-x64/blender --background --factory-startup --python docs/assets/KIT_Nature/build/build.py
"""
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "..", "_kit"))
sys.path.insert(0, os.path.join(ROOT, "..", "_figurines"))
import kit as K  # noqa: E402
from mathutils import Vector  # noqa: E402
import bmesh  # noqa: E402
import figurine as F  # noqa: E402

TAU = 2 * math.pi


def golden(k, lo=0.0, hi=1.0):
    """Valeur déterministe, répartie dans [lo, hi] (sans aléatoire)."""
    return lo + (hi - lo) * ((k * 0.6180339887) % 1.0)


# ------------------------------------------------------------------------------------------ briques communes

def blade(name, x, y, ang, h, lean, r0, mat, segs=5):
    """Brin effilé : sweep courbé de la base (z = 0) à la pointe."""
    dx, dy = math.cos(ang) * lean, math.sin(ang) * lean
    pts = [(x, y, 0.0), (x + dx * 0.45, y + dy * 0.45, h * 0.5), (x + dx, y + dy, h)]
    radii = [(r0, r0 * 0.75), (r0 * 0.5, r0 * 0.4), (r0 * 0.15, r0 * 0.12)]
    return K.sweep(name, pts, radii, mat, segs=segs, caps=(False, True), subsurf=0)


def stem(name, x, y, h, lean, r, mat, short=False):
    if short:
        pts = [(x, y, 0.0), (x + lean, y + lean * 0.3, h)]
        return K.sweep(name, pts, [(r, r), (r * 0.6, r * 0.6)], mat, segs=5, caps=(False, False), subsurf=0)
    pts = [(x, y, 0.0), (x + lean * 0.4, y + lean * 0.2, h * 0.5), (x + lean, y + lean * 0.3, h)]
    return K.sweep(name, pts, [(r, r), (r * 0.8, r * 0.8), (r * 0.6, r * 0.6)], mat, segs=5, caps=(False, False), subsurf=0)


def bloom(name, x, y, z, r, petal_mat, core_mat=None, lobes=5, segs=10, core=True, ang=0.0):
    """Fleur : corolle en coupe à `lobes` pétales (loft lobé), cœur ovoïde optionnel. Base en z, rayon r."""
    def lobe(i, a):
        return 1.0 if i == 0 else 1.0 + 0.24 * math.cos(lobes * (a - ang))
    parts = [K.loft(name + "_P", [(z, r * 0.18, r * 0.18, x, y), (z + r * 0.34, r * 0.8, r * 0.8, x, y),
                                  (z + r * 0.5, r, r, x, y)],
                    petal_mat, segs=segs, caps=(False, True), subsurf=0, shape=lobe)]
    if core and core_mat is not None:
        parts.append(K.ellipsoid(name + "_C", (x, y, z + r * 0.42), (r * 0.36, r * 0.36, r * 0.26), core_mat,
                                 segs=5, rings=3, subsurf=0))
    return parts


def mushroom(prefix, x, y, s, cap_mat, dot_mat, dots):
    parts = [K.cylinder(prefix + "_T", (x, y, 0.0), (x, y, 0.075 * s), 0.011 * s, K.M("blanc"), segs=6, r1=0.014 * s)]
    parts.append(K.loft(prefix + "_C", [(0.06 * s, 0.022 * s, 0.022 * s, x, y), (0.078 * s, 0.08 * s, 0.08 * s, x, y),
                                        (0.096 * s, 0.084 * s, 0.084 * s, x, y), (0.11 * s, 0.012 * s, 0.012 * s, x, y)],
                        cap_mat, segs=6, caps=(False, True), subsurf=0))
    for k, (dx, dy) in enumerate(dots):
        px, py = x + dx * s, y + dy * s
        parts.append(K.ellipsoid(f"{prefix}_D{k}", (px, py, 0.095 * s), (0.014 * s, 0.014 * s, 0.006 * s), dot_mat,
                                 segs=4, rings=2, subsurf=0))
    return parts


def notched_leaf(name, cx, cy, r, a0, mat, wedge=0.7, n=14):
    """Feuille de nénuphar : disque légèrement bombé, échancré d'un secteur (bmesh, faces triangulées)."""
    bm = bmesh.new()
    c = bm.verts.new((cx, cy, 0.014))
    ring = []
    start, end = a0 + wedge / 2, a0 + TAU - wedge / 2
    for k in range(n + 1):
        a = start + (end - start) * k / n
        rr = r * (1.0 + 0.04 * math.sin(3 * a))
        ring.append(bm.verts.new((cx + math.cos(a) * rr, cy + math.sin(a) * rr, 0.0)))
    for k in range(n):
        bm.faces.new((c, ring[k], ring[k + 1]))
    bm.normal_update()
    return F.from_bmesh(name, bm, mat, True, 0)


# ------------------------------------------------------------------------------------------ objets

def buisson_rond():
    """Buisson dense : quatre masses de feuillage mêlées, h 0,45, diamètre 0,6."""
    return [
        K.blob("Masse_A", (0.0, 0.0, 0.22), (0.24, 0.23, 0.21), K.M("feuillage"), seed=1, lumps=0.2, segs=12, rings=7, subsurf=0),
        K.blob("Masse_B", (0.13, -0.08, 0.17), (0.16, 0.15, 0.15), K.M("feuillage_sombre"), seed=2, lumps=0.22, segs=12, rings=7, subsurf=0),
        K.blob("Masse_C", (-0.12, 0.1, 0.16), (0.15, 0.14, 0.14), K.M("feuillage_clair"), seed=3, lumps=0.22, segs=12, rings=7, subsurf=0),
        K.blob("Masse_D", (0.04, 0.16, 0.3), (0.13, 0.12, 0.12), K.M("feuillage"), seed=4, lumps=0.25, segs=12, rings=7, subsurf=0),
    ]


def buisson_fleuri():
    """Buisson bas et allongé, une dizaine de petites fleurs posées dessus, h 0,38, emprise 0,75 x 0,5."""
    parts = [
        K.blob("Masse_A", (0.0, 0.0, 0.2), (0.27, 0.19, 0.17), K.M("feuillage"), seed=5, lumps=0.2, segs=12, rings=7, subsurf=0),
        K.blob("Masse_B", (0.17, 0.03, 0.15), (0.17, 0.15, 0.14), K.M("feuillage_clair"), seed=6, lumps=0.2, segs=12, rings=7, subsurf=0),
        K.blob("Masse_C", (-0.17, -0.02, 0.15), (0.16, 0.15, 0.13), K.M("feuillage_sombre"), seed=7, lumps=0.2, segs=12, rings=7, subsurf=0),
    ]
    spots = [(-0.2, 0.06, 0.25), (-0.05, -0.08, 0.31), (0.08, 0.1, 0.3), (0.22, -0.06, 0.26), (0.02, 0.0, 0.34),
             (-0.12, -0.02, 0.29), (0.14, 0.02, 0.33), (-0.28, -0.04, 0.2), (0.3, 0.05, 0.18), (-0.06, 0.12, 0.27)]
    for k, (x, y, z) in enumerate(spots):
        petal, core = ("enduit_rose", "jaune") if k % 3 == 0 else ("blanc", "jaune") if k % 3 == 1 else ("enduit_rose", "jaune")
        if k % 4 == 3:
            petal = "rouge_vif"
        parts += bloom(f"Fleur{k}", x, y, z, 0.062, K.M(petal), K.M(core), lobes=5, segs=8, ang=golden(k, 0, TAU))
    return parts


def rocher_gros():
    """Bloc de pierre taillé par la nature, h 0,45, emprise 0,8, un peu de mousse dessus."""
    return [
        K.rock("Bloc", (0.0, 0.0, 0.16), (0.34, 0.28, 0.26), K.M("pierre"), seed=11, segs=9, rings=6, rough=0.22),
        K.rock("Eclat", (0.24, 0.1, 0.05), (0.09, 0.08, 0.06), K.M("pierre_sombre"), seed=12, segs=7, rings=4, rough=0.25),
        K.blob("Mousse", (-0.04, 0.02, 0.4), (0.17, 0.13, 0.04), K.M("mousse"), seed=13, lumps=0.3, segs=8, rings=4, subsurf=0),
    ]


def rocher_moyen():
    """Rocher taillé, h 0,25, emprise 0,45."""
    return [
        K.rock("Roc", (0.0, 0.0, 0.07), (0.2, 0.17, 0.13), K.M("pierre_chaude"), seed=21, segs=9, rings=6, rough=0.22),
        K.rock("Roc_petit", (0.15, -0.09, 0.02), (0.07, 0.06, 0.04), K.M("pierre"), seed=22, segs=7, rings=4, rough=0.2),
    ]


def rochers_petits():
    """Groupe de quatre cailloux aux tons pierre différents, h <= 0,12, emprise 0,5."""
    spec = [((-0.12, -0.04), (0.09, 0.08, 0.055), "pierre", 31),
            ((0.07, -0.1), (0.07, 0.06, 0.045), "pierre_sombre", 32),
            ((0.1, 0.08), (0.06, 0.05, 0.04), "pierre_chaude", 33),
            ((-0.06, 0.1), (0.05, 0.045, 0.035), "pierre", 34)]
    return [K.rock(f"Caillou{i}", (x, y, sz[2] * 0.4), sz, K.M(m), seed=s, segs=8, rings=5, rough=0.2, cuts=3)
            for i, ((x, y), sz, m, s) in enumerate(spec)]


def touffe_herbe():
    """Touffe pleine de 14 brins larges à la base, recourbés vers l'extérieur, h 0,18, emprise 0,3."""
    parts = []
    for k in range(14):
        a = golden(k, 0, TAU)
        d = 0.06 * golden(k + 3)
        h = 0.12 + 0.06 * golden(k + 7)
        lean = 0.04 + 0.03 * golden(k + 5)
        mat = K.M("feuillage_clair") if k % 3 == 0 else K.M("feuillage_sombre") if k % 7 == 2 else K.M("herbe")
        parts.append(blade(f"Brin{k}", math.cos(a) * d, math.sin(a) * d, a + 0.2 * (golden(k + 11) - 0.5), h, lean,
                           0.027, mat, segs=4))
    return parts


def touffe_herbe_haute():
    """Touffe plus haute (h 0,26) et plus large : 11 brins verts et 3 épis de chaume."""
    parts = []
    for k in range(11):
        a = golden(k, 0, TAU)
        d = 0.06 * golden(k + 2)
        h = 0.14 + 0.07 * golden(k + 9)
        lean = 0.04 + 0.03 * golden(k + 6)
        mat = K.M("feuillage_clair") if k % 3 == 0 else K.M("feuillage_sombre") if k % 7 == 2 else K.M("herbe")
        parts.append(blade(f"Brin{k}", math.cos(a) * d, math.sin(a) * d, a + 0.2 * (golden(k + 4) - 0.5), h, lean,
                           0.027, mat, segs=4))
    for k in range(3):
        a = golden(k + 20, 0, TAU)
        d = 0.05 + 0.05 * golden(k + 22)
        x, y = math.cos(a) * d, math.sin(a) * d
        h = 0.17 + 0.02 * k
        lean = 0.03 + 0.02 * k
        parts.append(blade(f"Chaume{k}", x, y, a, h, lean, 0.014, K.M("chaume"), segs=4))
        tx, ty = x + math.cos(a) * lean, y + math.sin(a) * lean
        parts.append(K.ellipsoid(f"Epi{k}", (tx, ty, h + 0.02), (0.016, 0.016, 0.034), K.M("chaume", "z"),
                                 segs=5, rings=3, subsurf=0))
    return parts


def fougere():
    """Petite fougère : sept frondes arquées, larges et claires (feuillage_clair), h 0,22, emprise 0,4."""
    parts = []
    for k in range(7):
        a = TAU * k / 7 + 0.25 * golden(k)
        pts, radii = [], []
        for j in range(5):
            t = j / 4.0
            r = 0.02 + 0.17 * t
            z = 0.02 + 0.2 * math.sin(0.5 * math.pi * t) - 0.04 * t * t
            pts.append((math.cos(a) * r, math.sin(a) * r, z))
            radii.append((0.06 * (1 - 0.55 * t), 0.014 * (1 - 0.4 * t)))
        parts.append(K.sweep(f"Fronde{k}", pts, radii, K.M("feuillage_clair"), segs=6, caps=(False, True), subsurf=0))
    return parts


def petit_bloom(name, x, y, z, r, petal_mat, core_mat=None, lobes=5, segs=8, ang=0.0):
    """Corolle à cinq pétales, diamètre 2r : une bande lobée (coupe) et un cœur optionnel."""
    def lobe(i, a):
        return 1.0 if i == 0 else 1.0 + 0.24 * math.cos(lobes * (a - ang))
    parts = [K.loft(name + "_P", [(z, r * 0.25, r * 0.25, x, y), (z + r * 0.45, r, r, x, y)],
                    petal_mat, segs=segs, caps=(False, True), subsurf=0, shape=lobe)]
    if core_mat is not None:
        parts.append(K.ellipsoid(name + "_C", (x, y, z + r * 0.4), (r * 0.32, r * 0.32, r * 0.22), core_mat,
                                 segs=4, rings=2, subsurf=0))
    return parts


def rosette(prefix, n, mat, length=0.07, seed=40):
    """Rosette de feuilles vertes au pied (5 lames couchées vers l'extérieur)."""
    return [blade(f"{prefix}_Feuille{k}", 0.0, 0.0, TAU * k / n + 0.3 * golden(k + seed), 0.035, length, 0.012, mat, segs=3)
            for k in range(n)]


def fleurs(prefix, petal, core, n, base):
    """Petite touffe de fleurs : rosette de feuilles, n corolles de diamètre 0,06 sur tiges courtes, h 0,12 à 0,14."""
    parts = rosette(prefix, 5, K.M("feuillage"))
    for k in range(n):
        a = golden(k + 1, 0, TAU)
        d = 0.04 + 0.05 * golden(k + 3)
        x, y = math.cos(a) * d, math.sin(a) * d
        top = base + 0.03 * golden(k + 5)
        parts.append(stem(f"{prefix}_Tige{k}", x, y, top, 0.01, 0.0045, K.M("feuillage"), short=True))
        parts += petit_bloom(f"{prefix}_Fleur{k}", x, y, top - 0.004, 0.03, K.M(petal),
                             K.M(core) if core else None, lobes=5, segs=8, ang=a)
    return parts


def fleurs_rouges():
    """Touffe de dix fleurs rouges à cœur jaune, h 0,12 à 0,14, diamètre de corolle 0,06."""
    return fleurs("Rouge", "rouge_vif", "jaune", 10, 0.09)


def fleurs_jaunes():
    """Touffe de dix fleurs jaunes à cœur orange."""
    return fleurs("Jaune", "jaune", "orange", 10, 0.09)


def fleurs_bleues():
    """Touffe de douze fleurs bleues et mauves, sans cœur, plus petites en nombre de pétales."""
    parts = rosette("Bleue", 5, K.M("feuillage"), seed=60)
    for k in range(12):
        a = golden(k + 2, 0, TAU)
        d = 0.04 + 0.05 * golden(k + 6)
        x, y = math.cos(a) * d, math.sin(a) * d
        top = 0.09 + 0.03 * golden(k + 8)
        parts.append(stem(f"Bleue_Tige{k}", x, y, top, 0.01, 0.0035, K.M("feuillage_clair"), short=True))
        parts += petit_bloom(f"Bleue_Fleur{k}", x, y, top - 0.004, 0.03,
                             K.M("mauve" if k % 3 == 2 else "bleu_fleur"), None, lobes=5, segs=8, ang=a)
    return parts


def champignons():
    """Trois champignons au sol, chapeaux rouge vif à points blancs ou bois clair, h <= 0,12."""
    return (mushroom("Champ_A", -0.1, -0.04, 1.0, K.M("rouge_vif"), K.M("blanc"), [(-0.03, 0.01), (0.02, -0.02)])
            + mushroom("Champ_B", 0.09, -0.05, 0.78, K.M("rouge_vif"), K.M("bois_clair"), [(0.01, 0.03), (-0.02, -0.01)])
            + mushroom("Champ_C", 0.0, 0.1, 0.62, K.M("rouge_vif"), K.M("blanc"), [(-0.01, 0.02), (0.02, -0.01)]))


def roseaux():
    """Bord de mare : dix tiges fines et trois massettes brunes, h 0,55, emprise 0,35."""
    parts = []
    for k in range(10):
        a = golden(k + 4, 0, TAU)
        d = 0.02 + 0.09 * golden(k + 1)
        x, y = math.cos(a) * d, math.sin(a) * d
        h = 0.44 + 0.11 * golden(k + 7)
        lean = 0.02 + 0.03 * golden(k + 9)
        parts.append(stem(f"Roseau{k}", x, y, h, lean, 0.0045, K.M("herbe")))
        if k in (1, 4, 8):
            tx, ty = x + lean, y + lean * 0.3
            parts.append(K.loft(f"Massette{k}", [(h - 0.16, 0.014, 0.014, tx, ty), (h - 0.07, 0.024, 0.024, tx, ty),
                                                 (h - 0.01, 0.019, 0.019, tx, ty)],
                                K.M("ecorce"), segs=8, caps=(True, True), subsurf=0))
    return parts


def nenuphars():
    """Trois feuilles plates échancrées et une fleur blanche, posées sur l'eau (z 0 à 0,03), emprise 0,6."""
    parts = [
        notched_leaf("Feuille_A", -0.12, -0.05, 0.15, 0.2, K.M("feuillage"), wedge=0.7),
        notched_leaf("Feuille_B", 0.1, -0.1, 0.13, 2.1, K.M("feuillage_clair"), wedge=0.6),
        notched_leaf("Feuille_C", 0.02, 0.13, 0.14, 4.0, K.M("feuillage_sombre"), wedge=0.8),
    ]
    parts += bloom("Nenuphar_Fleur", 0.07, 0.03, 0.02, 0.06, K.M("blanc"), K.M("jaune"), lobes=6, segs=12, ang=0.3)
    return parts


K.run_kit("KIT_Nature", {
    "buisson_rond": buisson_rond,
    "buisson_fleuri": buisson_fleuri,
    "rocher_gros": rocher_gros,
    "rocher_moyen": rocher_moyen,
    "rochers_petits": rochers_petits,
    "touffe_herbe": touffe_herbe,
    "touffe_herbe_haute": touffe_herbe_haute,
    "fougere": fougere,
    "fleurs_rouges": fleurs_rouges,
    "fleurs_jaunes": fleurs_jaunes,
    "fleurs_bleues": fleurs_bleues,
    "champignons": champignons,
    "roseaux": roseaux,
    "nenuphars": nenuphars,
}, ROOT, tex_res=1024)
