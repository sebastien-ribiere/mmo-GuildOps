"""CH_ZelieCloudOps — Zélie CloudOps, figurine peinte (DA V2, docs/22 ; fiche docs/personnages/zelie-cloudops.md).

  blender --background --factory-startup --python build.py [-- --no-renders]

Fiche : bleu ciel, capeline et bocal ; nuage miniature dans un bocal ; « J'ai invoqué vingt nuages. La
facture arrivera en trois orages. » Invocatrice de capacité. Silhouette : mince et légère, sur la pointe
d'un pied, capeline courte à capuche rabattue ; elle lève à bout de bras un bocal de verre ouvert d'où
s'échappe un gros nuage blanc, dessous gris d'orage et petit éclair jaune (la facture !) : la masse
blanche au-dessus de la tête est sa marque de loin. Couvercle pendu à sa ficelle. Visage : grand sourire
espiègle, yeux pétillants ; chignon de boucles blondes en nuage. Cotes : # inferred.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), "_figurines"))
import figurine as F  # noqa: E402
from mathutils import Vector  # noqa: E402

ASSET = "CH_ZelieCloudOps"


def build():
    P = F.paint
    skin = P("skin", "#F2C8A8", dark="#AC7A62", light="#FFE6D0", strokes=0.22, noise=14)
    blush = P("blush", "#EC9C90", dark="#A85A50", light="#FFC8BC", strokes=0.2, noise=14)
    dress = P("dress", "#A2C6EC", dark="#5A7EA8", light="#DCEBFA", strokes=0.38)
    cape = P("cape", "#7AA2D2", dark="#3C5C88", light="#B4D0F0", strokes=0.36)
    white = P("white", "#F4F2EC", dark="#B8BCC8", light="#FFFFFF", strokes=0.2, noise=10)
    storm = P("storm", "#8A92A8", dark="#4A5066", light="#C4CAD8", strokes=0.25, noise=10)
    bolt = P("bolt", "#F6D24A", dark="#B8901A", light="#FFF0A0", strokes=0.1, ao=0.1)
    glass = P("glass", "#CFEAF0", dark="#86B4C2", light="#FFFFFF", strokes=0.1, zen=0.45, ao=0.2)
    cork = P("cork", "#A87A4E", dark="#5E3E22", light="#D4A87A")
    string = P("string", "#C8A87A", dark="#7A5A34")
    tights = P("tights", "#F0EEE8", dark="#B4B0A8", light="#FFFFFF")
    shoe = P("shoe", "#3E5E8C", dark="#1E2E48", light="#6E8EBC", strokes=0.3)
    hair = P("hair", "#F0D088", dark="#B08A40", light="#FFF0C0", strokes=0.42, noise=18)
    eye_w = P("eye_w", "#F4EEE2", flat=True)
    lash = P("lash", "#3A2A20", flat=True)
    pupil = P("pupil", "#2A3A5A", flat=True)
    mouth = P("mouth", "#A2404A", flat=True)
    tooth = P("tooth", "#F6F0E2", flat=True)
    o = []
    # --- jambes fines : gauche (à l'écran) d'appui, droite pliée en arrière, sur la pointe
    o.append(F.loft("LegL", [(0.05, 0.03, 0.03, -0.05, 0.0), (0.2, 0.034, 0.034, -0.05, 0.0), (0.34, 0.042, 0.042, -0.055, 0.0)], tights, segs=10, caps=(False, True)))
    o.append(F.loft("ShoeL", [(0.0, 0.035, 0.07, -0.05, -0.025), (0.025, 0.038, 0.072, -0.05, -0.028), (0.06, 0.032, 0.035, -0.05, -0.005)], shoe, segs=10))
    o.append(F.sweep("LegR", [(0.055, 0.0, 0.34), (0.06, 0.05, 0.2), (0.06, 0.16, 0.13)], [0.04, 0.034, 0.03], tights, segs=10))
    o.append(F.ellipsoid("ShoeR", (0.06, 0.2, 0.11), (0.034, 0.065, 0.03), shoe, segs=10, rings=6, rot=(-0.7, 0, 0)))
    # --- robe trapèze courte, ourlet en vagues (nuages)
    o.append(F.loft("Dress", [(0.27, 0.17, 0.15), (0.32, 0.165, 0.145), (0.44, 0.13, 0.115), (0.52, 0.11, 0.095), (0.62, 0.12, 0.095), (0.69, 0.11, 0.085), (0.73, 0.06, 0.05)],
                    dress, segs=22, caps=(False, True), shape=lambda i, a: 1 + (0.06 * abs(math.sin(5 * a)) if i == 0 else 0)))
    o.append(F.torus("Hem", (0, 0, 0.285), 0.17, 0.014, white, segs=30, rsegs=5, scale=(1, 0.88, 1)))
    o.append(F.torus("Belt", (0, 0, 0.52), 0.11, 0.014, cape, segs=22, rsegs=4, scale=(1, 0.86, 1)))
    # --- capeline : cape courte sur les épaules, capuche rabattue dans le dos, attache dorée
    o.append(F.loft("Capelet", [(0.52, 0.19, 0.17, 0, 0.01), (0.6, 0.17, 0.15, 0, 0.01), (0.68, 0.13, 0.115, 0, 0.0), (0.74, 0.07, 0.065, 0, 0.0)],
                    cape, segs=22, caps=(False, False), shape=lambda i, a: 1 + (0.06 * math.sin(6 * a) if i == 0 else 0)))
    o.append(F.ellipsoid("Hood", (0, 0.1, 0.74), (0.1, 0.06, 0.07), cape, segs=14, rings=8,
                         deform=lambda p: Vector((p.x, p.y, p.z - (0.03 if p.y > 0 else 0)))))
    o.append(F.ellipsoid("Clasp", (0, -0.075, 0.72), (0.018, 0.01, 0.018), bolt, segs=8, rings=5))
    # --- bras droit (à l'écran) levé : le bocal à bout de bras
    sh, el, wr = Vector((0.12, 0.0, 0.68)), Vector((0.2, -0.02, 0.84)), Vector((0.2, -0.05, 1.0))
    o.append(F.sweep("ArmR", [sh, sh.lerp(el, 0.5), el, el.lerp(wr, 0.5), wr], [0.036, 0.034, 0.032, 0.03, 0.028], skin, segs=10))
    o.append(F.ellipsoid("HandR", (0.2, -0.055, 1.02), (0.03, 0.028, 0.032), skin, segs=10, rings=7))
    jx, jy, jz = 0.2, -0.06, 1.1
    o.append(F.loft("Jar", [(jz - 0.08, 0.05, 0.05, jx, jy), (jz - 0.06, 0.065, 0.065, jx, jy), (jz + 0.02, 0.068, 0.068, jx, jy),
                             (jz + 0.05, 0.05, 0.05, jx, jy), (jz + 0.07, 0.045, 0.045, jx, jy)], glass, segs=18, caps=(True, False)))
    o.append(F.torus("JarLip", (jx, jy, jz + 0.07), 0.047, 0.009, glass, segs=18, rsegs=4))
    o.append(F.sweep("String", [(jx + 0.045, jy, jz + 0.06), (jx + 0.08, jy - 0.02, jz + 0.0), (jx + 0.09, jy - 0.02, jz - 0.06)], [0.003] * 3, string, segs=4, subsurf=0))
    o.append(F.cylinder("Lid", (jx + 0.09, jy - 0.02, jz - 0.065), (jx + 0.095, jy - 0.02, jz - 0.1), 0.035, cork, segs=14, bevel=0.006))
    # --- nuage qui s'échappe : grappe de boules, dessous gris d'orage, petit éclair jaune
    cloud = [((0.0, 0.0, 0.0), 0.08), ((0.08, 0.0, 0.02), 0.07), ((-0.07, 0.01, 0.015), 0.065), ((0.03, 0.02, 0.08), 0.075),
             ((-0.04, 0.01, 0.07), 0.06), ((0.11, 0.02, 0.07), 0.05), ((0.0, 0.05, 0.03), 0.07)]
    cx, cy, cz = jx - 0.02, jy + 0.01, jz + 0.2
    for k, (d, r) in enumerate(cloud):
        o.append(F.ellipsoid(f"Puff{k}", (cx + d[0], cy + d[1], cz + d[2]), (r, r * 0.9, r * 0.85), white, segs=14, rings=9))
    # ventre d'orage : boules grises sous le nuage (un disque plat avait été essayé : il faisait « assiette »)
    for k, (dx, r) in enumerate(((-0.06, 0.045), (0.0, 0.055), (0.07, 0.045))):
        o.append(F.ellipsoid(f"Storm{k}", (cx + dx, cy - 0.005, cz - 0.045), (r, r * 0.85, r * 0.7), storm, segs=12, rings=7))
    o.append(F.sweep("Wisp", [(jx, jy, jz + 0.06), (jx - 0.01, jy, jz + 0.1), (cx, cy, cz - 0.04)], [0.03, 0.04, 0.06], white, segs=10, subsurf=1))
    zig = [(cx + 0.09, cy - 0.04, cz - 0.05), (cx + 0.07, cy - 0.05, cz - 0.1), (cx + 0.1, cy - 0.05, cz - 0.11), (cx + 0.075, cy - 0.06, cz - 0.17)]
    o.append(F.sweep("Bolt", zig, [(0.014, 0.006), (0.012, 0.005), (0.012, 0.005), (0.003, 0.003)], bolt, segs=4, subsurf=0))
    # --- bras gauche : main sur la hanche, coude en dehors
    sh, el, wr = Vector((-0.12, 0.0, 0.68)), Vector((-0.22, 0.03, 0.56)), Vector((-0.12, -0.04, 0.5))
    o.append(F.sweep("ArmL", [sh, sh.lerp(el, 0.5), el, el.lerp(wr, 0.5), wr], [0.036, 0.034, 0.032, 0.03, 0.028], skin, segs=10))
    o.append(F.ellipsoid("HandL", (-0.115, -0.05, 0.5), (0.028, 0.026, 0.03), skin, segs=10, rings=7))
    # --- tête : sourire espiègle, chignon de boucles en nuage
    hz, hy = 0.85, 0.0
    head = []
    head.append(F.loft("Neck", [(0.7, 0.034, 0.032), (0.78, 0.032, 0.03)], skin, segs=10, caps=(False, False), subsurf=0))
    head.append(F.ellipsoid("Head", (0, hy, hz), (0.108, 0.104, 0.114), skin, segs=20, rings=14,
                            deform=lambda p: Vector((p.x * (1 - 0.2 * max(0.0, -p.z) / 0.114), p.y, p.z))))
    head.append(F.ellipsoid("Nose", (0, hy - 0.103, hz - 0.012), (0.014, 0.013, 0.013), skin, segs=8, rings=6))
    for s in (1, -1):
        ex = 0.043 * s
        # yeux ouverts et pétillants (des yeux fermés rendaient le grand sourire inquiétant)
        head.append(F.ellipsoid(f"Eye{s}", (ex, hy - 0.093, hz + 0.018), (0.024, 0.011, 0.026), eye_w, segs=12, rings=7))
        head.append(F.ellipsoid(f"Pupil{s}", (ex - 0.003 * s, hy - 0.103, hz + 0.016), (0.013, 0.005, 0.016), pupil, segs=8, rings=5))
        head.append(F.ellipsoid(f"Shine{s}", (ex + 0.004 - 0.003 * s, hy - 0.108, hz + 0.024), (0.004, 0.003, 0.004), eye_w, segs=6, rings=4))
        head.append(F.sweep(f"Lash{s}", [(ex - 0.004 * s, hy - 0.104, hz + 0.045), (ex + 0.02 * s, hy - 0.097, hz + 0.044), (ex + 0.032 * s, hy - 0.088, hz + 0.054)],
                            [(0.003, 0.003), (0.004, 0.003), (0.002, 0.002)], lash, segs=6, subsurf=0))
        head.append(F.sweep(f"Brow{s}", [(0.018 * s, hy - 0.1, hz + 0.07), (0.044 * s, hy - 0.101, hz + 0.08), (0.07 * s, hy - 0.086, hz + 0.068)],
                            [0.006, 0.007, 0.004], hair, segs=6, subsurf=0))
        head.append(F.ellipsoid(f"Blush{s}", (0.062 * s, hy - 0.08, hz - 0.025), (0.026, 0.015, 0.017), blush, segs=10, rings=6))
        head.append(F.ellipsoid(f"Ear{s}", (0.105 * s, hy + 0.005, hz), (0.016, 0.024, 0.032), skin, segs=8, rings=6))
    head.append(F.sweep("Mouth", [(-0.035, hy - 0.088, hz - 0.035), (-0.015, hy - 0.1, hz - 0.058), (0.015, hy - 0.1, hz - 0.058), (0.037, hy - 0.087, hz - 0.03)],
                        [(0.005, 0.004), (0.011, 0.007), (0.011, 0.007), (0.005, 0.004)], mouth, segs=6, subsurf=0))
    head.append(F.sweep("Teeth", [(-0.02, hy - 0.099, hz - 0.046), (0.0, hy - 0.105, hz - 0.05), (0.02, hy - 0.099, hz - 0.045)], [(0.008, 0.004)] * 3, tooth, segs=5, subsurf=0))
    head.append(F.ellipsoid("HairCap", (0, hy + 0.012, hz + 0.03), (0.116, 0.112, 0.105), hair, segs=18, rings=10,
                            deform=lambda p: Vector((p.x, p.y * 0.35, p.z)) if (p.y < -0.04 and p.z < 0.05) else p))
    for s in (1, -1):
        head.append(F.sweep(f"Curl{s}", [(0.08 * s, hy - 0.06, hz + 0.02), (0.1 * s, hy - 0.06, hz - 0.04), (0.085 * s, hy - 0.07, hz - 0.09)], [0.022, 0.02, 0.012], hair, segs=8))
    bun = [((0, 0.03, 0.15), 0.06), ((0.05, 0.02, 0.13), 0.045), ((-0.05, 0.03, 0.13), 0.045), ((0.0, 0.07, 0.12), 0.05), ((0.02, 0.0, 0.19), 0.04)]
    for k, (d, r) in enumerate(bun):
        head.append(F.ellipsoid(f"Bun{k}", (d[0], hy + d[1], hz + d[2]), (r, r, r * 0.9), hair, segs=12, rings=8))
    F.transform(head, (0, 0, 0.75), (math.radians(-6), math.radians(-8), math.radians(-10)))
    o += head
    return o


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    F.run(ASSET, build, ROOT, height_hint="mince ~1,05 u, nuage levé ~1,45 u (aventurier : 1,22 u)",
          portrait_target=(0.02, -0.04, 0.88), portrait_cam=(-12, 6, 1.95), target_tris=None, renders="--no-renders" not in argv)
