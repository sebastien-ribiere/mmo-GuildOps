"""Kit architectural GuildOps, lot C : modules paramétriques (bpy).

Chaque fonction publique construit ses pièces dans un repère local (façade le long de X, face
extérieure vers -Y, base à z = 0) et renvoie la liste de ses pièces (objets Blender). L'appelant
les place avec K.rotated(parts, rot=(0, 0, a), offset=(x, y, z)). Matériaux uniquement via K.M.

    import archi as A
    parts = A.mur_pierre("mur_nord", 2.0, 1.5, seed=3)
"""
import functools
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "_kit"))

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Matrix, Vector, noise  # noqa: E402

import kit as K  # noqa: E402

F = K.F
PI = math.pi


# ------------------------------------------------------------------------------------------ outillage

def _beam(name, p0, p1, width, thick, mat=None, bevel=0.012, up=(0, 0, 1), seed=0, wob=0.0):
    """Planche/poutre de p0 à p1 sans découpe intermédiaire (une seule boîte biseautée, légère torsion)."""
    p0, p1 = Vector(p0), Vector(p1)
    L = (p1 - p0).length
    c = (p0 + p1) / 2
    o = F.box(name, (0, 0, 0), (L, width, thick), mat, bevel=bevel, segs=1)
    if bevel:
        o.modifiers["Bevel"].limit_method = "ANGLE"
    if wob:
        K.wobble(o, wob, 4.0, seed)
    x = (p1 - p0).normalized()
    y = Vector(up).cross(x)
    if y.length < 1e-6:
        y = Vector((0, 1, 0)).cross(x)
    y.normalize()
    z = x.cross(y)
    o.data.transform(Matrix.Translation(c) @ Matrix((x, y, z)).transposed().to_4x4())
    o.data.update()
    return o


def _pieces(fn):
    """Renvoie les objets créés pendant l'appel (y compris ceux des sous-appels)."""
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        before = set(bpy.data.objects)
        fn(*args, **kwargs)
        return [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    return wrapper


def _m(key, axis="z"):
    return K.M(key, axis)


def _rng(*key):
    return random.Random("|".join(str(k) for k in key))


def _split(rnd, total, lo, hi):
    """Découpe une longueur en segments aléatoires de lo à hi (le dernier absorbe le reste)."""
    out, rest = [], total
    while rest > hi + lo:
        seg = rnd.uniform(lo, hi)
        out.append(seg)
        rest -= seg
    if rest > hi:
        out += [rest / 2, rest / 2]
    else:
        out.append(rest)
    return out


def _grid_slab(name, w, h, t, mat, bulge, seed, cell=0.25):
    """Panneau de torchis : face avant en grille bombée (-Y), dos et chants simples, sans fond."""
    rnd = _rng(name, seed)
    nx = max(2, round(w / cell))
    nz = max(2, round(h / cell))
    bm = bmesh.new()
    fr = [[None] * (nz + 1) for _ in range(nx + 1)]
    for i in range(nx + 1):
        ux = 2 * i / nx - 1
        for j in range(nz + 1):
            uz = 2 * j / nz - 1
            x = -w / 2 + w * i / nx
            z = h * j / nz
            y = -t / 2 - bulge * (1 - ux * ux) * (1 - uz * uz)
            if 0 < i < nx and 0 < j < nz:
                x += rnd.uniform(-0.006, 0.006)
                z += rnd.uniform(-0.006, 0.006)
                y -= rnd.uniform(0.0, 0.008)
            fr[i][j] = bm.verts.new((x, y, z))
    b00 = bm.verts.new((-w / 2, t / 2, 0.0))
    b01 = bm.verts.new((-w / 2, t / 2, h))
    b11 = bm.verts.new((w / 2, t / 2, h))
    b10 = bm.verts.new((w / 2, t / 2, 0.0))
    for i in range(nx):
        for j in range(nz):
            bm.faces.new((fr[i][j], fr[i + 1][j], fr[i + 1][j + 1], fr[i][j + 1]))
    bm.faces.new((b00, b01, b11, b10))
    bm.faces.new((fr[0][0], fr[0][nz], b01, b00))
    bm.faces.new((fr[nx][0], b10, b11, fr[nx][nz]))
    bm.faces.new((fr[0][nz], fr[nx][nz], b11, b01))
    return F.from_bmesh(name, bm, _m(mat), smooth=True)


def _gable_slab(name, w, h, t, mat, bulge, seed):
    """Pignon en torchis : triangle bombé en façade (fan depuis le sommet), dos et deux chants."""
    rnd = _rng(name, seed)
    nb = max(3, round(w / 0.3))
    xs = [-w / 2 + w * i / nb for i in range(nb + 1)]
    bm = bmesh.new()
    apex_f = bm.verts.new((0.0, -t / 2, h))
    apex_b = bm.verts.new((0.0, t / 2, h))
    fr = []
    for i, x in enumerate(xs):
        k = 1 - (2 * x / w) ** 2
        y = -t / 2 - bulge * k * (0.7 + 0.3 * rnd.random()) if 0 < i < nb else -t / 2
        fr.append(bm.verts.new((x, y, 0.0)))
    br = [bm.verts.new((x, t / 2, 0.0)) for x in xs]
    for i in range(nb):
        bm.faces.new((apex_f, fr[i], fr[i + 1]))
    bm.faces.new((apex_b, br[-1], br[0]))
    bm.faces.new((apex_f, apex_b, br[0], fr[0]))
    bm.faces.new((apex_f, fr[-1], br[-1], apex_b))
    return F.from_bmesh(name, bm, _m(mat), smooth=True)


def _slab(name, pts, yc, thick, mat, zc):
    """Plaque fermée dans le plan XZ (pts = [(x, z)] relatifs à zc), épaisseur thick en Y."""
    bm = bmesh.new()
    front = [bm.verts.new((x, yc - thick / 2, zc + z)) for x, z in pts]
    back = [bm.verts.new((x, yc + thick / 2, zc + z)) for x, z in pts]
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((front[i], front[j], back[j], back[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = F.from_bmesh(name, bm, mat, smooth=False)
    mod = o.modifiers.new("Bevel", "BEVEL")
    mod.width = 0.01
    mod.segments = 1
    mod.limit_method = "ANGLE"
    return o


def _stone_wall(p, w, h, t, mat, seed, course, length, relief, bevel, quoin):
    """Mur de pierres taillées : cœur de joints en retrait, blocs biseautés en relief, chaînes d'angle."""
    rnd = _rng(p, seed, w, h)
    keys = [mat, mat, "pierre_sombre", "pierre_chaude"]
    K.box(f"{p}_joints", (0, 0, h / 2), (w, t, h), _m("pierre_sombre"))
    gap = 0.03
    z, row = 0.0, 0
    while z < h - 1e-6:
        ch = rnd.uniform(*course)
        if h - (z + ch) < course[0]:
            ch = h - z
        ch = min(ch, h - z)
        q0, q1 = rnd.uniform(*quoin), rnd.uniform(*quoin)
        if w - q0 - q1 > 2 * length[0]:
            lens = [q0] + _split(rnd, w - q0 - q1, *length) + [q1]
        else:
            lens = [w / 2, w / 2]
        x0 = -w / 2
        for k, L in enumerate(lens):
            x1 = x0 + L
            quoin_piece = k == 0 or k == len(lens) - 1
            xl = x0 + (gap / 2 if k > 0 else 0.0)
            xr = x1 - (gap / 2 if k < len(lens) - 1 else 0.0)
            zb = z + (gap / 2 if z > 1e-6 else 0.0)
            zt = z + ch - (gap / 2 if z + ch < h - 1e-6 else 0.0)
            r = relief[1] if quoin_piece else rnd.uniform(*relief)
            key = mat if quoin_piece else rnd.choice(keys)
            o = K.box(f"{p}_p{row}_{k}", ((xl + xr) / 2, -r / 2, (zb + zt) / 2),
                      (xr - xl, t + r, zt - zb), _m(key), bevel=bevel, segs=1)
            K.wobble(o, 0.008, 5.0, seed=row * 31 + k)
            x0 = x1
        z += ch
        row += 1


@_pieces
def mur_pierre(p, w, h, t=0.22, mat="pierre", seed=0):
    """Mur de pierres taillées (face -Y), de x = -w/2 à w/2, y = -t/2 à t/2 (relief en plus), z = 0 à h."""
    _stone_wall(p, w, h, t, mat, seed, course=(0.22, 0.32), length=(0.5, 0.75), relief=(0.015, 0.03),
                bevel=0.018, quoin=(0.45, 0.6))


@_pieces
def soubassement(p, w, h=0.3, t=0.26, mat="pierre_sombre", seed=0):
    """Socle de pierres plus massif que le mur (blocs plus gros, relief plus fort)."""
    _stone_wall(p, w, h, t, mat, seed, course=(0.18, 0.3), length=(0.6, 0.9), relief=(0.03, 0.045),
                bevel=0.025, quoin=(0.5, 0.7))


def _poutre(p, p0, p1, s, mat, bevel):
    p0, p1 = Vector(p0), Vector(p1)
    rnd = _rng(p, tuple(round(v, 3) for v in (*p0, *p1)))
    vert = abs(p1.z - p0.z) > abs(p1.x - p0.x)
    _beam(p, p0, p1, s * rnd.uniform(0.92, 1.08), s * rnd.uniform(0.92, 1.08), _m(mat, "z" if vert else "x"),
          bevel=bevel, wob=0.008, seed=rnd.randrange(999))


@_pieces
def poutre(p, p0, p1, s=0.08, mat="colombage"):
    """Poutre biseautée de section s x s, légèrement irrégulière et tordue, de p0 à p1."""
    _poutre(p, p0, p1, s, mat, 0.012)


def _beam_y(t, s, rel=0.03):
    """Ligne centrale d'une poutre dont la face avant est à `rel` devant le torchis."""
    return -t / 2 - rel + s / 2


@_pieces
def mur_colombage(p, w, h, t=0.16, enduit="enduit", bois="colombage", motif="croix", seed=0):
    """Panneau de torchis dans une ossature de poutres (relief 0,03 vers -Y)."""
    if motif not in ("croix", "diagonale", "simple"):
        raise ValueError(f"motif inconnu : {motif}")
    _grid_slab(f"{p}_torchis", w, h, t, enduit, bulge=0.012, seed=seed, cell=0.4)
    z_lo, z_hi = 0.08, h - 0.08
    n = max(1, round(w / 0.6))
    xs = [-w / 2 + w * k / n for k in range(n + 1)]
    xs[0] += 0.045
    xs[-1] -= 0.045
    for k, x in enumerate(xs):
        _poutre(f"{p}_poteau{k}", (x, _beam_y(t, 0.09), 0.0), (x, _beam_y(t, 0.09), h), 0.09, bois, 0.0)
    poutre(f"{p}_sab_basse", (-w / 2, _beam_y(t, 0.1), z_lo), (w / 2, _beam_y(t, 0.1), z_lo), s=0.1, mat=bois)
    poutre(f"{p}_sab_haute", (-w / 2, _beam_y(t, 0.1), z_hi), (w / 2, _beam_y(t, 0.1), z_hi), s=0.1, mat=bois)
    poutre(f"{p}_lisse", (-w / 2, _beam_y(t, 0.08), h / 2), (w / 2, _beam_y(t, 0.08), h / 2), s=0.08, mat=bois)
    zb, zt = z_lo + 0.05, z_hi - 0.05
    if motif != "simple":
        for k in range(n):
            xa, xb = xs[k], xs[k + 1]
            y = _beam_y(t, 0.07)
            if motif == "croix" or k % 2 == 0:
                _poutre(f"{p}_echarpe{k}a", (xa, y, zb), (xb, y, zt), 0.07, bois, 0.0)
            if motif == "croix" or k % 2 == 1:
                _poutre(f"{p}_echarpe{k}b", (xa, y, zt), (xb, y, zb), 0.07, bois, 0.0)


@_pieces
def pignon(p, w, h, t=0.16, enduit="enduit", bois="colombage"):
    """Triangle de pignon : base w à z = 0, sommet h à x = 0 ; torchis et poutres (entrait, poinçon, arbalétriers)."""
    _gable_slab(f"{p}_torchis", w, h, t, enduit, bulge=0.012, seed=p)
    y = _beam_y(t, 0.08)
    apex = h - 0.02
    poutre(f"{p}_sablière", (-w / 2 + 0.03, _beam_y(t, 0.1), 0.07), (w / 2 - 0.03, _beam_y(t, 0.1), 0.07), s=0.1, mat=bois)
    poutre(f"{p}_arb_g", (-w / 2 + 0.05, y, 0.07), (0.0, y, apex), s=0.09, mat=bois)
    poutre(f"{p}_arb_d", (w / 2 - 0.05, y, 0.07), (0.0, y, apex), s=0.09, mat=bois)
    z0 = 0.42 * h
    hw = (w / 2 - 0.05) * (1 - z0 / apex)
    poutre(f"{p}_entrait", (-hw, y, z0), (hw, y, z0), s=0.08, mat=bois)
    poutre(f"{p}_poincon", (0.0, y, z0), (0.0, y, apex), s=0.08, mat=bois)


@_pieces
def volet(p, w, h, couleur="bois_vert"):
    """Volet à planches verticales et barres en Z ; origine en bas au centre, face -Y."""
    rnd = _rng(p, w, h)
    n = max(2, round(w / 0.1))
    wp = w / n
    for k in range(n):
        xc = -w / 2 + wp * (k + 0.5)
        key = couleur if rnd.random() < 0.7 else _planche_variante(couleur)
        _beam(f"{p}_pl{k}", (xc, -0.02, 0.0), (xc, -0.02, h), wp * 0.97, 0.03, _m(key, "z"),
                bevel=0.008, up=(0, 1, 0), wob=0.003, seed=k)
    for z in (0.08, h - 0.08):
        _beam(f"{p}_barre{z:.2f}", (-w / 2 + 0.01, -0.04, z), (w / 2 - 0.01, -0.04, z), 0.05, 0.02,
                _m("bois_sombre", "x"), bevel=0.0, up=(0, 1, 0))
    _beam(f"{p}_diag", (w / 2 - 0.03, -0.04, h - 0.08), (-w / 2 + 0.03, -0.04, 0.08), 0.05, 0.02,
            _m("bois_sombre", "x"), bevel=0.0, up=(0, 1, 0))


_PLANCHE_VAR = {"bois_rouge": "bois_sombre", "bois_vert": "feuillage_sombre", "bois_bleu": "sarcelle",
                "bois_clair": "bois", "bois": "bois_sombre"}


def _planche_variante(key):
    return _PLANCHE_VAR.get(key, key)


@_pieces
def porte(p, w=0.62, h=1.12, style="planches", couleur="bois_rouge"):
    """Porte posée contre le mur (dos à y = 0, vantail jusqu'à y = -0.06) ; origine au bas-centre."""
    if style not in ("planches", "arc"):
        raise ValueError(f"style inconnu : {style}")
    rnd = _rng(p, w, h, style)
    yc, th = -0.03, 0.06
    zc_arc = h - w / 2
    n = max(3, round(w / 0.13))
    wp = w / n
    for k in range(n):
        xc = -w / 2 + wp * (k + 0.5)
        if style == "arc":
            top = zc_arc + math.sqrt(max(0.0, (w / 2) ** 2 - xc * xc))
        else:
            top = h
        key = couleur if rnd.random() < 0.65 else _planche_variante(couleur)
        _beam(f"{p}_pl{k}", (xc, yc, 0.0), (xc, yc, top), wp * 0.98, th, _m(key, "z"),
                bevel=0.012, up=(0, 1, 0), wob=0.004, seed=k)
    zs = (0.2, h - 0.22) if style == "planches" else (0.2, 0.62 * h)
    for k, z in enumerate(zs):
        _beam(f"{p}_traverse{k}", (-w / 2 + 0.005, -0.065, z), (w / 2 - 0.005, -0.065, z), 0.1, 0.02,
                _m("bois_sombre", "x"), bevel=0.01, up=(0, 1, 0))
        _beam(f"{p}_penture{k}", (-w / 2, -0.065, z), (-w / 2 + 0.24, -0.065, z), 0.045, 0.02, K.M("fer"),
                bevel=0.0, up=(0, 1, 0))
        K.torus(f"{p}_volute{k}", (-w / 2 + 0.24, -0.065, z), 0.03, 0.008, K.M("fer"), segs=8, rsegs=4,
                rot=(PI / 2, 0, 0))
    xa = w * 0.22
    K.cylinder(f"{p}_rosace", (xa, -0.06, h * 0.52), (xa, -0.068, h * 0.52), 0.025, K.M("fer"), segs=10)
    K.torus(f"{p}_anneau", (xa, -0.07, h * 0.52), 0.045, 0.008, K.M("fer"), segs=10, rsegs=4, rot=(PI / 2, 0, 0))
    if style == "planches":
        _beam(f"{p}_montant_g", (-w / 2 - 0.04, -0.035, 0.0), (-w / 2 - 0.04, -0.035, h), 0.08, 0.07,
                _m("bois_sombre", "z"), bevel=0.0, up=(0, 1, 0))
        _beam(f"{p}_montant_d", (w / 2 + 0.04, -0.035, 0.0), (w / 2 + 0.04, -0.035, h), 0.08, 0.07,
                _m("bois_sombre", "z"), bevel=0.0, up=(0, 1, 0))
        _beam(f"{p}_linteau", (-w / 2 - 0.08, -0.035, h + 0.04), (w / 2 + 0.08, -0.035, h + 0.04), 0.08, 0.07,
                _m("bois_sombre", "x"), bevel=0.0, up=(0, 1, 0))
    else:
        rc = w / 2 + 0.05
        for sx in (-1, 1):
            K.box(f"{p}_piedroit{sx}", (sx * rc, -0.04, zc_arc / 2), (0.1, 0.08, zc_arc), _m(rnd.choice(["pierre", "pierre_chaude"])),
                  bevel=0.0, segs=1)
        nv = 6
        for k in range(nv + 1):
            a = PI * k / nv
            K.box(f"{p}_claveau{k}", (rc * math.cos(a), -0.04, zc_arc + rc * math.sin(a)), (0.1, 0.08, 0.075),
                  _m(rnd.choice(["pierre", "pierre_sombre", "pierre_chaude"])), bevel=0.0, segs=1, rot=(0, -a, 0))


@_pieces
def fenetre(p, w=0.42, h=0.5, style="croisillon", volets=None):
    """Fenêtre à encadrement de pierre et appui saillant ; origine au bas-centre (appui), dos à y = 0."""
    if style not in ("croisillon", "losanges"):
        raise ValueError(f"style inconnu : {style}")
    rnd = _rng(p, w, h)
    zb, zt = 0.05, 0.05 + h
    K.box(f"{p}_appui", (0, -0.04, 0.025), (w + 0.16, 0.08, 0.05), _m("pierre_chaude"), bevel=0.01, segs=1)
    K.box(f"{p}_jambe_g", (-(w / 2 + 0.035), -0.03, (zb + zt + 0.08) / 2), (0.07, 0.06, h + 0.08), _m("pierre"),
          bevel=0.01, segs=1)
    K.box(f"{p}_jambe_d", ((w / 2 + 0.035), -0.03, (zb + zt + 0.08) / 2), (0.07, 0.06, h + 0.08), _m("pierre"),
          bevel=0.01, segs=1)
    K.box(f"{p}_linteau", (0, -0.03, zt + 0.04), (w + 0.14, 0.06, 0.08), _m("pierre_sombre"), bevel=0.01, segs=1)
    K.box(f"{p}_vitre", (0, -0.015, (zb + zt) / 2), (w, 0.02, h), _m("vitre"))
    if style == "croisillon":
        _beam(f"{p}_meneau_v", (0, -0.035, zb), (0, -0.035, zt), 0.03, 0.03, _m("bois_sombre", "z"), bevel=0.0,
                up=(0, 1, 0))
        _beam(f"{p}_meneau_h", (-w / 2, -0.035, (zb + zt) / 2), (w / 2, -0.035, (zb + zt) / 2), 0.03, 0.03,
                _m("bois_sombre", "x"), bevel=0.006, up=(0, 1, 0))
    else:
        sp = 0.13
        c0 = zb - w / 2
        k = 0
        while c0 + k * sp <= zt + w / 2:
            c = c0 + k * sp
            for fam in (1, -1):
                if fam == 1:      # z = x + c
                    xa0, xa1 = max(-w / 2, zb - c), min(w / 2, zt - c)
                    if xa1 - xa0 > 0.02:
                        pts = [(xa0, xa0 + c), (xa1, xa1 + c)]
                    else:
                        continue
                else:             # z = -x + c
                    xa0, xa1 = max(-w / 2, c - zt), min(w / 2, c - zb)
                    if xa1 - xa0 > 0.02:
                        pts = [(xa0, -xa0 + c), (xa1, -xa1 + c)]
                    else:
                        continue
                (x0, z0), (x1, z1) = pts
                _beam(f"{p}_losange{k}_{fam}", (x0, -0.03, z0), (x1, -0.03, z1), 0.018, 0.018, K.M("fer"),
                        bevel=0.0, up=(0, 1, 0))
            k += 1
    if volets:
        hx = w / 2 + 0.07
        wv = 0.2
        vd = volet(f"{p}_volet_d", wv, h + 0.12, volets)
        K.rotated(vd, rot=(0, 0, -70 * PI / 180), pivot=(-wv / 2, 0, 0), offset=(hx + wv / 2, 0, 0))
        vg = volet(f"{p}_volet_g", wv, h + 0.12, volets)
        K.rotated(vg, rot=(0, 0, 70 * PI / 180), pivot=(wv / 2, 0, 0), offset=(-hx - wv / 2, 0, 0))


@_pieces
def toit(p, w, d, h, mat="tuile", debord=0.16, seed=0):
    """Toit à deux pans, faîtage le long de X ; égout à z = 0, faîtage à z = h.

    Couverture en rangs qui se chevauchent (bord inférieur festonné), tuiles faîtières, planches de rive.
    """
    if mat not in ("tuile", "ardoise", "chaume"):
        raise ValueError(f"mat inconnu : {mat}")
    rnd = _rng(p, seed, w, d, h, mat)
    R = d / 2 + debord
    W = w + 2 * debord
    if mat == "tuile":
        P, amp, e, band, off0 = 0.36, 0.06, 0.12, 2.2, 0.03
        variants = ["tuile", "tuile", "tuile", "tuile_sombre"]
        ridge_r, ridge_z = 0.06, h - 0.06
    elif mat == "ardoise":
        P, amp, e, band, off0 = 0.36, 0.05, 0.12, 2.4, 0.018
        variants = ["ardoise", "ardoise", "ardoise", "ardoise"]
        ridge_r, ridge_z = 0.045, h - 0.045
    else:
        P, amp, e, band, off0 = 0.36, 0.11, 0.15, 2.4, 0.07
        variants = ["chaume", "chaume", "jute"]
        ridge_r, ridge_z = 0.13, h - 0.13

    # égout ajusté pour que le bombé des rangs reste dans l'emprise y = +-(d/2 + debord)
    sa0 = h / math.hypot(R, h)
    R = R - sa0 * off0 * 1.05
    L = math.hypot(R, h)
    ca, sa = R / L, h / L

    def pt(u, s, off, sg):
        return Vector((u, sg * (R - ca * s) + sg * sa * off, sa * s + ca * off))

    nP = max(3, round(W / P))
    Pe = W / nP
    nu = 2 * nP
    n_rows = max(1, math.ceil((L - 0.02) / e))
    for sg in (-1, 1):
        for k in range(n_rows):
            sb0 = 0.02 + k * e + rnd.uniform(-0.003, 0.003)
            st = L if k == n_rows - 1 else min(L, sb0 + band * e)
            shift = rnd.random()
            key = rnd.choice(variants)
            off_k = off0 + 0.004 * k
            Ob, Ot, Ib = [], [], []
            for i in range(nu + 1):
                u = -W / 2 + W * i / nu
                tt = ((u + W / 2) / Pe + shift) % 1.0
                if mat == "ardoise":
                    g = abs(2 * tt - 1)
                elif mat == "tuile":
                    g = (1 + math.cos(2 * PI * tt)) / 2
                else:
                    g = min(1.0, max(0.0, 0.5 + 0.8 * noise.noise(Vector((u * 7.0, k * 1.7, sg * 0.5)))))
                sb = sb0 + amp * g
                ob = off_k * (0.8 + 0.25 * math.sin(PI * tt))
                Ob.append(pt(u, sb, ob, sg))
                Ot.append(pt(u, st, ob, sg))
                Ib.append(pt(u, sb, 0.0, sg))
            bm = bmesh.new()
            vb = [bm.verts.new(v) for v in Ob]
            vt = [bm.verts.new(v) for v in Ot]
            vi = [bm.verts.new(v) for v in Ib]
            for i in range(nu):
                if sg < 0:
                    bm.faces.new((vb[i], vb[i + 1], vt[i + 1], vt[i]))
                else:
                    bm.faces.new((vb[i], vt[i], vt[i + 1], vb[i + 1]))
                bm.faces.new((vb[i], vb[i + 1], vi[i + 1], vi[i]))
            F.from_bmesh(f"{p}_rang_{'av' if sg < 0 else 'ar'}{k}", bm, _m(key), smooth=False)

    K.cylinder(f"{p}_faitage", (-W / 2, 0.0, ridge_z), (W / 2, 0.0, ridge_z), ridge_r, _m(
        "chaume" if mat == "chaume" else ("ardoise" if mat == "ardoise" else "tuile_sombre")), segs=10)
    for sg in (-1, 1):
        for uu in (-W / 2 + 0.02, W / 2 - 0.02):
            _beam(f"{p}_rive_{sg:+d}_{uu:+.1f}", pt(uu, 0.0, 0.02, sg), pt(uu, L - 0.04, 0.02, sg), 0.1, 0.03,
                    _m("bois_sombre", "x"), bevel=0.01, up=(1, 0, 0))


@_pieces
def cheminee(p, h=0.9, mat="pierre"):
    """Souche de cheminée en pierres ou en brique, couronnement débordant, mitron ; origine à la base."""
    rnd = _rng(p, h, mat)
    a = 0.16
    body = h - 0.22
    brique = mat == "brique"
    K.box(f"{p}_ame", (0, 0, body / 2), (2 * a, 2 * a, body), _m("pierre_sombre"))
    if brique:
        keys = ["brique", "brique", "tuile_sombre"]
        n_c = max(2, round(body / 0.075))
    else:
        keys = [mat, mat, "pierre_sombre", "pierre_chaude"]
        n_c = max(2, round(body / 0.2))
    ch = body / n_c
    sides = [((0, -1), (1, 0)), ((1, 0), (0, 1)), ((0, 1), (-1, 0)), ((-1, 0), (0, -1))]
    for r in range(n_c):
        zc = r * ch + ch / 2
        for si, (nrm, tan) in enumerate(sides):
            nx_, ny_ = nrm
            tx, ty = tan
            if brique:
                nb = 3
                seg = 2 * a / nb
                for k in range(nb):
                    tk = (k - (nb - 1) / 2) * seg
                    cx = nx_ * (a + 0.03) + tx * tk
                    cy = ny_ * (a + 0.03) + ty * tk
                    sx = abs(tx) * (seg - 0.012) + abs(nx_) * 0.06
                    sy = abs(ty) * (seg - 0.012) + abs(ny_) * 0.06
                    K.box(f"{p}_br{r}_{si}_{k}", (cx, cy, zc), (sx, sy, ch - 0.012),
                          _m(rnd.choice(keys)), bevel=0.0)
            else:
                L = 2 * a + 0.04
                cx = nx_ * (a - 0.01)
                cy = ny_ * (a - 0.01)
                sx = abs(tx) * (L - 0.02) + abs(nx_) * 0.1
                sy = abs(ty) * (L - 0.02) + abs(ny_) * 0.1
                o = K.box(f"{p}_pierre{r}_{si}", (cx, cy, zc), (sx, sy, ch - 0.02), _m(rnd.choice(keys)),
                          bevel=0.0, segs=1)
                K.wobble(o, 0.006, 6.0, seed=r * 7 + si)
    couronne = "brique" if brique else "pierre_chaude"
    K.box(f"{p}_couronne", (0, 0, body + 0.04), (2 * a + 0.14, 2 * a + 0.14, 0.08), _m(couronne), bevel=0.015, segs=1)
    K.cylinder(f"{p}_mitron", (0, 0, h - 0.14), (0, 0, h), 0.085, _m("tuile_sombre" if brique else "pierre_sombre"),
               segs=12)
    K.box(f"{p}_chapeau", (0, 0, h - 0.01), (0.24, 0.24, 0.03), _m("pierre_chaude"), bevel=0.01, segs=1)


@_pieces
def enseigne(p, forme="planche", couleur="bois_clair", motif=None):
    """Potence de fer et enseigne pendue à 0,3 devant le mur ; origine au point de fixation (y = 0)."""
    if forme not in ("planche", "ronde"):
        raise ValueError(f"forme inconnue : {forme}")
    K.box(f"{p}_platine", (0, -0.01, 0), (0.1, 0.02, 0.1), _m("fer"), bevel=0.006, segs=1)
    K.cylinder(f"{p}_bras", (0, -0.02, 0), (0, -0.3, 0), 0.018, _m("fer"), segs=10)
    K.cylinder(f"{p}_jambe", (0, 0.0, -0.22), (0, -0.2, 0.0), 0.012, _m("fer"), segs=8)
    K.cylinder(f"{p}_crosse", (-0.15, -0.3, 0), (0.15, -0.3, 0), 0.012, _m("fer"), segs=8)
    yc, zc, thick = -0.3, -0.28, 0.04
    if forme == "planche":
        W, H, c = 0.36, 0.26, 0.06
        pts = [(-W / 2 + c, H / 2), (W / 2 - c, H / 2), (W / 2, H / 2 - c), (W / 2, -H / 2 + c),
               (W / 2 - c, -H / 2), (-W / 2 + c, -H / 2), (-W / 2, -H / 2 + c), (-W / 2, H / 2 - c)]
        ztop = lambda sx: H / 2
    else:
        r = 0.18
        pts = [(r * math.cos(2 * PI * k / 16), r * math.sin(2 * PI * k / 16)) for k in range(16)]
        ztop = lambda sx: math.sqrt(max(0.0, r * r - sx * sx))
    _slab(f"{p}_enseigne", pts, yc, thick, _m(couleur), zc)
    for sx in (-0.13, 0.13):
        K.cylinder(f"{p}_chaine{'g' if sx < 0 else 'd'}", (sx, yc, 0.0), (sx, yc, zc + ztop(sx)), 0.008,
                   _m("fer"), segs=6)
    yf = yc - thick / 2
    if motif == "roue":
        K.cylinder(f"{p}_roue", (0, yf, zc), (0, yf - 0.02, zc), 0.08, _m("laiton"), segs=12)
        for k in range(8):
            a = 2 * PI * k / 8
            K.box(f"{p}_dent{k}", (0.095 * math.cos(a), yf - 0.02, zc + 0.095 * math.sin(a)), (0.04, 0.02, 0.035),
                  _m("laiton"), rot=(0, -a, 0))
    elif motif == "pain":
        K.ellipsoid(f"{p}_pain", (0, yf - 0.02, zc), (0.11, 0.03, 0.06), _m("chaume"), segs=12, rings=8)
    elif motif == "chope":
        K.cylinder(f"{p}_chope", (0, yf - 0.03, zc - 0.09), (0, yf - 0.03, zc + 0.06), 0.065, _m("laiton"), segs=12)
        K.ellipsoid(f"{p}_mousse", (0, yf - 0.03, zc + 0.07), (0.07, 0.03, 0.04), _m("blanc"), segs=12, rings=6)
        K.torus(f"{p}_anse", (0.085, yf - 0.03, zc - 0.01), 0.04, 0.012, _m("laiton"), segs=12, rsegs=5,
                rot=(PI / 2, 0, 0))
    elif motif == "marteau":
        K.box(f"{p}_tete", (0, yf - 0.02, zc + 0.07), (0.16, 0.04, 0.06), _m("laiton"), bevel=0.01, segs=1)
        K.cylinder(f"{p}_manche", (0, yf - 0.02, zc - 0.1), (0, yf - 0.02, zc + 0.06), 0.018, _m("bois_sombre"),
                   segs=10)
    elif motif is not None:
        raise ValueError(f"motif inconnu : {motif}")


def _canvas(p, w, d, c, sn, couleurs):
    """Toile : bandes alternées, bord inférieur festonné, légèrement gonflée."""
    nst = 8
    stripe = w / nst
    ncol = 2 * nst
    ny = 4
    bm = bmesh.new()
    g = [[None] * (ny + 1) for _ in range(ncol + 1)]
    for ci in range(ncol + 1):
        x = -w / 2 + ci * stripe / 2
        tt = ((x + w / 2) / stripe) % 1.0
        s_end = d + 0.05 * (1 - abs(2 * tt - 1))
        for j in range(ny + 1):
            s = s_end * j / ny
            bulge = 0.025 * math.sin(PI * min(1.0, s / d)) * math.sin(PI * (x + w / 2) / w)
            g[ci][j] = bm.verts.new((x, -s * c - bulge * sn, -s * sn + bulge * c))
    for ci in range(ncol):
        for j in range(ny):
            f = bm.faces.new((g[ci][j], g[ci][j + 1], g[ci + 1][j + 1], g[ci + 1][j]))
            f.material_index = (ci // 2) % 2
    o = F.from_bmesh(f"{p}_toile", bm, None, smooth=True)
    for cname in couleurs[:2]:
        o.data.materials.append(_m(cname))


@_pieces
def auvent(p, w, d=0.5, style="toile", couleurs=("tissu_rouge", "tissu_creme")):
    """Auvent : pan incliné à 25 deg vers -Y et vers le bas ; origine au point haut contre le mur (y = 0)."""
    if style not in ("toile", "bardeaux"):
        raise ValueError(f"style inconnu : {style}")
    th = math.radians(25)
    c, sn = math.cos(th), math.sin(th)
    xc = w / 2 - 0.12
    if style == "toile":
        _canvas(p, w, d, c, sn, couleurs)
        for sx in (-1, 1):
            K.cylinder(f"{p}_perche{'g' if sx < 0 else 'd'}", (sx * xc, 0.0, -0.34), (sx * xc, -d * c, -d * sn - 0.02),
                       0.02, _m("bois_gris"), segs=8)
    else:
        n = (0.0, -sn, c)
        nrows = math.ceil(d / 0.07)
        for k in range(nrows):
            s = min(d, 0.045 + k * 0.07)
            yy = -s * c + n[1] * 0.01
            zz = -s * sn + n[2] * 0.01
            _beam(f"{p}_bardeau{k}", (-w / 2 - 0.02, yy, zz), (w / 2 + 0.02, yy, zz), 0.09, 0.02,
                    _m("bois" if k % 2 == 0 else "bois_gris", "x"), bevel=0.006, up=n)
        for sx in (-1, 1):
            _beam(f"{p}_console{'g' if sx < 0 else 'd'}", (sx * xc, 0.0, -0.34), (sx * xc, -0.24, -0.15), 0.07, 0.04,
                    _m("bois_sombre", "x"), bevel=0.008, up=(1, 0, 0))


@_pieces
def marches(p, w=0.8, n=2, hm=0.09, prof=0.16, mat="pierre"):
    """Marches en pierres taillées ; la plus haute contre le mur (y = 0), descendant vers -Y."""
    rnd = _rng(p, w, n)
    for i in range(n):
        y0, y1 = -prof * (i + 1), -prof * i
        ztop = hm * (n - i)
        half = w / 2
        for k, (xa, xb) in enumerate(((-half, 0.0), (0.0, half))):
            key = mat if rnd.random() < 0.6 else "pierre_sombre"
            o = K.box(f"{p}_marche{i}_{k}", ((xa + xb) / 2, (y0 + y1) / 2, ztop / 2), (xb - xa - 0.012, prof, ztop),
                      _m(key), bevel=0.012, segs=1)
            K.wobble(o, 0.006, 5.0, seed=i * 5 + k)


def _wall_stub(p, w, z0, z1, key="pierre_sombre"):
    """Pan de mur de démonstration (face à y = 0, épaisseur vers +Y)."""
    K.box(f"{p}_mur", (0, 0.1, (z0 + z1) / 2), (w, 0.2, z1 - z0), _m(key))


# ------------------------------------------------------------------------------------------ famille de démonstration

@_pieces
def demo_mur_pierre():
    mur_pierre("demo_mur_pierre", 2.0, 1.4, seed=1)


@_pieces
def demo_colombage_croix():
    mur_colombage("demo_colombage_croix", 2.0, 1.4, motif="croix", seed=2)


@_pieces
def demo_colombage_diagonale():
    mur_colombage("demo_colombage_diagonale", 1.6, 1.2, motif="diagonale", seed=3)


@_pieces
def demo_pignon():
    pignon("demo_pignon", 2.0, 0.9)


@_pieces
def demo_porte_planches():
    porte("demo_porte_planches")


@_pieces
def demo_porte_arc():
    porte("demo_porte_arc", style="arc", couleur="bois_vert")


@_pieces
def demo_fenetre_volets():
    fenetre("demo_fenetre_volets", volets="bois_vert")


@_pieces
def demo_fenetre_losanges():
    fenetre("demo_fenetre_losanges", style="losanges")


@_pieces
def demo_toit_tuile():
    toit("demo_toit_tuile", 2.0, 1.6, 0.9, mat="tuile")


@_pieces
def demo_toit_ardoise():
    toit("demo_toit_ardoise", 1.6, 1.4, 0.8, mat="ardoise")


@_pieces
def demo_toit_chaume():
    toit("demo_toit_chaume", 1.6, 1.4, 0.8, mat="chaume")


@_pieces
def demo_cheminee():
    cheminee("demo_cheminee", 0.9)


@_pieces
def demo_enseigne_roue():
    _wall_stub("demo_enseigne_roue", 0.9, 0.0, 2.0)
    K.rotated(enseigne("demo_enseigne_roue_fer", "planche", "bois_clair", "roue"), offset=(0, 0, 1.5))


@_pieces
def demo_auvent_toile():
    _wall_stub("demo_auvent_toile", 1.6, 0.0, 0.6)
    K.rotated(auvent("demo_auvent_toile_t", 1.2, style="toile"), offset=(0, 0, 0.6))


@_pieces
def demo_auvent_bardeaux():
    _wall_stub("demo_auvent_bardeaux", 1.2, 0.0, 0.6)
    K.rotated(auvent("demo_auvent_bardeaux_t", 1.0, style="bardeaux"), offset=(0, 0, 0.6))


@_pieces
def demo_marches():
    marches("demo_marches", 0.8, 2, hm=0.09, prof=0.16)


@_pieces
def demo_facade():
    """Petite façade : soubassement, colombage, porte, deux fenêtres à volets, marches, enseigne."""
    W = 3.0
    soubassement("fac_soubassement", W, 0.3, seed=5)
    col = mur_colombage("fac_colombage", W, 1.7, motif="croix", seed=7)
    K.rotated(col, offset=(0, 0, 0.3))
    pt = porte("fac_porte", couleur="bois_rouge")
    K.rotated(pt, offset=(0, -0.11, 0.3))
    for sx, nm in ((-1, "g"), (1, "d")):
        fw = fenetre(f"fac_fenetre_{nm}", volets="bois_bleu")
        K.rotated(fw, offset=(sx * 0.95, -0.11, 1.0))
    mc = marches("fac_marches", 0.8, 3, hm=0.1, prof=0.16)
    K.rotated(mc, offset=(0, -0.17, 0))
    en = enseigne("fac_enseigne", "planche", "bois_clair", "pain")
    K.rotated(en, offset=(0, -0.11, 1.75))


ITEMS = {
    "demo_mur_pierre": demo_mur_pierre,
    "demo_colombage_croix": demo_colombage_croix,
    "demo_colombage_diagonale": demo_colombage_diagonale,
    "demo_pignon": demo_pignon,
    "demo_porte_planches": demo_porte_planches,
    "demo_porte_arc": demo_porte_arc,
    "demo_fenetre_volets": demo_fenetre_volets,
    "demo_fenetre_losanges": demo_fenetre_losanges,
    "demo_toit_tuile": demo_toit_tuile,
    "demo_toit_ardoise": demo_toit_ardoise,
    "demo_toit_chaume": demo_toit_chaume,
    "demo_cheminee": demo_cheminee,
    "demo_enseigne_roue": demo_enseigne_roue,
    "demo_auvent_toile": demo_auvent_toile,
    "demo_auvent_bardeaux": demo_auvent_bardeaux,
    "demo_marches": demo_marches,
    "demo_facade": demo_facade,
}
