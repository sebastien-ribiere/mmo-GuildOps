"""CH_JeanMichelSRE — Jean-Michel SRE, figurine peinte (DA V2, docs/22 ; fiche docs/personnages/jean-michel-sre.md).

  blender --background --factory-startup --python build.py [-- --no-renders]

Fiche : tunique bleu gris, loupe, petit automate, posture d'observation ; « J'ai presque terminé la
machine qui résoudra le problème à ma place. » Silhouette opposée à Gérard : grand, maigre, voûté,
longue veste fendue, épaules étroites, tête en avant. Il examine à la loupe (surdimensionnée) le petit
automate posé dans sa paume gauche, bras tendu : la scène se lit de gauche à droite en caméra iso.
Visage : long, nez pointu, crâne dégarni, touffes grises, sourcils levés, un œil plissé.
Toutes les cotes sont des choix de design (aucune image de référence) : # inferred.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), "_figurines"))
import figurine as F  # noqa: E402
from mathutils import Vector  # noqa: E402

ASSET = "CH_JeanMichelSRE"


def build():
    P = F.paint
    skin = P("skin", "#E6BC9C", dark="#A06A55", light="#FFDDC2", strokes=0.25, noise=14)
    nose = P("nose", "#DE9C82", dark="#9C5A48", light="#FFC9AE", strokes=0.2, noise=14)
    coat = P("coat", "#6F8FA3", dark="#3B4F5A", light="#A9C3D2", strokes=0.38)
    coat_d = P("coat_d", "#4A6272", dark="#26343D", light="#7E98A8", strokes=0.3)
    brass = P("brass", "#C9A04E", dark="#6E5222", light="#F2D98E", strokes=0.35, noise=12)
    pants = P("pants", "#5E5852", dark="#2E2A27", light="#8C847A")
    shoe = P("shoe", "#3E3430", dark="#1C1614", light="#6E5E54")
    leather = P("leather", "#7A4E2D", dark="#3B2717", light="#A9754A", strokes=0.32)
    hair = P("hair", "#C9C6C0", dark="#77746E", light="#F2F0EC", strokes=0.4, noise=18)
    wood = P("wood", "#9A6A40", dark="#4E321C", light="#C99868", strokes=0.4, noise=12)
    glass = P("glass", "#BFE0E8", dark="#6F9EAD", light="#F2FBFD", strokes=0.15, zen=0.4)
    bot = P("bot", "#B5793E", dark="#5E3A1A", light="#E3AE70", strokes=0.3, noise=12)
    eye_w = P("eye_w", "#F4EEE2", flat=True)
    pupil = P("pupil", "#2A1C14", flat=True)
    lens_d = P("lens_d", "#2E4A5C", flat=True)
    mouth = P("mouth", "#6A2E2A", flat=True)
    o = []
    lean = lambda z: -0.11 * max(0.0, (z - 0.45) / 0.6) ** 1.6   # dos voûté : le haut part en avant
    # --- pieds longs et pointus, jambes fines
    for s in (1, -1):
        o.append(F.sweep(f"Shoe{s}", [(0.075 * s, 0.03, 0.035), (0.077 * s, -0.04, 0.04), (0.08 * s, -0.13, 0.03), (0.082 * s, -0.17, 0.035)],
                         [(0.05, 0.045), (0.058, 0.05), (0.046, 0.034), (0.018, 0.014)], shoe, segs=10))
        o.append(F.loft(f"Leg{s}", [(0.05, 0.05, 0.05, 0.075 * s, 0.02), (0.25, 0.052, 0.052, 0.073 * s, 0.01),
                                     (0.45, 0.062, 0.062, 0.07 * s, 0.0)], pants, segs=10, caps=(True, False)))
    # --- longue veste fendue devant (deux pans), épaules étroites, dos voûté
    secs = []
    for z, rx, ry in ((0.25, 0.185, 0.16), (0.4, 0.158, 0.132), (0.55, 0.14, 0.115), (0.68, 0.14, 0.11),
                      (0.8, 0.15, 0.11), (0.9, 0.15, 0.105), (0.96, 0.11, 0.085), (1.0, 0.06, 0.055)):
        secs.append((z, rx, ry, 0.0, lean(z)))
    # fente avant : on creuse la jupe au centre avant (sin a ~ -1 -> face -Y) en bas seulement
    def slit(i, a):
        if i <= 1 and math.sin(a) < -0.92:
            return 0.86
        return 1 + 0.03 * math.sin(5 * a) * (1 if i <= 1 else 0)
    o.append(F.loft("Coat", secs, coat, segs=20, shape=slit))
    o.append(F.torus("CoatHem", (0, lean(0.25), 0.255), 0.182, 0.012, coat_d, segs=24, rsegs=5, scale=(1, 0.87, 1)))
    # col montant
    o.append(F.loft("Collar", [(0.94, 0.1, 0.085, 0, lean(0.94) + 0.01), (1.03, 0.085, 0.075, 0, lean(1.03) + 0.025)],
                    coat_d, segs=16, caps=(False, False), subsurf=1))
    # boutons de laiton en ligne, ceinture fine et engrenage pendu
    for k, z in enumerate((0.58, 0.68, 0.78, 0.88)):
        o.append(F.ellipsoid(f"Button{k}", (0.0, lean(z) - 0.112, z), (0.016, 0.01, 0.016), brass, segs=8, rings=5))
    o.append(F.torus("Belt", (0, lean(0.55) + 0.0, 0.55), 0.142, 0.014, leather, segs=24, rsegs=5, scale=(1, 0.82, 1)))
    o.append(F.torus("Gear", (0.14, lean(0.5) - 0.06, 0.47), 0.035, 0.011, brass, segs=12, rsegs=4, rot=(math.pi / 2, 0, 0.7)))
    for k in range(6):
        a = k * math.pi / 3
        o.append(F.box(f"Tooth{k}", (0.14 + 0.048 * math.cos(a) * 0.766, lean(0.5) - 0.06 - 0.048 * math.cos(a) * 0.643, 0.47 + 0.048 * math.sin(a)),
                       (0.014, 0.014, 0.014), brass))
    o.append(F.box("Pouch", (-0.135, lean(0.5) - 0.06, 0.49), (0.06, 0.05, 0.08), leather, bevel=0.012, rot=(0, 0, -0.6)))
    # --- bras longs et fins ; droit tient la loupe, gauche tend l'automate
    sh_r, el_r, wr_r = Vector((0.14, lean(0.92), 0.92)), Vector((0.2, -0.2, 0.74)), Vector((0.06, -0.31, 0.86))
    sh_l, el_l, wr_l = Vector((-0.14, lean(0.92), 0.92)), Vector((-0.24, -0.15, 0.74)), Vector((-0.27, -0.29, 0.73))
    for tag, sh, el, wr in (("R", sh_r, el_r, wr_r), ("L", sh_l, el_l, wr_l)):
        o.append(F.sweep(f"Sleeve{tag}", [sh + Vector((0, 0, 0.015)), sh.lerp(el, 0.5), el, el.lerp(wr, 0.75)],
                         [(0.055, 0.05), (0.05, 0.047), (0.047, 0.045), (0.05, 0.048)], coat, segs=10))
        o.append(F.torus(f"Cuff{tag}", tuple(el.lerp(wr, 0.78)), 0.05, 0.012, coat_d, segs=12, rsegs=4, rot=F.align(wr - el)))
        o.append(F.ellipsoid(f"Shoulder{tag}", tuple(sh), (0.065, 0.065, 0.055), coat, segs=12, rings=8))
    # main droite : poing serré sur le manche de la loupe
    o.append(F.ellipsoid("HandR", (0.045, -0.33, 0.875), (0.035, 0.04, 0.042), skin, segs=12, rings=8))
    # loupe surdimensionnée : manche, cerclage laiton, verre
    lc = Vector((-0.11, -0.37, 0.94))
    o.append(F.cylinder("LoupeHandle", (0.06, -0.33, 0.83), tuple(lc + Vector((0.065, 0.0, -0.05))), 0.014, wood, segs=8))
    ax = Vector((-0.55, -0.35, -0.75))   # le verre regarde l'automate (en bas à gauche, vers l'avant)
    o.append(F.torus("LoupeRim", tuple(lc), 0.09, 0.016, brass, segs=24, rsegs=6, rot=F.align(ax)))
    o.append(F.ellipsoid("LoupeGlass", (0, 0, 0), (0.084, 0.084, 0.009), glass, segs=18, rings=6))
    F.transform([o[-1]], (0, 0, 0), F.align(ax), tuple(lc))
    # main gauche : paume ouverte, l'automate posé dessus
    o.append(F.ellipsoid("HandL", (-0.285, -0.31, 0.715), (0.05, 0.055, 0.025), skin, segs=12, rings=8))
    o.append(F.ellipsoid("ThumbL", (-0.245, -0.33, 0.735), (0.016, 0.03, 0.016), skin, segs=8, rings=6, rot=(0, 0, 0.6)))
    # --- petit automate (laiton et bois) : corps rond, gros œil-lentille, antenne, clé de remontage
    bx, by, bz = -0.29, -0.31, 0.735
    o.append(F.ellipsoid("BotBody", (bx, by, bz + 0.055), (0.045, 0.04, 0.05), bot, segs=12, rings=8))
    o.append(F.ellipsoid("BotHead", (bx, by - 0.005, bz + 0.13), (0.038, 0.035, 0.034), brass, segs=12, rings=8))
    o.append(F.ellipsoid("BotEye", (bx, by - 0.037, bz + 0.132), (0.019, 0.01, 0.019), lens_d, segs=10, rings=6))
    o.append(F.torus("BotEyeRim", (bx, by - 0.036, bz + 0.132), 0.02, 0.005, brass, segs=12, rsegs=4, rot=(math.pi / 2, 0, 0)))
    o.append(F.cylinder("BotAntenna", (bx, by, bz + 0.16), (bx + 0.01, by, bz + 0.2), 0.004, brass, segs=6))
    o.append(F.ellipsoid("BotBulb", (bx + 0.01, by, bz + 0.205), (0.01, 0.01, 0.01), bot, segs=8, rings=5))
    for s in (1, -1):
        o.append(F.cylinder(f"BotLeg{s}", (bx + 0.02 * s, by, bz + 0.015), (bx + 0.022 * s, by, bz + 0.0), 0.012, brass, segs=8))
        o.append(F.cylinder(f"BotArm{s}", (bx + 0.045 * s, by, bz + 0.07), (bx + 0.06 * s, by - 0.015, bz + 0.03), 0.008, brass, segs=6))
    o.append(F.cylinder("BotKey", (bx, by + 0.035, bz + 0.06), (bx, by + 0.065, bz + 0.06), 0.005, brass, segs=6))
    o.append(F.torus("BotKeyLoop", (bx, by + 0.072, bz + 0.06), 0.014, 0.004, brass, segs=10, rsegs=4, rot=(0, math.pi / 2, 0)))
    # --- tête allongée, penchée vers l'automate
    head = []
    hz, hy = 1.14, -0.13
    head.append(F.loft("Neck", [(0.97, 0.042, 0.04, 0, -0.08), (1.06, 0.04, 0.038, 0, -0.11)], skin, segs=10, caps=(False, False), subsurf=0))

    def long_face(p):   # menton pointu, crâne haut et étroit
        if p.z < 0:
            k = 1 - 0.35 * min(1.0, -p.z / 1.0)
            p.x *= k
            p.y = p.y * (0.92 if p.y > 0 else 1.0)
        return p
    head.append(F.ellipsoid("Head", (0, hy, hz), (0.112, 0.118, 0.152), skin, segs=20, rings=14, deform=long_face))
    head.append(F.sweep("Nose", [(0, hy - 0.1, hz + 0.015), (0, hy - 0.155, hz - 0.015), (0, hy - 0.195, hz - 0.04)],
                        [(0.028, 0.028), (0.025, 0.023), (0.013, 0.013)], nose, segs=10))
    for s in (1, -1):
        head.append(F.ellipsoid(f"Ear{s}", (0.114 * s, hy + 0.01, hz), (0.024, 0.045, 0.055), skin, segs=10, rings=7, rot=(0, 0, 0.35 * s)))
        # œil gauche (côté loupe) grand ouvert, droit plissé
        open_ = 1.0 if s < 0 else 0.45
        ex = 0.048 * s
        head.append(F.ellipsoid(f"Eye{s}", (ex, hy - 0.098, hz + 0.035), (0.032, 0.016, 0.032 * open_), eye_w, segs=12, rings=7))
        head.append(F.ellipsoid(f"Pupil{s}", (ex - 0.007, hy - 0.112, hz + 0.03), (0.015, 0.006, 0.015 * min(1, open_ + 0.2)), pupil, segs=8, rings=5))
        # sourcils gris en broussaille, levés en accent circonflexe (curiosité)
        lift = 0.02 if s < 0 else 0.0
        head.append(F.sweep(f"Brow{s}", [(0.015 * s, hy - 0.108, hz + 0.072 + lift), (0.055 * s, hy - 0.11, hz + 0.088 + lift), (0.095 * s, hy - 0.085, hz + 0.072 + lift * 0.4)],
                            [0.017, 0.022, 0.014], hair, segs=7, subsurf=0))
        # touffes grises au-dessus des oreilles (crâne dégarni)
        head.append(F.ellipsoid(f"Tuft{s}", (0.105 * s, hy + 0.035, hz + 0.06), (0.04, 0.06, 0.045), hair, segs=10, rings=7, rot=(0, 0.4 * s, 0)))
        head.append(F.ellipsoid(f"TuftTip{s}", (0.135 * s, hy + 0.05, hz + 0.095), (0.025, 0.03, 0.03), hair, segs=8, rings=6, rot=(0, 0.7 * s, 0)))
    head.append(F.ellipsoid("HairBack", (0, hy + 0.085, hz + 0.0), (0.095, 0.05, 0.075), hair, segs=12, rings=8))
    # bouche pincée de travers, petite barbiche
    head.append(F.sweep("Mouth", [(-0.035, hy - 0.098, hz - 0.068), (0.0, hy - 0.106, hz - 0.072), (0.034, hy - 0.1, hz - 0.058)],
                        [(0.008, 0.005), (0.01, 0.006), (0.008, 0.005)], mouth, segs=6, subsurf=0))
    head.append(F.sweep("Goatee", [(0, hy - 0.085, hz - 0.1), (0, hy - 0.088, hz - 0.14), (0, hy - 0.072, hz - 0.18)],
                        [0.02, 0.016, 0.004], hair, segs=8))
    # lunettes de travail relevées sur le front
    for s in (1, -1):
        head.append(F.torus(f"Goggle{s}", (0.045 * s, hy - 0.1, hz + 0.125), 0.03, 0.008, brass, segs=14, rsegs=4, rot=(math.pi / 2 - 0.5, 0, 0)))
        head.append(F.ellipsoid(f"GoggleLens{s}", (0.045 * s, hy - 0.1, hz + 0.125), (0.027, 0.006, 0.025), glass, segs=10, rings=5, rot=(-0.5, 0, 0)))
    head.append(F.torus("GoggleStrap", (0, hy + 0.0, hz + 0.11), 0.116, 0.008, leather, segs=22, rsegs=4, rot=(-0.35, 0, 0), scale=(1, 1.05, 1)))
    # tête tournée et penchée vers l'automate (pivot : base du cou)
    F.transform(head, (0, -0.09, 1.0), (math.radians(14), math.radians(-6), math.radians(-24)))
    o += head
    return o


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    F.run(ASSET, build, ROOT, height_hint="grand et maigre, ~1,30 u (aventurier : 1,22 u)",
          portrait_target=(-0.04, -0.17, 1.09), portrait_cam=(-10, 6, 1.55), target_tris=None, renders="--no-renders" not in argv)
