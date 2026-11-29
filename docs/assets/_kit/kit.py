"""Kit d'environnement GuildOps (DA V2 : livre illustré + figurines peintes, docs/22 du dépôt formateur).

S'appuie sur la bibliothèque des figurines (../_figurines/figurine.py, inchangée) et ajoute ce qu'il faut
pour le décor :

- une FAMILLE d'objets = un GLB, N nœuds nommés (un par objet), UN matériau et UNE texture (atlas cuit) ;
  le jeu fusionne ensuite le décor statique par famille (peu d'appels de dessin) ;
- une palette de matériaux peints PARTAGÉE (bois, fer, pierre, enduit, tuile, tissus, végétation...) ;
- des reflets d'arêtes « brossés à sec » (masque d'arête par le nœud Bevel de Cycles, cuit au pixel) :
  biseaux et sculptures lisent comme sur une figurine peinte ;
- le veinage du bois (bandes ondulées) et un « tremblé » de sculpteur (wobble) contre l'aspect
  primitives géométriques ;
- planche de contrôle (caméra du jeu et face, figurine de Gérard pour l'échelle) et manifeste.

Conventions (docs/16) : 1 u = 1 case, Blender Z haut, face avant -Y (= +Z glTF/Three.js), origine au sol
au centre de l'empreinte, transformations appliquées. Aucune ressource externe, aucun réseau.

Usage dans un script de famille (blender --background --factory-startup --python build.py) :

    import kit as K
    def crate_small():
        return [K.box("Body", (0, 0, 0.2), (0.4, 0.4, 0.4), K.M("bois"), bevel=0.02)]
    K.run_kit("KIT_Exemple", {"crate_small": crate_small}, ROOT)
"""
import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "_figurines"))

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Euler, Matrix, Vector, noise  # noqa: E402

import figurine as F  # noqa: E402

REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
# Réexports : les scripts de famille n'importent que kit.
box, cylinder, sweep, loft, ellipsoid, torus, deform, mirror, transform, align = (
    F.box, F.cylinder, F.sweep, F.loft, F.ellipsoid, F.torus, F.deform, F.mirror, F.transform, F.align)
hex3, mix3, rgba = F.hex3, F.mix3, F.rgba

# ------------------------------------------------------------------------------------------ palette partagée
# sRGB, cohérente avec docs/16 (végétation #698A54, bois #936747, pierre #B6ADA0, toiture #A75D48) et les
# douze figurines. (base, sombre, clair) ; sombre/clair None = dérivés automatiquement.
PALETTE = {
    # bois
    "bois": ("#936747", None, None),
    "bois_clair": ("#B88A5A", None, None),
    "bois_sombre": ("#6B4A2E", None, None),
    "bois_gris": ("#8C7F6C", None, None),        # bois vieilli (clôtures, ponts)
    "bois_rouge": ("#8E4A35", None, None),       # bois peint (portes, volets)
    "bois_vert": ("#50704A", None, None),        # bois peint (volets, portes)
    "bois_bleu": ("#4C6A86", None, None),        # bois peint (volets, portes)
    "colombage": ("#5A3D27", None, None),        # poutres des façades
    "ecorce": ("#6E5038", "#3E2C20", "#9A7A58"),
    # métal (peint mat comme sur les figurines : pas de métal PBR)
    "fer": ("#4E5359", "#2A2D33", "#8E959C"),
    "fer_rouille": ("#6E5040", "#3A2A22", "#A2775A"),
    "laiton": ("#C9A04E", "#7A5A26", "#F2D58C"),
    "cuivre": ("#B06A3E", "#6A3A22", "#E0A070"),
    # pierre et maçonnerie
    "pierre": ("#B6ADA0", "#7D766C", "#DCD5C8"),
    "pierre_sombre": ("#8C857A", "#5A554E", "#B5AEA2"),
    "pierre_chaude": ("#C2A884", "#86704F", "#E3CFAE"),   # grès
    "mousse": ("#7E9A5A", "#4E6838", "#A6BE7A"),
    "enduit": ("#E3D3AE", "#B09C76", "#F6ECD2"),          # torchis clair
    "enduit_ocre": ("#D9B07A", "#A07A4A", "#F0D2A2"),
    "enduit_rose": ("#D8A48E", "#A2705E", "#F0C8B4"),
    "tuile": ("#A75D48", "#6E3528", "#D08A6E"),
    "tuile_sombre": ("#8A4A3A", "#552A20", "#B87060"),
    "ardoise": ("#5E6670", "#363C44", "#8A939C"),
    "chaume": ("#C9A866", "#8A6E3A", "#E8D49A"),
    "brique": ("#A8573E", "#6A3222", "#CF8466"),
    # tissus, cordes, papier
    "tissu_rouge": ("#A4473A", "#62261E", "#D07A66"),     # rouge de la guilde (Gérard)
    "tissu_bleu": ("#4F6E9A", "#2C3E5C", "#83A2C8"),
    "tissu_vert": ("#5E8C4E", "#36522D", "#8CB878"),
    "tissu_creme": ("#E8D9B5", "#B09E7A", "#FBF2DC"),
    "tissu_ocre": ("#C99A50", "#86622A", "#E8C27E"),      # or de la guilde
    "jute": ("#B89B6A", "#7A6440", "#DCC496"),
    "corde": ("#C2A676", "#7E6844", "#E2CEA2"),
    "parchemin": ("#EADCB8", "#B8A47C", "#FBF3DE"),
    "cuir": ("#7A4E30", "#46281A", "#A87450"),
    # végétation et sol
    "feuillage": ("#698A54", "#3C5A34", "#9CBC70"),
    "feuillage_sombre": ("#4E6E40", "#2C4428", "#7A9A5E"),
    "feuillage_clair": ("#8AA65E", "#58753A", "#BCD08A"),
    "feuillage_automne": ("#C0843E", "#7A4A22", "#E8B26A"),
    "herbe": ("#7C9A55", "#4C6A38", "#A8C27A"),
    "terre": ("#7A5A3E", "#4A3424", "#A08060"),
    "sable": ("#C9AE7E", "#8E7650", "#E6D2A6"),
    "eau": ("#4F8FA8", "#2C5A70", "#8CC2D4"),
    # couleurs vives (fleurs, enseignes, fruits) : touches plus courtes
    "rouge_vif": ("#C8503C", "#7A2A1E", "#EE8A70"),
    "jaune": ("#E3B53E", "#9A7420", "#F6DA86"),
    "bleu_fleur": ("#6F8FCF", "#3C5490", "#A8C0EE"),
    "blanc": ("#EFE6D2", "#B8AE98", "#FFFFFF"),
    "mauve": ("#9A86C2", "#5E4C84", "#C8B8E8"),
    "orange": ("#D87A3A", "#8A4420", "#F2AA72"),
    "noir": ("#2E2A2A", "#151313", "#5A5454"),
    "braise": ("#FF9A3C", "#C0501A", "#FFD08A"),
    "vitre": ("#E9C77A", "#9A7A3E", "#FFF0B8"),          # vitre éclairée (fenêtres chaudes)
    "sarcelle": ("#2F5A62", "#183238", "#5E8C94"),       # bleu sombre de la guilde (interface #273f42)
    "or_guilde": ("#D8AE65", "#8E6A2E", "#F4DDA4"),      # or de la guilde (interface --gold)
}
# Veinage : matériaux qui reçoivent des bandes ondulées (bois) ou des strates (pierre).
GRAIN = {"bois": 1.0, "bois_clair": 1.0, "bois_sombre": 1.0, "bois_gris": 1.2, "bois_rouge": 0.6, "bois_vert": 0.6,
         "bois_bleu": 0.6, "colombage": 0.9, "ecorce": 1.4}
EDGE = 0.55          # force du reflet d'arête (brossage à sec), 0 = aucun
EDGE_RADIUS = 0.018  # largeur du biseau détecté (u)

_MATS = {}


def M(key, axis="z"):
    """Matériau peint partagé de la palette. axis : direction du veinage du bois ('x', 'y' ou 'z')."""
    name = key if key not in GRAIN else f"{key}_{axis}"
    if name in _MATS:
        return _MATS[name]
    base, dark, light = PALETTE[key]
    vivid = key in ("rouge_vif", "jaune", "bleu_fleur", "blanc", "mauve", "orange", "braise", "vitre")
    m = kpaint(name, base, dark, light, strokes=0.16 if vivid else 0.26, grain=GRAIN.get(key, 0.0), axis=axis,
               flat=key == "braise")
    _MATS[name] = m
    return m


def kpaint(name, base, dark=None, light=None, strokes=0.26, noise_scale=7.0, zen=0.30, ao=0.6, edge=EDGE,
           grain=0.0, axis="z", flat=False):
    """Matériau peint de figurine.paint + veinage + reflets d'arêtes. Cuisson uniquement."""
    m = F.paint(name, base, dark, light, strokes=strokes, noise=noise_scale, zen=zen, ao=ao, flat=flat)
    if flat:
        return m
    nt = m.node_tree
    N = nt.nodes.new
    em = next(n for n in nt.nodes if n.type == "EMISSION")
    src = em.inputs["Color"].links[0].from_socket          # sortie du mélange « creux »
    b = hex3(base)
    l = hex3(light) if light else mix3(b, F.WARM_LIGHT, 0.42)
    d = hex3(dark) if dark else mix3(tuple(x * 0.55 for x in b), F.COOL_DARK, 0.25)
    col = src
    if grain:
        # Veinage : bandes ondulées le long de l'axe choisi, distordues, assombrissement léger.
        tc = N("ShaderNodeTexCoord")
        mp = N("ShaderNodeMapping")
        stretch = {"x": (0.12, 1.0, 1.0), "y": (1.0, 0.12, 1.0), "z": (1.0, 1.0, 0.12)}[axis]
        mp.inputs["Scale"].default_value = stretch
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
        wv = N("ShaderNodeTexWave")
        wv.wave_type = "RINGS"
        wv.inputs["Scale"].default_value = 9.0
        wv.inputs["Distortion"].default_value = 6.0
        wv.inputs["Detail"].default_value = 1.5
        nt.links.new(mp.outputs[0], wv.inputs["Vector"])
        sc = N("ShaderNodeMapRange")
        sc.inputs["From Min"].default_value = 0.55
        sc.inputs["From Max"].default_value = 1.0
        sc.inputs["To Max"].default_value = 0.22 * grain
        nt.links.new(wv.outputs["Fac"], sc.inputs["Value"])
        mg = N("ShaderNodeMixRGB")
        mg.inputs[2].default_value = rgba(d)
        nt.links.new(sc.outputs[0], mg.inputs["Fac"])
        nt.links.new(col, mg.inputs[1])
        col = mg.outputs[0]
    if edge:
        # Arêtes convexes et biseaux : écart entre normale biseautée (Cycles) et normale réelle.
        bev = N("ShaderNodeBevel")
        bev.samples = 8
        bev.inputs["Radius"].default_value = EDGE_RADIUS
        geo = N("ShaderNodeNewGeometry")
        dot = N("ShaderNodeVectorMath")
        dot.operation = "DOT_PRODUCT"
        nt.links.new(bev.outputs["Normal"], dot.inputs[0])
        nt.links.new(geo.outputs["True Normal"], dot.inputs[1])
        mr = N("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value = 0.995
        mr.inputs["From Max"].default_value = 0.80
        mr.inputs["To Max"].default_value = edge
        nt.links.new(dot.outputs["Value"], mr.inputs["Value"])
        me = N("ShaderNodeMixRGB")
        me.inputs[2].default_value = rgba(mix3(l, F.WARM_LIGHT, 0.25))
        nt.links.new(mr.outputs[0], me.inputs["Fac"])
        nt.links.new(col, me.inputs[1])
        col = me.outputs[0]
    nt.links.new(col, em.inputs["Color"])
    return m


# ------------------------------------------------------------------------------------------ géométrie de décor

def wobble(obj, amp=0.012, scale=3.0, seed=0, axes=(1, 1, 1)):
    """Tremblé déterministe du sculpteur : déplace chaque sommet d'un bruit lisse (pas d'aléatoire pur)."""
    off = Vector((seed * 17.31, seed * 5.77, seed * 11.13))
    for v in obj.data.vertices:
        n = noise.noise_vector(v.co * scale + off)
        v.co += Vector((n.x * axes[0], n.y * axes[1], n.z * axes[2])) * amp
    obj.data.update()
    return obj


def plank(name, p0, p1, width, thick, mat=None, bevel=0.012, up=(0, 0, 1), sag=0.0, seed=0, wob=0.006):
    """Planche de p0 à p1 (axe long), largeur dans le plan défini par `up`, biseautée, légèrement irrégulière."""
    p0, p1 = Vector(p0), Vector(p1)
    L = (p1 - p0).length
    c = (p0 + p1) / 2
    o = F.box(name, (0, 0, 0), (L, width, thick), mat, bevel=bevel, segs=1)
    if bevel:   # chanfrein sur les arêtes vives seulement (pas sur les coupes de flexion)
        o.modifiers["Bevel"].limit_method = "ANGLE"
    # subdivisions dans la longueur pour pouvoir fléchir / trembler
    if sag or wob:
        _cut_long(o, max(2, int(L / 0.25)))
    if sag:
        F.deform(o, lambda v: Vector((v.x, v.y, v.z - sag * (1 - (2 * v.x / L) ** 2))))
    if wob:
        wobble(o, wob, 4.0, seed)
    x = (p1 - p0).normalized()
    u = Vector(up)
    y = u.cross(x)
    if y.length < 1e-6:
        y = Vector((0, 1, 0)).cross(x)
    y.normalize()
    z = x.cross(y)
    R = Matrix((x, y, z)).transposed().to_4x4()
    o.data.transform(Matrix.Translation(c) @ R)
    o.data.update()
    return o


def _cut_long(obj, n):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    xs = [v.co.x for v in bm.verts]
    lo, hi = min(xs), max(xs)
    for i in range(1, n):
        x = lo + (hi - lo) * i / n
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(x, 0, 0), plane_no=(1, 0, 0))
    bm.to_mesh(obj.data)
    bm.free()


def rock(name, center, size, mat=None, seed=0, segs=9, rings=6, rough=0.32, flat_bottom=True, cuts=4):
    """Rocher taillé : ellipsoïde bosselé puis tranché par quelques plans (pans de taille), base au sol."""
    off = Vector((seed * 3.7, seed * 1.9, seed * 2.3))

    def bump(p):
        n = noise.noise(p * 1.3 + off)
        return p * (1 + rough * n)
    o = F.ellipsoid(name, center, size, mat, segs=segs, rings=rings, deform=bump)
    # pans de taille : on écrase les sommets au-delà de quelques plans tangents (facettes franches)
    c = Vector(center)
    for k in range(cuts):
        a = seed * 1.3 + k * 2.39996
        nrm = Vector((math.cos(a) * 0.9, math.sin(a) * 0.9, 0.55 + 0.35 * math.sin(seed + k))).normalized()
        d = 0.78 * (abs(nrm.x) * size[0] + abs(nrm.y) * size[1] + abs(nrm.z) * size[2]) / (abs(nrm.x) + abs(nrm.y) + abs(nrm.z))

        def cut(v, nrm=nrm, d=d):
            e = (v - c).dot(nrm) - d
            return v - nrm * e if e > 0 else v
        F.deform(o, cut)
    if flat_bottom:
        F.deform(o, lambda v: Vector((v.x, v.y, max(v.z, 0.0))))
    for p in o.data.polygons:
        p.use_smooth = False   # taille de pierre : facettes nettes, reflets d'arêtes à la cuisson
    return o


def blob(name, center, radii, mat=None, seed=0, lumps=0.22, segs=14, rings=9, subsurf=1):
    """Masse végétale (feuillage, buisson) : ellipsoïde à bosses arrondies, lissé."""
    off = Vector((seed * 2.1, seed * 4.3, seed * 1.7))

    def lump(p):
        n = noise.noise(p * 2.2 + off)
        return p * (1 + lumps * n)
    return F.ellipsoid(name, center, radii, mat, segs=segs, rings=rings, deform=lump, subsurf=subsurf)


def rotated(objs, rot=(0, 0, 0), pivot=(0, 0, 0), offset=(0, 0, 0)):
    """Tourne/translate des pièces déjà construites (alias lisible de figurine.transform)."""
    return F.transform(objs, pivot, rot, offset)


def array_around(fn, n, radius, z=0.0, phase=0.0):
    """Appelle fn(i, x, y, angle) pour n positions sur un cercle ; renvoie la liste à plat des pièces."""
    out = []
    for i in range(n):
        a = phase + 2 * math.pi * i / n
        r = fn(i, math.cos(a) * radius, math.sin(a) * radius, a)
        out.extend(r if isinstance(r, (list, tuple)) else [r])
    return out


# ------------------------------------------------------------------------------------------ assemblage de famille

SPACING = 6.0   # écart entre objets pendant la cuisson commune (l'occlusion ne doit pas traverser)


def _join_item(name, objs, coll):
    obj = F.join_export(name, objs, coll, None)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    # Ombrage : faces lisses, arêtes vives au-delà de 40° (biseaux arrondis, faces planes nettes).
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        e.smooth = (not e.is_boundary) and e.calc_face_angle(math.pi) < math.radians(40)
    bm.to_mesh(obj.data)
    bm.free()
    return obj


def run_kit(kit, items, root, *, tex_res=1024, meta=None, review=True, occl_dist=0.09, samples=24,
            ref_figurine="CH_GerardDev", cols=None, item_meta=None, pivots=None):
    """Construit une famille : items = {nom: fonction() -> [objets]} (ordre conservé).

    Écrit : export/<kit>.glb (un nœud par objet, un matériau, une texture), source/<kit>.blend (texture
    empaquetée), textures/T_<kit>_BaseColor.png, review/<kit>_{jeu,face}.png, asset-manifest.json.
    pivots : {nom: (x, y, z)} pour un objet animé par le jeu (origine du nœud en ce point, Blender Z haut).
    """
    t0 = time.time()
    F.reset()
    F.parts_collection()
    exp = F.collection("EXPORT")
    joined, info = [], {}
    for i, (name, fn) in enumerate(items.items()):
        before = set(bpy.data.objects)
        objs = fn()
        objs = [o for o in objs if o is not None]
        assert objs, f"{name} : aucune pièce"
        # pièces créées mais non renvoyées : erreur fréquente, on la signale
        stray = [o.name for o in bpy.data.objects if o not in before and o not in objs and o.type == "MESH"]
        if stray:
            print(f"ATTENTION {name} : pièces non renvoyées ignorées : {stray[:8]}")
        tris_parts = F.tris_by_part(objs)
        o = _join_item(name, objs, exp)
        mn, mx = F.bounds(o)
        n = sum(len(p.vertices) - 2 for p in o.data.polygons)
        o.data.name = name
        info[name] = {"triangles": n, "bounds_blender_zup": {"min": mn, "max": mx},
                      "height": round(mx[2] - mn[2], 4), "footprint_xy": [round(mx[0] - mn[0], 3), round(mx[1] - mn[1], 3)],
                      "z_min": mn[2], "parts": len(tris_parts)}
        if item_meta and name in item_meta:
            info[name].update(item_meta[name])
        o.data.transform(Matrix.Translation((i * SPACING, 0, 0)))
        joined.append(o)
        # pièces sources masquées (conservées dans le .blend)
    # objet de cuisson unique : un atlas pour toute la famille
    bm = bmesh.new()
    ranges = []
    for o in joined:
        a = len(bm.faces)
        bm.from_mesh(o.data)
        ranges.append((a, len(bm.faces)))
    me = bpy.data.meshes.new(kit + "_bake")
    bm.to_mesh(me)
    bm.free()
    # matériaux : reconstruire les slots communs
    mats, slot_of = [], {}
    for o in joined:
        for m in o.data.materials:
            if m.name not in slot_of:
                slot_of[m.name] = len(mats)
                mats.append(m)
    me.materials.clear()
    for m in mats:
        me.materials.append(m)
    fi = 0
    for o in joined:
        local = [slot_of[m.name] for m in o.data.materials]
        for p in o.data.polygons:
            me.polygons[fi].material_index = local[p.material_index] if local else 0
            fi += 1
    bake = bpy.data.objects.new(kit + "_bake", me)
    exp.objects.link(bake)
    for o in joined:
        me_old = o.data
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(me_old)
    F.unwrap(bake, margin=0.003)
    bpy.context.view_layer.update()
    F.vertex_occlusion(bake, dist=occl_dist)
    img, tex_path = _bake(bake, kit, tex_res, os.path.join(root, "textures"), samples)
    mat = F.delivery_material(bake, kit, img)
    # découpe par objet, retour à l'origine
    items_out = []
    src = bake.data
    for i, (name, (a, b)) in enumerate(zip(items.keys(), ranges)):
        bm = bmesh.new()
        bm.from_mesh(src)
        bm.faces.ensure_lookup_table()
        dead = [f for k, f in enumerate(bm.faces) if not (a <= k < b)]
        bmesh.ops.delete(bm, geom=dead, context="FACES")
        bmesh.ops.translate(bm, verts=bm.verts, vec=(-i * SPACING, 0, 0))
        m2 = bpy.data.meshes.new(name)
        bm.to_mesh(m2)
        bm.free()
        m2.materials.clear()
        m2.materials.append(mat)
        o = bpy.data.objects.new(name, m2)
        if pivots and name in pivots:
            pv = Vector(pivots[name])
            m2.transform(Matrix.Translation(-pv))
            o.location = pv
        exp.objects.link(o)
        items_out.append(o)
    bake_me = bake.data
    bpy.data.objects.remove(bake)
    bpy.data.meshes.remove(bake_me)
    F.PARTS.hide_render = True
    F.PARTS.hide_viewport = True
    img.pack()
    src_path = os.path.join(root, "source", f"{kit}.blend")
    os.makedirs(os.path.dirname(src_path), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=src_path, compress=True)
    glb = _export(items_out, os.path.join(root, "export", f"{kit}.glb"))
    total = sum(v["triangles"] for v in info.values())
    manifest = {
        "asset_name": kit,
        "direction_artistique": "V2 livre illustré + figurines peintes (docs/22 du dépôt formateur)",
        "status": "review",
        "technical": {
            "format": "glTF 2.0 binaire (GLB) autonome, sans extension, sans Draco ni meshopt",
            "bytes": os.path.getsize(glb), "sha256": F.sha256(glb),
            "nodes": list(items.keys()), "meshes": len(items_out), "materials": 1, "textures": 1,
            "triangles_total": total,
            "texture": {"name": f"T_{kit}_BaseColor", "role": "baseColor (sRGB), atlas de la famille", "px": [tex_res, tex_res],
                        "embedded_format": "JPEG", "png_source_bytes": os.path.getsize(tex_path)},
            "pbr": {"metallic": 0.0, "roughness": 0.88, "normal_map": False},
            "origin": "au sol (z = 0), centre de l'empreinte de chaque objet",
            "orientation": {"blender": "Z haut, face avant -Y", "gltf_threejs": "Y haut, face avant +Z", "node_transform": "identité"},
        },
        "items": info,
        "provenance": {
            "method": "géométrie et peinture 100 % procédurales (bpy), cuisson Cycles « Emit » en un atlas couleur",
            "external_assets": [], "generators": [], "network": False,
            "build_script": "build/build.py + ../_kit/kit.py + ../_figurines/figurine.py",
            "blender": bpy.app.version_string, "license": "original, produit pour GuildOps (même licence que le dépôt)",
        },
        "build_seconds": None,
    }
    if meta:
        manifest.update(meta)
    if review:
        manifest["review"] = review_sheet(kit, items_out, root, ref_figurine, cols)
    manifest["build_seconds"] = round(time.time() - t0, 1)
    F.write_json(os.path.join(root, "asset-manifest.json"), manifest)
    print("KIT", kit, "objets", len(items_out), "tris", total, "octets", manifest["technical"]["bytes"])
    for k, v in info.items():
        print(f"  {k:28s} {v['triangles']:6d} tris  h={v['height']:.2f}  emprise={v['footprint_xy']}  zmin={v['z_min']}")
    return items_out, manifest


def _bake(obj, kit, res, tex_dir, samples):
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.device = "CPU"
    s.cycles.samples = samples
    img = bpy.data.images.new(f"T_{kit}_BaseColor", res, res, alpha=False)
    img.colorspace_settings.name = "sRGB"
    for slot in obj.material_slots:
        nt = slot.material.node_tree
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = img
        nt.nodes.active = n
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.bake(type="EMIT", margin=4, use_clear=True)
    obj.data.attributes.remove(obj.data.attributes["occl"])
    os.makedirs(tex_dir, exist_ok=True)
    path = os.path.join(tex_dir, f"T_{kit}_BaseColor.png")
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    return img, path


def _export(objs, path, quality=84):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True,
                              export_yup=True, export_texcoords=True, export_normals=True,
                              export_materials="EXPORT", export_image_format="JPEG",
                              export_jpeg_quality=quality, export_image_quality=quality,
                              export_animations=False, export_cameras=False, export_lights=False,
                              export_extras=False)
    return path


# ------------------------------------------------------------------------------------------ planche de contrôle

def review_sheet(kit, objs, root, ref_figurine="CH_GerardDev", cols=None):
    """Tous les objets de la famille en grille + une figurine pour l'échelle ; caméra du jeu et face."""
    F.look_dev_world()
    out = os.path.join(root, "review")
    os.makedirs(out, exist_ok=True)
    n = len(objs)
    cols = cols or max(3, math.ceil(math.sqrt(n * 1.6)))
    sizes = [max(F.bounds(o)[1][0] - F.bounds(o)[0][0], F.bounds(o)[1][1] - F.bounds(o)[0][1], 0.5) for o in objs]
    cell = max(1.1, min(max(sizes) * 1.15, 4.0))
    for i, o in enumerate(objs):
        r, c = divmod(i, cols)
        o.location = (c * cell, r * cell * 1.15, 0)
    rows = math.ceil(n / cols)
    ref = os.path.join(REPO, "public", "models", ref_figurine + ".glb")
    if ref_figurine and os.path.exists(ref):
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=ref)
        for o in bpy.data.objects:
            if o not in before and o.parent is None:
                o.location = (-cell * 0.9, 0, 0)
    # sol de revue (herbe du jeu) pour juger les contrastes
    bpy.ops.mesh.primitive_plane_add(size=1, location=((cols - 1) * cell / 2 - cell * 0.45, (rows - 1) * cell * 0.575, 0))
    g = bpy.context.active_object
    g.scale = (cols * cell + cell * 2.5, rows * cell * 1.15 + cell * 2, 1)
    gm = bpy.data.materials.new("review_ground")
    gm.use_nodes = True
    bsdf = next(nd for nd in gm.node_tree.nodes if nd.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = rgba(hex3("#63865a"))
    bsdf.inputs["Roughness"].default_value = 0.95
    g.data.materials.append(gm)
    w = cols * cell + cell
    h = rows * cell * 1.15
    c = ((cols - 1) * cell / 2 - cell * 0.45, (rows - 1) * cell * 0.575, 0.4)
    files = {}
    for k, (az, el) in {"jeu": (45, F.GAME_EL), "face": (0, 12)}.items():
        span = max(w, h * 1.3) * 1.05
        cam = F.camera("CAM_" + k, c, az, el, 60, ortho=span)
        res = (1600, int(1600 * 0.72))
        files[k] = F.render(os.path.join(out, f"{kit}_{k}.png"), cam, res, samples=48, transparent=False)
    return {k: os.path.relpath(v, root) for k, v in files.items()}
