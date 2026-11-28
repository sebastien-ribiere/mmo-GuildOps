"""Relit export/PR_Bridge.glb dans une scène vierge : contrôles (JSON) puis rendus de revue (Cycles CPU).
  blender --background --factory-startup --python build/review_bridge.py
Même procédure que PR_MayorHat/build/review_hat.py ; deux nœuds attendus (pont + planche desserrée).
"""
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), ".pydeps"))
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

bpy.ops.wm.read_factory_settings(use_empty=True)
glb = os.path.join(ROOT, "export", "PR_Bridge.glb")
bpy.ops.import_scene.gltf(filepath=glb)
objs = list(bpy.context.scene.objects)
meshes = [o for o in objs if o.type == "MESH"]
by_name = {o.name: o for o in meshes}
main, plank = by_name.get("PR_Bridge"), by_name.get("PR_Bridge_Plank")
pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
mn = [min(p[i] for p in pts) for i in range(3)]; mx = [max(p[i] for p in pts) for i in range(3)]
tris = {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in meshes}
mats = {m.name for o in meshes for m in o.data.materials}
mat = main.data.materials[0]
tex = next(n for n in mat.node_tree.nodes if n.type == "TEX_IMAGE")
checks = {
  "objects": len(objs), "meshes": len(meshes), "nodes": sorted(by_name), "cameras": sum(x.type == "CAMERA" for x in objs),
  "lights": sum(x.type == "LIGHT" for x in objs), "triangles": sum(tris.values()), "triangles_by_node": tris,
  "materials": len(mats), "material": mat.name, "texture": [tex.image.size[0], tex.image.size[1]], "interpolation": tex.interpolation,
  "bounds_blender_zup": {"min": [round(v, 4) for v in mn], "max": [round(v, 4) for v in mx]},
  "origin_on_ground_centered": abs(mn[2]) < 1e-4 and abs(mn[0] + mx[0]) < 0.02 and abs(mn[1] + mx[1]) < 0.02,
  "transform_identity": all(abs(v) < 1e-6 for v in main.location) and all(abs(v) < 1e-6 for v in main.rotation_euler) and all(abs(v - 1) < 1e-6 for v in main.scale),
  "plank_parented_to_bridge": plank is not None and plank.parent == main,
  "plank_location": [round(v, 4) for v in plank.location] if plank else None,
  "bytes": os.path.getsize(glb),
}
checks["ok"] = checks["meshes"] == 2 and checks["cameras"] == 0 and checks["lights"] == 0 and checks["materials"] == 1 \
  and checks["origin_on_ground_centered"] and checks["transform_identity"] and checks["plank_parented_to_bridge"] and checks["triangles"] <= 800
json.dump(checks, open(os.path.join(ROOT, "review", "roundtrip.json"), "w"), indent=2, ensure_ascii=False)
print(json.dumps(checks, ensure_ascii=False))

# Rendus : face (-Y), profil (+X), iso jeu (caméra du côté +X/-Y Blender = +X/+Z Three.js, 35,26°),
# puis iso « grince » : planche desserrée soulevée comme dans le jeu (rotation 0,55 rad, +7 cm).
sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 32; sc.cycles.use_denoising = False
sc.render.resolution_x = 768; sc.render.resolution_y = 512
world = bpy.data.worlds.new("W"); sc.world = world; world.use_nodes = True
bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs[0].default_value = (0.153, 0.247, 0.259, 1); bg.inputs[1].default_value = 0.9
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN")); sun.data.energy = 3.5
sun.rotation_euler = (math.radians(50), 0, math.radians(30)); sc.collection.objects.link(sun)
bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, -0.001))
gm = bpy.data.materials.new("G"); gm.use_nodes = True
next(n for n in gm.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (0.3, 0.42, 0.27, 1)
bpy.context.object.data.materials.append(gm)
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); cam.data.type = "ORTHO"; cam.data.ortho_scale = 4.2
sc.collection.objects.link(cam); sc.camera = cam
target = Vector((0, 0, 0.2))
elev = math.atan(1 / math.sqrt(2))
iso = (math.cos(elev) * math.sin(math.pi / 4), -math.cos(elev) * math.cos(math.pi / 4), math.sin(elev))
views = {"front": (0, -1, 0.25), "right": (1, 0, 0.25), "iso": iso, "iso_grince": iso}
for name, d in views.items():
    if name == "iso_grince":
        plank.rotation_euler.x = 0.55; plank.location.z += 0.07
    cam.data.ortho_scale = 1.6 if name == "front" else 4.2
    cam.location = target + Vector(d).normalized() * 8
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(ROOT, "captures", f"PR_Bridge_{name}.png")
    bpy.ops.render.render(write_still=True)
