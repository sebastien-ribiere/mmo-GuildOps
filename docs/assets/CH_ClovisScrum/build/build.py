"""CH_ClovisScrum — Clovis Scrum, figurine peinte (DA V2, docs/22 ; fiche docs/personnages/clovis-scrum.md).

  blender --background --factory-startup --python build.py [-- --no-renders]

Fiche : jaune moutarde, ceinture, sablier ; sablier de quinze minutes et clochette de cérémonie ; « Une
courte réunion de quinze minutes. Vous avez trois heures ? » Coordinateur. Silhouette en poire : épaules
étroites, ventre rond serré par une large ceinture, chaperon médiéval dont la longue queue retombe dans
le dos. Un sablier surdimensionné pend à la ceinture, sur la hanche droite (à l'écran) ; la main gauche
lève bien haut une clochette de cérémonie (on l'entend presque). Visage : enthousiaste, sourcils hauts,
grands yeux ronds, sourire ouvert, joues rondes, petite barbe en collier. Cotes : # inferred.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), "_figurines"))
import figurine as F  # noqa: E402
from mathutils import Vector  # noqa: E402

ASSET = "CH_ClovisScrum"


def build():
    P = F.paint
    skin = P("skin", "#E2A47E", dark="#9A5E44", light="#FFD0AE", strokes=0.24, noise=14)
    cheek = P("cheek", "#E28A74", dark="#A04A3A", light="#FFB8A4", strokes=0.2, noise=14)
    tunic = P("tunic", "#D0A83E", dark="#866A22", light="#F4D682", strokes=0.38)
    tunic_d = P("tunic_d", "#866A22", dark="#44340E", light="#B8984E", strokes=0.32)
    hood = P("hood", "#B0503A", dark="#5C2418", light="#DC8468", strokes=0.38)
    leather = P("leather", "#5E3E26", dark="#2A1A0E", light="#8A6444", strokes=0.35)
    brass = P("brass", "#E0B860", dark="#8A6430", light="#FFE8A8", strokes=0.3, zen=0.4)
    wood = P("wood", "#7A4E2D", dark="#3B2717", light="#A9754A", strokes=0.38)
    glass = P("glass", "#D6ECF0", dark="#8EB4C0", light="#FFFFFF", strokes=0.1, zen=0.45, ao=0.2)
    sand = P("sand", "#E8C478", dark="#A8843A", light="#FFE8B0", strokes=0.3, noise=24)
    tights = P("tights", "#6A4E7A", dark="#32223E", light="#9A7EAA")
    shoe = P("shoe", "#4E3322", dark="#22150C", light="#7A563A", strokes=0.35)
    hair = P("hair", "#8A5A30", dark="#442810", light="#BE8A58", strokes=0.42, noise=18)
    eye_w = P("eye_w", "#F4EEE2", flat=True)
    pupil = P("pupil", "#22180E", flat=True)
    mouth = P("mouth", "#6A2422", flat=True)
    tooth = P("tooth", "#F4ECD8", flat=True)
    o = []
    # --- jambes en collant prune, poulaines courtes
    for s in (1, -1):
        x = 0.07 * s
        o.append(F.loft(f"Shoe{s}", [(0.0, 0.042, 0.085, x, -0.04), (0.03, 0.046, 0.09, x, -0.042), (0.065, 0.04, 0.05, x, -0.01), (0.09, 0.036, 0.036, x, 0.0)], shoe, segs=10,
                        shape=lambda i, a: 1 + (0.25 * max(0.0, -math.sin(a)) if i < 2 else 0)))
        o.append(F.loft(f"Leg{s}", [(0.08, 0.034, 0.034, x), (0.2, 0.04, 0.04, x), (0.3, 0.05, 0.048, x * 1.05)], tights, segs=10, caps=(False, True)))
    # --- tunique en poire : ventre rond, épaules étroites, bas festonné
    o.append(F.loft("Tunic", [(0.26, 0.17, 0.155, 0, 0.0), (0.3, 0.2, 0.185, 0, -0.01), (0.4, 0.22, 0.205, 0, -0.03), (0.5, 0.205, 0.19, 0, -0.025),
                              (0.6, 0.16, 0.14, 0, -0.005), (0.68, 0.13, 0.11, 0, 0.0), (0.73, 0.07, 0.06, 0, 0.0)], tunic, segs=22, caps=(False, True),
                    shape=lambda i, a: 1 + (0.06 * abs(math.sin(6 * a)) if i == 0 else 0)))
    o.append(F.torus("Hem", (0, 0, 0.27), 0.17, 0.012, tunic_d, segs=28, rsegs=4, scale=(1, 0.92, 1)))
    # large ceinture de cuir à grosse boucle
    o.append(F.torus("Belt", (0, -0.025, 0.42), 0.215, 0.034, leather, segs=26, rsegs=6, scale=(1, 0.93, 0.8)))
    o.append(F.box("Buckle", (0, -0.235, 0.42), (0.07, 0.025, 0.06), brass, bevel=0.008))
    o.append(F.box("BuckleIn", (0, -0.248, 0.42), (0.035, 0.01, 0.03), leather, bevel=0.004))
    # --- sablier surdimensionné pendu à la ceinture (hanche droite à l'écran)
    gx, gy, gz = 0.22, -0.11, 0.3
    hg = []
    for k, z in enumerate((-0.11, 0.11)):
        hg.append(F.cylinder(f"GlassCap{k}", (0, 0, z - 0.012), (0, 0, z + 0.012), 0.07, wood, segs=16, bevel=0.006))
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.4
        hg.append(F.cylinder(f"Post{k}", (0.058 * math.cos(a), 0.058 * math.sin(a), -0.1), (0.058 * math.cos(a), 0.058 * math.sin(a), 0.1), 0.008, wood, segs=6))
    hg.append(F.loft("Bulbs", [(-0.1, 0.05, 0.05), (-0.06, 0.052, 0.052), (-0.02, 0.022, 0.022), (0.0, 0.01, 0.01), (0.02, 0.022, 0.022), (0.06, 0.052, 0.052), (0.1, 0.05, 0.05)],
                       glass, segs=16, caps=(False, False)))
    hg.append(F.loft("SandLow", [(-0.1, 0.044, 0.044), (-0.07, 0.046, 0.046), (-0.045, 0.03, 0.03)], sand, segs=12))
    hg.append(F.loft("SandHigh", [(0.02, 0.012, 0.012), (0.05, 0.036, 0.036), (0.065, 0.03, 0.03)], sand, segs=12))
    hg.append(F.cylinder("Stream", (0, 0, -0.045), (0, 0, 0.02), 0.003, sand, segs=5))
    hg.append(F.torus("Hook", (0, 0, 0.14), 0.022, 0.006, brass, segs=10, rsegs=4, rot=(math.pi / 2, 0, 0)))
    F.transform(hg, (0, 0, 0), (0.15, 0.25, 0), (gx, gy, gz))
    o += hg
    o.append(F.sweep("GlassStrap", [(0.17, -0.18, 0.42), (0.2, -0.15, 0.44), (gx + 0.035, gy - 0.02, gz + 0.135)], [0.01, 0.01, 0.008], leather, segs=6, subsurf=0))
    # --- bras droit : main posée sur le sablier ; bras gauche levé, clochette brandie
    sh, el, wr = Vector((0.13, 0.0, 0.66)), Vector((0.22, 0.0, 0.5)), Vector((0.25, -0.1, 0.42))
    o.append(F.ellipsoid("ShoulderR", tuple(sh), (0.06, 0.058, 0.052), tunic, segs=12, rings=8))
    o.append(F.sweep("SleeveR", [sh, sh.lerp(el, 0.5), el, el.lerp(wr, 0.5), wr], [(0.048, 0.046), (0.05, 0.048), (0.052, 0.05), (0.058, 0.054), (0.065, 0.06)], tunic, segs=12, caps=(True, False)))
    o.append(F.torus("CuffR", tuple(wr), 0.06, 0.012, tunic_d, segs=14, rsegs=4, rot=F.align(wr - el)))
    o.append(F.ellipsoid("HandR", (0.255, -0.12, 0.405), (0.036, 0.034, 0.036), skin, segs=10, rings=7))
    sh, el, wr = Vector((-0.13, 0.0, 0.66)), Vector((-0.27, -0.02, 0.74)), Vector((-0.33, -0.06, 0.9))
    o.append(F.ellipsoid("ShoulderL", tuple(sh), (0.06, 0.058, 0.052), tunic, segs=12, rings=8))
    o.append(F.sweep("SleeveL", [sh, sh.lerp(el, 0.5), el, el.lerp(wr, 0.5), wr], [(0.048, 0.046), (0.05, 0.048), (0.052, 0.05), (0.058, 0.054), (0.065, 0.06)], tunic, segs=12, caps=(True, False)))
    o.append(F.torus("CuffL", tuple(wr), 0.06, 0.012, tunic_d, segs=14, rsegs=4, rot=F.align(wr - el)))
    o.append(F.ellipsoid("HandL", (-0.335, -0.065, 0.93), (0.034, 0.032, 0.036), skin, segs=10, rings=7))
    # clochette tenue par le manche, cloche projetée vers l'extérieur par le geste (tenue verticale, elle
    # disparaissait dans la manche du bras levé)
    bell = []
    bell.append(F.cylinder("BellHandle", (0, 0, 0.0), (0, 0, 0.08), 0.013, wood, segs=8, bevel=0.004))
    bell.append(F.ellipsoid("BellKnob", (0, 0, 0.09), (0.02, 0.02, 0.018), wood, segs=8, rings=5))
    bell.append(F.loft("Bell", [(-0.005, 0.02, 0.02), (-0.03, 0.04, 0.04), (-0.08, 0.05, 0.05), (-0.11, 0.068, 0.068), (-0.12, 0.074, 0.074)], brass, segs=18, caps=(True, False)))
    bell.append(F.torus("BellLip", (0, 0, -0.118), 0.072, 0.008, brass, segs=18, rsegs=4))
    bell.append(F.ellipsoid("Clapper", (0.02, 0, -0.12), (0.016, 0.016, 0.016), wood, segs=8, rings=5))
    F.transform(bell, (0, 0, 0.05), (0.1, 1.3, 0), (-0.335, -0.065, 0.88))
    o += bell
    # traits de mouvement : deux petits arcs de son près de la cloche
    for k, r in enumerate((0.1, 0.135)):
        pts = [Vector((-0.42 - r * 0.2, -0.07, 0.86 + r * math.sin(a))) + Vector((-r * math.cos(a) * 0.6, 0, 0)) for a in (-0.6, 0.0, 0.6)]
        o.append(F.sweep(f"Ring{k}", pts, [0.005, 0.007, 0.005], brass, segs=5, subsurf=0))
    # --- tête ronde : sourire enthousiaste, barbe en collier, chaperon à longue queue
    hz, hy = 0.86, -0.01
    head = []
    head.append(F.loft("Neck", [(0.7, 0.045, 0.042), (0.77, 0.043, 0.04)], skin, segs=10, caps=(False, False), subsurf=0))
    head.append(F.ellipsoid("Head", (0, hy, hz), (0.118, 0.112, 0.118), skin, segs=20, rings=14))
    head.append(F.ellipsoid("Nose", (0, hy - 0.118, hz - 0.012), (0.026, 0.024, 0.024), cheek, segs=10, rings=7))
    for s in (1, -1):
        ex = 0.046 * s
        head.append(F.ellipsoid(f"Eye{s}", (ex, hy - 0.1, hz + 0.024), (0.026, 0.013, 0.03), eye_w, segs=12, rings=8))
        head.append(F.ellipsoid(f"Pupil{s}", (ex - 0.003 * s, hy - 0.112, hz + 0.022), (0.013, 0.005, 0.016), pupil, segs=8, rings=5))
        head.append(F.sweep(f"Brow{s}", [(0.02 * s, hy - 0.108, hz + 0.072), (0.046 * s, hy - 0.106, hz + 0.086), (0.072 * s, hy - 0.09, hz + 0.078)],
                            [0.008, 0.01, 0.006], hair, segs=6, subsurf=0))
        head.append(F.ellipsoid(f"Cheek{s}", (0.068 * s, hy - 0.09, hz - 0.03), (0.032, 0.02, 0.024), cheek, segs=10, rings=6))
        head.append(F.ellipsoid(f"Ear{s}", (0.116 * s, hy + 0.005, hz), (0.02, 0.028, 0.038), skin, segs=8, rings=6))
    head.append(F.sweep("Mouth", [(-0.045, hy - 0.098, hz - 0.042), (-0.02, hy - 0.112, hz - 0.068), (0.02, hy - 0.112, hz - 0.068), (0.045, hy - 0.098, hz - 0.042)],
                        [(0.006, 0.005), (0.014, 0.009), (0.014, 0.009), (0.006, 0.005)], mouth, segs=8, subsurf=0))
    head.append(F.sweep("Teeth", [(-0.028, hy - 0.11, hz - 0.052), (0.0, hy - 0.117, hz - 0.057), (0.028, hy - 0.11, hz - 0.052)], [(0.01, 0.005)] * 3, tooth, segs=5, subsurf=0))
    # barbe en collier : arc sous la mâchoire, d'une oreille à l'autre
    jaw = [Vector((0.105 * math.cos(a), hy + 0.1 * math.sin(a) - 0.005, hz - 0.03 - 0.07 * max(0.0, -math.sin(a)))) for a in [math.radians(d) for d in range(-10, -171, -20)]]
    head.append(F.sweep("Beard", jaw, [0.022] * len(jaw), hair, segs=8, subsurf=1))
    # chaperon : bourrelet enroulé (gros tore), calotte, queue (cornette) qui retombe sur l'épaule gauche
    head.append(F.torus("HoodRoll", (0, hy + 0.005, hz + 0.075), 0.11, 0.04, hood, segs=24, rsegs=8, scale=(1, 0.95, 1), rot=(-0.12, 0, 0.05)))
    head.append(F.ellipsoid("HoodCap", (0, hy + 0.01, hz + 0.1), (0.12, 0.115, 0.075), hood, segs=18, rings=8,
                            deform=lambda p: Vector((p.x, p.y, max(p.z, -0.01)))))
    # (une cornette tombant sur le côté avait été essayée : devant la joue, elle se lisait comme une mèche)
    head.append(F.sweep("Cornette", [(0.03, hy + 0.07, hz + 0.13), (0.06, hy + 0.14, hz + 0.1), (0.08, hy + 0.17, hz + 0.0), (0.09, hy + 0.16, hz - 0.12), (0.1, hy + 0.14, hz - 0.22)],
                        [0.04, 0.034, 0.028, 0.022, 0.016], hood, segs=10, subsurf=1))
    head.append(F.sweep("Fold", [(0.07, hy - 0.06, hz + 0.13), (0.11, hy + 0.0, hz + 0.16), (0.1, hy + 0.06, hz + 0.18)], [0.03, 0.035, 0.02], hood, segs=8))
    F.transform(head, (0, 0, 0.75), (math.radians(-4), math.radians(5), math.radians(8)))
    o += head
    return o


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    F.run(ASSET, build, ROOT, height_hint="moyen en poire ~1,05 u, clochette levée ~1,15 u (aventurier : 1,22 u)",
          portrait_target=(-0.03, -0.05, 0.88), portrait_cam=(-14, 6, 2.0), target_tris=None, renders="--no-renders" not in argv)
