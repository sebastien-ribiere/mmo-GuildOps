"""Comparaison avant/après dans les mêmes conditions de rendu Blender (DA V2, docs/22).

  blender --background --factory-startup --python lineup.py -- <dossier-assets> <sortie>

Importe les GLB LIVRÉS (pas les sources) : l'aventurier V1 (CH_Adventurer, base de tous les personnages
actuels, recoloré en jeu) et les trois figurines V2, côte à côte à la même échelle (1 u = 1 case), sous la
même lumière de revue (ciel/sol et soleil du jeu) et les mêmes caméras orthographiques : face et caméra
du jeu (élévation 35,26°, modèle tourné face caméra comme dans renderer-3d.js). Rappel docs/22 : la
lumière Blender n'est pas une preuve du rendu en jeu ; les captures réelles sont dans docs/preuves-figurines.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import figurine as F  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:]
root, out = argv[0], argv[1]
os.makedirs(out, exist_ok=True)
F.reset()
ASSETS = [("CH_Adventurer", "V1 aventurier (base recolorée)"), ("CH_GerardDev", "V2 Gérard"),
          ("CH_JeanMichelSRE", "V2 Jean-Michel"), ("CH_MerlindaQA", "V2 Merlinda")]
info = []
for i, (a, label) in enumerate(ASSETS):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(root, a, "export", a + ".glb"))
    objs = [o for o in bpy.data.objects if o not in before]
    for o in objs:
        if o.parent is None:
            o.location.x += i * 1.0
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs if o.type == "MESH")
    info.append((a, tris, os.path.getsize(os.path.join(root, a, "export", a + ".glb"))))
F.look_dev_world()
c = (1.55, 0.0, 0.68)
for name, (az, el) in {"face": (0, 4), "jeu": (0, F.GAME_EL)}.items():
    cam = F.camera("CAM_" + name, c, az, el, 12, ortho=4.1)
    F.render(os.path.join(out, f"lineup_{name}.png"), cam, (1640, 700), samples=64)
print("LINEUP", info)
# Aventurier V1 seul, caméra du jeu : référence des planches (même taille apparente que les V2).
for o in bpy.data.objects:
    if o.type == "MESH" and o.location.x > 0.5:
        o.hide_render = True
cam = F.camera("CAM_adv", (0, 0, 0.61), 0, F.GAME_EL, 10, ortho=1.4)
F.render(os.path.join(out, "adventurer_jeu.png"), cam, (640, 640), samples=64)
