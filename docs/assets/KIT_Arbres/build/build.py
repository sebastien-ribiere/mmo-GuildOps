"""Famille KIT_Arbres (lot B1, végétation) : chêne, sapin, bouleau, pommier, chêne à chapeau, souches, rondins.

  ~/opt/blender-4.5.17-linux-x64/blender --background --factory-startup --python docs/assets/KIT_Arbres/build/build.py
"""
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "..", "_kit"))
import kit as K  # noqa: E402
from mathutils import Vector  # noqa: E402

PIVOT_CHAPEAU = (0.24, -0.24, 0.80)   # point d'accroche du chapeau (contrat avec le jeu)
CLEAR = 0.28                          # aucune feuille à moins de cette distance


def blobs(spec, seed0):
    """Grappes de feuillage : spec = [(x, y, z, rx, ry, rz, clé_matériau)]."""
    out = []
    for i, (x, y, z, rx, ry, rz, key) in enumerate(spec):
        out.append(K.blob(f"Feuillage{i}", (x, y, z), (rx, ry, rz), K.M(key), seed=seed0 + i,
                          lumps=0.16, segs=9, rings=6, subsurf=0))
    return out


def check_clear(objs, point, d=CLEAR):
    dmin = min((Vector(v.co) - Vector(point)).length for o in objs for v in o.data.vertices)
    print(f"  dégagement feuillage autour du chapeau : {dmin:.3f} u (min {d})")
    if dmin < d:
        raise RuntimeError(f"feuillage trop proche du point d'accroche : {dmin:.3f} < {d}")


def roots(n, r0, reach, phase, mat):
    """Racines fines qui se perdent dans le sol (souches)."""
    out = []
    for k in range(n):
        a = phase + 2 * math.pi * k / n + 0.35 * math.sin(2.1 * k)
        ca, sa = math.cos(a), math.sin(a)
        pts = [(0.6 * r0 * ca, 0.6 * r0 * sa, 0.12),
               (0.5 * (r0 + reach) * ca, 0.5 * (r0 + reach) * sa, 0.08),
               (reach * ca, reach * sa, 0.05)]
        out.append(K.sweep(f"Racine{k}", pts, [(0.07, 0.07), (0.05, 0.05), (0.028, 0.028)], mat, segs=8, subsurf=0))
    return out


def buttress(n, r0, reach, phase, mat):
    """Contreforts courts : départ dans le fût à z 0,12, fin enfouie à `reach` du centre (z de fin ~0)."""
    out = []
    for k in range(n):
        a = phase + 2 * math.pi * k / n + 0.3 * math.sin(1.7 * k)
        ca, sa = math.cos(a), math.sin(a)
        pts = [(0.7 * r0 * ca, 0.7 * r0 * sa, 0.12),
               (0.5 * (0.7 * r0 + reach) * ca, 0.5 * (0.7 * r0 + reach) * sa, 0.05),
               (reach * ca, reach * sa, 0.0)]
        o = K.sweep(f"Contrefort{k}", pts, [(0.065, 0.065), (0.05, 0.05), (0.03, 0.03)], mat, segs=8, subsurf=0)
        K.deform(o, lambda v: Vector((v.x, v.y, max(v.z, 0.0))))   # pointe enfouie, rien sous z = 0
        out.append(o)
    return out


# masses du chêne : (x, y, z, rx, ry, rz, matériau) ; couronne de z ~0,78 à ~1,86, diamètre ~1,03
CHENE_CROWN = [
    (0.00, 0.00, 1.62, 0.30, 0.30, 0.24, "feuillage_clair"),
    (-0.24, 0.04, 1.45, 0.27, 0.26, 0.24, "feuillage"),
    (0.25, -0.05, 1.42, 0.27, 0.27, 0.24, "feuillage"),
    (0.00, -0.25, 1.35, 0.26, 0.22, 0.22, "feuillage"),
    (-0.08, 0.24, 1.30, 0.25, 0.22, 0.22, "feuillage_sombre"),
    (0.22, 0.20, 1.12, 0.22, 0.20, 0.20, "feuillage_sombre"),
    (-0.28, -0.15, 1.00, 0.22, 0.20, 0.20, "feuillage_sombre"),
    (0.02, -0.02, 0.98, 0.24, 0.22, 0.20, "feuillage_sombre"),
    (0.27, -0.20, 0.98, 0.20, 0.20, 0.18, "feuillage_sombre"),
]


def _chene(low_branch):
    bark = K.M("ecorce")
    # fût court, épais à la base, légèrement tordu
    parts = [K.sweep("Tronc", [(0, 0, 0.0), (0, 0, 0.12), (0.0, 0.0, 0.35), (0.03, -0.02, 0.7), (0.02, 0.01, 1.0)],
                     [(0.15, 0.15), (0.12, 0.12), (0.095, 0.095), (0.085, 0.085), (0.075, 0.075)], bark, segs=14, subsurf=0, twist=0.3)]
    parts += buttress(4, 0.12, 0.16, 0.5, bark)
    # branches maîtresses visibles, qui entrent dans la couronne
    parts.append(K.sweep("BrancheA", [(0, 0, 0.9), (-0.16, 0.06, 1.08), (-0.34, 0.08, 1.26)],
                         [(0.05, 0.05), (0.035, 0.035), (0.02, 0.02)], bark, segs=12, subsurf=0))
    parts.append(K.sweep("BrancheC", [(0.02, 0.02, 0.9), (0.16, 0.16, 1.08), (0.28, 0.24, 1.24)],
                         [(0.05, 0.05), (0.035, 0.035), (0.02, 0.02)], bark, segs=12, subsurf=0))
    crown = CHENE_CROWN
    if low_branch:
        # branche basse dégagée : part du tronc vers l'avant-droite, se termine au point d'accroche
        parts.append(K.sweep("BrancheBasse", [(0.0, 0.0, 0.55), (0.12, -0.12, 0.68), PIVOT_CHAPEAU],
                             [(0.085, 0.085), (0.06, 0.06), (0.045, 0.045)], bark, segs=10, subsurf=0))
        # côté avant-droit : la couronne commence à z >= 1,0 ; on retire les masses basses de ce quadrant
        crown = [c for c in CHENE_CROWN if not (c[2] - c[5] < 1.0 and c[0] > -0.1)]
    else:
        parts.append(K.sweep("BrancheB", [(0.02, -0.01, 0.92), (0.16, -0.1, 1.1), (0.3, -0.14, 1.28)],
                             [(0.05, 0.05), (0.035, 0.035), (0.02, 0.02)], bark, segs=12, subsurf=0))
    foliage = blobs(crown, 10)
    if low_branch:
        check_clear(foliage, PIVOT_CHAPEAU)
    return parts + foliage


def chene():
    return _chene(low_branch=False)


def chapeau():
    return _chene(low_branch=True)


# ------------------------------------------------------------------------------------------ sapin

def sapin():
    tiers = [(0.30, 0.40, 0.80), (0.62, 0.36, 1.10), (0.92, 0.28, 1.38), (1.20, 0.19, 1.62), (1.44, 0.13, 2.10)]
    parts = [K.cylinder("Tronc", (0, 0, 0.0), (0, 0, 0.5), 0.05, K.M("ecorce"), segs=10)]
    jupes = []
    for k, (zb, R, zt) in enumerate(tiers):
        amp = 0.22 if k < 4 else 0.10

        def shape(i, a, amp=amp):
            lobes = abs(math.cos(3 * a)) ** 0.6          # six festons arrondis
            if i == 0:
                return 1 + amp * lobes                   # bord inférieur dentelé
            if i == 1:
                return 1 + 0.4 * amp * lobes
            return 1.0
        sec = [(zb, R, R), (zb + 0.06, R * 0.97, R * 0.97), (zb + 0.55 * (zt - zb), R * 0.6, R * 0.6), (zt, R * 0.12, R * 0.12)]
        mat = K.M("feuillage" if k == 4 else "feuillage_sombre")
        jupes.append(K.loft(f"Jupe{k}", sec, mat, segs=22, caps=(True, True), subsurf=0, shape=shape))
    K.rotated(jupes, rot=(0.05, 0.03, 0.0), pivot=(0, 0, 0.3))   # pointe légèrement penchée
    return parts + jupes


# ------------------------------------------------------------------------------------------ bouleau

def bouleau():
    white = K.M("blanc")
    top = (0.14, 0.04, 1.45)
    # deux fûts fins, de hauteurs différentes, partant du même pied
    trunk = K.sweep("Tronc", [(0, 0, 0.0), (0.07, 0.02, 0.72), top],
                    [(0.075, 0.075), (0.055, 0.055), (0.035, 0.035)], white, segs=12, subsurf=0)
    trunk_b = K.sweep("TroncB", [(0, 0, 0.0), (-0.04, 0.03, 0.4), (-0.1, 0.06, 0.95)],
                      [(0.05, 0.05), (0.04, 0.04), (0.03, 0.03)], white, segs=12, subsurf=0)
    parts = [trunk, trunk_b]
    for k, t in enumerate((0.12, 0.25, 0.40, 0.55, 0.68, 0.82, 0.93)):
        x, y, z = top[0] * t, top[1] * t, top[2] * t
        r = 0.075 - 0.04 * t
        a = 0.9 * k + 0.4
        px, py = x + (r - 0.003) * math.cos(a), y + (r - 0.003) * math.sin(a)
        parts.append(K.ellipsoid(f"Marque{k}", (px, py, z), (0.014, 0.006, 0.022), K.M("noir"), segs=6, rings=4))
    for k, t in enumerate((0.35, 0.6)):
        x, y, z = -0.1 * t, 0.06 * t, 0.95 * t
        r = 0.05 - 0.02 * t
        a = 2.0 + 1.7 * k
        parts.append(K.ellipsoid(f"MarqueB{k}", (x + (r - 0.003) * math.cos(a), y + (r - 0.003) * math.sin(a), z),
                                 (0.012, 0.006, 0.02), K.M("noir"), segs=6, rings=4))
    # couronne ovale verticale (~0,6 de large, ~1,0 de haut), descend vers z ~0,8
    parts += blobs([
        (0.00, 0.00, 1.60, 0.20, 0.18, 0.20, "feuillage_clair"),
        (-0.13, 0.04, 1.40, 0.17, 0.17, 0.20, "feuillage_clair"),
        (0.14, -0.03, 1.38, 0.17, 0.17, 0.20, "feuillage"),
        (0.02, 0.12, 1.28, 0.17, 0.16, 0.18, "feuillage_clair"),
        (-0.04, -0.14, 1.18, 0.17, 0.16, 0.18, "feuillage"),
        (0.12, 0.05, 1.05, 0.16, 0.15, 0.17, "feuillage"),
        (-0.10, 0.06, 0.94, 0.15, 0.14, 0.16, "feuillage_sombre"),
        (0.05, -0.02, 0.90, 0.14, 0.14, 0.12, "feuillage_sombre"),
    ], 40)
    return parts


# ------------------------------------------------------------------------------------------ pommier

POMMIER_CROWN = [
    (0.00, 0.00, 1.20, 0.30, 0.30, 0.30, "feuillage_clair"),
    (-0.20, 0.06, 1.32, 0.24, 0.23, 0.22, "feuillage"),
    (0.20, -0.04, 1.30, 0.24, 0.24, 0.22, "feuillage"),
    (0.02, -0.20, 1.12, 0.23, 0.21, 0.20, "feuillage_sombre"),
    (-0.05, 0.20, 0.98, 0.24, 0.22, 0.20, "feuillage_sombre"),
    (0.20, 0.15, 0.90, 0.22, 0.20, 0.20, "feuillage_sombre"),
    (-0.18, -0.12, 0.84, 0.22, 0.20, 0.20, "feuillage_sombre"),
]


def _surface_points(clusters, origin, n_want, lift=0.02):
    """Points posés à la surface de la couronne (direction réparties sur la sphère), centre légèrement enfoncé."""
    dirs = []
    N = 90
    for k in range(N):
        z = 1 - 2 * (k + 0.5) / N
        if z < -0.35 or z > 0.85:
            continue
        r = math.sqrt(1 - z * z)
        th = k * 2.399963
        dirs.append(Vector((math.cos(th) * r, math.sin(th) * r, z)))
    step = len(dirs) / n_want
    out = []
    for i in range(n_want):
        d = dirs[int(i * step)]
        best, best_d = None, -1.0
        for (x, y, z, rx, ry, rz, _k) in clusters:
            t = 1.0 / math.sqrt((d.x / rx) ** 2 + (d.y / ry) ** 2 + (d.z / rz) ** 2)
            p = Vector((x, y, z)) + d * t
            dist = (p - Vector(origin)).length
            if dist > best_d:
                best, best_d = p, dist
        out.append(best + d * lift)
    return out


def pommier():
    C = (0.0, 0.0, 1.20)
    bark = K.M("ecorce")
    parts = [K.sweep("Tronc", [(0, 0, 0.0), (0, 0, 0.12), (0.04, 0.02, 0.25), (-0.03, -0.02, 0.45), (0.02, 0.01, 0.78)],
                     [(0.11, 0.11), (0.09, 0.09), (0.065, 0.065), (0.05, 0.05), (0.045, 0.045)], bark, segs=12, subsurf=0, twist=0.3)]
    parts += buttress(4, 0.085, 0.14, 0.9, bark)
    foliage = blobs(POMMIER_CROWN, 60)
    parts += foliage
    for i, p in enumerate(_surface_points(POMMIER_CROWN, C, 11)):
        parts.append(K.ellipsoid(f"Pomme{i}", (p.x, p.y, p.z), (0.04, 0.04, 0.04), K.M("rouge_vif"), segs=6, rings=3))
    return parts


# ------------------------------------------------------------------------------------------ souches

def _souche_base():
    bark = K.cylinder("Ecorce", (0, 0, 0.0), (0, 0, 0.2), 0.175, K.M("ecorce"), segs=12, bevel=0.012)
    K.wobble(bark, amp=0.006, scale=5.0, seed=3, axes=(1, 1, 0.0))
    top = K.cylinder("Dessus", (0, 0, 0.2), (0, 0, 0.25), 0.166, K.M("bois_clair", "z"), segs=12, bevel=0.01)
    parts = [bark, top]
    parts.append(K.torus("Cerne1", (0, 0, 0.25), 0.11, 0.007, K.M("bois_sombre"), segs=16, rsegs=3))
    parts.append(K.torus("Cerne2", (0, 0, 0.25), 0.055, 0.006, K.M("bois_sombre"), segs=12, rsegs=3))
    parts += roots(3, 0.16, 0.22, 0.3, K.M("ecorce"))
    return parts


def souche():
    return _souche_base()


def souche_champignons():
    parts = _souche_base()
    for i, (x, y, s) in enumerate(((0.06, -0.05, 1.0), (-0.02, 0.07, 0.8), (0.11, 0.08, 0.7))):
        top = 0.27 + 0.03 * s
        parts.append(K.cylinder(f"Pied{i}", (x, y, 0.245), (x, y, top), 0.013 * s + 0.006, K.M("blanc"), segs=8))
        parts.append(K.ellipsoid(f"Chapeau{i}", (x, y, top), (0.05 * s, 0.05 * s, 0.03 * s), K.M("rouge_vif"),
                                 segs=6, rings=3, deform=lambda p: Vector((p.x, p.y, max(p.z, 0.0)))))
        parts.append(K.ellipsoid(f"Point{i}", (x + 0.02 * s, y, top + 0.02 * s), (0.011, 0.011, 0.006),
                                 K.M("blanc"), segs=5, rings=2))
    parts.append(K.blob("Mousse", (-0.12, 0.0, 0.24), (0.07, 0.06, 0.03), K.M("mousse"), seed=5,
                        lumps=0.3, segs=7, rings=3, subsurf=0))
    return parts


# ------------------------------------------------------------------------------------------ rondins

def _log(name, y, z, seed):
    """Tronc couché le long de X (±0,36) : écorce sombre, bouts clairs à cernes."""
    parts = [K.cylinder(name, (-0.36, y, z), (0.36, y, z), 0.1, K.M("ecorce", "x"), segs=10, bevel=0.012)]
    for sx, side in ((-1, "G"), (1, "D")):
        parts.append(K.cylinder(f"{name}Bout{side}", (sx * 0.355, y, z), (sx * 0.364, y, z), 0.094, K.M("bois_clair", "x"), segs=10))
        parts.append(K.torus(f"{name}Cerne{side}", (sx * 0.364, y, z), 0.05, 0.01, K.M("bois_sombre"),
                             segs=14, rsegs=3, rot=(0, math.pi / 2, 0)))
    return parts


def rondin():
    parts = _log("Rondin", 0.0, 0.1, 1)
    parts.append(K.cylinder("Moignon", (0.0, -0.06, 0.16), (0.02, -0.16, 0.24), 0.028, K.M("ecorce"), segs=6, bevel=0.006))
    parts.append(K.ellipsoid("MoignonNoeud", (0.02, -0.16, 0.23), (0.034, 0.034, 0.024), K.M("ecorce"), segs=6, rings=3))
    return parts


def rondins_pile():
    parts = []
    parts += _log("RondinA", -0.10, 0.10, 1)
    parts += _log("RondinB", 0.10, 0.10, 2)
    parts += _log("RondinC", 0.0, 0.273, 3)
    for side, x in (("G", -0.40), ("D", 0.40)):
        parts.append(K.cylinder(f"Piquet{side}", (x, 0.23, 0.0), (x, 0.23, 0.44), 0.03, K.M("bois_gris", "z"), segs=10, bevel=0.01))
    return parts


# ordre de la planche de revue : petits objets au premier rang (les arbres ne masquent rien)
K.run_kit("KIT_Arbres", {
    "souche": souche,
    "souche_champignons": souche_champignons,
    "rondin": rondin,
    "rondins_pile": rondins_pile,
    "arbre_chene": chene,
    "arbre_sapin": sapin,
    "arbre_bouleau": bouleau,
    "arbre_fruitier": pommier,
    "arbre_chapeau": chapeau,
}, ROOT, tex_res=1024)
