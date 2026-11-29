"""CH_LeonDataOps — Léon DataOps, figurine peinte (DA V2, docs/22 ; fiche docs/personnages/leon-dataops.md).

  blender --background --factory-startup --python build.py [-- --no-renders]

Fiche : indigo, boule de cristal et graphiques stylisés ; « Il me manque seulement 30 000 observations pour
me prononcer. » Analyste. Silhouette : longiligne, droit, bras droit (à l'écran) levé qui brandit au-dessus
de la tête une grosse boule de cristal sur un pied de laiton : le disque clair se lit de loin. Dans la boule,
des graphiques stylisés (trois barres de couleur, une courbe) affleurent à la surface avant : aucun chiffre
(fiche). Main gauche au menton (il doute). Robe d'érudit indigo à étoiles dorées, écharpe, rouleaux de notes
à la ceinture. Visage : regard levé vers la boule, un sourcil haut, bouche en « hmm », boucles sombres.
Toutes les cotes sont des choix de design : # inferred.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), "_figurines"))
import figurine as F  # noqa: E402
from mathutils import Vector  # noqa: E402

ASSET = "CH_LeonDataOps"


def build():
    P = F.paint
    skin = P("skin", "#C98E68", dark="#80503A", light="#F0BE98", strokes=0.24, noise=14)
    robe = P("robe", "#5B5EA6", dark="#2C2E60", light="#9A9CDA", strokes=0.38)
    robe_d = P("robe_d", "#343665", dark="#181A36", light="#5E6096", strokes=0.32)
    gold = P("gold", "#E2BE6A", dark="#9A7430", light="#FFF0B8", strokes=0.3)
    scarf = P("scarf", "#D8C8E8", dark="#968AAE", light="#FFFFFF", strokes=0.3, noise=16)
    crystal = P("crystal", "#C8E4F4", dark="#7AA4C4", light="#FFFFFF", strokes=0.12, noise=6, zen=0.4, ao=0.2)
    bar_a = P("bar_a", "#E07A5F", dark="#A04A34", strokes=0.1, ao=0.1)
    bar_b = P("bar_b", "#F2C14E", dark="#B08A20", strokes=0.1, ao=0.1)
    bar_c = P("bar_c", "#5FA88A", dark="#2E6A50", strokes=0.1, ao=0.1)
    curve = P("curve", "#4A4AA0", dark="#22225A", strokes=0.1, ao=0.1)
    brass = P("brass", "#D8AE65", dark="#8A6430", light="#F4D9A0", strokes=0.3)
    page = P("page", "#EFE3C4", dark="#B8A47A", light="#FFF8E6", strokes=0.25, noise=20)
    pants = P("pants", "#3A3A52", dark="#1A1A28", light="#666684")
    boot = P("boot", "#4A3424", dark="#20150C", light="#76563C", strokes=0.35)
    hair = P("hair", "#2A2230", dark="#100C14", light="#5A4A64", strokes=0.42, noise=20)
    eye_w = P("eye_w", "#F4EEE2", flat=True)
    pupil = P("pupil", "#1E1A22", flat=True)
    mouth = P("mouth", "#6A3030", flat=True)
    o = []
    # --- bottes et pantalon sous la robe fendue
    for s in (1, -1):
        x = 0.07 * s
        o.append(F.loft(f"Boot{s}", [(0.0, 0.048, 0.08, x, -0.025), (0.03, 0.052, 0.084, x, -0.028), (0.08, 0.044, 0.056, x, -0.008), (0.17, 0.044, 0.046, x, 0.0)], boot, segs=12))
        o.append(F.loft(f"Leg{s}", [(0.15, 0.042, 0.042, x), (0.3, 0.048, 0.046, x)], pants, segs=10, caps=(False, True)))
    # --- robe d'érudit longue jusqu'au mollet, fendue devant, étoiles dorées
    o.append(F.loft("Robe", [(0.13, 0.17, 0.15, 0, 0.0), (0.25, 0.155, 0.135, 0, 0.0), (0.42, 0.13, 0.11, 0, 0.0), (0.5, 0.125, 0.105, 0, 0.0),
                             (0.62, 0.14, 0.11, 0, 0.0), (0.72, 0.15, 0.11, 0, 0.0), (0.8, 0.12, 0.09, 0, 0.0), (0.85, 0.06, 0.05, 0, 0.0)], robe, segs=22, caps=(False, True),
                    shape=lambda i, a: (0.82 if (i <= 1 and math.sin(a) < -0.9) else 1.0) + (0.035 * math.sin(9 * a) if i == 0 else 0)))
    o.append(F.torus("Hem", (0, 0, 0.14), 0.165, 0.012, robe_d, segs=28, rsegs=4, scale=(1, 0.9, 1)))
    o.append(F.torus("Sash", (0, 0, 0.5), 0.127, 0.02, robe_d, segs=24, rsegs=5, scale=(1, 0.85, 1)))
    for k, (a, z) in enumerate(((-1.9, 0.3), (-1.2, 0.2), (-0.7, 0.36), (-2.4, 0.4), (-1.6, 0.66), (-0.9, 0.7))):
        r = 0.16 - 0.06 * (z - 0.2)
        o.append(F.ellipsoid(f"Star{k}", (r * math.cos(a), r * 0.9 * math.sin(a), z), (0.011, 0.006, 0.011), gold, segs=6, rings=4,
                             deform=lambda p: p * (1 + 0.6 * abs(math.sin(2.5 * math.atan2(p.z, p.x))))))
    # rouleaux de notes glissés dans la ceinture (côté gauche à l'écran)
    for k, (x, ang) in enumerate(((-0.09, 0.3), (-0.115, 0.55))):
        o.append(F.cylinder(f"Note{k}", (x, -0.1, 0.42), (x - 0.05 * math.sin(ang), -0.11, 0.42 + 0.14 * math.cos(ang)), 0.018, page, segs=10, bevel=0.004))
    # écharpe claire en col
    o.append(F.torus("Scarf", (0, 0, 0.8), 0.072, 0.03, scarf, segs=18, rsegs=6))
    o.append(F.sweep("ScarfEnd", [(-0.04, -0.07, 0.8), (-0.06, -0.12, 0.7), (-0.06, -0.13, 0.6)], [(0.026, 0.009), (0.028, 0.01), (0.026, 0.009)], scarf, segs=6, subsurf=0))
    # --- bras droit levé, boule de cristal sur son pied au-dessus de la tête
    sh, el, wr = Vector((0.14, 0.0, 0.76)), Vector((0.25, -0.02, 0.92)), Vector((0.24, -0.06, 1.1))
    o.append(F.ellipsoid("ShoulderR", tuple(sh), (0.058, 0.056, 0.052), robe, segs=12, rings=8))
    o.append(F.sweep("SleeveR", [sh, sh.lerp(el, 0.5), el, el.lerp(wr, 0.5), wr], [(0.046, 0.044), (0.045, 0.043), (0.047, 0.045), (0.052, 0.05), (0.06, 0.056)], robe, segs=12, caps=(True, False)))
    o.append(F.torus("CuffR", tuple(wr), 0.058, 0.012, gold, segs=14, rsegs=4, rot=F.align(wr - el)))
    o.append(F.ellipsoid("HandR", (0.24, -0.065, 1.13), (0.034, 0.032, 0.036), skin, segs=10, rings=7))
    bx, by, bz = 0.24, -0.07, 1.29
    o.append(F.cylinder("Stand", (bx, by, 1.13), (bx, by, 1.18), 0.045, brass, segs=14, bevel=0.008, r1=0.055))
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.5
        o.append(F.sweep(f"Claw{k}", [(bx + 0.045 * math.cos(a), by + 0.045 * math.sin(a), 1.16), (bx + 0.07 * math.cos(a), by + 0.07 * math.sin(a), 1.2)], [0.008, 0.005], brass, segs=5, subsurf=0))
    o.append(F.ellipsoid("Crystal", (bx, by, bz), (0.12, 0.12, 0.12), crystal, segs=24, rings=16))
    # graphiques peints à la surface de la boule (trois barres et une courbe, sans chiffres), projetés sur la
    # sphère puis tournés vers la caméra du jeu (élévation ~30°). Des pièces enfoncées dans la boule avaient
    # été essayées : vues d'en haut, elles affleuraient par morceaux et dessinaient un visage.
    R = 0.12
    on_ball = lambda u, v: Vector((bx, by, bz)) + Vector((u, -R, v)).normalized() * (R + 0.002)
    chart = []
    for k, (u, hgt, m) in enumerate(((-0.04, 0.05, bar_a), (0.0, 0.08, bar_b), (0.04, 0.035, bar_c))):
        pts = [on_ball(u, -0.05 + hgt * t / 3) for t in range(4)]
        chart.append(F.sweep(f"Bar{k}", pts, [(0.015, 0.004)] * 4, m, segs=4, subsurf=0, ref=Vector((1, 0, 0))))
    curve_uv = [(-0.07, 0.0), (-0.035, 0.035), (0.0, 0.02), (0.035, 0.05), (0.068, 0.07)]
    chart.append(F.sweep("Curve", [on_ball(u, v) for u, v in curve_uv], [0.007] * 5, curve, segs=6, subsurf=0))
    F.transform(chart, (bx, by, bz), (math.radians(-30), 0, 0))
    o += chart
    # --- bras gauche : main au menton (il doute)
    sh, el, wr = Vector((-0.14, 0.0, 0.76)), Vector((-0.2, -0.06, 0.6)), Vector((-0.06, -0.12, 0.84))
    o.append(F.ellipsoid("ShoulderL", tuple(sh), (0.058, 0.056, 0.052), robe, segs=12, rings=8))
    o.append(F.sweep("SleeveL", [sh, sh.lerp(el, 0.5), el, el.lerp(wr, 0.5), wr], [(0.046, 0.044), (0.045, 0.043), (0.047, 0.045), (0.05, 0.048), (0.054, 0.05)], robe, segs=12, caps=(True, False)))
    o.append(F.torus("CuffL", tuple(wr), 0.052, 0.012, gold, segs=14, rsegs=4, rot=F.align(wr - el)))
    # --- tête : boucles sombres, regard levé vers la boule
    hz, hy = 0.97, 0.0
    head = []
    head.append(F.loft("Neck", [(0.8, 0.04, 0.038), (0.88, 0.038, 0.036)], skin, segs=10, caps=(False, False), subsurf=0))
    head.append(F.ellipsoid("Head", (0, hy, hz), (0.105, 0.108, 0.125), skin, segs=20, rings=14,
                            deform=lambda p: Vector((p.x * (1 - 0.15 * max(0.0, -p.z) / 0.125), p.y, p.z))))
    head.append(F.ellipsoid("Nose", (0, hy - 0.11, hz - 0.01), (0.022, 0.022, 0.03), skin, segs=10, rings=7))
    for s in (1, -1):
        ex = 0.044 * s
        head.append(F.ellipsoid(f"Eye{s}", (ex, hy - 0.094, hz + 0.022), (0.025, 0.012, 0.028), eye_w, segs=12, rings=8))
        # pupilles en haut à droite : il regarde la boule
        head.append(F.ellipsoid(f"Pupil{s}", (ex + 0.008, hy - 0.105, hz + 0.034), (0.012, 0.005, 0.014), pupil, segs=8, rings=5))
        lift = 0.024 if s > 0 else 0.0
        head.append(F.sweep(f"Brow{s}", [(0.018 * s, hy - 0.103, hz + 0.062 + lift * 0.4), (0.045 * s, hy - 0.103, hz + 0.074 + lift), (0.072 * s, hy - 0.088, hz + 0.066 + lift * 0.6)],
                            [0.008, 0.01, 0.006], hair, segs=6, subsurf=0))
        head.append(F.ellipsoid(f"Ear{s}", (0.105 * s, hy + 0.005, hz), (0.017, 0.026, 0.036), skin, segs=8, rings=6))
    # bouche en « hmm » : petit trait de travers (un bouc avait été essayé : il masquait la bouche)
    head.append(F.sweep("Mouth", [(-0.018, hy - 0.098, hz - 0.064), (0.0, hy - 0.103, hz - 0.06), (0.02, hy - 0.098, hz - 0.066)],
                        [(0.005, 0.004), (0.006, 0.005), (0.004, 0.003)], mouth, segs=6, subsurf=0))
    # boucles : calotte et grappes de boucles rondes tout autour
    head.append(F.ellipsoid("HairCap", (0, hy + 0.015, hz + 0.035), (0.118, 0.116, 0.112), hair, segs=18, rings=10,
                            deform=lambda p: Vector((p.x, p.y, p.z)) if (p.y > -0.04 or p.z > 0.045) else Vector((p.x, p.y * 0.3, p.z))))
    for k in range(14):
        a = 2 * math.pi * k / 14
        if -2.2 < a - math.pi < -0.9 and k % 2:   # pas de boucles sur le visage
            continue
        r = 0.112
        z = hz + 0.07 + 0.03 * math.sin(3 * a)
        y = hy + r * math.sin(a) * 0.95
        if y < hy - 0.06:
            z += 0.035
        head.append(F.ellipsoid(f"Curl{k}", (r * math.cos(a), y, z), (0.04, 0.04, 0.036), hair, segs=10, rings=7))
    for k in range(5):
        a = math.pi * (0.15 + 0.7 * k / 4)
        head.append(F.ellipsoid(f"Top{k}", (0.07 * math.cos(a), hy + 0.02 - 0.03 * math.sin(a), hz + 0.12), (0.042, 0.042, 0.035), hair, segs=10, rings=7))
    F.transform(head, (0, 0, 0.82), (math.radians(-8), math.radians(6), math.radians(-6)))
    o += head
    # main gauche posée sous le menton (après l'inclinaison de la tête)
    o.append(F.ellipsoid("HandL", (-0.04, -0.13, 0.86), (0.032, 0.03, 0.034), skin, segs=10, rings=7))
    return o


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    F.run(ASSET, build, ROOT, height_hint="longiligne ~1,15 u, boule levée ~1,37 u (aventurier : 1,22 u)",
          portrait_target=(0.05, -0.05, 1.0), portrait_cam=(12, 6, 2.1), target_tris=None, renders="--no-renders" not in argv)
