"""Bibliothèque partagée des figurines GuildOps (DA V2, docs/22 du dépôt formateur).

Livre illustré + figurines peintes : mid-poly stylisé, volumes sculptés par lofts et ellipsoïdes,
couleurs peintes (variations de touche, éclaircissement zénithal doux, assombrissement des creux)
cuites dans UNE texture couleur, un seul matériau mat par personnage.

Aucune ressource externe : géométrie et peinture sont entièrement procédurales, puis cuites (bake
Cycles « Emit ») en texture compatible glTF. Lumière du jeu inchangée : la cuisson ne contient aucune
ombre directionnelle, seulement des nuances de peinture et une occlusion douce (creux).

Conventions (docs/16, art-direction-brief.md) : 1 u = 1 case, Z haut, face avant -Y (+Z glTF),
origine au sol au centre de l'empreinte, transformations appliquées.
"""
import hashlib
import json
import math
import os

import bmesh
import bpy
from mathutils import Matrix, Vector

# ------------------------------------------------------------------------------------------ couleurs

def lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex3(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def mix3(a, b, t):
    return tuple(a[i] * (1 - t) + b[i] * t for i in range(3))


def rgba(c):
    return (lin(c[0]), lin(c[1]), lin(c[2]), 1.0)


WARM_LIGHT = hex3("#FFF1D2")
COOL_DARK = hex3("#2B2140")

# ------------------------------------------------------------------------------------------ scène

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.unit_settings.system = "METRIC"
    s.unit_settings.scale_length = 1.0
    return s


def collection(name):
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(c)
    return c


PARTS = None


def parts_collection():
    global PARTS
    PARTS = collection("PARTS")
    return PARTS


def link(obj):
    (PARTS or bpy.context.scene.collection).objects.link(obj)
    return obj


def from_bmesh(name, bm, mat=None, smooth=True, subsurf=0):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    link(obj)
    if mat:
        obj.data.materials.append(mat)
    if subsurf:
        m = obj.modifiers.new("Subsurf", "SUBSURF")
        m.levels = m.render_levels = subsurf
    return obj


# ------------------------------------------------------------------------------------------ matériaux peints

MATS = {}


def paint(name, base, dark=None, light=None, strokes=0.22, noise=7.0, zen=0.28, ao=0.55, flat=False):
    """Matériau « peint à la main » (pour la cuisson uniquement).

    base/dark/light : hex sRGB. strokes : amplitude des touches (variation de couleur), noise :
    échelle des touches (1/u), zen : éclaircissement des faces tournées vers le haut (lumière
    zénithale des figurines, sans direction horizontale), ao : assombrissement des creux.
    flat : couleur pure (yeux, pupilles).
    """
    b = hex3(base)
    d = hex3(dark) if dark else mix3(tuple(x * 0.55 for x in b), COOL_DARK, 0.25)
    l = hex3(light) if light else mix3(b, WARM_LIGHT, 0.42)
    m = bpy.data.materials.new("P_" + name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    N = nt.nodes.new
    out = N("ShaderNodeOutputMaterial")
    em = N("ShaderNodeEmission")
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    m["base"] = base
    if flat:
        em.inputs["Color"].default_value = rgba(b)
        MATS[name] = m
        return m
    tc = N("ShaderNodeTexCoord")
    # touches : bruit étiré (coups de pinceau) + bruit fin
    mp = N("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.0, 1.0, 1.8)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nz = N("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = noise
    nz.inputs["Detail"].default_value = 2.0
    nz.inputs["Distortion"].default_value = 0.35
    nt.links.new(mp.outputs[0], nz.inputs["Vector"])
    ramp = N("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.interpolation = "EASE"
    cr.elements[0].position = 0.30
    cr.elements[0].color = rgba(mix3(b, d, strokes))
    cr.elements[1].position = 0.70
    cr.elements[1].color = rgba(mix3(b, l, strokes))
    mid = cr.elements.new(0.5)
    mid.color = rgba(b)
    nt.links.new(nz.outputs["Fac"], ramp.inputs["Fac"])
    col = ramp.outputs["Color"]
    # zénithal : normale Z -> éclaircit le haut, assombrit le dessous (doux, sans azimut)
    geo = N("ShaderNodeNewGeometry")
    sep = N("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Normal"], sep.inputs[0])
    up = N("ShaderNodeMapRange")
    up.inputs["From Min"].default_value = 0.1
    up.inputs["From Max"].default_value = 1.0
    up.inputs["To Min"].default_value = 0.0
    up.inputs["To Max"].default_value = zen
    nt.links.new(sep.outputs["Z"], up.inputs["Value"])
    mixu = N("ShaderNodeMixRGB")
    mixu.blend_type = "MIX"
    mixu.inputs[2].default_value = rgba(l)
    nt.links.new(up.outputs[0], mixu.inputs["Fac"])
    nt.links.new(col, mixu.inputs[1])
    dn = N("ShaderNodeMapRange")
    dn.inputs["From Min"].default_value = -0.2
    dn.inputs["From Max"].default_value = -1.0
    dn.inputs["To Min"].default_value = 0.0
    dn.inputs["To Max"].default_value = zen * 0.9
    nt.links.new(sep.outputs["Z"], dn.inputs["Value"])
    mixd = N("ShaderNodeMixRGB")
    mixd.inputs[2].default_value = rgba(d)
    nt.links.new(dn.outputs[0], mixd.inputs["Fac"])
    nt.links.new(mixu.outputs[0], mixd.inputs[1])
    # creux : occlusion locale par sommet (attribut « occl », calculé par vertex_occlusion sur la
    # pièce jointe) ; l'AO de Cycles en cuisson dessinait les facettes (vérifié, voir README)
    aon = N("ShaderNodeAttribute")
    aon.attribute_type = "GEOMETRY"
    aon.attribute_name = "occl"
    sc = N("ShaderNodeMath")
    sc.operation = "MULTIPLY"
    sc.inputs[1].default_value = ao
    sc.use_clamp = True
    nt.links.new(aon.outputs["Fac"], sc.inputs[0])
    mixa = N("ShaderNodeMixRGB")
    mixa.inputs[2].default_value = rgba(d)
    nt.links.new(sc.outputs[0], mixa.inputs["Fac"])
    nt.links.new(mixd.outputs[0], mixa.inputs[1])
    nt.links.new(mixa.outputs[0], em.inputs["Color"])
    MATS[name] = m
    return m


# ------------------------------------------------------------------------------------------ géométrie

def _frame(tangent, ref):
    t = tangent.normalized()
    x = (ref - t * ref.dot(t))
    if x.length < 1e-6:
        x = Vector((1, 0, 0)) if abs(t.x) < 0.9 else Vector((0, 1, 0))
        x = x - t * x.dot(t)
    x.normalize()
    y = t.cross(x)
    return x, y


def sweep(name, pts, radii, mat=None, segs=16, caps=(True, True), subsurf=1, shape=None,
          ref=Vector((1, 0, 0)), twist=0.0, smooth=True):
    """Tube le long d'une polyligne (repère transporté), sections elliptiques (rx, ry).

    shape(i, theta) -> facteur radial optionnel (aplatissements, plis sculptés).
    Pour une pièce verticale, rx suit X et ry suit Y (ref = X).
    """
    pts = [Vector(p) for p in pts]
    radii = [(r, r) if isinstance(r, (int, float)) else r for r in radii]
    bm = bmesh.new()
    rings = []
    prev_x = ref
    n = len(pts)
    for i, p in enumerate(pts):
        if i == 0:
            t = pts[1] - pts[0]
        elif i == n - 1:
            t = pts[-1] - pts[-2]
        else:
            t = (pts[i + 1] - pts[i]).normalized() + (pts[i] - pts[i - 1]).normalized()
        x, y = _frame(t, prev_x)
        prev_x = x
        rx, ry = radii[i]
        ring = []
        for k in range(segs):
            a = 2 * math.pi * k / segs + twist * i
            f = shape(i, a) if shape else 1.0
            ring.append(bm.verts.new(p + x * math.cos(a) * rx * f + y * math.sin(a) * ry * f))
        rings.append(ring)
    for i in range(n - 1):
        a, b = rings[i], rings[i + 1]
        for k in range(segs):
            bm.faces.new((a[k], a[(k + 1) % segs], b[(k + 1) % segs], b[k]))
    for idx, cap in ((0, caps[0]), (n - 1, caps[1])):
        if not cap:
            continue
        ring = rings[idx]
        c = bm.verts.new(sum((v.co for v in ring), Vector()) / segs + (pts[idx] - pts[1 if idx == 0 else -2]).normalized() * 0.0)
        for k in range(segs):
            f = (ring[k], ring[(k + 1) % segs], c) if idx == n - 1 else (ring[(k + 1) % segs], ring[k], c)
            bm.faces.new(f)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return from_bmesh(name, bm, mat, smooth, subsurf)


def loft(name, sections, mat=None, segs=16, caps=(True, True), subsurf=1, shape=None):
    """Loft vertical : sections = [(z, rx, ry, cx, cy)] (cx, cy facultatifs)."""
    pts, radii = [], []
    for s in sections:
        z, rx, ry = s[:3]
        cx = s[3] if len(s) > 3 else 0.0
        cy = s[4] if len(s) > 4 else 0.0
        pts.append((cx, cy, z))
        radii.append((rx, ry))
    return sweep(name, pts, radii, mat, segs, caps, subsurf, shape)


def ellipsoid(name, center, radii, mat=None, segs=16, rings=10, rot=(0, 0, 0), subsurf=0, deform=None):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1.0)
    R = Matrix.LocRotScale(Vector(center), Matrix.Rotation(0, 3, "X").to_quaternion(), Vector((1, 1, 1)))
    from mathutils import Euler
    rotm = Euler(rot, "XYZ").to_matrix()
    for v in bm.verts:
        p = Vector((v.co.x * radii[0], v.co.y * radii[1], v.co.z * radii[2]))
        if deform:
            p = deform(p)
        v.co = rotm @ p + Vector(center)
    return from_bmesh(name, bm, mat, True, subsurf)


def box(name, center, size, mat=None, bevel=0.0, segs=2, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    from mathutils import Euler
    rotm = Euler(rot, "XYZ").to_matrix()
    for v in bm.verts:
        v.co = rotm @ Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2])) + Vector(center)
    obj = from_bmesh(name, bm, mat, True, 0)
    if bevel:
        m = obj.modifiers.new("Bevel", "BEVEL")
        m.width = bevel
        m.segments = segs
        m.limit_method = "NONE"
    return obj


def cylinder(name, p0, p1, r, mat=None, segs=16, bevel=0.0, r1=None):
    """Cylindre (ou tronc de cône) de p0 à p1, arêtes biseautées (chanfrein lisse)."""
    r1 = r if r1 is None else r1
    p0, p1 = Vector(p0), Vector(p1)
    if bevel:
        d = (p1 - p0).normalized() * bevel
        pts = [p0, p0 + d * 0.15, p0 + d, p1 - d, p1 - d * 0.15, p1]
        rr = [r - bevel, r - bevel * 0.15, r, r1, r1 - bevel * 0.15, r1 - bevel]
        return sweep(name, pts, rr, mat, segs, (True, True), 0)
    return sweep(name, [p0, p1], [r, r1], mat, segs, (True, True), 0)


def torus(name, center, R, r, mat=None, segs=24, rsegs=8, rot=(0, 0, 0), scale=(1, 1, 1)):
    bm = bmesh.new()
    from mathutils import Euler
    rotm = Euler(rot, "XYZ").to_matrix()
    rings = []
    for i in range(segs):
        a = 2 * math.pi * i / segs
        ring = []
        for j in range(rsegs):
            b = 2 * math.pi * j / rsegs
            p = Vector(((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), r * math.sin(b)))
            p = Vector((p.x * scale[0], p.y * scale[1], p.z * scale[2]))
            ring.append(bm.verts.new(rotm @ p + Vector(center)))
        rings.append(ring)
    for i in range(segs):
        a, b = rings[i], rings[(i + 1) % segs]
        for j in range(rsegs):
            bm.faces.new((a[j], b[j], b[(j + 1) % rsegs], a[(j + 1) % rsegs]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return from_bmesh(name, bm, mat, True, 0)


def deform(obj, fn):
    for v in obj.data.vertices:
        v.co = fn(v.co.copy())
    obj.data.update()
    return obj


def mirror(obj, name=None):
    """Copie miroir en X (pièces gauche/droite), normales corrigées."""
    me = obj.data.copy()
    for v in me.vertices:
        v.co.x = -v.co.x
    me.flip_normals()
    o = obj.copy()
    o.data = me
    o.name = name or obj.name.replace(".L", ".R")
    link(o)
    return o


# ------------------------------------------------------------------------------------------ assemblage, cuisson

def tri_count(obj):
    deps = bpy.context.evaluated_depsgraph_get()
    me = obj.evaluated_get(deps).to_mesh()
    n = sum(len(p.vertices) - 2 for p in me.polygons)
    obj.evaluated_get(deps).to_mesh_clear()
    return n


def tris_by_part(objs):
    return {o.name: tri_count(o) for o in objs}


def join_export(asset, objs, export_coll, target_tris=None):
    """Copie évaluée (modificateurs appliqués) de toutes les pièces, jointe en un seul objet."""
    deps = bpy.context.evaluated_depsgraph_get()
    copies = []
    for o in objs:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(deps))
        me.transform(o.matrix_world)
        c = bpy.data.objects.new(o.name + "_x", me)
        export_coll.objects.link(c)
        copies.append(c)
    bpy.ops.object.select_all(action="DESELECT")
    for c in copies:
        c.select_set(True)
    bpy.context.view_layer.objects.active = copies[0]
    bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    obj.name = asset
    obj.data.name = asset
    # triangulation verrouillée avant UV et cuisson : l'ombrage ne change plus ensuite
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    # ancrage au sol garanti : la subdivision fait déborder les semelles sous z = 0 ; on les aplatit
    for v in bm.verts:
        if v.co.z < 0:
            v.co.z = 0.0
    bmesh.ops.triangulate(bm, faces=bm.faces, quad_method="BEAUTY", ngon_method="BEAUTY")
    bm.to_mesh(obj.data)
    bm.free()
    obj["tris_before_decimate"] = len(obj.data.polygons)
    if target_tris and len(obj.data.polygons) > target_tris:
        # réduction contrôlée (collapse) des surfaces lisses subdivisées ; silhouettes vérifiées en revue
        m = obj.modifiers.new("Decimate", "DECIMATE")
        m.decimate_type = "COLLAPSE"
        m.ratio = target_tris / len(obj.data.polygons)
        m.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=m.name)
    return obj


def vertex_occlusion(obj, dist=0.07, rays=32, offset=0.0015):
    """Occlusion ambiante par sommet (0 = dégagé, 1 = enfoui), stockée dans l'attribut « occl ».

    Rayons en demi-sphère (pondération cosinus) depuis chaque sommet, décalés le long de la normale
    lissée ; un impact plus proche que dist assombrit, linéairement avec la distance. Lisse par
    construction (interpolé entre sommets) : ni facettes ni bruit d'échantillonnage.
    """
    from mathutils.bvhtree import BVHTree
    me = obj.data
    bvh = BVHTree.FromPolygons([v.co for v in me.vertices], [p.vertices for p in me.polygons])
    golden = math.pi * (3 - math.sqrt(5))
    dirs = []
    for k in range(rays):   # spirale de Fibonacci sur la demi-sphère, pondération cosinus
        r = math.sqrt((k + 0.5) / rays)
        a = k * golden
        dirs.append(Vector((r * math.cos(a), r * math.sin(a), math.sqrt(max(0.0, 1 - r * r)))))
    occl = []
    for v in me.vertices:
        n = v.normal
        x, y = _frame(n, Vector((1, 0, 0)))
        o = v.co + n * offset
        acc = 0.0
        for d in dirs:
            w = x * d.x + y * d.y + n * d.z
            hit = bvh.ray_cast(o, w, dist)
            if hit[0] is not None:
                acc += 1 - hit[3] / dist
        occl.append(min(1.0, acc / rays * 1.6))
    attr = me.attributes.get("occl") or me.attributes.new("occl", "FLOAT", "POINT")
    attr.data.foreach_set("value", occl)
    return occl


def unwrap(obj, margin=0.004):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(78), island_margin=margin, area_weight=0.0, scale_to_bounds=False)
    # rangement déterministe (boîtes englobantes, sans rotation) : deux constructions = même GLB
    bpy.ops.uv.pack_islands(margin=margin, rotate=False, shape_method="AABB")
    bpy.ops.object.mode_set(mode="OBJECT")


def bake_color(obj, asset, res, tex_dir, samples=8):
    s = bpy.context.scene
    try:
        s.render.engine = "CYCLES"
    except TypeError as e:
        raise RuntimeError(str(e))
    s.cycles.device = "CPU"
    s.cycles.samples = samples
    img = bpy.data.images.new(f"T_{asset}_BaseColor", res, res, alpha=False)
    img.colorspace_settings.name = "sRGB"
    for slot in obj.material_slots:
        nt = slot.material.node_tree
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = img
        nt.nodes.active = n
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    vertex_occlusion(obj)
    bpy.ops.object.bake(type="EMIT", margin=6, use_clear=True)
    obj.data.attributes.remove(obj.data.attributes["occl"])   # rien d'autre que la texture n'est livré
    os.makedirs(tex_dir, exist_ok=True)
    path = os.path.join(tex_dir, f"T_{asset}_BaseColor.png")
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    return img, path


def delivery_material(obj, asset, img, roughness=0.88):
    """Un seul matériau glTF : Principled mat, texture couleur cuite, métal 0."""
    m = bpy.data.materials.new(f"M_{asset}")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = 0.0
    # spéculaire laissé par défaut : le modifier ajoute KHR_materials_specular (contrat : sans extension)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.interpolation = "Linear"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    obj.data.materials.clear()
    obj.data.materials.append(m)
    for p in obj.data.polygons:
        p.material_index = 0
    return m


def export_glb(obj, path, quality=84):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True,
                              export_yup=True, export_texcoords=True, export_normals=True,
                              export_materials="EXPORT", export_image_format="JPEG",
                              export_jpeg_quality=quality, export_image_quality=quality,
                              export_animations=False, export_cameras=False, export_lights=False,
                              export_extras=False)
    return path


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        h.update(f.read())
    return h.hexdigest()


def bounds(obj):
    vs = [obj.matrix_world @ v.co for v in obj.data.vertices]
    mn = [min(v[i] for v in vs) for i in range(3)]
    mx = [max(v[i] for v in vs) for i in range(3)]
    return [round(x, 4) for x in mn], [round(x, 4) for x in mx]


# ------------------------------------------------------------------------------------------ rendus de revue

def look_dev_world(strength=1.0):
    """Éclairage de revue proche du jeu : ciel #fff4dc / sol #3b5a3a + soleil chaud (Three.js)."""
    s = bpy.context.scene
    w = bpy.data.worlds.new("W_review")
    s.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Incoming"], sep.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = rgba(hex3("#3b5a3a"))
    ramp.color_ramp.elements[1].color = rgba(hex3("#fff4dc"))
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = -1
    mr.inputs["From Max"].default_value = 1
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    nt.links.new(mr.outputs[0], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs[0], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.85 * strength
    sun = bpy.data.lights.new("SUN_review", "SUN")
    sun.energy = 3.2 * strength
    sun.color = tuple(lin(c) for c in hex3("#ffe2b0"))
    sun.angle = math.radians(8)
    so = bpy.data.objects.new("SUN_review", sun)
    s.collection.objects.link(so)
    # soleil du jeu : position (8, 14, 6) environ par rapport à la cible, -> vient de -X à l'écran
    so.rotation_euler = (math.radians(50), 0, math.radians(-140))
    s.view_settings.view_transform = "Standard"
    s.view_settings.look = "None"
    return so


def camera(name, target, az_deg, el_deg, dist, ortho=None, lens=50):
    cam = bpy.data.cameras.new(name)
    if ortho:
        cam.type = "ORTHO"
        cam.ortho_scale = ortho
    else:
        cam.lens = lens
    o = bpy.data.objects.new(name, cam)
    bpy.context.scene.collection.objects.link(o)
    az, el = math.radians(az_deg), math.radians(el_deg)
    # az 0 = face (-Y), az 90 = profil droit du personnage (+X... vue depuis -X?)
    t = Vector(target)
    d = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
    o.location = t + d * dist
    o.rotation_euler = (t - o.location).to_track_quat("-Z", "Y").to_euler()
    cam.clip_end = 100
    return o


def render(path, cam, res=(768, 768), samples=64, transparent=True):
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.device = "CPU"
    s.cycles.samples = samples
    s.cycles.use_denoising = True
    s.render.resolution_x, s.render.resolution_y = res
    s.render.film_transparent = transparent
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGBA"
    s.camera = cam
    s.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return path


def write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)


# ------------------------------------------------------------------------------------------ pipeline complet

VIEWS = {  # az (0 = face, 90 = profil droit du personnage vu de +X), élévation
    "face": (0, 4), "profil": (90, 4), "dos": (180, 4), "trois-quarts": (35, 14),
}
GAME_EL = math.degrees(math.atan(1 / math.sqrt(2)))   # 35,26° : le jeu tourne le modèle face caméra


def run(asset, build, root, *, height_hint, tex_res=1024, portrait_target=None, portrait_cam=(18, 6, 2.2), meta=None, renders=True, target_tris=10000):
    """build() crée les pièces dans PARTS et renvoie la liste des objets à exporter."""
    import time
    t0 = time.time()
    reset()
    parts_collection()
    objs = build()
    tris_parts = tris_by_part(objs)
    src = os.path.join(root, "source", f"{asset}.blend")
    os.makedirs(os.path.dirname(src), exist_ok=True)
    exp = collection("EXPORT")
    obj = join_export(asset, objs, exp, target_tris)
    unwrap(obj)
    img, tex_path = bake_color(obj, asset, tex_res, os.path.join(root, "textures"))
    delivery_material(obj, asset, img)
    PARTS.hide_render = True
    PARTS.hide_viewport = True
    img.pack()   # source autonome : la texture cuite voyage avec le .blend
    bpy.ops.wm.save_as_mainfile(filepath=src, compress=True)
    glb = export_glb(obj, os.path.join(root, "export", f"{asset}.glb"))
    mn, mx = bounds(obj)
    tris = sum(len(p.vertices) - 2 for p in obj.data.polygons)
    manifest = {
        "asset_name": asset,
        "direction_artistique": "V2 livre illustré + figurines peintes (docs/22 du dépôt formateur)",
        "status": "review",
        "technical": {
            "format": "glTF 2.0 binaire (GLB) autonome, sans extension, sans Draco ni meshopt",
            "bytes": os.path.getsize(glb), "sha256": sha256(glb),
            "triangles": tris, "triangles_before_decimate": obj["tris_before_decimate"], "decimate_target": target_tris, "triangles_by_part_source": tris_parts,
            "vertices_blender": len(obj.data.vertices),
            "meshes": 1, "materials": 1, "draw_calls": 1,
            "textures": [{"name": f"T_{asset}_BaseColor", "role": "baseColor (sRGB)", "px": [tex_res, tex_res],
                          "embedded_format": "JPEG", "png_source_bytes": os.path.getsize(tex_path)}],
            "pbr": {"metallic": 0.0, "roughness": 0.88, "normal_map": False},
            "bounds_blender_zup": {"min": mn, "max": mx},
            "height": round(mx[2] - mn[2], 4),
            "height_hint": height_hint,
            "origin": "au sol (z = 0), centre de l'empreinte entre les pieds",
            "orientation": {"blender": "Z haut, face avant -Y", "gltf_threejs": "Y haut, face avant +Z (conversion par l'exporteur)", "node_transform": "identité"},
            "rig": None, "animations": 0,
        },
        "provenance": {
            "method": "géométrie et peinture 100 % procédurales (bpy), cuisson Cycles « Emit » de la peinture en texture couleur",
            "external_assets": [], "generators": [], "network": False,
            "build_script": "build/build.py + ../_figurines/figurine.py",
            "blender": bpy.app.version_string,
        },
        "build_seconds": round(time.time() - t0, 1),
    }
    if meta:
        manifest.update(meta)
    if renders:
        manifest["review"] = review(asset, obj, root, portrait_target, portrait_cam)
    write_json(os.path.join(root, "asset-manifest.json"), manifest)
    print("ASSET", asset, "tris", tris, "bytes", manifest["technical"]["bytes"], "h", manifest["technical"]["height"])
    return obj, manifest


def review(asset, obj, root, portrait_target, portrait_cam=(18, 6, 2.2)):
    look_dev_world()
    mn, mx = bounds(obj)
    h = mx[2] - mn[2]
    c = ((mn[0] + mx[0]) / 2, (mn[1] + mx[1]) / 2, h / 2)
    span = max(h, mx[0] - mn[0], mx[1] - mn[1]) * 1.12
    out = os.path.join(root, "review")
    os.makedirs(out, exist_ok=True)
    files = {}
    for k, (az, el) in VIEWS.items():
        cam = camera("CAM_" + k, c, az, el, 10, ortho=span)
        files[k] = render(os.path.join(out, f"{asset}_{k}.png"), cam, (640, 640))
    # caméra du jeu : orthographique, élévation isométrique ; le jeu oriente le modèle face caméra
    cam = camera("CAM_jeu", c, 0, GAME_EL, 10, ortho=span)
    files["jeu"] = render(os.path.join(out, f"{asset}_jeu.png"), cam, (640, 640))
    if portrait_target:
        t = Vector(portrait_target)
        az, el, dist = portrait_cam
        cam = camera("CAM_portrait", t, az, el, dist, lens=85)
        files["portrait_raw"] = render(os.path.join(out, f"{asset}_portrait_raw.png"), cam, (560, 640), samples=96)
    return {k: os.path.relpath(v, root) for k, v in files.items()}


def transform(objs, pivot=(0, 0, 0), rot=(0, 0, 0), offset=(0, 0, 0)):
    """Tourne un groupe de pièces autour d'un pivot (tête qui se penche, accessoire incliné)."""
    from mathutils import Euler
    M = Matrix.Translation(Vector(pivot) + Vector(offset)) @ Euler(rot, "XYZ").to_matrix().to_4x4() @ Matrix.Translation(-Vector(pivot))
    for o in objs:
        o.data.transform(M)
    return objs


def align(v):
    """Rotation Euler qui aligne l'axe Z local (tore, anneau) sur la direction v."""
    q = Vector(v).normalized().to_track_quat("Z", "Y")
    return tuple(q.to_euler())
