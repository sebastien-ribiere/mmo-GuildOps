"""CH_ArchibaldPlatform — Archibald Platform, figurine peinte (DA V2, docs/22 ; fiche
docs/personnages/archibald-platform.md).

  blender --background --factory-startup --python build.py [-- --no-renders]

Fiche : vert mousse, carte roulée et trousse à gabarits ; « Encore une quête unique ? Donne-moi un mois
pour la rendre standard. » Bâtisseur et standardisateur. Silhouette en bloc : torse et tête aux sections
presque carrées (il range tout dans des gabarits), épaules larges, barbe carrée, béret plat. La carte des
chemins dorés, roulée, est calée sous le bras gauche (à l'écran) et dépasse franchement : trait horizontal.
De l'autre main il porte sa trousse à gabarits (boîte à poignée d'où sortent une équerre et une règle).
Compas pointe en bas dans la poche de poitrine. Visage : sourcils épais et droits, petits yeux plissés,
sourire assuré. Toutes les cotes sont des choix de design : # inferred.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), "_figurines"))
import figurine as F  # noqa: E402
from mathutils import Vector  # noqa: E402

ASSET = "CH_ArchibaldPlatform"


def squarish(n=3.2, k=1.0):
    """Facteur radial d'une superellipse : sections presque carrées aux coins arrondis."""
    def f(i, a):
        c, s = abs(math.cos(a)), abs(math.sin(a))
        return 1 + k * ((c ** n + s ** n) ** (-1 / n) - 1)
    return f


def build():
    P = F.paint
    skin = P("skin", "#D9A07A", dark="#94583E", light="#F8CCA8", strokes=0.25, noise=14)
    nose = P("nose", "#D88A70", dark="#9C4A3C", light="#FFC0A4", strokes=0.2, noise=14)
    vest = P("vest", "#7E9A5A", dark="#465A2E", light="#B4CC8C", strokes=0.38)
    vest_d = P("vest_d", "#4A5D33", dark="#24301A", light="#748C58", strokes=0.32)
    shirt = P("shirt", "#E8DCC0", dark="#AC9C78", light="#FFF6E2", strokes=0.25, noise=14)
    pants = P("pants", "#5A5048", dark="#2A2420", light="#887C70")
    boot = P("boot", "#5E3E26", dark="#2A1A0E", light="#8A6444", strokes=0.35)
    leather = P("leather", "#8A5A34", dark="#43281A", light="#BE8A5C", strokes=0.36)
    brass = P("brass", "#D8AE65", dark="#8A6430", light="#F4D9A0", strokes=0.3)
    wood = P("wood", "#C8A070", dark="#7A5430", light="#EED2A2", strokes=0.35, noise=12)
    map_p = P("map", "#EBDDB8", dark="#B09A6C", light="#FFF6DC", strokes=0.28, noise=18)
    gold = P("gold_path", "#E0B040", dark="#9A7018", light="#FFE08A", strokes=0.2)
    cap = P("cap", "#3F5230", dark="#1E2816", light="#6A8250", strokes=0.38)
    hair = P("hair", "#8A7A68", dark="#463C30", light="#BCAE9A", strokes=0.42, noise=18)
    eye_w = P("eye_w", "#F4EEE2", flat=True)
    pupil = P("pupil", "#2A2018", flat=True)
    mouth = P("mouth", "#6A2C28", flat=True)
    o = []
    # --- jambes droites, bottes carrées
    for s in (1, -1):
        x = 0.095 * s
        o.append(F.loft(f"Boot{s}", [(0.0, 0.07, 0.11, x, -0.03), (0.035, 0.074, 0.114, x, -0.032), (0.08, 0.066, 0.09, x, -0.015),
                                       (0.15, 0.062, 0.062, x, 0.0), (0.18, 0.066, 0.066, x, 0.0)], boot, segs=12, shape=squarish(4, 0.6)))
        o.append(F.loft(f"Leg{s}", [(0.17, 0.06, 0.06, x), (0.28, 0.066, 0.064, x), (0.37, 0.075, 0.07, x * 0.95)], pants, segs=12, caps=(False, True)))
    # --- torse en bloc : chemise claire, gilet long vert mousse ouvert devant
    sq = squarish(3.2, 0.85)
    o.append(F.loft("Shirt", [(0.34, 0.19, 0.15), (0.5, 0.2, 0.155), (0.62, 0.215, 0.155), (0.7, 0.22, 0.15), (0.75, 0.17, 0.12), (0.78, 0.08, 0.07)],
                    shirt, segs=20, shape=sq, caps=(False, True)))

    def vest_shape(i, a):
        f = sq(i, a)
        front = math.sin(a) < 0 and abs(math.cos(a)) < 0.3   # ouverture devant : le gilet s'écarte
        return f * (0.96 if front else 1.04)
    o.append(F.loft("Vest", [(0.3, 0.205, 0.165), (0.42, 0.21, 0.168), (0.56, 0.222, 0.165), (0.68, 0.228, 0.16), (0.74, 0.2, 0.135)],
                    vest, segs=20, shape=vest_shape, caps=(False, False)))
    o.append(F.torus("VestHem", (0, 0, 0.305), 0.205, 0.012, vest_d, segs=28, rsegs=4, scale=(1, 0.8, 1)))
    for s in (1, -1):
        o.append(F.sweep(f"Lapel{s}", [(0.02 * s, -0.16, 0.74), (0.05 * s, -0.17, 0.62), (0.055 * s, -0.175, 0.48), (0.05 * s, -0.172, 0.32)],
                         [(0.022, 0.008), (0.026, 0.009), (0.022, 0.009), (0.02, 0.008)], vest_d, segs=6, subsurf=0))
        for k, z in enumerate((0.42, 0.52, 0.62)):
            o.append(F.ellipsoid(f"Button{s}{k}", (0.075 * s, -0.172, z), (0.012, 0.008, 0.012), brass, segs=8, rings=5))
    o.append(F.torus("Belt", (0, 0, 0.36), 0.2, 0.018, leather, segs=26, rsegs=5, scale=(1, 0.8, 1)))
    o.append(F.box("Buckle", (0, -0.163, 0.36), (0.05, 0.016, 0.042), brass, bevel=0.006))
    # poche de poitrine, compas pointe en bas (outil de plan)
    o.append(F.box("Pocket", (-0.09, -0.172, 0.6), (0.07, 0.014, 0.06), vest_d, bevel=0.006))
    o.append(F.cylinder("CompassA", (-0.095, -0.18, 0.67), (-0.11, -0.182, 0.55), 0.006, brass, segs=6))
    o.append(F.cylinder("CompassB", (-0.095, -0.18, 0.67), (-0.075, -0.182, 0.56), 0.006, brass, segs=6))
    o.append(F.ellipsoid("CompassHead", (-0.095, -0.18, 0.675), (0.012, 0.008, 0.012), brass, segs=8, rings=5))
    # --- bras : gauche (à l'écran) serre la carte roulée sous l'aisselle ; droit porte la trousse
    for s, sh, el, wr in ((-1, Vector((-0.22, 0.0, 0.7)), Vector((-0.27, -0.02, 0.53)), Vector((-0.17, -0.14, 0.5))),
                          (1, Vector((0.22, 0.0, 0.7)), Vector((0.28, 0.0, 0.52)), Vector((0.3, -0.02, 0.36)))):
        o.append(F.ellipsoid(f"Shoulder{s}", tuple(sh), (0.075, 0.072, 0.065), shirt, segs=12, rings=8))
        o.append(F.sweep(f"Sleeve{s}", [sh, sh.lerp(el, 0.5), el + (el - sh).normalized() * 0.01], [(0.07, 0.066), (0.068, 0.064), (0.064, 0.06)], shirt, segs=12, caps=(True, False)))
        # manches retroussées : bourrelet au coude, avant-bras nu
        o.append(F.torus(f"Roll{s}", tuple(el), 0.064, 0.02, shirt, segs=14, rsegs=5, rot=F.align(wr - el)))
        o.append(F.sweep(f"Forearm{s}", [el, el.lerp(wr, 0.5), wr], [0.05, 0.048, 0.044], skin, segs=10))
    o.append(F.ellipsoid("HandL", (-0.15, -0.15, 0.5), (0.045, 0.04, 0.042), skin, segs=12, rings=8))
    o.append(F.ellipsoid("HandR", (0.305, -0.025, 0.33), (0.045, 0.04, 0.048), skin, segs=12, rings=8))
    # --- carte des chemins dorés : grand rouleau calé sous le bras gauche, qui dépasse devant et derrière
    a, b = Vector((-0.12, -0.3, 0.55)), Vector((-0.32, 0.22, 0.6))
    o.append(F.cylinder("MapRoll", tuple(a), tuple(b), 0.05, map_p, segs=16, bevel=0.008))
    o.append(F.torus("MapTie", tuple(a.lerp(b, 0.25)), 0.052, 0.009, cap, segs=14, rsegs=4, rot=F.align(b - a)))
    # bout déroulé côté spectateur : on voit un tracé de chemin doré
    o.append(F.ellipsoid("MapEnd", tuple(a), (0.05, 0.05, 0.05), map_p, segs=12, rings=6, rot=F.align(b - a),
                         deform=lambda p: Vector((p.x, p.y, p.z * 0.2))))
    o.append(F.sweep("MapFlap", [a + Vector((0.0, 0.0, -0.04)), a + Vector((0.03, -0.04, -0.09)), a + Vector((0.035, -0.06, -0.15))],
                     [(0.05, 0.004), (0.052, 0.004), (0.05, 0.004)], map_p, segs=4, subsurf=0, ref=Vector((1, 0, 0))))
    o.append(F.sweep("MapPath", [a + Vector((0.0, -0.018, -0.06)), a + Vector((0.02, -0.04, -0.1)), a + Vector((0.01, -0.055, -0.14))],
                     [(0.008, 0.004)] * 3, gold, segs=4, subsurf=0))
    # --- trousse à gabarits : boîte de bois cerclée, poignée, équerre et règle qui dépassent
    kx, ky, kz = 0.33, -0.03, 0.2
    o.append(F.box("Kit", (kx, ky, kz), (0.25, 0.11, 0.17), leather, bevel=0.016))
    o.append(F.box("KitBand", (kx, ky, kz + 0.035), (0.255, 0.115, 0.026), brass, bevel=0.005))
    o.append(F.box("KitLatch", (kx, ky - 0.058, kz + 0.035), (0.035, 0.012, 0.04), brass, bevel=0.004))
    o.append(F.sweep("KitHandle", [(kx - 0.06, ky, kz + 0.085), (kx - 0.04, ky, kz + 0.13), (kx, ky, kz + 0.14), (kx + 0.04, ky, kz + 0.13), (kx + 0.06, ky, kz + 0.085)],
                     [0.012] * 5, leather, segs=6, subsurf=0))
    # équerre (triangle évidé) et règle graduée, dans le plan de l'image : lecture « gabarits »
    tri = [(kx + 0.105, ky - 0.01, kz + 0.08), (kx + 0.105, ky - 0.01, kz + 0.34), (kx + 0.0, ky - 0.01, kz + 0.08)]
    for k in range(3):
        o.append(F.cylinder(f"Square{k}", tri[k], tri[(k + 1) % 3], 0.013, wood, segs=6))
    o.append(F.box("Ruler", (kx - 0.085, ky + 0.02, kz + 0.2), (0.032, 0.012, 0.27), wood, bevel=0.003, rot=(0, 0.22, 0)))
    for k in range(5):
        F.transform([o.append(F.box(f"Tick{k}", (kx - 0.093, ky + 0.012, kz + 0.1 + 0.045 * k), (0.016, 0.004, 0.005), vest_d)) or o[-1]],
                    (kx - 0.085, ky + 0.02, kz + 0.2), (0, 0.22, 0))
    # --- tête carrée, barbe carrée, béret plat
    hz, hy = 0.92, 0.0
    head = []
    head.append(F.loft("Neck", [(0.76, 0.06, 0.055), (0.84, 0.058, 0.054)], skin, segs=12, caps=(False, False), subsurf=0))
    head.append(F.loft("Head", [(hz - 0.12, 0.08, 0.08), (hz - 0.09, 0.115, 0.11), (hz, 0.125, 0.12), (hz + 0.08, 0.118, 0.115), (hz + 0.12, 0.08, 0.08), (hz + 0.135, 0.02, 0.02)],
                       skin, segs=20, shape=squarish(3.0, 0.7)))
    head.append(F.ellipsoid("Nose", (0, hy - 0.13, hz - 0.005), (0.036, 0.034, 0.042), nose, segs=12, rings=8,
                            deform=lambda p: Vector((p.x, p.y, p.z + 0.4 * max(0.0, p.z) * 0))))
    for s in (1, -1):
        ex = 0.05 * s
        # petits yeux plissés de contentement
        head.append(F.ellipsoid(f"Eye{s}", (ex, hy - 0.118, hz + 0.025), (0.024, 0.01, 0.014), eye_w, segs=12, rings=6))
        head.append(F.ellipsoid(f"Pupil{s}", (ex, hy - 0.126, hz + 0.023), (0.012, 0.005, 0.011), pupil, segs=8, rings=5))
        head.append(F.sweep(f"Lid{s}", [(ex - 0.026 * s, hy - 0.12, hz + 0.03), (ex, hy - 0.13, hz + 0.038), (ex + 0.026 * s, hy - 0.118, hz + 0.03)],
                            [(0.006, 0.005), (0.007, 0.006), (0.005, 0.004)], mouth, segs=6, subsurf=0))
        # sourcils épais et droits (règle !)
        head.append(F.box(f"Brow{s}", (0.05 * s, hy - 0.125, hz + 0.068), (0.06, 0.022, 0.02), hair, bevel=0.007, rot=(0, 0, 0.06 * s)))
        head.append(F.ellipsoid(f"Ear{s}", (0.128 * s, hy + 0.0, hz + 0.0), (0.022, 0.034, 0.045), skin, segs=10, rings=6))
    # barbe carrée (bloc arrondi), moustache, sourire assuré qui remonte les joues
    head.append(F.loft("Beard", [(hz - 0.2, 0.075, 0.03, 0, hy - 0.1), (hz - 0.15, 0.11, 0.05, 0, hy - 0.095), (hz - 0.07, 0.125, 0.06, 0, hy - 0.08),
                                 (hz - 0.02, 0.125, 0.06, 0, hy - 0.06)], hair, segs=16, shape=squarish(3.5, 0.9), caps=(True, False)))
    for s in (1, -1):
        head.append(F.sweep(f"Stache{s}", [(0.0, hy - 0.152, hz - 0.045), (0.04 * s, hy - 0.15, hz - 0.05), (0.075 * s, hy - 0.13, hz - 0.06)],
                            [0.02, 0.022, 0.014], hair, segs=8, subsurf=0))
        head.append(F.ellipsoid(f"Cheek{s}", (0.075 * s, hy - 0.11, hz - 0.02), (0.035, 0.02, 0.028), nose, segs=10, rings=6))
    head.append(F.sweep("Mouth", [(-0.035, hy - 0.142, hz - 0.075), (0.0, hy - 0.152, hz - 0.085), (0.035, hy - 0.142, hz - 0.075)],
                        [(0.006, 0.004), (0.01, 0.006), (0.006, 0.004)], mouth, segs=6, subsurf=0))
    head.append(F.ellipsoid("HairBack", (0, hy + 0.04, hz + 0.0), (0.13, 0.1, 0.1), hair, segs=14, rings=8))
    # béret plat, débordant, légèrement de travers, queue de béret
    beret = []
    beret.append(F.ellipsoid("Beret", (0, 0, 0), (0.17, 0.165, 0.05), cap, segs=24, rings=10,
                             deform=lambda p: Vector((p.x, p.y, p.z * (1.0 if p.z > 0 else 0.5)))))
    beret.append(F.torus("BeretBand", (0, 0, -0.022), 0.122, 0.014, vest_d, segs=22, rsegs=5))
    beret.append(F.cylinder("BeretStalk", (0, 0, 0.045), (0.006, 0.0, 0.07), 0.009, cap, segs=6))
    F.transform(beret, (0, 0, 0), (math.radians(-4), math.radians(-10), 0), (0.01, 0.0, hz + 0.135))
    head += beret
    F.transform(head, (0, 0, 0.78), (0, 0, math.radians(-4)))
    o += head
    return o


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    F.run(ASSET, build, ROOT, height_hint="moyen et carré, béret compris ~1,15 u (aventurier : 1,22 u)",
          portrait_target=(0.0, -0.05, 0.9), portrait_cam=(-14, 6, 2.0), target_tris=None, renders="--no-renders" not in argv)
