"""Famille KIT_Mobilier (lot A2) : mobilier de rue du village (banc, lanternes, panneaux, clotures, tables).

  ~/opt/blender-4.5.17-linux-x64/blender --background --factory-startup --python docs/assets/KIT_Mobilier/build/build.py
"""
import math
import os
import sys

import bmesh  # noqa: E402
from mathutils import Matrix  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "..", "_kit"))
import kit as K  # noqa: E402

PI = math.pi


# ------------------------------------------------------------------------------------------ outils

def ground(parts, xy=True):
    """Recale les pieces : base au sol (z = 0) et, si xy, empreinte centree sur l'origine."""
    bs = [K.F.bounds(o) for o in parts]
    lo = [min(b[0][i] for b in bs) for i in range(3)]
    hi = [max(b[1][i] for b in bs) for i in range(3)]
    dx = -(lo[0] + hi[0]) / 2 if xy else 0.0
    dy = -(lo[1] + hi[1]) / 2 if xy else 0.0
    K.F.transform(parts, (0, 0, 0), (0, 0, 0), (dx, dy, -lo[2]))
    return parts


def slab_xz(name, pts, t, mat):
    """Planche plane : polygone (x, z) dans le plan XZ, epaisseur t selon Y (face avant -Y)."""
    bm = bmesh.new()
    a = [bm.verts.new((x, -t / 2, z)) for x, z in pts]
    b = [bm.verts.new((x, t / 2, z)) for x, z in pts]
    bm.faces.new(a)
    bm.faces.new(b[::-1])
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[i], a[j], b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return K.F.from_bmesh(name, bm, mat, smooth=False, subsurf=0)


def bois(k="bois"):
    """Bois a veinage horizontal (planches le long de X)."""
    return K.M(k, "x")


def montant(k="bois_sombre"):
    """Bois a veinage vertical (poteaux)."""
    return K.M(k, "z")


# ------------------------------------------------------------------------------------------ mobilier

def banc():
    """Banc de bois : assise en 2 planches (0,40), pieds massifs en biais, longueur 0,85, profondeur 0,30."""
    p = []
    for i, y in enumerate((-0.08, 0.08)):
        p.append(K.plank(f"Assise{i}", (-0.425, y, 0.375), (0.425, y, 0.375), 0.14, 0.05,
                         bois("bois_clair" if i == 0 else "bois"), up=(0, 0, 1), seed=i, bevel=0.012, wob=0.003))
    for sx in (-1, 1):
        p.append(K.plank(f"Pied{sx}", (sx * 0.30, 0, 0.36), (sx * 0.40, 0, 0.0), 0.10, 0.08,
                         montant("bois_sombre"), up=(1, 0, 0), bevel=0.012, wob=0))
    p.append(K.plank("Traverse", (-0.30, 0, 0.12), (0.30, 0, 0.12), 0.06, 0.04, bois("bois_gris"),
                     up=(0, 0, 1), bevel=0.008, wob=0))
    return ground(p)


def lanterne_poteau():
    """Poteau de bois h 1,55 sur socle de pierre, potence en fer, lanterne a cage de fer et vitres chaudes."""
    ly = -0.20
    p = []
    p.append(K.box("Socle", (0, 0, 0.10), (0.30, 0.30, 0.20), K.M("pierre"), bevel=0.03, segs=1))
    p.append(K.box("SocleDessus", (0, 0, 0.21), (0.26, 0.26, 0.03), K.M("pierre_sombre"), bevel=0.01, segs=1))
    p.append(K.cylinder("Fut", (0, 0, 0.22), (0, 0, 1.55), 0.045, montant("bois_sombre"), segs=10, bevel=0.01, r1=0.035))
    p.append(K.torus("Collier", (0, 0, 1.50), 0.05, 0.012, K.M("fer"), segs=12, rsegs=5))
    # potence : bras horizontal, volute, jambe de force
    p.append(K.cylinder("Bras", (0, 0, 1.38), (0, ly, 1.38), 0.02, K.M("fer"), segs=8))
    p.append(K.torus("Volute", (0, -0.07, 1.33), 0.045, 0.012, K.M("fer"), segs=12, rsegs=5, rot=(PI / 2, 0, 0)))
    p.append(K.torus("VoluteIn", (0, -0.07, 1.33), 0.02, 0.008, K.M("fer"), segs=10, rsegs=4, rot=(PI / 2, 0, 0)))
    p.append(K.cylinder("Jambe", (0, -0.04, 1.10), (0, -0.16, 1.36), 0.012, K.M("fer"), segs=8))
    # lanterne suspendue
    p.append(K.torus("Anneau", (0, ly, 1.35), 0.022, 0.008, K.M("fer"), segs=10, rsegs=4, rot=(PI / 2, 0, 0)))
    p.append(K.box("PlaqueBas", (0, ly, 0.955), (0.22, 0.22, 0.03), K.M("fer"), bevel=0.01, segs=1))
    p.append(K.box("PlaqueHaut", (0, ly, 1.225), (0.22, 0.22, 0.03), K.M("fer"), bevel=0.01, segs=1))
    for sx in (-1, 1):
        for sy in (-1, 1):
            p.append(K.cylinder(f"Barreau{sx}{sy}", (sx * 0.10, ly + sy * 0.10, 0.97), (sx * 0.10, ly + sy * 0.10, 1.21),
                                0.011, K.M("fer"), segs=6))
    p.append(K.box("Verre", (0, ly, 1.09), (0.15, 0.15, 0.22), K.M("vitre"), bevel=0.012, segs=1))
    roof = K.loft("Toit", [(1.24, 0.16, 0.16, 0, ly), (1.33, 0.012, 0.012, 0, ly)], K.M("fer"), segs=4,
                  caps=(True, True), subsurf=0)
    p.extend(K.rotated([roof], rot=(0, 0, PI / 4), pivot=(0, ly, 1.24)))
    return ground(p)


def lanterne_murale():
    """Lanterne sur console de fer. Origine = point de fixation au mur (z = 0 base de la platine, y = 0 au mur)."""
    ly = -0.26
    p = []
    p.append(K.box("Platine", (0, -0.015, 0.20), (0.12, 0.03, 0.40), K.M("fer"), bevel=0.008, segs=1))
    for sx in (-1, 1):
        for z in (0.08, 0.32):
            p.append(K.ellipsoid(f"Rivet{sx}{z}", (sx * 0.04, -0.032, z), (0.01, 0.01, 0.01), K.M("fer"), segs=8, rings=5))
    p.append(K.cylinder("Console", (0, -0.02, 0.38), (0, ly, 0.38), 0.02, K.M("fer"), segs=8))
    p.append(K.cylinder("Jambe", (0, -0.03, 0.18), (0, -0.20, 0.36), 0.013, K.M("fer"), segs=8))
    p.append(K.cylinder("Chaine", (0, ly, 0.33), (0, ly, 0.36), 0.008, K.M("fer"), segs=6))
    p.append(K.torus("Crochet", (0, ly, 0.37), 0.018, 0.007, K.M("fer"), segs=10, rsegs=4, rot=(PI / 2, 0, 0)))
    p.append(K.box("PlaqueHaut", (0, ly, 0.265), (0.12, 0.12, 0.02), K.M("fer"), bevel=0.006, segs=1))
    p.append(K.box("PlaqueBas", (0, ly, 0.11), (0.12, 0.12, 0.02), K.M("fer"), bevel=0.006, segs=1))
    for sx in (-1, 1):
        for sy in (-1, 1):
            p.append(K.cylinder(f"Barreau{sx}{sy}", (ly * 0 + sx * 0.05, ly + sy * 0.05, 0.12),
                                (sx * 0.05, ly + sy * 0.05, 0.255), 0.009, K.M("fer"), segs=6))
    p.append(K.box("Verre", (0, ly, 0.19), (0.10, 0.10, 0.14), K.M("vitre"), bevel=0.01, segs=1))
    roof = K.loft("Toit", [(0.265, 0.09, 0.09, 0, ly), (0.33, 0.012, 0.012, 0, ly)], K.M("fer"), segs=4,
                  caps=(True, True), subsurf=0)
    p.extend(K.rotated([roof], rot=(0, 0, PI / 4), pivot=(0, ly, 0.265)))
    p.append(K.ellipsoid("Pommeau", (0, ly, 0.095), (0.012, 0.012, 0.012), K.M("fer"), segs=8, rings=5))
    return p  # pas de recalage : origine imposee par le mur


def panneau_directionnel():
    """Poteau indicateur h 1,40, trois fleches en planche, petit chapeau de bois, pied renforce."""
    p = []
    p.append(K.box("PiedBloc", (0, 0, 0.07), (0.26, 0.26, 0.14), K.M("bois_gris"), bevel=0.03, segs=1))
    p.append(K.torus("CerclePied", (0, 0, 0.12), 0.066, 0.012, K.M("fer"), segs=12, rsegs=5))
    p.append(K.cylinder("Poteau", (0, 0, 0.12), (0, 0, 1.30), 0.05, montant("bois_sombre"), segs=10, bevel=0.01))
    p.append(K.box("Chapeau", (0, 0, 1.315), (0.22, 0.22, 0.03), K.M("bois_clair"), bevel=0.01, segs=1))
    roof = K.loft("Toit", [(1.33, 0.16, 0.16), (1.40, 0.012, 0.012)], montant("bois_rouge"), segs=4,
                  caps=(True, True), subsurf=0)
    p.extend(K.rotated([roof], rot=(0, 0, PI / 4), pivot=(0, 0, 1.33)))
    pts = [(0.04, -0.06), (0.24, -0.06), (0.24, -0.15), (0.40, 0.0), (0.24, 0.15), (0.24, 0.06), (0.04, 0.06)]
    for i, (z, yaw, mat) in enumerate(((1.10, 0.0, "bois_clair"), (0.84, PI, "bois"), (0.58, -0.5, "bois_sombre"))):
        o = slab_xz(f"Fleche{i}", pts, 0.05, bois(mat))
        p.extend(K.rotated([o], rot=(0, 0, yaw), pivot=(0, 0, 0), offset=(0, 0, z)))
    return ground(p)


def tableau_contrats():
    """Panneau d'affichage de guilde : deux montants h 1,55, fond en planches verticales, cadre,
    toit a deux pans en bardeaux qui deborde de 0,08 de chaque cote (largeur totale 0,96), parchemins."""
    th = 0.61   # pente du toit (rad, ~35 degres)
    p = []
    # montants
    for x in (-0.37, 0.37):
        p.append(K.box(f"Montant{x}", (x, 0, 0.775), (0.07, 0.07, 1.55), montant("bois_sombre"), bevel=0.01, segs=1))
    # fond : planches verticales alternees
    for i in range(8):
        x = -0.3325 + i * 0.095
        p.append(K.plank(f"Lame{i}", (x, -0.02, 0.415), (x, -0.02, 1.245), 0.095, 0.02,
                         bois("bois_clair" if i % 2 == 0 else "bois"), up=(0, 1, 0), bevel=0.004, wob=0, seed=i))
    # cadre (largeur panneau 0,80 au nu exterieur)
    p.append(K.plank("CadreHaut", (-0.40, -0.03, 1.245), (0.40, -0.03, 1.245), 0.06, 0.04, bois("bois_clair"),
                     up=(0, 1, 0), bevel=0.008, wob=0))
    p.append(K.plank("CadreBas", (-0.40, -0.03, 0.415), (0.40, -0.03, 0.415), 0.06, 0.04, bois("bois_clair"),
                     up=(0, 1, 0), bevel=0.008, wob=0))
    for sx in (-1, 1):
        p.append(K.plank(f"CadreCote{sx}", (sx * 0.37, -0.03, 0.415), (sx * 0.37, -0.03, 1.245), 0.06, 0.04,
                         bois("bois_clair"), up=(0, 1, 0), bevel=0.008, wob=0))
    # toit : faitage le long de X, deux pans en bardeaux (rangs decales), debord 0,08 de chaque cote
    W = 0.96
    rise = 0.19 * math.sin(th)
    eave = 1.55
    apex = eave + rise
    zc = apex - 0.078 * math.tan(th)
    for yc, rot in ((-0.078, th), (0.078, -th)):
        rows = []
        for k in range(5):
            yk = -0.0855 + k * 0.0342
            rows.append(K.box(f"Bardeau{yc}{k}", (0, yk, 0.012 * k), (W, 0.040, 0.026),
                              bois("bois_gris" if k % 2 == 0 else "bois_sombre"), bevel=0, segs=1))
        p.extend(K.rotated(rows, rot=(rot, 0, 0), pivot=(0, 0, 0), offset=(0, yc, zc)))
        # planches de rive le long des egouts (bas du pan), bois sombre
        p.append(K.box(f"Rive{yc}", (0, 0, 0), (W, 0.02, 0.03), montant("bois_sombre"), bevel=0.004, segs=1))
        p[-1].location = (0, 0, 0)
        p.extend(K.rotated([p.pop()], rot=(rot, 0, 0), pivot=(0, 0, 0),
                           offset=(0, yc + (0.095 if yc > 0 else -0.095) * 0.97, zc - 0.095 * math.tan(th) * 0.97 - 0.01)))
    # rives de pignon (le long de la pente, aux deux extremites en X)
    for sx in (-1, 1):
        for yc, rot in ((-0.078, th), (0.078, -th)):
            p.extend(K.rotated([K.box(f"Pignon{sx}{yc}", (0, 0, 0), (0.025, 0.19, 0.03), montant("bois_sombre"),
                                      bevel=0.004, segs=1)],
                               rot=(rot, 0, 0), pivot=(0, 0, 0), offset=(sx * (W / 2 - 0.0125), yc, zc + 0.005)))
    p.append(K.box("Faitiere", (0, 0, apex), (W, 0.05, 0.04), montant("bois_sombre"), bevel=0.01, segs=1))
    # parchemins cloues (un avec sceau rouge), dans la largeur du fond
    cartes = [(-0.27, 1.06, 0.10), (-0.02, 1.11, -0.07), (0.22, 1.04, 0.08), (-0.14, 0.70, 0.05), (0.16, 0.70, -0.06)]
    for i, (x, z, tilt) in enumerate(cartes):
        p.append(K.box(f"Parchemin{i}", (x, -0.034, z), (0.17, 0.008, 0.22), K.M("parchemin"), bevel=0.004,
                       segs=1, rot=(0, tilt, 0)))
        p.append(K.ellipsoid(f"Clou{i}", (x, -0.05, z + 0.095), (0.012, 0.008, 0.012), K.M("fer"), segs=8, rings=5))
    p.append(K.cylinder("Sceau", (0.03, -0.037, 1.05), (0.03, -0.052, 1.05), 0.024, K.M("tissu_rouge"), segs=12))
    return ground(p)


def cloture():
    """Section de cloture de 1,0 u le long de X (x -0,5 a +0,5), h 0,6, deux poteaux, deux lisses."""
    p = []
    for x in (-0.45, 0.45):
        p.append(K.box(f"Poteau{x}", (x, 0, 0.30), (0.09, 0.09, 0.60), bois("bois_gris"), bevel=0.02, segs=1))
    p.append(K.plank("Lisse1", (-0.5, -0.015, 0.20), (0.5, 0.01, 0.22), 0.10, 0.045, bois("bois_gris"),
                     up=(0, 1, 0), bevel=0.008, wob=0.002, seed=2))
    p.append(K.plank("Lisse2", (-0.5, 0.005, 0.42), (0.5, -0.01, 0.40), 0.10, 0.045, bois("bois"),
                     up=(0, 1, 0), bevel=0.008, wob=0.002, seed=5))
    return ground(p, xy=False)


def barriere():
    """Barriere a claire-voie 1,0 u le long de X, h 0,7 : deux poteaux, cadre, diagonales (portillon ferme)."""
    p = []
    for x in (-0.46, 0.46):
        p.append(K.box(f"Poteau{x}", (x, 0, 0.35), (0.08, 0.08, 0.70), bois("bois_sombre"), bevel=0.02, segs=1))
    p.append(K.plank("CadreHaut", (-0.46, 0, 0.60), (0.46, 0, 0.60), 0.10, 0.05, bois("bois_clair"), up=(0, 1, 0),
                     bevel=0.008, wob=0.002, seed=1))
    p.append(K.plank("CadreBas", (-0.46, 0, 0.14), (0.46, 0, 0.14), 0.09, 0.05, bois("bois_clair"), up=(0, 1, 0),
                     bevel=0.008, wob=0.002, seed=2))
    for i, x in enumerate((-0.23, 0.23)):
        p.append(K.plank(f"Montant{i}", (x, 0, 0.16), (x, 0, 0.58), 0.07, 0.035, bois("bois"), up=(0, 1, 0),
                         bevel=0.006, wob=0.002, seed=3 + i))
    p.append(K.plank("DiagA", (-0.42, -0.01, 0.19), (0.42, -0.01, 0.55), 0.08, 0.03, bois("bois_sombre"),
                     up=(0, 1, 0), bevel=0.006, wob=0.002, seed=7))
    p.append(K.plank("DiagB", (-0.42, 0.0, 0.55), (0.42, 0.0, 0.19), 0.08, 0.03, bois("bois_gris"),
                     up=(0, 1, 0), bevel=0.006, wob=0.002, seed=9))
    return ground(p, xy=False)


def palissade():
    """Section de palissade de 1,0 u le long de X : 4 pieux tailles en pointe, traverse liee par des cordes."""
    p = []
    pieux = [(-0.38, 0.95, 0.05, -0.03, "bois_gris"), (-0.13, 1.10, -0.04, 0.03, "bois_sombre"),
             (0.13, 1.02, 0.03, -0.04, "bois_clair"), (0.38, 0.98, -0.03, 0.02, "bois")]
    for i, (x, h, tx, ty, mat) in enumerate(pieux):
        o = K.loft(f"Pieu{i}", [(0, 0.085, 0.085), (h - 0.14, 0.08, 0.08), (h, 0.012, 0.012)], bois(mat),
                   segs=8, caps=(True, True), subsurf=0)
        p.extend(K.rotated([o], rot=(tx, ty, 0), pivot=(0, 0, 0), offset=(x, 0, 0)))
        p.append(K.torus(f"Corde{i}", (x, 0, 0.30), 0.09, 0.014, K.M("corde"), segs=10, rsegs=4))
        p.append(K.torus(f"Lien{i}", (x, 0.10, 0.55), 0.045, 0.012, K.M("corde"), segs=8, rsegs=3, rot=(0, PI / 2, 0)))
    p.append(K.cylinder("Traverse", (-0.5, 0.10, 0.55), (0.5, 0.10, 0.55), 0.03, bois("bois_clair"), segs=10))
    return ground(p, xy=False)


def poteau():
    """Borne d'amarrage h 0,8, tete arrondie, anneau de fer, corde enroulee."""
    p = []
    p.append(K.cylinder("Fut", (0, 0, 0.0), (0, 0, 0.66), 0.09, montant("bois_sombre"), segs=8, bevel=0.02))
    p.append(K.ellipsoid("Tete", (0, 0, 0.69), (0.095, 0.095, 0.11), bois("bois_clair"), segs=8, rings=6))
    p.append(K.box("Plaque", (0, -0.085, 0.46), (0.07, 0.02, 0.10), K.M("fer"), bevel=0.006, segs=1))
    p.append(K.torus("Anneau", (0, -0.12, 0.46), 0.06, 0.013, K.M("fer"), segs=10, rsegs=4, rot=(PI / 2, 0, 0)))
    for z in (0.12, 0.18):
        p.append(K.torus(f"Corde{z:.2f}", (0, 0, z), 0.112, 0.022, K.M("corde"), segs=10, rsegs=4))
    return ground(p)


def table_base():
    """Table rustique 0,75 x 0,5, h 0,5 : plateau en 3 planches, pieds en X."""
    p = []
    for i, (y, mk) in enumerate(((-0.165, "bois_clair"), (0.0, "bois"), (0.165, "bois_sombre"))):
        p.append(K.plank(f"Plateau{i}", (-0.375, y, 0.475), (0.375, y, 0.475), 0.16, 0.05, bois(mk),
                         up=(0, 0, 1), seed=i + 3, bevel=0.012, wob=0.002))
    for x in (-0.27, 0.27):
        p.append(K.plank(f"PiedA{x}", (x, -0.20, 0.02), (x, 0.20, 0.44), 0.07, 0.05, bois("bois_sombre"),
                         up=(1, 0, 0), bevel=0.01, wob=0))
        p.append(K.plank(f"PiedB{x}", (x, -0.20, 0.44), (x, 0.20, 0.02), 0.07, 0.05, bois("bois_sombre"),
                         up=(1, 0, 0), bevel=0.01, wob=0))
    return p


def table():
    return ground(table_base())


def table_cartes():
    """Table + grande carte depliee (coins roules, chemins en relief), pupitre, boule de cristal sur socle dore."""
    p = table_base()
    p.append(K.box("Carte", (-0.07, 0.0, 0.506), (0.50, 0.34, 0.010), K.M("parchemin"), bevel=0.004, segs=1,
                   rot=(0, 0, 0.03)))
    for i, x in enumerate((-0.32, 0.18)):
        p.append(K.cylinder(f"Rouleau{i}", (x, -0.17, 0.515), (x, 0.17, 0.515), 0.018, K.M("parchemin"), segs=8))
    routes = [[(-0.25, -0.12), (-0.14, -0.02), (-0.02, -0.06), (0.10, 0.06)],
              [(-0.02, -0.06), (-0.06, 0.10)],
              [(-0.22, 0.10), (-0.12, 0.04)]]
    for ri, pts in enumerate(routes):
        for k in range(len(pts) - 1):
            (x0, y0), (x1, y1) = pts[k], pts[k + 1]
            p.append(K.plank(f"Route{ri}{k}", (x0, y0, 0.512), (x1, y1, 0.512), 0.02, 0.008, K.M("terre"),
                             up=(0, 0, 1), bevel=0.003, wob=0, seed=ri * 5 + k))
    # pupitre (incline vers l'avant)
    p.append(K.cylinder("PupitrePied", (0.27, 0.12, 0.5), (0.27, 0.12, 0.62), 0.02, montant("bois_sombre"), segs=8))
    top = K.box("PupitreTable", (0, 0, 0), (0.20, 0.02, 0.20), bois("bois_clair"), bevel=0.008, segs=1)
    p.extend(K.rotated([top], rot=(0.6, 0, 0), pivot=(0, 0, 0), offset=(0.27, 0.12, 0.66)))
    # boule de cristal sur socle dore
    p.append(K.cylinder("SocleOr", (0.26, -0.14, 0.5), (0.26, -0.14, 0.53), 0.05, K.M("or_guilde"), segs=12, bevel=0.01))
    p.append(K.ellipsoid("Boule", (0.26, -0.14, 0.60), (0.065, 0.065, 0.065), K.M("bleu_fleur"), segs=14, rings=10))
    return ground(p)


def _grenouille(x, y, z):
    p = []
    p.append(K.ellipsoid("GrenCorps", (x, y, z + 0.035), (0.05, 0.06, 0.04), K.M("tissu_vert"), segs=8, rings=6))
    p.append(K.ellipsoid("GrenTete", (x, y - 0.035, z + 0.07), (0.045, 0.04, 0.035), K.M("tissu_vert"), segs=8, rings=6))
    for sx in (-1, 1):
        p.append(K.ellipsoid(f"Oeil{sx}", (x + sx * 0.025, y - 0.065, z + 0.095), (0.016, 0.016, 0.016), K.M("blanc"),
                             segs=6, rings=4))
        p.append(K.ellipsoid(f"Pupille{sx}", (x + sx * 0.025, y - 0.078, z + 0.10), (0.007, 0.007, 0.007), K.M("noir"),
                             segs=6, rings=3))
        p.append(K.ellipsoid(f"PatteAr{sx}", (x + sx * 0.055, y + 0.02, z + 0.02), (0.03, 0.04, 0.02), K.M("tissu_vert"),
                             segs=6, rings=4))
    return p


def _fiole(x, y, z, liquide):
    p = []
    p.append(K.ellipsoid("FioleCorps", (x, y, z + 0.05), (0.05, 0.05, 0.05), K.M(liquide), segs=8, rings=6))
    p.append(K.cylinder("FioleCol", (x, y, z + 0.09), (x, y, z + 0.16), 0.014, K.M("blanc"), segs=8))
    p.append(K.cylinder("FioleBouchon", (x, y, z + 0.16), (x, y, z + 0.20), 0.018, bois("bois_clair"), segs=8))
    return p


def table_essais():
    """Table de laboratoire : grimoire ouvert (couverture mauve), trois fioles, grenouille assise."""
    p = table_base()
    p.append(K.box("GrimoireCuir", (-0.10, 0.0, 0.508), (0.36, 0.26, 0.016), K.M("mauve"), bevel=0.006, segs=1))
    p.append(K.box("PageG", (-0.19, 0.0, 0.525), (0.17, 0.23, 0.010), K.M("parchemin"), bevel=0.003, segs=1,
                   rot=(0, -0.08, 0)))
    p.append(K.box("PageD", (-0.01, 0.0, 0.525), (0.17, 0.23, 0.010), K.M("parchemin"), bevel=0.003, segs=1,
                   rot=(0, 0.08, 0)))
    p.extend(_fiole(0.24, -0.12, 0.5, "feuillage"))
    p.extend(_fiole(0.30, 0.04, 0.5, "mauve"))
    p.extend(_fiole(0.20, 0.13, 0.5, "bleu_fleur"))
    p.extend(_grenouille(-0.29, -0.13, 0.5))
    return ground(p)


# ------------------------------------------------------------------------------------------ famille

ITEMS = {
    "banc": banc,
    "lanterne_poteau": lanterne_poteau,
    "lanterne_murale": lanterne_murale,
    "panneau_directionnel": panneau_directionnel,
    "tableau_contrats": tableau_contrats,
    "cloture": cloture,
    "barriere": barriere,
    "palissade": palissade,
    "poteau": poteau,
    "table": table,
    "table_cartes": table_cartes,
    "table_essais": table_essais,
}

K.run_kit("KIT_Mobilier", ITEMS, ROOT, tex_res=1024)
