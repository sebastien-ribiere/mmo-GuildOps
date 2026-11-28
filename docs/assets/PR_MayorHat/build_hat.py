"""PR_MayorHat — chapeau du maire, quête « Le chapeau du maire » (GuildOps MMO, pipeline Blender docs/16).

Reproductible, sans ressource externe :
  blender --background --factory-startup --python build_hat.py
Écrit source/PR_MayorHat.blend, textures/T_PR_MayorHat_Palette.png, export/PR_MayorHat.glb.

Conventions (docs/16, identiques à PR_Crate) : 1 unité = 1 case logique, Z haut dans Blender,
face avant -Y (+Z glTF/Three.js après export), origine au sol au centre du bord, palette 4x4
64x64 échantillonnée en « nearest », un seul matériau mat, ombrage plat.
Gabarit imposé par le jeu : bord Ø 0,50 u, hauteur ≈ 0,26 u (même gabarit que la primitive de
repli de public/render/renderer-3d.js). Cotes = choix de design, pas de référence image.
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
from mathutils import Vector  # noqa: E402

ASSET = "PR_MayorHat"
PALETTE = [
    "#6B2E3A", "#4D1F29", "#D8AE65", "#B08A48",   # 0 feutre, 1 bord, 2 bande, 3 bande ombre
    "#F2E4C9", "#C9BA9F", "#3A161E", "#7A3746",   # 4 plume, 5 tige, 6 dessous du bord, 7 dessus calotte
    "#000000", "#000000", "#000000", "#000000",
    "#000000", "#000000", "#000000", "#000000",
]
GRID = 4
SEG = 16              # segments du bord et de la calotte (silhouette ronde à taille jeu)
BRIM_R, BRIM_T, BRIM_UP = 0.25, 0.028, 0.035   # rayon, épaisseur, relevé des côtés (x)
CROWN_R0, CROWN_R1, CROWN_H, DENT = 0.155, 0.135, 0.20, 0.025
BAND_R, BAND_H = 0.162, 0.045


def srgb(h):
    h = h.lstrip("#")
    return [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]


def uv_of(i):
    return ((i % GRID + 0.5) / GRID, 1 - (i // GRID + 0.5) / GRID)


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
    mat = bpy.data.materials.new(f"M_{ASSET}_Felt")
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

    def face(self, pts, sw, outward=None):
        f = self.bm.faces.new([self.bm.verts.new(p) for p in pts])
        f.normal_update()
        if outward is not None and f.normal.dot(Vector(outward)) < 0:
            f.normal_flip()
        for loop in f.loops:
            loop[self.uv].uv = uv_of(sw)
        return f

    def ring(self, r, z, n=SEG, lift=0.0):
        """Points d'un cercle ; `lift` relève les côtés gauche/droite (bord de chapeau)."""
        return [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n),
                 z + lift * math.cos(2 * math.pi * i / n) ** 2) for i in range(n)]

    def band(self, lo, hi, sw, center_z):
        n = len(lo)
        for i in range(n):
            j = (i + 1) % n
            mid = Vector(lo[i]) + Vector(lo[j])
            self.face([lo[i], lo[j], hi[j], hi[i]], sw, outward=(mid.x, mid.y, 0))

    def cap(self, pts, center, sw, up):
        n = len(pts)
        for i in range(n):
            self.face([pts[i], pts[(i + 1) % n], center], sw, outward=(0, 0, 1 if up else -1))


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    b = Builder()
    # Bord : disque épais, côtés légèrement relevés (silhouette de feutre), dessous plus sombre.
    top, bot = b.ring(BRIM_R, BRIM_T, lift=BRIM_UP), b.ring(BRIM_R, 0.0, lift=BRIM_UP)
    b.band(bot, top, 1, BRIM_T / 2)
    inner_top = b.ring(CROWN_R0 - 0.004, BRIM_T)
    for i in range(SEG):   # dessus du bord : anneau entre la calotte et l'arête
        j = (i + 1) % SEG
        b.face([inner_top[i], inner_top[j], top[j], top[i]], 1, outward=(0, 0, 1))
    b.cap(bot, (0, 0, 0.0), 6, up=False)
    # Calotte : tronc de cône, dessus pincé (creux central).
    c0, c1 = b.ring(CROWN_R0, BRIM_T), b.ring(CROWN_R1, BRIM_T + CROWN_H)
    b.band(c0, c1, 0, 0.1)
    b.cap(c1, (0, 0, BRIM_T + CROWN_H - DENT), 7, up=True)
    # Bande dorée, légèrement en saillie sur la calotte.
    k = (CROWN_R1 - CROWN_R0) / CROWN_H
    b0 = b.ring(BAND_R, BRIM_T + 0.004)
    b1 = b.ring(BAND_R + k * BAND_H, BRIM_T + 0.004 + BAND_H)
    b.band(b0, b1, 2, 0.05)
    b.cap(b1, (0, 0, BRIM_T + 0.004 + BAND_H), 3, up=True)   # liseré supérieur (se lit comme ombre)
    # Plume : lame à section triangulaire, glissée sous la bande à droite, vers l'arrière.
    base, tip = Vector((0.15, 0.03, BRIM_T + 0.03)), Vector((0.20, 0.11, BRIM_T + 0.25))
    side, w = Vector((0.0, -0.035, 0.0)), Vector((0.02, 0.0, 0.0))
    mid = base.lerp(tip, 0.45) + Vector((0.025, 0, 0))
    for a, c in ((base, mid), (mid, tip)):
        wa = 1.0 if a is base else 1.3
        wc = 0.0 if c is tip else 1.3
        p0, p1, p2 = a - side * wa, a + side * wa, a + w
        q0, q1, q2 = c - side * wc, c + side * wc, c + w
        for (s0, s1, t0, t1), sw in (((p0, p1, q0, q1), 4), ((p1, p2, q1, q2), 4), ((p2, p0, q2, q0), 5)):
            if c is tip:
                b.face([s0, s1, t0], sw)
            else:
                b.face([s0, s1, t1, t0], sw)
    bmesh.ops.remove_doubles(b.bm, verts=b.bm.verts, dist=1e-5)
    mesh = bpy.data.meshes.new(ASSET)
    b.bm.to_mesh(mesh)
    b.bm.free()
    obj = bpy.data.objects.new(ASSET, mesh)
    bpy.context.scene.collection.objects.link(obj)
    img = palette_image(os.path.join(ROOT, "textures", f"T_{ASSET}_Palette.png"))
    mesh.materials.append(material(img))
    for p in mesh.polygons:
        p.use_smooth = False
    return obj


def export(obj):
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "source", f"{ASSET}.blend"), compress=True)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.gltf(filepath=os.path.join(ROOT, "export", f"{ASSET}.glb"), export_format="GLB",
                              use_selection=True, export_apply=True, export_yup=True,
                              export_cameras=False, export_lights=False, export_animations=False)


if __name__ == "__main__":
    o = build()
    tris = sum(len(p.vertices) - 2 for p in o.data.polygons)
    print("PR_MayorHat triangles", tris, "dimensions", tuple(round(v, 3) for v in o.dimensions))
    export(o)
