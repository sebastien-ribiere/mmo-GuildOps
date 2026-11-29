"""BLD_Village — bâtiments emblématiques du village (DA V2), composés avec les modules du lot C.

  ~/opt/blender-4.5.17-linux-x64/blender --background --factory-startup --python docs/assets/BLD_Village/build/build.py

Une famille, un atlas : hall de la guilde, atelier de maintenance, forge à automates, trois maisons.
Modules architecturaux : docs/assets/KIT_Archi/archi.py (murs, colombages, pignons, portes, fenêtres,
toits, cheminées, enseignes, auvents, marches). Pièces propres à un bâtiment (blason, rouages de la
forge, tourelle du hall) : géométrie du kit (docs/assets/_kit/kit.py).

Repère de chaque bâtiment : origine au sol au centre de l'emprise, façade principale vers -Y (= +Z dans
le jeu, vers la caméra et la carte). Le jeu pose le hall et les maisons hors carte (nord, ouest),
l'atelier sur son emprise solide 3×3 (porte en face de la case 13,4), la forge sur sa case (16,4).
"""
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "..", "KIT_Archi"))
sys.path.insert(0, os.path.join(ROOT, "..", "_kit"))
import archi as A  # noqa: E402
import kit as K  # noqa: E402

PI = math.pi
FACES = {"avant": 0.0, "droite": PI / 2, "arriere": PI, "gauche": -PI / 2}
# Faces jamais vues par la caméra du jeu (fixe, depuis le sud-est) : murs et pignons réduits à une
# dalle peinte. Valeur par défaut pour un bâtiment posé façade vers le sud ; maison_c (tournée d'un
# quart de tour vers l'est) cache son arrière et sa droite.
HIDDEN = {"arriere", "gauche"}
SLAB = {"pierre": "pierre", "socle": "pierre_sombre", "colombage": "enduit"}


def rot2(theta, u, v):
    c, s = math.cos(theta), math.sin(theta)
    return (u * c - v * s, u * s + v * c)


def place(parts, theta=0.0, off=(0, 0, 0)):
    return K.rotated(parts, rot=(0, 0, theta), offset=off)


def etage(p, w, d, z, h, kind, t=0.18, faces=FACES, seed=0, hidden=None, **kw):
    """Quatre murs d'un niveau (avant/arrière pleine largeur, côtés entre les deux)."""
    hidden = HIDDEN if hidden is None else hidden
    out = []
    for i, (face, th) in enumerate(faces.items()):
        along = w if face in ("avant", "arriere") else d - 2 * t + 0.02
        he = d / 2 if face in ("avant", "arriere") else w / 2
        if face in hidden:
            mat = kw.get("mat") if kind == "pierre" and kw.get("mat") else kw.get("enduit") if kind == "colombage" and kw.get("enduit") else SLAB[kind]
            parts = [K.box(f"{p}_{face}_dalle", (0, 0, h / 2), (along, t, h), K.M(mat), bevel=0.02, segs=1)]
        elif kind == "pierre":
            parts = A.mur_pierre(f"{p}_{face}", along, h, t=t, seed=seed + i, **kw)
        elif kind == "socle":
            parts = A.soubassement(f"{p}_{face}", along, h, t=t, seed=seed + i, **kw)
        else:
            motif = kw.get("motif", "croix") if face in ("avant", "droite") else "simple"
            parts = A.mur_colombage(f"{p}_{face}", along, h, t=t, enduit=kw.get("enduit", "enduit"),
                                    bois=kw.get("bois", "colombage"), motif=motif, seed=seed + i)
        x, y = rot2(th, 0, -he + t / 2)
        out += place(parts, th, (x, y, z))
    return out


def sur_face(parts, face, w, d, u, z, saillie=0.035):
    """Pose un module (dos à y = 0) contre la face extérieure `face` d'un volume w × d."""
    th = FACES[face]
    he = d / 2 if face in ("avant", "arriere") else w / 2
    x, y = rot2(th, u, -he - saillie)
    return place(parts, th, (x, y, z))


def _pig_dalle(p, w, h, t, enduit):
    """Pignon caché : prisme triangulaire plein (base w à z = 0, sommet h), une seule pièce."""
    import bmesh
    bm = bmesh.new()
    pts = [(-w / 2, 0.0), (w / 2, 0.0), (0.0, h)]
    front = [bm.verts.new((x, -t / 2, z)) for x, z in pts]
    back = [bm.verts.new((x, t / 2, z)) for x, z in pts]
    bm.faces.new(front[::-1])
    bm.faces.new(back)
    for i in range(3):
        j = (i + 1) % 3
        bm.faces.new((front[i], front[j], back[j], back[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return [K.F.from_bmesh(p, bm, K.M(enduit), smooth=False)]


def pignons(p, w, d, z, h, t=0.18, kind="colombage", enduit="enduit", axe="x", hidden=None):
    """Pignons triangulaires aux deux bouts du faîtage (axe x : pignons à gauche et à droite)."""
    hidden = HIDDEN if hidden is None else hidden
    out = []
    if axe == "x":
        for face in ("droite", "gauche"):
            parts = A.pignon(f"{p}_{face}", d, h, t=t, enduit=enduit) if face not in hidden else _pig_dalle(f"{p}_{face}", d, h, t, enduit)
            th = FACES[face]
            x, y = rot2(th, 0, -w / 2 + t / 2)
            out += place(parts, th, (x, y, z))
    else:
        for face in ("avant", "arriere"):
            parts = A.pignon(f"{p}_{face}", w, h, t=t, enduit=enduit) if face not in hidden else _pig_dalle(f"{p}_{face}", w, h, t, enduit)
            th = FACES[face]
            x, y = rot2(th, 0, -d / 2 + t / 2)
            out += place(parts, th, (x, y, z))
    return out


def toit(p, w, d, z, h, mat, debord=0.18, axe="x", seed=0):
    if axe == "x":
        return place(A.toit(p, w, d, h, mat=mat, debord=debord, seed=seed), 0, (0, 0, z))
    return place(A.toit(p, d, w, h, mat=mat, debord=debord, seed=seed), PI / 2, (0, 0, z))


def ceinture(p, w, d, z, s=0.1, mat="colombage"):
    out = []
    for face, th in FACES.items():
        along = (w if face in ("avant", "arriere") else d) + 0.1
        he = (d if face in ("avant", "arriere") else w) / 2 + 0.02
        x0, y0 = rot2(th, -along / 2, -he)
        x1, y1 = rot2(th, along / 2, -he)
        out.append(K.box(f"{p}_{face}", ((x0 + x1) / 2, (y0 + y1) / 2, z), (abs(x1 - x0) + s * abs(math.sin(th)), abs(y1 - y0) + s * abs(math.cos(th)), s),
                         K.M(mat, "x" if face in ("avant", "arriere") else "y"), bevel=0.015, segs=1))
    return out


# ------------------------------------------------------------------------------------------ blason

def blason(p, center, size=0.5, rot=0.0):
    """Écu de la guilde : champ or, bordure rouge, bande bleu sarcelle, roue dentée en relief. Face -Y."""
    cx, cy, cz = center
    s = size
    parts = []
    # écu : loft plat (profil en écu), épaisseur 0,05
    def shield(name, scale, y, mat, th):
        pts, radii = [], []
        prof = [(0.0, 0.02), (0.15, 0.32), (0.4, 0.46), (0.7, 0.5), (1.0, 0.5)]
        for z, r in prof:
            pts.append((0, y, cz - s * 0.55 + z * s * 1.05 * scale + s * 0.55 * (1 - scale) * 0.5))
            radii.append((r * s * scale, th))
        return K.sweep(name, pts, radii, K.M(mat), segs=12, subsurf=0)
    parts.append(shield(f"{p}_bord", 1.0, cy, "tissu_rouge", 0.03))
    parts.append(shield(f"{p}_champ", 0.86, cy - 0.025, "or_guilde", 0.03))
    band = K.box(f"{p}_bande", (cx, cy - 0.05, cz + s * 0.05), (s * 0.95, 0.025, s * 0.16), K.M("sarcelle"), bevel=0.008, segs=1,
                 rot=(0, -0.65, 0))
    parts.append(band)
    # roue dentée au centre (moyeu + dents)
    parts.append(K.cylinder(f"{p}_roue", (cx, cy - 0.06, cz + s * 0.05), (cx, cy - 0.085, cz + s * 0.05), s * 0.17, K.M("laiton"), segs=14))
    for k in range(8):
        a = k * PI / 4
        parts.append(K.box(f"{p}_dent{k}", (cx + math.cos(a) * s * 0.2, cy - 0.072, cz + s * 0.05 + math.sin(a) * s * 0.2),
                           (s * 0.07, 0.025, s * 0.07), K.M("laiton"), rot=(0, -a, 0)))
    parts.append(K.cylinder(f"{p}_moyeu", (cx, cy - 0.08, cz + s * 0.05), (cx, cy - 0.1, cz + s * 0.05), s * 0.06, K.M("fer"), segs=10))
    # recentrer sur cx (les écus sont construits en x = 0)
    for o in parts[:2]:
        K.rotated([o], offset=(cx, 0, 0))
    if rot:
        K.rotated(parts, rot=(0, 0, rot), pivot=(cx, cy, cz))
    return parts


def banniere(p, x, y, z, h=0.9, w=0.36, mat="tissu_rouge"):
    """Bannière pendue à une hampe horizontale fixée au mur (face -Y)."""
    parts = [K.cylinder(f"{p}_hampe", (x - w / 2 - 0.05, y - 0.05, z), (x + w / 2 + 0.05, y - 0.05, z), 0.022, K.M("bois_sombre"), segs=8)]
    for sx in (-1, 1):
        parts.append(K.ellipsoid(f"{p}_pom{sx}", (x + sx * (w / 2 + 0.07), y - 0.05, z), (0.035, 0.035, 0.035), K.M("laiton"), segs=8, rings=5))
    # tissu : planche fine ondulée terminée en pointe (queue d'aronde), bordure or
    cloth = K.box(f"{p}_tissu", (x, y - 0.07, z - h / 2 - 0.02), (w, 0.02, h), K.M(mat), segs=1)
    K.deform(cloth, lambda v: v + K.F.Vector((0, 0.015 * math.sin(v.x * 18), 0)) if hasattr(K.F, "Vector") else v)
    parts.append(cloth)
    for sx in (-1, 1):
        parts.append(K.box(f"{p}_bord{sx}", (x + sx * (w / 2 - 0.015), y - 0.085, z - h / 2 - 0.02), (0.03, 0.012, h), K.M("or_guilde"), segs=1))
    tip = K.loft(f"{p}_pointe", [(0, w / 2, 0.012), (0.18, 0.02, 0.012)], K.M(mat), segs=4, subsurf=0)
    K.rotated([tip], rot=(PI, 0, 0), offset=(x, y - 0.07, z - h - 0.02))
    parts.append(tip)
    return parts


# ------------------------------------------------------------------------------------------ hall

def hall():
    """Hall de la guilde : grand corps de pierre et colombage, avant-corps à pignon sur rue avec
    porte monumentale, blason, bannières, tourelle-lanterne au faîtage. Emprise 4,4 × 2,4."""
    W, D, t = 4.4, 2.3, 0.2
    parts = []
    parts += etage("H_rdc", W, D, 0.0, 1.25, "pierre", t=t, seed=1, mat="pierre")
    parts += ceinture("H_cein", W, D, 1.3, s=0.11)
    W2, D2 = W + 0.12, D + 0.12   # encorbellement
    parts += etage("H_et", W2, D2, 1.35, 0.95, "colombage", t=0.16, seed=10, motif="croix", enduit="enduit_ocre")
    z_roof = 2.3
    parts += pignons("H_pig", W2, D2, z_roof, 1.25, t=0.16, enduit="enduit_ocre")
    parts += toit("H_toit", W2, D2, z_roof, 1.3, "tuile", debord=0.22, seed=3)
    # avant-corps central (porche) : pierre, pignon sur rue, toit perpendiculaire
    PW, PD = 1.7, 0.75
    py = -D / 2 - PD / 2 + 0.1
    porch = etage("H_por", PW, PD, 0.0, 1.55, "pierre", t=0.18, seed=20, mat="pierre_chaude",
                  faces={"avant": 0.0, "droite": PI / 2, "gauche": -PI / 2})
    parts += place(porch, 0, (0, py, 0))
    gab = A.pignon("H_por_pig", PW + 0.1, 1.05, t=0.18, enduit="enduit_ocre")
    parts += place(gab, 0, (0, py - PD / 2 + 0.09, 1.55))
    proof = A.toit("H_por_toit", PD + 0.4, PW + 0.1, 1.05, mat="tuile", debord=0.16, seed=4)
    parts += place(proof, PI / 2, (0, py + 0.2, 1.55))
    # porte monumentale en arc + marches larges
    door = A.porte("H_porte", w=0.9, h=1.3, style="arc", couleur="bois_rouge")
    parts += place(door, 0, (0, py - PD / 2 - 0.03, 0.18))
    parts += place(A.marches("H_marches", 1.3, 2, hm=0.09, prof=0.16, mat="pierre_sombre"), 0, (0, py - PD / 2 - 0.02, 0))
    # blason dans le pignon de l'avant-corps
    parts += blason("H_blason", (0, py - PD / 2 - 0.02, 2.05), size=0.52)
    # fenêtres : rez (4 à losanges), étage (6 croisillons à volets) sur l'avant ; côtés droit/gauche
    for u in (-1.65, -1.15, 1.15, 1.65):
        parts += sur_face(A.fenetre(f"H_fr{u}", w=0.36, h=0.52, style="losanges"), "avant", W, D, u, 0.45)
    for u in (-1.75, -1.05, 1.05, 1.75):
        parts += sur_face(A.fenetre(f"H_fe{u}", w=0.36, h=0.48, style="croisillon", volets="bois_bleu"), "avant", W2, D2, u, 1.6, saillie=0.05)
    for u in (-0.6, 0.6):
        parts += sur_face(A.fenetre(f"H_fd{u}", w=0.36, h=0.48, volets="bois_bleu"), "droite", W2, D2, u, 1.6, saillie=0.05)
        parts += sur_face(A.fenetre(f"H_fdr{u}", w=0.34, h=0.5, style="losanges"), "droite", W, D, u, 0.45)
    # bannières de part et d'autre du porche (sous l'encorbellement)
    parts += banniere("H_ban_g", -1.4 + 0.0, -D / 2 - 0.02, 1.22, h=0.72, w=0.34)
    parts += banniere("H_ban_d", 1.4, -D / 2 - 0.02, 1.22, h=0.72, w=0.34)
    # tourelle-lanterne au faîtage (silhouette) et cheminées
    tz = z_roof + 1.3 - 0.25
    parts.append(K.box("H_tour", (0.0, 0.0, tz + 0.3), (0.42, 0.42, 0.6), K.M("enduit_ocre"), bevel=0.02, segs=1))
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(K.box(f"H_tour_pot{sx}{sy}", (sx * 0.2, sy * 0.2, tz + 0.3), (0.06, 0.06, 0.62), K.M("colombage"), bevel=0.01, segs=1))
    parts.append(K.box("H_tour_baie", (0.0, -0.215, tz + 0.36), (0.22, 0.02, 0.3), K.M("noir"), segs=1))
    parts.append(K.loft("H_fleche", [(tz + 0.6, 0.32, 0.32), (tz + 1.25, 0.02, 0.02)], K.M("ardoise"), segs=4, subsurf=0))
    K.rotated(parts[-1:], rot=(0, 0, PI / 4))
    parts.append(K.cylinder("H_epi", (0, 0, tz + 1.2), (0, 0, tz + 1.45), 0.02, K.M("laiton"), segs=6))
    parts.append(K.ellipsoid("H_epi_boule", (0, 0, tz + 1.45), (0.05, 0.05, 0.05), K.M("or_guilde"), segs=8, rings=6))
    for x in (-1.7, 1.6):
        parts += place(A.cheminee(f"H_chem{x}", h=1.55, mat="pierre"), 0, (x, 0.45, z_roof))
    return parts


# ------------------------------------------------------------------------------------------ atelier

def atelier():
    """Atelier de maintenance : pierre sombre et colombage, toit d'ardoise, grande cheminée, porte
    double à pentures, roue dentée en enseigne, auvent de bardeaux sur l'établi (côté droit)."""
    W, D, t = 2.5, 2.1, 0.18
    parts = []
    parts += etage("A_rdc", W, D, 0.0, 1.05, "pierre", t=t, seed=31, mat="pierre_sombre")
    parts += ceinture("A_cein", W, D, 1.1, s=0.1)
    parts += etage("A_et", W, D, 1.15, 0.6, "colombage", t=0.16, seed=40, motif="diagonale", enduit="enduit")
    z_roof = 1.75
    parts += pignons("A_pig", W, D, z_roof, 0.95, t=0.16)
    parts += toit("A_toit", W, D, z_roof, 1.0, "ardoise", debord=0.2, seed=5)
    # porte double (deux vantaux) + linteau
    for sx in (-1, 1):
        parts += sur_face(A.porte(f"A_porte{sx}", w=0.44, h=0.98, couleur="bois_vert"), "avant", W, D, sx * 0.23, 0.02)
    parts.append(K.box("A_linteau", (0, -D / 2 - 0.05, 1.05), (1.15, 0.1, 0.12), K.M("colombage", "x"), bevel=0.015, segs=1))
    for u in (-0.9, 0.9):
        parts += sur_face(A.fenetre(f"A_f{u}", w=0.36, h=0.42), "avant", W, D, u, 0.45)
    parts += sur_face(A.fenetre("A_fe", w=0.4, h=0.36, volets="bois_rouge"), "avant", W, D, 0.0, 1.25, saillie=0.05)
    parts += sur_face(A.fenetre("A_fd", w=0.36, h=0.42), "droite", W, D, -0.45, 0.45)
    # enseigne : grande roue dentée sur potence, au-dessus de la porte (lisible depuis la grand-rue)
    parts += sur_face(A.enseigne("A_enseigne", forme="ronde", couleur="laiton", motif="roue"), "avant", W, D, 0.95, 1.55, saillie=0.06)
    gx, gy, gz = 0.0, -D / 2 - 0.16, 1.45
    parts.append(K.cylinder("A_roue", (gx, gy, gz), (gx, gy - 0.07, gz), 0.26, K.M("laiton"), segs=20))
    for k in range(10):
        a = k * PI / 5
        parts.append(K.box(f"A_dent{k}", (gx + math.cos(a) * 0.3, gy - 0.035, gz + math.sin(a) * 0.3), (0.1, 0.07, 0.1), K.M("laiton"),
                           bevel=0.01, segs=1, rot=(0, -a, 0)))
    parts.append(K.cylinder("A_moyeu", (gx, gy + 0.02, gz), (gx, gy - 0.1, gz), 0.08, K.M("fer"), segs=10))
    parts.append(K.box("A_support", (gx, gy + 0.06, gz), (0.06, 0.12, 0.06), K.M("fer"), segs=1))
    # auvent de bardeaux sur le côté droit + établi dessous
    # (reste dans l'emprise 3×3 : côté droit à x = W/2 = 1,25, limite de l'emprise à 1,5)
    parts += sur_face(A.auvent("A_auvent", 1.4, d=0.24, style="bardeaux"), "droite", W, D, 0.15, 1.05)
    parts.append(K.box("A_etabli", (W / 2 + 0.13, 0.15, 0.42), (0.2, 1.0, 0.07), K.M("bois", "y"), bevel=0.012, segs=1))
    for sy in (-1, 1):
        parts.append(K.box(f"A_etabli_pied{sy}", (W / 2 + 0.13, 0.15 + sy * 0.42, 0.2), (0.06, 0.06, 0.4), K.M("bois_sombre"), segs=1))
    parts.append(K.box("A_etau", (W / 2 + 0.13, -0.2, 0.5), (0.09, 0.14, 0.09), K.M("fer"), bevel=0.01, segs=1))
    # grande cheminée de forge (arrière gauche)
    parts += place(A.cheminee("A_chem", h=1.95, mat="brique"), 0, (-0.75, 0.55, 1.1))
    return parts


# ------------------------------------------------------------------------------------------ forge à automates

def forge():
    """Forge à automates de Jean-Michel (une case) : foyer de briques rougeoyant, hotte et conduit,
    soufflet, grande roue dentée et rouages, cadran de mesure, petit automate en cours de montage."""
    parts = []
    # foyer en briques
    parts.append(K.box("F_foyer", (0, 0.05, 0.3), (0.72, 0.6, 0.6), K.M("brique"), bevel=0.03, segs=1))
    parts.append(K.box("F_rebord", (0, 0.05, 0.62), (0.8, 0.68, 0.06), K.M("pierre_sombre"), bevel=0.015, segs=1))
    parts.append(K.box("F_braise", (0, 0.02, 0.655), (0.48, 0.36, 0.03), K.M("braise"), segs=1))
    for i in range(7):
        parts.append(K.rock(f"F_charbon{i}", (-0.18 + 0.06 * i, 0.02 + 0.08 * math.sin(i * 2.1), 0.67), (0.04, 0.035, 0.025), K.M("noir"),
                            seed=i, segs=6, rings=4, cuts=1))
    parts.append(K.box("F_bouche", (0, -0.255, 0.28), (0.3, 0.02, 0.22), K.M("braise"), segs=1))
    # hotte et conduit (cuivre)
    parts.append(K.loft("F_hotte", [(0.95, 0.36, 0.3, 0, 0.08), (1.2, 0.1, 0.1, 0, 0.12)], K.M("cuivre"), segs=4, subsurf=0))
    K.rotated(parts[-1:], rot=(0, 0, PI / 4), pivot=(0, 0.1, 0))
    parts.append(K.cylinder("F_conduit", (0, 0.12, 1.15), (0, 0.12, 1.75), 0.08, K.M("cuivre"), segs=10))
    parts.append(K.torus("F_collier", (0, 0.12, 1.45), 0.085, 0.015, K.M("fer"), segs=12, rsegs=4))
    parts.append(K.loft("F_chapeau", [(1.75, 0.13, 0.13, 0, 0.12), (1.85, 0.02, 0.02, 0, 0.12)], K.M("fer"), segs=8, subsurf=0))
    for sx in (-1, 1):
        parts.append(K.cylinder(f"F_tige{sx}", (sx * 0.3, 0.3, 0.62), (sx * 0.15, 0.2, 1.0), 0.02, K.M("fer"), segs=6))
    # soufflet (côté gauche)
    parts.append(K.loft("F_soufflet", [(0.0, 0.02, 0.1), (0.25, 0.14, 0.12), (0.45, 0.02, 0.1)], K.M("cuir"), segs=8, subsurf=0))
    K.rotated(parts[-1:], rot=(0, PI / 2, 0), offset=(-0.42, 0.05, 0.42))
    parts.append(K.box("F_souff_bras", (-0.62, 0.05, 0.5), (0.05, 0.05, 0.3), K.M("bois_sombre"), segs=1))
    # grande roue dentée verticale (côté droit) et petit pignon engrené
    def roue(name, c, r, n, ep, mat):
        out = [K.cylinder(f"{name}_disque", (c[0] - ep / 2, c[1], c[2]), (c[0] + ep / 2, c[1], c[2]), r, K.M(mat), segs=18)]
        for k in range(n):
            a = 2 * PI * k / n
            out.append(K.box(f"{name}_d{k}", (c[0], c[1] + math.cos(a) * (r + 0.03), c[2] + math.sin(a) * (r + 0.03)), (ep, 0.06, 0.06), K.M(mat),
                             bevel=0.008, segs=1, rot=(a, 0, 0)))
        out.append(K.cylinder(f"{name}_axe", (c[0] - ep, c[1], c[2]), (c[0] + ep, c[1], c[2]), r * 0.22, K.M("fer"), segs=8))
        return out
    parts += roue("F_grande", (0.43, 0.1, 0.62), 0.27, 12, 0.06, "laiton")
    parts += roue("F_petite", (0.43, -0.25, 0.92), 0.11, 8, 0.05, "cuivre")
    parts.append(K.box("F_support", (0.43, 0.1, 0.3), (0.05, 0.08, 0.6), K.M("fer"), bevel=0.01, segs=1))
    # cadran de mesure (manomètre) sur le foyer
    parts.append(K.cylinder("F_cadran", (0.18, -0.26, 0.45), (0.18, -0.3, 0.45), 0.08, K.M("laiton"), segs=12))
    parts.append(K.cylinder("F_cadran_face", (0.18, -0.3, 0.45), (0.18, -0.305, 0.45), 0.065, K.M("parchemin"), segs=12))
    parts.append(K.box("F_aiguille", (0.2, -0.31, 0.47), (0.05, 0.006, 0.01), K.M("rouge_vif"), segs=1, rot=(0, -0.7, 0)))
    # petit automate en cours de montage, posé sur le rebord
    parts.append(K.ellipsoid("F_auto_corps", (-0.22, -0.18, 0.76), (0.07, 0.06, 0.09), K.M("cuivre"), segs=10, rings=7))
    parts.append(K.ellipsoid("F_auto_tete", (-0.22, -0.18, 0.88), (0.05, 0.05, 0.045), K.M("laiton"), segs=10, rings=6))
    parts.append(K.box("F_auto_oeil", (-0.22, -0.23, 0.89), (0.05, 0.01, 0.015), K.M("bleu_fleur"), segs=1))
    parts.append(K.torus("F_auto_cle", (-0.13, -0.18, 0.78), 0.025, 0.007, K.M("fer"), segs=8, rsegs=4, rot=(0, PI / 2, 0)))
    return parts


# ------------------------------------------------------------------------------------------ maisons

def maison_a():
    """Maison du boulanger : rez de pierre, étage en encorbellement à colombage ocre, toit de tuiles
    à pignons latéraux, volets verts, enseigne au pain, jardinière fleurie. Silhouette large et basse."""
    W, D = 2.3, 1.6
    parts = []
    parts += etage("MA_rdc", W, D, 0.0, 0.95, "pierre", t=0.18, seed=51, mat="pierre_chaude")
    parts += ceinture("MA_cein", W, D, 1.0, s=0.09)
    W2, D2 = W + 0.12, D + 0.12
    parts += etage("MA_et", W2, D2, 1.04, 0.8, "colombage", t=0.16, seed=55, motif="croix", enduit="enduit_ocre")
    parts += pignons("MA_pig", W2, D2, 1.84, 0.85, t=0.16, enduit="enduit_ocre")
    parts += toit("MA_toit", W2, D2, 1.84, 0.9, "tuile", debord=0.18, seed=7)
    parts += sur_face(A.porte("MA_porte", w=0.58, h=0.9, couleur="bois_rouge"), "avant", W, D, -0.45, 0.06)
    parts += sur_face(A.marches("MA_marches", 0.7, 1, hm=0.07, prof=0.18), "avant", W, D, -0.45, 0.0, saillie=0.0)
    parts += sur_face(A.fenetre("MA_f1", w=0.5, h=0.42, style="losanges", volets="bois_vert"), "avant", W, D, 0.55, 0.38)
    for u in (-0.6, 0.55):
        parts += sur_face(A.fenetre(f"MA_fe{u}", w=0.38, h=0.4, volets="bois_vert"), "avant", W2, D2, u, 1.25, saillie=0.05)
    parts += sur_face(A.fenetre("MA_fd", w=0.36, h=0.4, volets="bois_vert"), "droite", W2, D2, 0.0, 1.25, saillie=0.05)
    parts += sur_face(A.enseigne("MA_enseigne", "planche", "bois_clair", "pain"), "avant", W, D, -1.0, 0.95, saillie=0.04)
    # jardinière sous la fenêtre du rez
    parts.append(K.box("MA_jard", (0.55, -D / 2 - 0.1, 0.33), (0.56, 0.12, 0.1), K.M("bois_sombre", "x"), bevel=0.012, segs=1))
    for i in range(6):
        parts.append(K.blob(f"MA_fl{i}", (0.33 + i * 0.09, -D / 2 - 0.1, 0.42), (0.05, 0.05, 0.04),
                            K.M(["rouge_vif", "jaune", "feuillage_clair"][i % 3]), seed=i, segs=6, rings=4, subsurf=0))
    parts += place(A.cheminee("MA_chem", h=1.3, mat="pierre"), 0, (0.75, 0.35, 1.84))
    return parts


def maison_b():
    """Maison haute et étroite : pignon sur rue, toit d'ardoise pentu, colombage en écharpes, volets
    bleus, auvent de toile bleue sur l'échoppe du rez. Silhouette verticale."""
    W, D = 1.6, 1.9
    parts = []
    parts += etage("MB_soc", W, D, 0.0, 0.28, "socle", t=0.2, seed=61)
    parts += etage("MB_rdc", W, D, 0.28, 0.9, "colombage", t=0.16, seed=62, motif="diagonale", enduit="enduit")
    parts += ceinture("MB_c1", W, D, 1.2, s=0.08)
    W2, D2 = W + 0.1, D + 0.1
    parts += etage("MB_et", W2, D2, 1.24, 0.85, "colombage", t=0.16, seed=64, motif="croix", enduit="enduit_rose")
    parts += pignons("MB_pig", W2, D2, 2.09, 1.15, t=0.16, enduit="enduit_rose", axe="y")
    parts += toit("MB_toit", W2, D2, 2.09, 1.2, "ardoise", debord=0.16, axe="y", seed=9)
    parts += sur_face(A.porte("MB_porte", w=0.56, h=0.86, couleur="bois_bleu"), "avant", W, D, 0.38, 0.28)
    parts += sur_face(A.marches("MB_marches", 0.62, 2, hm=0.13, prof=0.14), "avant", W, D, 0.38, 0.0, saillie=0.0)
    parts += sur_face(A.fenetre("MB_vitrine", w=0.55, h=0.5, style="losanges"), "avant", W, D, -0.35, 0.55)
    parts += sur_face(A.auvent("MB_auvent", 0.8, d=0.42, style="toile", couleurs=("tissu_bleu", "tissu_creme")), "avant", W, D, -0.35, 1.15)
    for u in (-0.38, 0.38):
        parts += sur_face(A.fenetre(f"MB_fe{u}", w=0.34, h=0.42, volets="bois_bleu"), "avant", W2, D2, u, 1.45, saillie=0.05)
    parts += sur_face(A.fenetre("MB_comble", w=0.3, h=0.32), "avant", W2, D2, 0.0, 2.35, saillie=0.05)
    for u in (-0.45, 0.45):
        parts += sur_face(A.fenetre(f"MB_fd{u}", w=0.32, h=0.4, volets="bois_bleu"), "droite", W2, D2, u, 1.45, saillie=0.05)
    parts += place(A.cheminee("MB_chem", h=1.1, mat="pierre"), 0, (-0.45, 0.6, 2.4))
    return parts


def maison_c():
    """Chaumière : murs de pierre chaude bas, gros toit de chaume arrondi qui descend bas, porte en
    arc, fenêtres à volets rouges, cheminée de briques, banc et tonneau de pluie. Silhouette trapue."""
    W, D = 2.2, 1.55
    parts = []
    hid = {"arriere", "droite"}   # tournée d'un quart de tour : façade vers l'est, côté gauche vers le sud
    parts += etage("MC_mur", W, D, 0.0, 0.95, "pierre", t=0.2, seed=71, mat="pierre_chaude", hidden=hid)
    parts += pignons("MC_pig", W, D, 0.95, 0.95, t=0.18, enduit="enduit", hidden=hid)
    parts += toit("MC_toit", W, D, 0.88, 1.05, "chaume", debord=0.26, seed=11)
    parts += sur_face(A.porte("MC_porte", w=0.6, h=0.88, style="arc", couleur="bois_vert"), "avant", W, D, 0.25, 0.0)
    parts += sur_face(A.fenetre("MC_f1", w=0.42, h=0.38, volets="bois_rouge"), "avant", W, D, -0.6, 0.38)
    parts += sur_face(A.fenetre("MC_fg", w=0.38, h=0.36, volets="bois_rouge"), "gauche", W, D, 0.0, 0.38)
    parts += place(A.cheminee("MC_chem", h=1.35, mat="pierre"), 0, (-0.85, 0.2, 0.9))
    # tonneau de pluie et banc contre la façade
    parts.append(K.cylinder("MC_tonneau", (0.85, -D / 2 - 0.2, 0.0), (0.85, -D / 2 - 0.2, 0.42), 0.16, K.M("bois", "z"), segs=12))
    parts.append(K.torus("MC_cercle", (0.85, -D / 2 - 0.2, 0.3), 0.165, 0.012, K.M("fer"), segs=12, rsegs=4))
    parts.append(K.cylinder("MC_eau", (0.85, -D / 2 - 0.2, 0.4), (0.85, -D / 2 - 0.2, 0.41), 0.14, K.M("eau"), segs=12))
    parts.append(K.plank("MC_banc", (-0.95, -D / 2 - 0.16, 0.3), (-0.3, -D / 2 - 0.16, 0.3), 0.2, 0.05, K.M("bois_clair", "x"), seed=3))
    for x in (-0.85, -0.4):
        parts.append(K.box(f"MC_pied{x}", (x, -D / 2 - 0.16, 0.14), (0.05, 0.16, 0.28), K.M("bois_sombre"), segs=1))
    return parts


ITEMS = {"hall": hall, "atelier": atelier, "forge": forge, "maison_a": maison_a, "maison_b": maison_b, "maison_c": maison_c}
if True:   # exécuté par Blender (--python)
    only = os.environ.get("BLD_ONLY")
    items = {k: v for k, v in ITEMS.items() if not only or k in only.split(",")}
    K.run_kit("BLD_Village", items, ROOT, tex_res=int(os.environ.get("BLD_TEX", "2048")), occl_dist=0.14,
              meta={"role": "bâtiments emblématiques : hall, atelier de maintenance, forge à automates, trois maisons (Sonnet)",
                    "modules": "../KIT_Archi/archi.py (lot C, Haiku)"})
