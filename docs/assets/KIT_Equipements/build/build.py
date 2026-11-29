"""Famille KIT_Equipements (lot D) : équipements du village, 12 objets, une case chacun, face -Y.

  ~/opt/blender-4.5.17-linux-x64/blender --background --factory-startup --python docs/assets/KIT_Equipements/build/build.py
"""
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "..", "_kit"))
import kit as K  # noqa: E402
import bmesh  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

F = K.F
PI = math.pi


# ------------------------------------------------------------------------------------------ outils communs

def bx(name, c, s, mat, bevel=0.012, rot=(0, 0, 0)):
    """Boîte biseautée (chanfrein à 1 segment : peu de triangles, arêtes lisibles)."""
    return K.box(name, c, s, K.M(mat) if isinstance(mat, str) else mat, bevel=bevel, segs=1, rot=rot)


def fin(parts):
    """Recentre l'empreinte sur l'origine (XY) et pose la pièce au sol (z min = 0)."""
    xs = [v.co.x for o in parts for v in o.data.vertices]
    ys = [v.co.y for o in parts for v in o.data.vertices]
    zs = [v.co.z for o in parts for v in o.data.vertices]
    off = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, min(zs)))
    for o in parts:
        o.data.transform(Matrix.Translation(-off))
    return parts


def _extrude(name, mat, r0, r1):
    """Prisme à base convexe entre deux anneaux de sommets (r0 -> r1)."""
    bm = bmesh.new()
    a = [bm.verts.new(p) for p in r0]
    b = [bm.verts.new(p) for p in r1]
    n = len(a)
    bm.faces.new(a)
    bm.faces.new(b)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[i], a[j], b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return F.from_bmesh(name, bm, mat, False, 0)


def _feuille(name, mat, nx, ny, fn, dy=0.004):
    """Surface paramétrique (u, v dans [0, 1]) vue des deux côtés ; sommets séparés pour des normales propres."""
    bm = bmesh.new()
    for verso in (False, True):
        off = Vector((0.0, dy if verso else 0.0, 0.0))
        V = [[bm.verts.new(fn(i / nx, j / ny) + off) for j in range(ny + 1)] for i in range(nx + 1)]
        for i in range(nx):
            for j in range(ny):
                a, b, c, d = V[i][j], V[i + 1][j], V[i + 1][j + 1], V[i][j + 1]
                bm.faces.new((a, d, c, b) if verso else (a, b, c, d))
    return F.from_bmesh(name, bm, mat, True, 0)


def _voile(name, mat, w, h, ztop, y, notch, bw=0.0, wave=0.012, ph=0.0, nx=8, ny=10):
    """Voile suspendu en queue d'aronde (encoche centrale) qui ondule. bw > 0 : version agrandie (bordure)."""
    W, H, top = w + 2 * bw, h + 2 * bw, ztop + bw

    def fn(u, v):
        x = (u - 0.5) * W
        zb = top - H + notch * (1.0 - abs(x) / (W / 2))
        z = top - v * (top - zb)
        yy = y - wave * math.sin(math.pi * (1.6 * u + ph)) * (0.35 + 0.65 * v)
        return Vector((x, yy, z))
    return _feuille(name, mat, nx, ny, fn)


def _fanion(name, mat, L, hh, zc, x0, y, bw=0.0):
    """Fanion triangulaire partant d'un mât (axe X), qui flotte vers +X (ondulation figée)."""
    def fn(u, v):
        x = x0 + u * L
        half = (hh / 2 + bw) * (1.0 - 0.85 * u)
        z = zc + half - 2 * half * v
        yy = y + 0.04 * u * math.sin(2 * math.pi * 1.3 * u)
        return Vector((x, yy, z))
    return _feuille(name, mat, 12, 4, fn)


def _toit(zr, theta, L, xw):
    """Toit à deux pans en tuiles (rangées qui se recouvrent) ; faîte à zr, égout à L le long du pan."""
    out = []
    st, ct = math.sin(theta), math.cos(theta)
    for s in (-1, 1):
        u = Vector((0.0, s * ct, -st))
        n = Vector((0.0, s * st, ct))
        for k, t in enumerate((0.07, 0.19, 0.31, 0.43)):
            if t > L + 0.01:
                continue
            c = Vector((0.0, 0.0, zr)) + u * t + n * 0.02
            key = "tuile" if (k + (s > 0)) % 2 == 0 else "tuile_sombre"
            out.append(K.box(f"Tuile{'G' if s < 0 else 'D'}{k}", tuple(c), (xw, 0.15, 0.035), K.M(key),
                             bevel=0.01, segs=1, rot=(-s * theta, 0, 0)))
    return out


def _pignon(name, mat, xc, zb, hh, half, t=0.04):
    """Pignon triangulaire (plan YZ) à l'extrémité d'un toit."""
    ring = [(-half, zb), (half, zb), (0.0, zb + hh)]
    return _extrude(name, mat, [Vector((xc - t / 2, y, z)) for y, z in ring],
                    [Vector((xc + t / 2, y, z)) for y, z in ring])


def _ressort(name, x0, cy, cz, L, R, turns, mat):
    """Ressort à boudin : hélice d'axe X, fil de 0,007 u."""
    n = turns * 8
    pts = []
    for i in range(n + 1):
        t = i / n
        th = 2 * PI * turns * t
        pts.append((x0 + L * t, cy + R * math.sin(th), cz + R * math.cos(th)))
    return K.sweep(name, pts, [0.007] * len(pts), K.M(mat), segs=6, caps=(True, True), subsurf=0)


# ------------------------------------------------------------------------------------------ puits

def puits():
    P = []
    # margelle : 12 pierres taillées en blocs biseautés, tailles et tons variés
    R, n = 0.32, 12
    mats = ["pierre", "pierre_sombre", "pierre_chaude"]
    for i in range(n):
        a = 2 * PI * i / n + 0.05 * math.sin(i * 2.1)
        rr = R + 0.01 * math.sin(i * 1.7)
        h = 0.40 + 0.03 * math.sin(i * 3.1)
        depth = 0.17 + 0.02 * math.cos(i * 2.3)
        tang = 0.19 + 0.02 * math.sin(i * 1.9)
        P.append(bx(f"Pierre{i:02d}", (rr * math.cos(a), rr * math.sin(a), h / 2), (depth, tang, h), mats[i % 3],
                    0.022, rot=(0, 0, a)))
    # deux montants, faîtière, treuil (axe, tambour, flasques, manivelle)
    for sx, nm in ((-1, "G"), (1, "D")):
        P.append(bx(f"Montant{nm}", (sx * 0.34, 0, 0.885), (0.08, 0.08, 0.97), "bois_sombre", 0.012))
    P.append(bx("Faitiere", (0, 0, 1.37), (0.9, 0.06, 0.06), "bois_clair", 0.01))
    P.append(K.cylinder("Treuil", (-0.36, 0, 1.12), (0.42, 0, 1.12), 0.024, K.M("bois_clair"), segs=10))
    P.append(K.cylinder("Tambour", (-0.25, 0, 1.12), (0.25, 0, 1.12), 0.06, K.M("bois_clair"), segs=12, bevel=0.01))
    P.append(K.cylinder("FlasqueG", (-0.27, 0, 1.12), (-0.245, 0, 1.12), 0.095, K.M("bois_sombre"), segs=12, bevel=0.008))
    P.append(K.cylinder("FlasqueD", (0.245, 0, 1.12), (0.27, 0, 1.12), 0.095, K.M("bois_sombre"), segs=12, bevel=0.008))
    P.append(K.cylinder("Manivelle", (0.42, 0, 1.12), (0.42, -0.14, 1.12), 0.018, K.M("fer"), segs=8))
    P.append(K.ellipsoid("Poignee", (0.42, -0.15, 1.12), (0.035, 0.035, 0.035), K.M("bois_sombre"), segs=8, rings=5))
    # seau cerclé de fer, suspendu par la corde
    P.append(K.cylinder("Seau", (0, 0, 0.44), (0, 0, 0.64), 0.12, K.M("bois_clair"), segs=14, r1=0.10))
    P.append(K.cylinder("SeauInterieur", (0, 0, 0.63), (0, 0, 0.645), 0.095, K.M("bois_sombre"), segs=14, r1=0.095))
    P.append(K.torus("Cerclage1", (0, 0, 0.49), 0.116, 0.011, K.M("fer"), segs=14, rsegs=4))
    P.append(K.torus("Cerclage2", (0, 0, 0.60), 0.105, 0.011, K.M("fer"), segs=14, rsegs=4))
    P.append(K.cylinder("Corde", (0, 0, 0.645), (0, 0, 1.065), 0.011, K.M("corde"), segs=6))
    # petit toit à deux pans en tuile
    th = math.radians(28)
    P += _toit(1.40, th, 0.5, 0.9)
    P.append(bx("Faite", (0, 0, 1.43), (0.9, 0.1, 0.04), "tuile_sombre", 0.01))
    for sx in (-1, 1):
        P.append(_pignon("Pignon" if sx > 0 else "PignonG", K.M("bois_clair"), 0.43 * sx, 1.40 - 0.44 * math.tan(th), 0.44 * math.tan(th), 0.44))
    return fin(P)


# ------------------------------------------------------------------------------------------ étals

def _biens_rouge():
    P = []
    top = 0.505
    # caissette de pommes
    P.append(bx("Caissette", (-0.22, 0.02, top + 0.06), (0.26, 0.2, 0.12), "bois_clair", 0.012))
    for i, (x, y) in enumerate([(x, y) for x in (-0.3, -0.22, -0.14) for y in (-0.04, 0.08)]):
        P.append(K.ellipsoid(f"Pomme{i}", (x, y, top + 0.12 + 0.02), (0.04, 0.04, 0.04), K.M("rouge_vif"), segs=8, rings=5))
    # pains
    for i, (x, y) in enumerate(((0.05, 0.0), (0.14, 0.1), (0.12, -0.08))):
        P.append(K.ellipsoid(f"Pain{i}", (x, y, top + 0.04), (0.075, 0.05, 0.04), K.M("enduit_ocre"), segs=8, rings=5))
    # pots de terre cuite
    P.append(K.cylinder("Pot1", (0.25, -0.08, top), (0.25, -0.08, top + 0.175), 0.075, K.M("tuile"), segs=12, bevel=0.012, r1=0.06))
    P.append(K.cylinder("Couvercle1", (0.25, -0.08, top + 0.175), (0.25, -0.08, top + 0.195), 0.07, K.M("bois_sombre"), segs=12, bevel=0.008))
    P.append(K.cylinder("Pot2", (0.35, 0.08, top), (0.35, 0.08, top + 0.115), 0.065, K.M("tuile_sombre"), segs=12, bevel=0.01, r1=0.055))
    return P


def _biens_bleu():
    P = []
    top = 0.505
    # piles de tissus pliés, de couleurs variées
    P.append(bx("TissuA1", (-0.2, 0.0, top + 0.03), (0.28, 0.2, 0.06), "tissu_bleu", 0.02))
    P.append(bx("TissuA2", (-0.19, 0.02, top + 0.09), (0.26, 0.18, 0.06), "tissu_ocre", 0.02, rot=(0, 0, 0.08)))
    P.append(bx("TissuB1", (0.12, 0.0, top + 0.03), (0.22, 0.18, 0.06), "tissu_vert", 0.02, rot=(0, 0, -0.05)))
    P.append(bx("TissuB2", (0.13, 0.02, top + 0.09), (0.2, 0.16, 0.05), "tissu_creme", 0.018))
    # tissu roulé
    P.append(K.cylinder("Rouleau", (-0.3, -0.12, top + 0.06), (-0.12, -0.12, top + 0.06), 0.05, K.M("tissu_creme"), segs=10))
    # pots et pichet
    P.append(K.cylinder("Pot", (0.3, -0.1, top), (0.3, -0.1, top + 0.095), 0.07, K.M("bleu_fleur"), segs=12, bevel=0.012, r1=0.065))
    P.append(K.cylinder("Pichet", (0.3, 0.1, top), (0.3, 0.1, top + 0.055), 0.055, K.M("jaune"), segs=10, bevel=0.01))
    return P


def _etal(tissu_a, tissu_b, biens):
    P = []
    # comptoir : caisson, dessus en planches, devant en planches
    P.append(bx("Caisson", (0, 0, 0.25), (0.8, 0.42, 0.46), "bois_sombre", 0.01))
    for k, y in enumerate((-0.15, 0.0, 0.15)):
        P.append(K.plank(f"Dessus{k}", (-0.42, y, 0.49), (0.42, y, 0.49), 0.14, 0.03, K.M("bois_clair", "x"),
                         bevel=0.008, seed=40 + k))
    for k, z in enumerate((0.13, 0.27, 0.39)):
        P.append(K.plank(f"Devant{k}", (-0.42, -0.205, z), (0.42, -0.205, z), 0.12, 0.03, K.M("bois", "x"),
                         bevel=0.008, up=(0, -1, 0), seed=60 + k))
    # deux montants à l'arrière
    for sx, nm in ((-1, "G"), (1, "D")):
        P.append(bx(f"Montant{nm}", (sx * 0.4, 0.32, 0.675), (0.06, 0.06, 1.35), "bois_sombre", 0.01))
    # auvent rayé, incliné vers l'avant, bord festonné
    NS = 8
    w = 0.9 / NS
    yb, yf = 0.34, -0.44
    L = math.hypot(yb - yf, 0.15)
    a = math.atan2(0.15, yb - yf)
    yc, zc = (yb + yf) / 2, (1.35 + 1.2) / 2
    for k in range(NS):
        xc = -0.45 + (k + 0.5) * w
        mat = tissu_a if k % 2 == 0 else tissu_b
        P.append(K.box(f"Rayure{k}", (xc, yc, zc), (w, L, 0.03), K.M(mat), bevel=0.006, segs=1, rot=(a, 0, 0)))
        P.append(K.ellipsoid(f"Feston{k}", (xc, yf - 0.01, 1.18), (w * 0.5, 0.03, 0.045), K.M(mat), segs=8, rings=4))
    P += biens()
    return fin(P)


def etal_rouge():
    return _etal("tissu_rouge", "tissu_creme", _biens_rouge)


def etal_bleu():
    return _etal("tissu_bleu", "tissu_creme", _biens_bleu)


# ------------------------------------------------------------------------------------------ dépôt, râtelier

def depot_bois():
    P = []
    cx = -0.2
    cols = ["bois_clair", "bois", "bois_clair", "bois_gris"]
    # trois couches croisées : X, Y, X
    for k in range(5):
        y = -0.28 + k * 0.14
        P.append(K.plank(f"CoucheA{k}", (cx - 0.26, y, 0.04), (cx + 0.26, y, 0.04), 0.13, 0.07,
                         K.M(cols[k % 4], "x"), bevel=0.008, seed=70 + k))
    for k in range(5):
        x = cx - 0.22 + k * 0.11
        P.append(K.plank(f"CoucheB{k}", (x, -0.35, 0.125), (x, 0.35, 0.125), 0.1, 0.07,
                         K.M(cols[(k + 1) % 4], "y"), bevel=0.008, seed=80 + k))
    for k in range(4):
        y = -0.21 + k * 0.14
        P.append(K.plank(f"CoucheC{k}", (cx - 0.25, y, 0.21), (cx + 0.25, y, 0.21), 0.13, 0.07,
                         K.M(cols[(k + 2) % 4], "x"), bevel=0.008, seed=90 + k))
    # caisse de fixations, clous dressés
    P.append(bx("CaisseClous", (0.25, -0.2, 0.07), (0.24, 0.2, 0.14), "bois_sombre", 0.012))
    for i in range(4):
        for j in range(3):
            x, y = 0.17 + i * 0.05, -0.27 + j * 0.07
            P.append(K.cylinder(f"Clou{i}{j}", (x, y, 0.13), (x + 0.004, y, 0.19), 0.007, K.M("fer"), segs=6))
    # maillet posé au sol
    P.append(K.cylinder("MancheMaillet", (0.25, 0.0, 0.04), (0.25, 0.34, 0.04), 0.02, K.M("bois_clair"), segs=8))
    P.append(K.cylinder("TeteMaillet", (0.19, 0.34, 0.04), (0.33, 0.34, 0.04), 0.045, K.M("bois_sombre"), segs=12, bevel=0.01))
    return fin(P)


def ratelier_outils():
    P = []
    for sx, nm in ((-1, "G"), (1, "D")):
        P.append(bx(f"Pied{nm}", (sx * 0.38, 0, 0.55), (0.06, 0.06, 1.1), "bois_sombre", 0.01))
    P.append(K.plank("Socle", (-0.42, 0, 0.03), (0.42, 0, 0.03), 0.2, 0.04, K.M("bois_gris", "x"), bevel=0.008, seed=50))
    P.append(K.cylinder("LisseHaute", (-0.4, 0, 0.95), (0.4, 0, 0.95), 0.022, K.M("bois_clair"), segs=10, bevel=0.005))
    P.append(K.cylinder("LisseBasse", (-0.4, 0, 0.45), (0.4, 0, 0.45), 0.02, K.M("bois"), segs=10, bevel=0.005))
    y = -0.06
    # fourche : manche épais, barre et quatre dents longues
    P.append(K.cylinder("MancheFourche", (-0.26, y, 0.24), (-0.26, y, 1.05), 0.022, K.M("bois_clair"), segs=8))
    P.append(bx("FourcheBarre", (-0.26, y, 0.24), (0.15, 0.03, 0.05), "fer", 0.008))
    for dx in (-0.05, -0.017, 0.017, 0.05):
        P.append(bx(f"Dent{dx:+.3f}", (-0.26 + dx, y, 0.13), (0.016, 0.016, 0.18), "fer", 0.004))
    # râteau : manche, barre large, six dents
    P.append(K.cylinder("MancheRateau", (-0.1, y, 0.24), (-0.1, y, 1.05), 0.022, K.M("bois_clair"), segs=8))
    P.append(bx("RateauBarre", (-0.1, y, 0.24), (0.24, 0.03, 0.05), "fer", 0.008))
    for dx in (-0.1, -0.06, -0.02, 0.02, 0.06, 0.1):
        P.append(bx(f"RateauDent{dx:+.3f}", (-0.1 + dx, y, 0.12), (0.014, 0.014, 0.16), "fer", 0.004))
    # pelle : manche épais et lame large
    P.append(K.cylinder("ManchePelle", (0.06, y, 0.24), (0.06, y, 1.05), 0.022, K.M("bois_clair"), segs=8))
    P.append(bx("Lame", (0.06, y, 0.13), (0.2, 0.02, 0.26), "fer", 0.012))
    # marteau suspendu : tête horizontale au faîte, manche vers le bas
    P.append(K.cylinder("MancheMarteau", (0.22, y, 0.2), (0.22, y, 0.99), 0.02, K.M("bois_clair"), segs=8))
    P.append(bx("TeteMarteau", (0.22, y, 1.0), (0.15, 0.06, 0.07), "fer", 0.01))
    return fin(P)


# ------------------------------------------------------------------------------------------ forge, rouage

def enclume():
    P = []
    # billot cerclé de fer
    P.append(K.cylinder("Billot", (0, 0, 0), (0, 0, 0.36), 0.2, K.M("bois_sombre"), segs=14, bevel=0.015))
    for z in (0.07, 0.29):
        P.append(K.torus(f"Cercle{z:.2f}", (0, 0, z), 0.205, 0.012, K.M("fer"), segs=16, rsegs=4))
    # enclume : pied, ventre, table, bigorne caricaturale
    P.append(bx("PiedEnclume", (0, 0, 0.385), (0.34, 0.2, 0.05), "fer", 0.015))
    P.append(bx("Ventre", (0, 0, 0.475), (0.24, 0.14, 0.13), "fer", 0.02))
    P.append(bx("Table", (0, 0, 0.58), (0.42, 0.17, 0.08), "fer", 0.02))
    P.append(K.sweep("Bigorne", [(0.18, 0, 0.55), (0.30, 0, 0.555), (0.42, 0, 0.55), (0.5, 0, 0.545)],
                     [(0.07, 0.07), (0.05, 0.05), (0.03, 0.03), (0.012, 0.012)], K.M("fer"),
                     segs=10, caps=(True, True), subsurf=0))
    # marteau posé contre le billot
    P.append(bx("TeteMarteau", (-0.33, -0.22, 0.045), (0.05, 0.13, 0.06), "fer", 0.008))
    P.append(K.cylinder("MancheMarteau", (-0.3, -0.22, 0.04), (0.0, -0.22, 0.04), 0.018, K.M("bois_clair"), segs=8, bevel=0.004))
    return fin(P)


def rouage():
    P = []
    zc = 0.47
    # roue en laiton, épaisse 0,08, plan XZ (face -Y)
    P.append(K.cylinder("Roue", (0, -0.04, zc), (0, 0.04, zc), 0.29, K.M("laiton"), segs=24, bevel=0.012))
    n = 11
    for i in range(n):
        a = 2 * PI * i / n
        c = (0.32 * math.cos(a), 0, zc + 0.32 * math.sin(a))
        P.append(bx(f"Dent{i:02d}", c, (0.11, 0.08, 0.06), "laiton", 0.015, rot=(0, PI / 2 - a, 0)))
    # quatre rayons en cuivre, moyeu de fer
    for k in range(4):
        a = PI / 4 + k * PI / 2
        c = (0.18 * math.cos(a), 0, zc + 0.18 * math.sin(a))
        P.append(bx(f"Rayon{k}", c, (0.06, 0.05, 0.2), "cuivre", 0.006, rot=(0, PI / 2 - a, 0)))
    P.append(K.cylinder("Moyeu", (0, -0.06, zc), (0, 0.06, zc), 0.07, K.M("fer"), segs=12, bevel=0.01))
    P.append(K.cylinder("Axe", (0, -0.06, zc), (0, 0.09, zc), 0.028, K.M("fer"), segs=8))
    # support de bois : socle, cale sous la jante, deux montants et une traverse à l'axe
    P.append(bx("Socle", (0, 0, 0.03), (0.66, 0.22, 0.06), "bois", 0.012))
    P.append(bx("Cale", (0, 0, 0.085), (0.1, 0.12, 0.05), "bois_clair", 0.008))
    for sx in (-1, 1):
        P.append(bx(f"Montant{sx:+d}", (sx * 0.1, 0.09, 0.265), (0.06, 0.06, 0.41), "bois_sombre", 0.01))
    P.append(bx("Traverse", (0, 0.09, zc), (0.26, 0.06, 0.05), "bois_clair", 0.008))
    return fin(P)


def engrenages_tas():
    P = []

    def roue(name, cx, cy, z0, r, n, th, mat):
        out = [K.cylinder(name, (cx, cy, z0), (cx, cy, z0 + th), r, K.M(mat), segs=16)]
        w = 0.9 * PI * r / n
        for i in range(n):
            a = 2 * PI * i / n
            rc = r + 0.02
            c = (cx + rc * math.cos(a), cy + rc * math.sin(a), z0 + th / 2)
            out.append(K.box(f"{name}Dent{i}", c, (0.04, w, th * 0.9), K.M(mat), segs=1, rot=(0, 0, a)))
        return out

    P += roue("Engrenage1", -0.11, -0.09, 0.0, 0.15, 11, 0.05, "laiton")
    P += roue("Engrenage2", 0.10, -0.13, 0.05, 0.11, 9, 0.04, "cuivre")
    P += roue("Engrenage3", 0.12, 0.11, 0.0, 0.13, 10, 0.05, "fer")
    P += roue("Engrenage4", -0.10, 0.17, 0.05, 0.09, 8, 0.04, "cuivre")
    P += roue("Engrenage5", -0.13, -0.11, 0.05, 0.10, 10, 0.04, "laiton")
    P += roue("Pignon", 0.10, -0.13, 0.09, 0.05, 7, 0.05, "laiton")
    P.append(_ressort("Ressort", -0.18, -0.11, 0.128, 0.14, 0.03, 3, "fer"))
    return fin(P)


# ------------------------------------------------------------------------------------------ bannière, drapeau

def banniere_guilde():
    P = []
    P.append(K.cylinder("Mat", (0, 0, 0.2), (0, 0, 1.88), 0.028, K.M("bois_sombre"), segs=10))
    P.append(K.cylinder("Traverse", (-0.34, 0, 1.8), (0.34, 0, 1.8), 0.02, K.M("bois_clair"), segs=10))
    P.append(K.ellipsoid("Pointe", (0, 0, 1.87), (0.03, 0.03, 0.03), K.M("laiton"), segs=8, rings=5))
    # pied de mât en pierre
    P.append(K.rock("PiedA", (0, 0, 0.12), (0.17, 0.15, 0.12), K.M("pierre"), seed=5, segs=8, rings=5, cuts=3))
    P.append(K.rock("PiedB", (0.13, -0.1, 0.06), (0.09, 0.08, 0.06), K.M("pierre_sombre"), seed=9, segs=7, rings=4, cuts=2))
    # tissu en queue d'aronde, bordure d'or derrière le rouge
    P.append(_voile("BanniereBordure", K.M("or_guilde"), 0.56, 1.0, 1.79, -0.04, 0.14, bw=0.03))
    P.append(_voile("BanniereTissu", K.M("tissu_rouge"), 0.56, 1.0, 1.79, -0.08, 0.14))
    # écu d'or, bande sarcelle
    sh = [(-0.1, 0.14), (0.1, 0.14), (0.1, 0.0), (0.0, -0.14), (-0.1, 0.0)]
    zc = 1.3
    r0 = [Vector((x, -0.125, z + zc)) for x, z in sh]
    r1 = [Vector((x, -0.105, z + zc)) for x, z in sh]
    P.append(_extrude("Ecu", K.M("or_guilde"), r0, r1))
    P.append(bx("BandeEcu", (0, -0.13, zc), (0.22, 0.024, 0.05), "sarcelle", 0.006, rot=(0, PI / 4, 0)))
    return fin(P)


def drapeau():
    P = []
    P.append(K.cylinder("Mat", (0, 0, 0), (0, 0, 2.06), 0.018, K.M("bois_clair"), segs=8))
    P.append(K.ellipsoid("Pointe", (0, 0, 2.08), (0.025, 0.025, 0.025), K.M("laiton"), segs=8, rings=5))
    P.append(K.rock("Pied", (0, 0, 0.06), (0.1, 0.1, 0.06), K.M("pierre"), seed=4, segs=7, rings=4, cuts=2))
    P.append(_fanion("FanionBordure", K.M("or_guilde"), 0.6, 0.2, 1.9, 0.02, 0.012, bw=0.02))
    P.append(_fanion("Fanion", K.M("sarcelle"), 0.6, 0.2, 1.9, 0.02, 0.0))
    return fin(P)


# ------------------------------------------------------------------------------------------ cloche, pilier

def cloche():
    P = []
    th = math.radians(30)
    for sx, nm in ((-1, "G"), (1, "D")):
        P.append(bx(f"Montant{nm}", (sx * 0.36, 0, 0.675), (0.07, 0.07, 1.35), "bois_sombre", 0.012))
        P.append(K.rock(f"Socle{nm}", (sx * 0.36, 0, 0.04), (0.07, 0.07, 0.04), K.M("pierre_sombre"), seed=3 + sx,
                        segs=7, rings=4, cuts=1))
    P.append(bx("Sabliere", (0, 0, 1.32), (0.84, 0.1, 0.06), "bois_clair", 0.01))
    P += _toit(1.62, th, 0.5, 0.9)
    P.append(bx("Faite", (0, 0, 1.65), (0.9, 0.1, 0.04), "tuile_sombre", 0.01))
    for sx in (-1, 1):
        P.append(_pignon("PignonD" if sx > 0 else "PignonG", K.M("bois_clair"), 0.43 * sx, 1.35, 1.62 - 1.35, 0.43))
    # tige de suspension, cloche en laiton évasée, lèvre épaisse, cerclage
    P.append(K.cylinder("Tige", (0, 0, 1.29), (0, 0, 1.07), 0.02, K.M("fer"), segs=8))
    secs = [(1.07, 0.06, 0.06), (1.03, 0.10, 0.10), (0.98, 0.14, 0.14), (0.90, 0.18, 0.18), (0.82, 0.20, 0.20),
            (0.74, 0.22, 0.22), (0.66, 0.25, 0.25), (0.60, 0.27, 0.27), (0.56, 0.28, 0.28)]
    P.append(K.loft("Cloche", secs, K.M("laiton"), segs=20, caps=(True, False), subsurf=0))
    P.append(K.torus("Levre", (0, 0, 0.55), 0.27, 0.03, K.M("laiton"), segs=20, rsegs=6))
    P.append(K.torus("Cerclage", (0, 0, 0.8), 0.21, 0.012, K.M("cuivre"), segs=20, rsegs=4))
    # battant et corde qui pend sous la lèvre
    P.append(K.cylinder("TigeBattant", (0, 0, 1.03), (0, 0, 0.5), 0.012, K.M("fer"), segs=6))
    P.append(K.ellipsoid("Battant", (0, 0, 0.47), (0.045, 0.045, 0.045), K.M("fer"), segs=8, rings=5))
    P.append(K.sweep("Corde", [(0, 0, 0.42), (0.01, 0, 0.30), (-0.005, 0, 0.18), (0.01, 0, 0.10)], [0.011] * 4,
                     K.M("corde"), segs=6, caps=(True, True), subsurf=0))
    P.append(K.ellipsoid("NoeudCorde", (0.01, 0, 0.10), (0.022, 0.022, 0.022), K.M("corde"), segs=8, rings=5))
    return fin(P)


def pilier_porte():
    P = []
    mats = ["pierre", "pierre_sombre", "pierre_chaude", "pierre"]
    # six assises de 0,21 ; joints décalés d'une assise à l'autre
    for k in range(6):
        z0 = k * 0.21
        jx = 0.05 if k % 2 == 0 else -0.05
        for side, (x0, x1) in enumerate(((-0.275, jx), (jx, 0.275))):
            cx = (x0 + x1) / 2
            sx = x1 - x0 - 0.012
            P.append(bx(f"Assise{k}{side}", (cx, 0, z0 + 0.105), (sx, 0.53, 0.2), mats[(k + side) % 4], 0.02))
    # tailloir, chaperon débordant
    P.append(bx("Tailloir", (0, 0, 1.31), (0.5, 0.5, 0.1), "pierre_sombre", 0.02))
    P.append(bx("Chaperon", (0, 0, 1.43), (0.66, 0.66, 0.14), "pierre_chaude", 0.03))
    # fanion : barre de fer sur la face avant, tissu rouge et bordure d'or
    P.append(K.cylinder("Barre", (0, -0.26, 1.16), (0, -0.35, 1.16), 0.016, K.M("fer"), segs=8))
    P.append(_voile("FanionBordure", K.M("or_guilde"), 0.26, 0.42, 1.155, -0.335, 0.08, bw=0.02, wave=0.008, nx=6, ny=8))
    P.append(_voile("Fanion", K.M("tissu_rouge"), 0.26, 0.42, 1.155, -0.37, 0.08, wave=0.008, nx=6, ny=8))
    return fin(P)


# ------------------------------------------------------------------------------------------ build

K.run_kit("KIT_Equipements", {
    "puits": puits,
    "etal_rouge": etal_rouge,
    "etal_bleu": etal_bleu,
    "depot_bois": depot_bois,
    "ratelier_outils": ratelier_outils,
    "enclume": enclume,
    "rouage": rouage,
    "engrenages_tas": engrenages_tas,
    "banniere_guilde": banniere_guilde,
    "drapeau": drapeau,
    "cloche": cloche,
    "pilier_porte": pilier_porte,
}, ROOT, tex_res=1024)
