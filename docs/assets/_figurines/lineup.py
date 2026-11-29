"""Comparaison avant/après dans les mêmes conditions de rendu Blender (DA V2, docs/22).

  blender --background --factory-startup --python lineup.py -- public/models <sortie>

Importe les GLB LIVRÉS au jeu (public/models, pas les sources) : l'aventurier V1 (CH_Adventurer, base des
personnages recolorés) et les douze figurines V2 (dans l'ordre de la guilde), côte à côte à la même échelle (1 u = 1 case), sous la même
lumière de revue (ciel/sol et soleil du jeu) et les mêmes caméras orthographiques : face et caméra du jeu
(élévation 35,26°, modèle tourné face caméra comme dans renderer-3d.js). L'import des GLB livrés sert
aussi de contrôle de réimport. Rappel docs/22 : la lumière Blender n'est pas une preuve du rendu en jeu ;
les captures réelles sont dans docs/preuves-figurines.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import figurine as F  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:]
models, out = argv[0], argv[1]
os.makedirs(out, exist_ok=True)
F.reset()
# Ordre de la guilde : première tranche, puis les trois lots de la deuxième (docs/figurines-da-v2.md).
ORDER = ["CH_GerardDev", "CH_JeanMichelSRE", "CH_MerlindaQA", "CH_PrudenceProductOwner", "CH_AliceUX", "CH_ArchibaldPlatform",
         "CH_BorborygmeRelease", "CH_HermineSecOps", "CH_GastonFinOps", "CH_LeonDataOps", "CH_ZelieCloudOps", "CH_ClovisScrum"]
ASSETS = ["CH_Adventurer"] + [a for a in ORDER if os.path.exists(os.path.join(models, a + ".glb"))]
STEP = 0.95
info = []
for i, a in enumerate(ASSETS):
    before = set(bpy.data.objects)
    path = os.path.join(models, a + ".glb")
    bpy.ops.import_scene.gltf(filepath=path)
    objs = [o for o in bpy.data.objects if o not in before]
    for o in objs:
        if o.parent is None:
            o.location.x += i * STEP
    meshes = [o for o in objs if o.type == "MESH"]
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in meshes)
    mats = {m.name for o in meshes for m in o.data.materials if m}
    zmin = min((o.matrix_world @ v.co).z for o in meshes for v in o.data.vertices)
    info.append({"asset": a, "triangles": tris, "bytes": os.path.getsize(path), "meshes": len(meshes), "materials": len(mats), "zmin": round(zmin, 4)})
F.look_dev_world()
width = (len(ASSETS) - 1) * STEP
c = (width / 2, 0.0, 0.66)
for name, (az, el) in {"face": (0, 4), "jeu": (0, F.GAME_EL)}.items():
    cam = F.camera("CAM_" + name, c, az, el, 30, ortho=width + 1.0)
    F.render(os.path.join(out, f"lineup_{name}.png"), cam, (3000, int(3000 * 1.75 / (width + 1.0))), samples=64)
F.write_json(os.path.join(out, "lineup.json"), info)
print("LINEUP", info)
# Aventurier V1 seul, caméra du jeu : référence des planches (même taille apparente que les V2).
for o in bpy.data.objects:
    if o.type == "MESH" and o.location.x > 0.5:
        o.hide_render = True
cam = F.camera("CAM_adv", (0, 0, 0.61), 0, F.GAME_EL, 10, ortho=1.4)
F.render(os.path.join(out, "adventurer_jeu.png"), cam, (640, 640), samples=64)
