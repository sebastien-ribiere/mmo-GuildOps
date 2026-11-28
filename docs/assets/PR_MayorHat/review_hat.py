"""Relit export/PR_MayorHat.glb dans une scène vierge : contrôles (JSON) puis rendus de revue (Cycles CPU).
  blender --background --factory-startup --python build/review_hat.py
"""
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), ".pydeps"))
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

bpy.ops.wm.read_factory_settings(use_empty=True)
glb = os.path.join(ROOT, "export", "PR_MayorHat.glb")
bpy.ops.import_scene.gltf(filepath=glb)
objs = [o for o in bpy.context.scene.objects]
meshes = [o for o in objs if o.type == "MESH"]
o = meshes[0]
pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
mn = [min(p[i] for p in pts) for i in range(3)]; mx = [max(p[i] for p in pts) for i in range(3)]
tris = sum(len(p.vertices) - 2 for p in o.data.polygons)
mat = o.data.materials[0]
tex = next(n for n in mat.node_tree.nodes if n.type == "TEX_IMAGE")
checks = {
  "objects": len(objs), "meshes": len(meshes), "cameras": sum(x.type == "CAMERA" for x in objs), "lights": sum(x.type == "LIGHT" for x in objs),
  "triangles": tris, "materials": len(o.data.materials), "material": mat.name, "texture": [tex.image.size[0], tex.image.size[1]],
  "interpolation": tex.interpolation, "bounds_blender_zup": {"min": [round(v, 4) for v in mn], "max": [round(v, 4) for v in mx]},
  "origin_on_ground_centered": abs(mn[2]) < 1e-4 and abs(mn[0] + mx[0]) < 0.02 and abs(mn[1] + mx[1]) < 0.02,
  "transform_identity": all(abs(v) < 1e-6 for v in o.location) and all(abs(v) < 1e-6 for v in o.rotation_euler) and all(abs(v - 1) < 1e-6 for v in o.scale),
  "bytes": os.path.getsize(glb),
}
checks["ok"] = checks["meshes"] == 1 and checks["cameras"] == 0 and checks["lights"] == 0 and checks["materials"] == 1 \
  and checks["origin_on_ground_centered"] and checks["transform_identity"] and tris <= 300
json.dump(checks, open(os.path.join(ROOT, "review", "roundtrip.json"), "w"), indent=2, ensure_ascii=False)
print(json.dumps(checks, ensure_ascii=False))

# Rendus : face (-Y), profil (+X), arrière (+Y), iso jeu (caméra du côté +X/-Y Blender = +X/+Z Three.js, 35,26°).
sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 32; sc.cycles.use_denoising = False
sc.render.resolution_x = sc.render.resolution_y = 512
sc.render.film_transparent = False
world = bpy.data.worlds.new("W"); sc.world = world; world.use_nodes = True
bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs[0].default_value = (0.153, 0.247, 0.259, 1); bg.inputs[1].default_value = 0.9
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN")); sun.data.energy = 3.5
sun.rotation_euler = (math.radians(50), 0, math.radians(30)); sc.collection.objects.link(sun)
ground = bpy.ops.mesh.primitive_plane_add(size=2, location=(0, 0, -0.001))
gm = bpy.data.materials.new("G"); gm.use_nodes = True
next(n for n in gm.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (0.3, 0.42, 0.27, 1)
bpy.context.object.data.materials.append(gm)
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); cam.data.type = "ORTHO"; cam.data.ortho_scale = 0.75
sc.collection.objects.link(cam); sc.camera = cam
target = Vector((0, 0, 0.12))
elev = math.atan(1 / math.sqrt(2))
views = {"front": (0, -1, 0.15), "right": (1, 0, 0.15), "back": (0, 1, 0.15),
         "iso": (math.cos(elev) * math.sin(math.pi / 4), -math.cos(elev) * math.cos(math.pi / 4), math.sin(elev))}
for name, d in views.items():
    cam.location = target + Vector(d).normalized() * 5
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(ROOT, "captures", f"PR_MayorHat_{name}.png")
    bpy.ops.render.render(write_still=True)
