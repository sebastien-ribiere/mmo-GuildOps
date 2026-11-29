"""CH_BorborygmeRelease — Borborygme Release, figurine peinte (DA V2, docs/22 ; fiche
docs/personnages/borborygme-release.md).

  blender --background --factory-startup --python build.py [-- --no-renders]

Fiche : rouge terre cuite, gros bouton rouge, sceau « LIVRÉ » ; toujours pressé ; « La mise en production
est passée. Je ne vois pas pourquoi vérifier. » Silhouette en diagonale : grand buste bombé sur des jambes
fines en pleine enjambée, penché vers l'avant, pans de veste qui volent derrière, cheveux plaqués en arrière
par la vitesse. Sur la paume gauche (à l'écran), le gros bouton rouge sur son socle de laiton, porté comme un
plateau ; main droite levée, le tampon « LIVRÉ » en plein élan (lettres en relief sur la face avant du
bloc, police Bfont livrée avec Blender). Visage : grand sourire à dents, yeux écarquillés, joues rouges.
Toutes les cotes sont des choix de design : # inferred.
"""
import math
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), "_figurines"))
import figurine as F  # noqa: E402
from mathutils import Vector  # noqa: E402

ASSET = "CH_BorborygmeRelease"


def text_mesh(name, body, size, mat, extrude=0.003):
    """Lettres en relief (police Bfont intégrée à Blender), converties en maillage, centrées sur l'origine."""
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body
    cu.size = size
    cu.extrude = extrude
    cu.resolution_u = 2
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    ob = bpy.data.objects.new(name + "_txt", cu)
    bpy.context.scene.collection.objects.link(ob)
    deps = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(deps))
    bpy.data.objects.remove(ob)
    o = bpy.data.objects.new(name, me)
    F.link(o)
    o.data.materials.append(mat)
    return o


def build():
    P = F.paint
    skin = P("skin", "#E8A888", dark="#A0604A", light="#FFD4B8", strokes=0.24, noise=14)
    cheek = P("cheek", "#E07A6A", dark="#A04438", light="#FFB0A0", strokes=0.2, noise=14)
    coat = P("coat", "#C2714C", dark="#74402A", light="#EDA382", strokes=0.38)
    coat_d = P("coat_d", "#6C3A2A", dark="#3A1C12", light="#9A5A44", strokes=0.32)
    shirt = P("shirt", "#EFE0C2", dark="#B4A07C", light="#FFF8E6", strokes=0.22)
    pants = P("pants", "#4E4436", dark="#241E16", light="#7C6E5A")
    boot = P("boot", "#3E2A1C", dark="#1C120A", light="#6A4C34", strokes=0.35)
    brass = P("brass", "#D8AE65", dark="#8A6430", light="#F4D9A0", strokes=0.3)
    button = P("button", "#E0302A", dark="#8A1410", light="#FF8A7A", strokes=0.15, zen=0.45)
    wood = P("wood", "#9A6A40", dark="#4E321C", light="#C99868", strokes=0.4, noise=12)
    ink = P("ink", "#C0302A", dark="#701410", light="#F07060", strokes=0.15)
    hair = P("hair", "#3A2A22", dark="#18100C", light="#6A5040", strokes=0.42, noise=18)
    eye_w = P("eye_w", "#F4EEE2", flat=True)
    pupil = P("pupil", "#20160E", flat=True)
    mouth = P("mouth", "#5A1A18", flat=True)
    tooth = P("tooth", "#F4ECD8", flat=True)
    o = []
    # --- jambes fines en enjambée : gauche (à l'écran) devant, droite derrière, talon levé
    legs = (("L", -0.075, Vector((-0.075, -0.13, 0.0)), Vector((-0.08, -0.06, 0.2))),
            ("R", 0.075, Vector((0.075, 0.15, 0.06)), Vector((0.08, 0.08, 0.22))))
    for tag, x, foot, knee in legs:
        hip = Vector((x, 0.0, 0.4))
        o.append(F.sweep(f"Leg{tag}", [hip, knee, foot + Vector((0, 0.0, 0.07))], [0.05, 0.042, 0.036], pants, segs=10))
        pitch = 0.0 if tag == "L" else -0.55
        b = F.loft(f"Boot{tag}", [(0.0, 0.05, 0.085, 0, -0.03), (0.03, 0.054, 0.09, 0, -0.032), (0.07, 0.044, 0.05, 0, -0.005), (0.1, 0.04, 0.04, 0, 0.0)], boot, segs=12)
        F.transform([b], (0, 0, 0), (pitch, 0, 0), tuple(foot))
        o.append(b)
    # --- buste bombé penché en avant : tout le haut du corps pivote autour des hanches
    up = []
    up.append(F.loft("Torso", [(0.36, 0.17, 0.15, 0, 0.0), (0.45, 0.2, 0.19, 0, -0.02), (0.56, 0.23, 0.22, 0, -0.04),
                               (0.68, 0.24, 0.2, 0, -0.03), (0.78, 0.2, 0.15, 0, 0.0), (0.83, 0.1, 0.08, 0, 0.0)], coat, segs=20))
    # plastron clair, rangée de boutons de laiton
    up.append(F.loft("Shirt", [(0.5, 0.06, 0.02, 0, -0.205), (0.62, 0.075, 0.025, 0, -0.225), (0.74, 0.07, 0.022, 0, -0.18), (0.8, 0.045, 0.02, 0, -0.12)], shirt, segs=10, subsurf=1))
    for k, z in enumerate((0.48, 0.56, 0.64)):
        up.append(F.ellipsoid(f"Btn{k}", (0.0, -0.235 + 0.01 * (k == 0), z), (0.016, 0.01, 0.016), brass, segs=8, rings=5))
    up.append(F.torus("Belt", (0, -0.015, 0.43), 0.19, 0.022, coat_d, segs=24, rsegs=5, scale=(1, 0.95, 1)))
    up.append(F.box("Buckle", (0, -0.195, 0.43), (0.05, 0.02, 0.045), brass, bevel=0.006))
    # pans de veste qui volent vers l'arrière
    for s in (1, -1):
        up.append(F.sweep(f"Tail{s}", [(0.1 * s, 0.13, 0.44), (0.12 * s, 0.2, 0.36), (0.14 * s, 0.27, 0.31)],
                          [(0.085, 0.014), (0.09, 0.014), (0.085, 0.013)], coat, segs=6, subsurf=1, ref=Vector((1, 0, 0))))
    up.append(F.torus("Collar", (0, 0.0, 0.81), 0.105, 0.028, coat_d, segs=18, rsegs=6, scale=(1, 0.9, 1)))
    # --- bras gauche (à l'écran) : porte le gros bouton rouge sur la paume, comme un plateau, dôme dégagé
    sh, el, wr = Vector((-0.23, 0.0, 0.74)), Vector((-0.31, 0.03, 0.56)), Vector((-0.3, -0.1, 0.45))
    up.append(F.ellipsoid("ShoulderL", tuple(sh), (0.085, 0.08, 0.075), coat, segs=12, rings=8))
    up.append(F.sweep("SleeveL", [sh, sh.lerp(el, 0.5), el, el.lerp(wr, 0.5), wr], [0.07, 0.066, 0.064, 0.06, 0.056], coat, segs=12, caps=(True, False)))
    up.append(F.torus("CuffL", tuple(wr), 0.058, 0.014, coat_d, segs=14, rsegs=4, rot=F.align(wr - el)))
    bx, by, bz = -0.31, -0.17, 0.5
    up.append(F.ellipsoid("HandL", (bx, by + 0.02, bz - 0.075), (0.06, 0.055, 0.03), skin, segs=12, rings=8))
    up.append(F.cylinder("ButtonBase", (bx, by, bz - 0.05), (bx, by, bz + 0.03), 0.095, brass, segs=20, bevel=0.012))
    up.append(F.torus("ButtonRing", (bx, by, bz + 0.035), 0.082, 0.014, coat_d, segs=20, rsegs=5))
    up.append(F.ellipsoid("ButtonDome", (bx, by, bz + 0.04), (0.075, 0.075, 0.065), button, segs=18, rings=10,
                          deform=lambda p: Vector((p.x, p.y, max(p.z, -0.1)))))
    for k in range(3):   # doigts qui dépassent sous le socle
        up.append(F.ellipsoid(f"FingerL{k}", (bx + 0.03 * (k - 1), by - 0.09, bz - 0.06), (0.016, 0.02, 0.016), skin, segs=8, rings=5))
    # --- bras droit levé : le tampon « LIVRÉ » brandi, prêt à frapper
    sh, el, wr = Vector((0.23, 0.0, 0.74)), Vector((0.33, 0.0, 0.86)), Vector((0.3, -0.06, 1.0))
    up.append(F.ellipsoid("ShoulderR", tuple(sh), (0.085, 0.08, 0.075), coat, segs=12, rings=8))
    up.append(F.sweep("SleeveR", [sh, sh.lerp(el, 0.5), el, el.lerp(wr, 0.5), wr], [0.07, 0.066, 0.064, 0.06, 0.056], coat, segs=12, caps=(True, False)))
    up.append(F.torus("CuffR", tuple(wr), 0.058, 0.014, coat_d, segs=14, rsegs=4, rot=F.align(wr - el)))
    up.append(F.ellipsoid("HandR", (0.3, -0.07, 1.04), (0.048, 0.045, 0.05), skin, segs=12, rings=8))
    stamp = []
    stamp.append(F.ellipsoid("StampKnob", (0, 0, 0.13), (0.045, 0.045, 0.04), wood, segs=14, rings=8))
    stamp.append(F.cylinder("StampNeck", (0, 0, 0.0), (0, 0, 0.11), 0.022, wood, segs=10))
    stamp.append(F.box("StampBlock", (0, 0, -0.04), (0.2, 0.1, 0.08), wood, bevel=0.012))
    stamp.append(F.box("StampFace", (0, 0, -0.088), (0.19, 0.092, 0.018), ink, bevel=0.004))
    word = text_mesh("StampWord", "LIVRÉ", 0.052, ink, extrude=0.004)
    F.transform([word], (0, 0, 0), (math.pi / 2, 0, 0), (0, -0.052, -0.04))
    stamp.append(word)
    # le tampon est tenu par le pommeau, face d'encre vers le bas, devant le visage à hauteur du bras levé
    F.transform(stamp, (0, 0, 0), (0.15, 0, -0.08), (0.3, -0.07, 0.92))
    up += stamp
    # --- tête : visage rond, double menton, grand sourire à dents, yeux écarquillés
    hz = 0.95
    head = []
    head.append(F.loft("Neck", [(0.8, 0.075, 0.07), (0.86, 0.07, 0.068)], skin, segs=12, caps=(False, False), subsurf=0))
    head.append(F.ellipsoid("Head", (0, -0.01, hz), (0.135, 0.125, 0.135), skin, segs=20, rings=14,
                            deform=lambda p: Vector((p.x * (1 + 0.12 * max(0.0, -p.z)), p.y, p.z))))
    head.append(F.ellipsoid("Chin2", (0, -0.07, hz - 0.12), (0.09, 0.07, 0.04), skin, segs=12, rings=7))
    head.append(F.ellipsoid("Nose", (0, -0.15, hz - 0.005), (0.032, 0.03, 0.03), cheek, segs=12, rings=8))
    for s in (1, -1):
        ex = 0.052 * s
        head.append(F.ellipsoid(f"Eye{s}", (ex, -0.118, hz + 0.035), (0.03, 0.016, 0.038), eye_w, segs=12, rings=8))
        head.append(F.ellipsoid(f"Pupil{s}", (ex - 0.006 * s, -0.132, hz + 0.034), (0.013, 0.006, 0.016), pupil, segs=8, rings=5))
        head.append(F.sweep(f"Brow{s}", [(0.02 * s, -0.125, hz + 0.09), (0.055 * s, -0.122, hz + 0.105), (0.09 * s, -0.1, hz + 0.095)],
                            [0.01, 0.013, 0.008], hair, segs=6, subsurf=0))
        head.append(F.ellipsoid(f"Cheek{s}", (0.085 * s, -0.1, hz - 0.035), (0.04, 0.025, 0.03), cheek, segs=12, rings=7))
        head.append(F.ellipsoid(f"Ear{s}", (0.138 * s, 0.0, hz + 0.0), (0.028, 0.04, 0.05), skin, segs=10, rings=7, rot=(0, 0, 0.35 * s)))
    # grand sourire en croissant, rangée de dents
    head.append(F.sweep("Mouth", [(-0.07, -0.108, hz - 0.04), (-0.04, -0.13, hz - 0.075), (0.0, -0.137, hz - 0.085), (0.04, -0.13, hz - 0.075), (0.07, -0.108, hz - 0.04)],
                        [(0.008, 0.006), (0.018, 0.01), (0.022, 0.011), (0.018, 0.01), (0.008, 0.006)], mouth, segs=8, subsurf=0))
    head.append(F.sweep("Teeth", [(-0.05, -0.128, hz - 0.055), (0.0, -0.142, hz - 0.066), (0.05, -0.128, hz - 0.055)],
                        [(0.012, 0.006), (0.014, 0.006), (0.012, 0.006)], tooth, segs=6, subsurf=0))
    # cheveux plaqués vers l'arrière par la vitesse : calotte et mèches en pointes derrière la tête
    head.append(F.ellipsoid("HairCap", (0, 0.01, hz + 0.035), (0.14, 0.13, 0.12), hair, segs=18, rings=10,
                            deform=lambda p: Vector((p.x, p.y, p.z if (p.y > -0.25 or p.z > 0.55) else 0.55))))
    # (des pointes sur le dessus avaient été essayées : en caméra de jeu elles se lisaient comme des cornes)
    for k, (x, z) in enumerate(((-0.075, 0.05), (0.0, 0.07), (0.075, 0.05), (-0.04, -0.01), (0.04, -0.01))):
        head.append(F.sweep(f"Lock{k}", [(x, 0.07, hz + z), (x * 1.1, 0.15, hz + z - 0.02), (x * 1.15, 0.21, hz + z - 0.06)],
                            [(0.045, 0.022), (0.035, 0.016), (0.004, 0.004)], hair, segs=8, ref=Vector((1, 0, 0))))
    # tête légèrement tournée vers le spectateur, menton en avant
    F.transform(head, (0, 0, 0.82), (math.radians(8), 0, math.radians(5)))
    up += head
    # penché vers l'avant : 12° autour des hanches
    F.transform(up, (0, 0.0, 0.4), (math.radians(-12), 0, 0), (0, -0.02, 0))
    o += up
    return o


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    F.run(ASSET, build, ROOT, height_hint="grand buste penché, tampon levé ~1,2 u (aventurier : 1,22 u)",
          portrait_target=(0.0, -0.12, 0.92), portrait_cam=(16, 6, 2.05), target_tris=None, renders="--no-renders" not in argv)
