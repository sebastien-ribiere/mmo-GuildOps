"""Famille KIT_Contenants (lot A1 : mobilier et accessoires du village).

  ~/opt/blender-4.5.17-linux-x64/blender --background --factory-startup --python docs/assets/KIT_Contenants/build/build.py
"""
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "..", "_kit"))
import kit as K  # noqa: E402
from mathutils import Vector  # noqa: E402

TAU = 2 * math.pi


def interp(zs, rs, z):
    """Rayon interpolé linéairement sur un profil (zs croissants)."""
    for z0, z1, r0, r1 in zip(zs, zs[1:], rs, rs[1:]):
        if z0 <= z <= z1:
            return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    return rs[-1]


def tube(name, pts, r, mat, segs=6):
    """Tube de rayon constant le long d'une polyligne."""
    return K.sweep(name, pts, [r] * len(pts), mat, segs=segs, caps=(True, True), subsurf=0)


def plank(name, p0, p1, w, t, mat, up=(0, 0, 1), seed=0, bevel=0.01):
    return K.plank(name, p0, p1, w, t, mat, bevel=bevel, up=up, seed=seed, wob=0.0)


def core(s, h):
    return K.box("Coeur", (0, 0, h / 2), (s - 0.04, s - 0.04, h - 0.02), K.M("bois_sombre"), segs=1)


# ------------------------------------------------------------------------------------------ caisses

def caisse_grande():
    """Caisse 0,6 x 0,6 x 0,55 : planches de tons alternés, poteaux, coins de fer, croisillon, clous."""
    s, h = 0.6, 0.55
    parts = [core(s, h)]
    rows = [(k + 0.5) * (h - 0.05) / 3 for k in range(3)]
    tones = ["bois", "bois_clair", "bois_sombre", "bois_gris"]
    for side in range(4):
        a = side * math.pi / 2
        nx, ny = math.sin(a), -math.cos(a)
        tx, ty = math.cos(a), math.sin(a)
        axis = "x" if side % 2 == 0 else "y"
        for k, z in enumerate(rows):
            c = Vector((nx * (s / 2 - 0.0175), ny * (s / 2 - 0.0175), z))
            t = Vector((tx, ty, 0)) * (s / 2 - 0.02)
            parts.append(plank(f"Planche{side}{k}", c - t, c + t, 0.155, 0.035,
                               K.M(tones[(side + k) % 4], axis), up=(nx, ny, 0), seed=side * 5 + k))
    # couvercle : quatre planches le long de X
    for k in range(4):
        y = -s / 2 + s * (k + 0.5) / 4
        parts.append(plank(f"Couvercle{k}", (-s / 2, y, h - 0.0175), (s / 2, y, h - 0.0175), s / 4 - 0.012, 0.035,
                           K.M(["bois_clair", "bois", "bois_clair", "bois_sombre"][k], "x"), seed=20 + k))
    # poteaux d'angle et coins de fer (dessus)
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx, cy = sx * (s / 2 - 0.035), sy * (s / 2 - 0.035)
            parts.append(K.box("Poteau", (cx, cy, h / 2), (0.07, 0.07, h), K.M("bois_sombre"), bevel=0.012, segs=1))
            parts.append(K.box("CoinFer", (sx * (s / 2 - 0.045), sy * (s / 2 - 0.045), h - 0.025),
                               (0.09, 0.09, 0.05), K.M("fer"), bevel=0.012, segs=1))
    # croisillon sur la face avant (-Y)
    yc = -s / 2 + 0.0175 - 0.02
    for d in (-1, 1):
        z0, z1 = (0.07, h - 0.07) if d < 0 else (h - 0.07, 0.07)
        parts.append(plank(f"Croisillon{d}", (-s / 2 + 0.07, yc, z0), (s / 2 - 0.07, yc, z1), 0.06, 0.025,
                           K.M("bois_sombre", "x"), up=(0, -1, 0), seed=30 + d))
    # clous aux extrémités du croisillon et au centre
    for (x, z) in ((-0.22, 0.09), (0.22, 0.09), (-0.22, h - 0.09), (0.22, h - 0.09), (0.0, h / 2)):
        parts.append(K.ellipsoid("Clou", (x, -s / 2 - 0.005, z), (0.013, 0.013, 0.013), K.M("fer"), segs=5, rings=3))
    return parts


def caisse_petite():
    """Caisse 0,38 x 0,38 x 0,34 : deux rangs de planches, poteaux, couvercle entrouvert."""
    s, h = 0.38, 0.34
    parts = [core(s, h)]
    tones = ["bois", "bois_sombre", "bois_clair", "bois"]
    for side in range(4):
        a = side * math.pi / 2
        nx, ny = math.sin(a), -math.cos(a)
        tx, ty = math.cos(a), math.sin(a)
        axis = "x" if side % 2 == 0 else "y"
        for k, z in enumerate((0.085, 0.255)):
            c = Vector((nx * (s / 2 - 0.0175), ny * (s / 2 - 0.0175), z))
            t = Vector((tx, ty, 0)) * (s / 2 - 0.02)
            parts.append(plank(f"Planche{side}{k}", c - t, c + t, 0.155, 0.035,
                               K.M(tones[(side + k) % 4], axis), up=(nx, ny, 0), seed=40 + side * 2 + k))
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(K.box("Poteau", (sx * (s / 2 - 0.025), sy * (s / 2 - 0.025), h / 2), (0.05, 0.05, h),
                               K.M("bois_sombre"), bevel=0.01, segs=1))
    lid = [plank("CouvercleA", (-s / 2 + 0.02, -0.085, h + 0.01), (s / 2 - 0.02, -0.085, h + 0.01), 0.16, 0.035,
                 K.M("bois_clair", "x"), seed=60),
           plank("CouvercleB", (-s / 2 + 0.02, 0.085, h + 0.01), (s / 2 - 0.02, 0.085, h + 0.01), 0.16, 0.035,
                 K.M("bois", "x"), seed=61)]
    # couvercle entrouvert : décalé vers +X et légèrement basculé
    K.rotated(lid, rot=(math.radians(-3), 0, math.radians(5)), pivot=(0, 0, h), offset=(0.01, 0, 0))
    return parts + lid


def caisse_ouverte():
    """Caisse ouverte 0,55 x 0,5 x 0,42 : planches, paille, engrenages en laiton, barre de fer."""
    parts = []
    zrows = (0.105, 0.315)
    for k, z in enumerate(zrows):
        for i, (y, mat_name) in enumerate(((-0.23, "bois"), (0.23, "bois_clair"))):
            # murs avant/arrière (le long de X)
            parts.append(plank(f"MurAV{k}{i}", (-0.275, y, z), (0.275, y, z), 0.21, 0.04,
                               K.M(mat_name if (k + i) % 2 == 0 else "bois_sombre", "x"),
                               up=(0, -1 if y < 0 else 1, 0), seed=70 + k * 2 + i))
        for i, (x, mat_name) in enumerate(((-0.255, "bois_sombre"), (0.255, "bois"))):
            # murs latéraux (le long de Y)
            parts.append(plank(f"MurLat{k}{i}", (x, -0.23, z), (x, 0.23, z), 0.21, 0.04,
                               K.M(mat_name, "y"), up=(-1 if x < 0 else 1, 0, 0), seed=80 + k * 2 + i))
    parts.append(K.box("Fond", (0, 0, 0.02), (0.46, 0.46, 0.04), K.M("bois_sombre"), segs=1))
    # paille
    parts.append(K.blob("Paille", (0, 0, 0.2), (0.2, 0.18, 0.13), K.M("chaume"), seed=4, lumps=0.2,
                        segs=12, rings=6, subsurf=0))
    for k, pts in enumerate((
            [(-0.12, -0.08, 0.25), (-0.15, -0.11, 0.33), (-0.18, -0.13, 0.38)],
            [(0.1, 0.08, 0.28), (0.13, 0.1, 0.35), (0.16, 0.12, 0.39)],
            [(0.0, -0.05, 0.3), (0.01, -0.08, 0.36), (-0.02, -0.1, 0.39)])):
        parts.append(tube(f"Brin{k}", pts, 0.007, K.M("chaume"), segs=5))
    # engrenages (plan XY construit à l'origine puis orienté) et barre de fer
    parts += K.rotated(gear("Engrenage1", 0.085, 8), rot=(math.pi / 2, 0, 0), offset=(-0.12, 0.02, 0.32))
    parts += K.rotated(gear("Engrenage2", 0.065, 7), rot=(0, math.pi / 2, 0), offset=(0.15, -0.04, 0.3))
    parts.append(tube("Barre", [(0.12, 0.1, 0.14), (0.1, -0.05, 0.3), (0.1, -0.17, 0.38), (0.12, -0.21, 0.4)],
                    0.012, K.M("fer"), segs=6))
    return parts


def gear(name, R, teeth, thick=0.02):
    """Engrenage laiton d'axe Z, centré à l'origine."""
    out = [K.cylinder(name + "Corps", (0, 0, -thick), (0, 0, thick), R * 0.82, K.M("laiton"), segs=14)]
    for k in range(teeth):
        a = TAU * k / teeth
        out.append(K.box(f"{name}Dent{k}", (R * math.cos(a), R * math.sin(a), 0), (0.035, 0.03, 2 * thick),
                         K.M("laiton"), rot=(0, 0, a)))
    out.append(K.cylinder(name + "Moyeu", (0, 0, -thick - 0.006), (0, 0, thick + 0.006), 0.022, K.M("fer"), segs=8))
    return out


# ------------------------------------------------------------------------------------------ tonneaux

BZ = [0.0, 0.07, 0.155, 0.31, 0.465, 0.55, 0.62]
BR = [0.19, 0.235, 0.25, 0.26, 0.25, 0.235, 0.20]
HOOPS = (0.1, 0.31, 0.52)


def barrel():
    """Tonneau debout, axe Z, base au sol : douelles (14 par tour), 3 cercles, couvercle, bonde."""
    def staves(i, a):
        return 1 - 0.04 * (1 - abs(math.sin(7 * a)))
    parts = [K.loft("Douelles", list(zip(BZ, BR, BR)), K.M("bois", "z"), segs=28, caps=(False, False),
                    subsurf=0, shape=staves)]
    parts.append(K.cylinder("Couvercle", (0, 0, 0.58), (0, 0, 0.62), BR[-1], K.M("bois_clair", "x"), segs=24))
    parts.append(K.cylinder("Fond", (0, 0, 0.0), (0, 0, 0.04), BR[0], K.M("bois_clair", "x"), segs=24))
    for i, z in enumerate(HOOPS):
        parts.append(K.torus(f"Cercle{i}", (0, 0, z), interp(BZ, BR, z) * 0.99, 0.014, K.M("fer"), segs=16, rsegs=4))
    parts.append(K.cylinder("Bonde", (0, -(BR[3] - 0.01), 0.31), (0, -(BR[3] + 0.025), 0.31), 0.03,
                            K.M("bois_sombre"), segs=10))
    return parts


def tonneau():
    return barrel()


def tonneau_couche():
    """Tonneau couché (axe X) sur deux cales de bois, emprise 0,62 x 0,55."""
    zc = 0.11 + 0.255
    parts = K.rotated(barrel(), rot=(0, math.pi / 2, 0), offset=(-0.31, 0, zc))
    for i, x in enumerate((-0.2, 0.2)):
        cale = K.box(f"Cale{i}", (x, 0, 0.055), (0.12, 0.2, 0.11), K.M("bois_sombre"), bevel=0.012, segs=1)
        parts.append(K.deform(cale, lambda v: Vector((v.x, v.y * (0.8 if v.z > 0.07 else 1.0), v.z))))
    return parts


# ------------------------------------------------------------------------------------------ sacs

def sac_parts(h, rx, ry, mat, seed):
    """Sac de jute ventru, base au sol : col nouée par une corde, couture et bout de corde."""
    fr = [0.0, 0.12, 0.45, 0.78, 0.92, 1.0]
    fa = [0.62, 0.94, 1.0, 0.86, 0.36, 0.30]
    secs = [(f * h, rx * a, ry * a) for f, a in zip(fr, fa)]

    def wrinkle(i, a):
        return 1 + 0.03 * math.sin(3 * a + seed) + 0.015 * math.sin(5 * a + 0.9 * i + seed)
    parts = [K.loft("Sac", secs, mat, segs=14, caps=(True, True), subsurf=0, shape=wrinkle)]
    parts.append(K.torus("Nouure", (0, 0, 0.9 * h), 0.36 * rx + 0.02, 0.012, K.M("corde"), segs=12, rsegs=3))
    parts.append(K.ellipsoid("Noeud", (0, -(0.36 * rx + 0.03), 0.9 * h), (0.028, 0.026, 0.026), K.M("corde"),
                             segs=6, rings=4))
    parts.append(tube("BoutCorde", [(0.0, -0.1, 0.9 * h - 0.01), (0.015, -0.12, 0.9 * h - 0.05),
                                (0.03, -0.13, 0.9 * h - 0.1)], 0.008, K.M("corde"), segs=5))
    parts.append(K.torus("Couture", (0, 0, 0.78 * h), 0.86 * rx + 0.003, 0.006, K.M("cuir"), segs=14, rsegs=3,
                         scale=(1, ry / rx, 1)))
    return parts


def sac():
    return sac_parts(0.34, 0.15, 0.125, K.M("jute"), seed=1)


def sacs_pile():
    """Trois sacs : deux en bas (un affaissé), un dessus ; tons de jute différents."""
    parts = []
    parts += K.rotated(sac_parts(0.34, 0.15, 0.125, K.M("jute"), seed=2), offset=(-0.19, 0, 0))
    parts += K.rotated(sac_parts(0.25, 0.17, 0.14, K.M("bois_gris"), seed=5), rot=(0, 0, 0.1), offset=(0.19, 0, 0))
    parts += K.rotated(sac_parts(0.3, 0.135, 0.12, K.M("corde"), seed=9), rot=(0, 0, -0.1), offset=(0.0, 0.0, 0.2))
    return parts


# ------------------------------------------------------------------------------------------ paniers

OSIER_ZS = [0.0, 0.06, 0.12, 0.17]
OSIER_RS = [0.13, 0.165, 0.18, 0.19]


def panier_pommes():
    """Panier d'osier haut 0,17 (anse jusqu'à 0,25) rempli de pommes rouges et vertes."""
    parts = [K.loft("Osier", list(zip(OSIER_ZS, OSIER_RS, OSIER_RS)), K.M("corde"), segs=16,
                    caps=(True, False), subsurf=0)]
    for i, z in enumerate((0.04, 0.11)):
        parts.append(K.torus(f"Lien{i}", (0, 0, z), interp(OSIER_ZS, OSIER_RS, z) * 0.99, 0.007,
                             K.M("bois_clair"), segs=16, rsegs=3))
    parts.append(K.torus("Bord", (0, 0, 0.17), 0.19, 0.011, K.M("bois_clair"), segs=16, rsegs=4))
    arc = [(0.18 * math.cos(math.pi * (1 - t / 8)), 0, 0.07 + 0.18 * math.sin(math.pi * (1 - t / 8)))
           for t in range(9)]
    parts.append(tube("Anse", arc, 0.011, K.M("bois_clair"), segs=6))
    spots = []
    for k in range(6):
        a = TAU * k / 6 + 0.3
        spots.append((0.11 * math.cos(a), 0.11 * math.sin(a), 0.14))
    for k in range(2):
        a = TAU * k / 2 + 1.0
        spots.append((0.045 * math.cos(a), 0.045 * math.sin(a), 0.19))
    spots.append((0.0, 0.0, 0.2))
    for i, (x, y, z) in enumerate(spots):
        mat = K.M("feuillage_clair") if i in (0, 3, 5) else K.M("rouge_vif")
        parts.append(K.ellipsoid(f"Pomme{i}", (x, y, z), (0.05, 0.05, 0.045), mat, segs=7, rings=4))
    return parts


def panier_legumes():
    """Panier bas et large : choux verts et carottes orange."""
    zs, rs = [0.0, 0.05, 0.11, 0.14], [0.2, 0.26, 0.3, 0.31]
    parts = [K.loft("Osier", list(zip(zs, rs, rs)), K.M("corde"), segs=16, caps=(True, False), subsurf=0)]
    for i, z in enumerate((0.04, 0.1)):
        parts.append(K.torus(f"Lien{i}", (0, 0, z), interp(zs, rs, z) * 0.99, 0.007, K.M("bois_clair"),
                             segs=16, rsegs=3))
    parts.append(K.torus("Bord", (0, 0, 0.14), 0.31, 0.011, K.M("bois_clair"), segs=16, rsegs=4))
    for i, a in enumerate((0.2, 2.3, 4.3)):
        mat = K.M(("feuillage", "feuillage_clair", "feuillage_sombre")[i])
        parts.append(K.blob(f"Chou{i}", (0.1 * math.cos(a), 0.1 * math.sin(a), 0.13), (0.115, 0.115, 0.1), mat,
                            seed=i + 1, lumps=0.18, segs=9, rings=6, subsurf=0))
    for i, a in enumerate((0.0, 1.2, 2.5, 3.6, 5.0)):
        d = Vector((math.cos(a), math.sin(a), -0.08)).normalized()
        p0 = Vector((0.12 * math.cos(a), 0.12 * math.sin(a), 0.2))
        p1 = p0 + d * 0.17
        parts.append(K.cylinder(f"Carotte{i}", tuple(p0), tuple(p1), 0.03, K.M("orange"), segs=7, r1=0.008))
        parts.append(K.blob(f"Fane{i}", tuple(p0 - d * 0.03), (0.035, 0.03, 0.03), K.M("feuillage_clair"),
                            seed=10 + i, lumps=0.2, segs=6, rings=4, subsurf=0))
    return parts


# ------------------------------------------------------------------------------------------ bois

def buche(name, x0, x1, y, z, r, mat, seed):
    """Bûche fendue : écorce sombre, bouts clairs (faces normales ±X)."""
    o = K.cylinder(name, (x0, y, z), (x1, y, z), r, mat, segs=9)
    o.data.materials.append(K.M("bois_clair", "x"))
    for p in o.data.polygons:
        if abs(p.normal.x) > 0.9:
            p.material_index = 1
    return K.wobble(o, 0.006, 5.0, seed)


def tas_de_bois():
    """Huit buches empilées sur quatre rangs, deux piquets de retenue ; emprise 0,85 x 0,45, h 0,54."""
    r = 0.075
    layers = [(0.075, (-0.075, 0.075)),
              (0.205, (-0.15, 0.0, 0.15)),
              (0.335, (-0.075, 0.075)),
              (0.465, (0.0,))]
    parts = []
    n = 0
    for z, ys in layers:
        for j, y in enumerate(ys):
            x_off = 0.02 * math.sin(n * 1.7)
            mat = K.M("bois_sombre" if n % 3 == 1 else "ecorce")
            parts.append(buche(f"Buche{n}", -0.37 + x_off, 0.37 + x_off, y, z, r, mat, seed=n + 1))
            n += 1
    for i, y in enumerate((-0.09, 0.09)):
        parts.append(K.cylinder(f"Piquet{i}", (0.4, y, 0.0), (0.41, y, 0.55), 0.024, K.M("bois_gris", "z"),
                                segs=8, r1=0.01))
        parts.append(K.cylinder(f"Piquet{i}b", (-0.4, y, 0.0), (-0.41, y, 0.55), 0.024, K.M("bois_gris", "z"),
                                segs=8, r1=0.01))
    return parts


ITEMS = {
    "caisse_grande": caisse_grande,
    "caisse_petite": caisse_petite,
    "caisse_ouverte": caisse_ouverte,
    "tonneau": tonneau,
    "tonneau_couche": tonneau_couche,
    "sac": sac,
    "sacs_pile": sacs_pile,
    "panier_pommes": panier_pommes,
    "panier_legumes": panier_legumes,
    "tas_de_bois": tas_de_bois,
}

K.run_kit("KIT_Contenants", ITEMS, ROOT, tex_res=1024)
