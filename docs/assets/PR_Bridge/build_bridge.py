"""PR_Bridge — pont de la mare, quête « Le pont qui grince » (GuildOps MMO, pipeline Blender docs/16).

Reproductible, sans ressource externe :
  blender --background --factory-startup --python build_bridge.py
Écrit source/PR_Bridge.blend, textures/T_PR_Bridge_Palette.png, export/PR_Bridge.glb.

Conventions (docs/16, identiques à PR_Crate et PR_MayorHat) : 1 unité = 1 case logique, Z haut dans
Blender, palette 4x4 64x64 échantillonnée en « nearest », un seul matériau mat, ombrage plat.
Axe long du pont = Y Blender (Z glTF/Three.js, donc l'axe y logique de la carte) : le jeu le pose
nord-sud au-dessus de la mare. Origine au sol, au centre de l'empreinte.

Deux objets, un seul matériau :
  - PR_Bridge        : culées, longerons, planches, poteaux et main courante (statique) ;
  - PR_Bridge_Plank  : la planche desserrée du milieu, origine en son centre, pour que le jeu la
                       soulève (pont qui grince) ou la remette à plat (fixations resserrées).
Exception d'empreinte assumée (fiche DA : un décor reste dans sa case) : un pont enjambe la mare,
3,6 u de long ; il ne couvre que des cases d'eau (déjà solides), sa case de pied et le bord nord.
Cotes = choix de design, pas de référence image.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
# numpy isolé (Blender 4.0.2 de la distribution, sans numpy : export glTF impossible sinon)
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), ".pydeps"))

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

ASSET = "PR_Bridge"
# Rôles repris de la fiche de direction artistique (assets-3d/art-direction-brief.md).
PALETTE = [
    "#B07F54", "#9F7049", "#A8784F", "#85593A",   # 0-1 dessus de planches (alternés), 2 chant de planche, 3 chant sombre
    "#6E4529", "#8A5C38", "#3B2717", "#B98A5B",   # 4 cadre (longerons, poteaux), 5 dessus du cadre, 6 joint/dessous, 7 biseau main courante
    "#B6ADA0", "#9A9184", "#47464B", "#B8885C",   # 8 pierre (culées), 9 pierre flanc, 10 fer, 11 dessus de la planche desserrée
    "#000000", "#000000", "#000000", "#000000",
]
GRID = 4
LENGTH, WIDTH = 3.6, 0.72          # emprise du tablier (Y, X)
END_Z, RISE = 0.13, 0.20           # hauteur du dessus des planches aux extrémités, flèche de l'arche
PLANKS = 13                        # planches transversales ; la 7e (indice 6) est desserrée
PLANK_T, PLANK_GAP = 0.045, 0.035
POST_H, POST_W = 0.40, 0.07
RAIL = 0.055
SEGMENTS = 8                       # segments des longerons et de la main courante (arche)


def srgb(h):
    h = h.lstrip("#")
    return [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]


def uv_of(i):
    return ((i % GRID + 0.5) / GRID, 1 - (i // GRID + 0.5) / GRID)


def deck_z(y):
    """Dessus des planches le long de l'axe (arche parabolique)."""
    t = y / (LENGTH / 2)
    return END_Z + RISE * (1 - t * t)


def slope(y):
    return -2 * RISE * y / (LENGTH / 2) ** 2


def palette_image(path):
    px, block = 64, 16
    img = bpy.data.images.new(f"T_{ASSET}_Palette", px, px, alpha=False)
    buf = [0.0] * (px * px * 4)
    for i, hx in enumerate(PALETTE):
        r, g, b = srgb(hx)
        cx, cy = i % GRID, i // GRID
        for y in range(px - (cy + 1) * block, px - cy * block):   # rangée 0 en haut de l'image
            for x in range(cx * block, (cx + 1) * block):
                k = (y * px + x) * 4
                buf[k:k + 4] = [r, g, b, 1.0]
    img.pixels[:] = buf
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    img.pack()
    return img


def material(img):
    mat = bpy.data.materials.new(f"M_{ASSET}_Wood")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image, tex.interpolation = img, "Closest"
    bsdf.inputs["Roughness"].default_value = 0.9
    bsdf.inputs["Metallic"].default_value = 0.0
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


class Builder:
    def __init__(self):
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UVMap")

    def quad(self, pts, sw, outward):
        f = self.bm.faces.new([self.bm.verts.new(p) for p in pts])
        f.normal_update()
        if f.normal.dot(Vector(outward)) < 0:
            f.normal_flip()
        for loop in f.loops:
            loop[self.uv].uv = uv_of(sw)

    def box(self, center, size, sw_top, sw_side, sw_bottom=6, rot_x=0.0, skip_bottom=False):
        """Pavé centré, incliné autour de X (suivre l'arche). Faces : dessus, 4 flancs, dessous."""
        cx, cy, cz = center
        hx, hy, hz = (s / 2 for s in size)
        m = Matrix.Translation(Vector(center)) @ Matrix.Rotation(rot_x, 4, "X")
        c = {(i, j, k): m @ Vector((i * hx, j * hy, k * hz)) for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)}
        r = Matrix.Rotation(rot_x, 3, "X")
        up, fwd, side = r @ Vector((0, 0, 1)), r @ Vector((0, 1, 0)), Vector((1, 0, 0))
        self.quad([c[-1, -1, 1], c[1, -1, 1], c[1, 1, 1], c[-1, 1, 1]], sw_top, up)
        if not skip_bottom:
            self.quad([c[-1, -1, -1], c[1, -1, -1], c[1, 1, -1], c[-1, 1, -1]], sw_bottom, -up)
        self.quad([c[-1, -1, -1], c[1, -1, -1], c[1, -1, 1], c[-1, -1, 1]], sw_side, -fwd)
        self.quad([c[-1, 1, -1], c[1, 1, -1], c[1, 1, 1], c[-1, 1, 1]], sw_side, fwd)
        self.quad([c[-1, -1, -1], c[-1, 1, -1], c[-1, 1, 1], c[-1, -1, 1]], sw_side, -side)
        self.quad([c[1, -1, -1], c[1, 1, -1], c[1, 1, 1], c[1, -1, 1]], sw_side, side)

    def arch_beam(self, x, w, h, top_offset, sw_top, sw_side, y0=-LENGTH / 2, y1=LENGTH / 2):
        """Poutre qui suit l'arche : dessus à deck_z(y) + top_offset, section w x h, segments raccordés."""
        ys = [y0 + (y1 - y0) * i / SEGMENTS for i in range(SEGMENTS + 1)]
        for a, b in zip(ys, ys[1:]):
            ta, tb = deck_z(a) + top_offset, deck_z(b) + top_offset
            pts = {(sx, sy, sz): Vector((x + sx * w / 2, yy, (tt if sz > 0 else tt - h)))
                   for sx in (-1, 1) for sy, yy, tt in ((-1, a, ta), (1, b, tb)) for sz in (-1, 1)}
            p = pts
            self.quad([p[-1, -1, 1], p[1, -1, 1], p[1, 1, 1], p[-1, 1, 1]], sw_top, (0, 0, 1))
            self.quad([p[-1, -1, -1], p[1, -1, -1], p[1, 1, -1], p[-1, 1, -1]], 6, (0, 0, -1))
            self.quad([p[-1, -1, -1], p[-1, 1, -1], p[-1, 1, 1], p[-1, -1, 1]], sw_side, (-1, 0, 0))
            self.quad([p[1, -1, -1], p[1, 1, -1], p[1, 1, 1], p[1, -1, 1]], sw_side, (1, 0, 0))
            if a == ys[0]:
                self.quad([p[-1, -1, -1], p[1, -1, -1], p[1, -1, 1], p[-1, -1, 1]], sw_side, (0, -1, 0))
            if b == ys[-1]:
                self.quad([p[-1, 1, -1], p[1, 1, -1], p[1, 1, 1], p[-1, 1, 1]], sw_side, (0, 1, 0))


def plank_geometry(i):
    pitch = LENGTH / PLANKS
    y = -LENGTH / 2 + pitch * (i + 0.5)
    depth = pitch - PLANK_GAP
    angle = math.atan(slope(y))
    center = (0.0, y, deck_z(y) - PLANK_T / 2)
    return center, (WIDTH - 0.04, depth, PLANK_T), angle


LOOSE = PLANKS // 2


def build_static():
    b = Builder()
    # Culées en pierre aux deux bouts (posées au sol, sous l'arrivée des planches).
    for sy in (-1, 1):
        b.box((0, sy * (LENGTH / 2 - 0.12), 0.035), (WIDTH + 0.10, 0.30, 0.07), 8, 9, skip_bottom=True)
    # Longerons sous les planches.
    for x in (-0.24, 0.24):
        b.arch_beam(x, 0.08, 0.08, -PLANK_T, 5, 4)
    # Planches transversales (teintes alternées), sauf la planche desserrée.
    for i in range(PLANKS):
        if i == LOOSE:
            continue
        center, size, angle = plank_geometry(i)
        b.box(center, size, 0 if i % 2 else 1, 2 if i % 3 else 3, rot_x=angle)
    # Poteaux (5 par côté) et main courante qui suit l'arche.
    side_x = WIDTH / 2 - POST_W / 2
    for sx in (-1, 1):
        for k in range(5):
            y = -LENGTH / 2 + 0.12 + (LENGTH - 0.24) * k / 4
            base = deck_z(y) - PLANK_T - 0.08
            top = deck_z(y) + POST_H - 0.02
            b.box((sx * side_x, y, (base + top) / 2), (POST_W, POST_W, top - base), 5, 4)
        b.arch_beam(sx * side_x, RAIL + 0.01, RAIL, POST_H, 7, 4, y0=-LENGTH / 2 + 0.08, y1=LENGTH / 2 - 0.08)
    # Boulons en fer aux pieds des poteaux du milieu (lisibles à taille jeu : 4 cm).
    for sx in (-1, 1):
        b.box((sx * (side_x + POST_W / 2 + 0.012), 0.0, deck_z(0) - PLANK_T - 0.03), (0.025, 0.045, 0.045), 10, 10)
    return b


def build_plank():
    """Planche desserrée, modélisée à plat (état « resserré ») autour de son propre centre."""
    b = Builder()
    center, size, angle = plank_geometry(LOOSE)
    b.box((0, 0, 0), size, 11, 2, rot_x=angle)
    return b, Vector(center)


def to_object(builder, name, mat, location=None):
    bmesh.ops.remove_doubles(builder.bm, verts=builder.bm.verts, dist=1e-5)
    mesh = bpy.data.meshes.new(name)
    builder.bm.to_mesh(mesh)
    builder.bm.free()
    obj = bpy.data.objects.new(name, mesh)
    if location is not None:
        obj.location = location
    bpy.context.scene.collection.objects.link(obj)
    mesh.materials.append(mat)
    for p in mesh.polygons:
        p.use_smooth = False
    return obj


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    img = palette_image(os.path.join(ROOT, "textures", f"T_{ASSET}_Palette.png"))
    mat = material(img)
    static = to_object(build_static(), ASSET, mat)
    pb, at = build_plank()
    plank = to_object(pb, ASSET + "_Plank", mat, location=at)
    plank.parent = static
    return static, plank


def export(objs):
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "source", f"{ASSET}.blend"), compress=True)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.gltf(filepath=os.path.join(ROOT, "export", f"{ASSET}.glb"), export_format="GLB",
                              use_selection=True, export_apply=True, export_yup=True,
                              export_cameras=False, export_lights=False, export_animations=False)


if __name__ == "__main__":
    objs = build()
    tris = sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons)
    print(ASSET, "triangles", tris, "dimensions", tuple(round(v, 3) for v in objs[0].dimensions))
    export(objs)
