"""CH_GastonFinOps — Gaston FinOps, figurine peinte (DA V2, docs/22 ; fiche docs/personnages/gaston-finops.md).

  blender --background --factory-startup --python build.py [-- --no-renders]

Fiche : vert profond, coffre portatif, boulier cuivré ; « Deux cuivres d'économisés. Combien coûte une
nouvelle mairie ? » Trésorier. Silhouette : petit et maigre, redingote longue, haut-de-forme très haut ;
son coffre-fort portatif, sanglé dans le dos, dépasse largement des deux côtés et au-dessus des épaules
(un grand rectangle derrière un petit homme). Il tient devant lui, à deux mains, un boulier aux perles
de cuivre, face au spectateur. Visage : long nez pointu, monocle à chaînette, fine moustache en crocs,
yeux plissés de calcul, petit sourire satisfait. Aucun chiffre ni coût affiché (fiche).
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

ASSET = "CH_GastonFinOps"


def build():
    P = F.paint
    skin = P("skin", "#EBC2A0", dark="#A8745A", light="#FFE2C8", strokes=0.22, noise=14)
    nose = P("nose", "#E8A088", dark="#A45C4A", light="#FFC8B4", strokes=0.2, noise=14)
    coat = P("coat", "#3E6B3A", dark="#1E381C", light="#76A46C", strokes=0.38)
    vest = P("vest", "#C9A24E", dark="#7A5A20", light="#F0D28A", strokes=0.3)
    shirt = P("shirt", "#F0E6D0", dark="#B4A688", light="#FFFFFF", strokes=0.2)
    pants = P("pants", "#3A3A32", dark="#1A1A16", light="#66665A")
    shoe = P("shoe", "#2A2018", dark="#100A06", light="#54443A", strokes=0.3)
    hat = P("hat", "#24301E", dark="#0E140A", light="#4E6440", strokes=0.3)
    copper = P("copper", "#C8743A", dark="#7A3A16", light="#F4B080", strokes=0.3, zen=0.4)
    brass = P("brass", "#D8AE65", dark="#8A6430", light="#F4D9A0", strokes=0.3)
    wood = P("wood", "#6A4228", dark="#341E10", light="#9A6A44", strokes=0.38, noise=12)
    chest = P("chest", "#7A4E2D", dark="#3B2717", light="#A9754A", strokes=0.4, noise=10)
    leather = P("leather", "#4E3220", dark="#24160C", light="#7A5638", strokes=0.32)
    hair = P("hair", "#2E2A26", dark="#12100E", light="#5E5650", strokes=0.4, noise=18)
    glass = P("glass", "#D6E4E8", flat=True)
    eye_w = P("eye_w", "#F4EEE2", flat=True)
    pupil = P("pupil", "#1E2418", flat=True)
    mouth = P("mouth", "#7A3634", flat=True)
    o = []
    # --- jambes très fines, souliers pointus
    for s in (1, -1):
        x = 0.06 * s
        o.append(F.loft(f"Shoe{s}", [(0.0, 0.035, 0.075, x, -0.045), (0.025, 0.038, 0.08, x, -0.048), (0.05, 0.032, 0.05, x, -0.025), (0.07, 0.03, 0.03, x, 0.0)], shoe, segs=10,
                        shape=lambda i, a: 1 + (0.35 * max(0.0, -math.sin(a)) if i < 2 else 0)))
        o.append(F.loft(f"Leg{s}", [(0.06, 0.028, 0.028, x), (0.2, 0.032, 0.032, x), (0.34, 0.042, 0.04, x * 1.05)], pants, segs=10, caps=(False, True)))
    # --- redingote longue et étroite, gilet moutarde, jabot
    o.append(F.loft("Coat", [(0.18, 0.13, 0.11, 0, 0.01), (0.3, 0.125, 0.105, 0, 0.0), (0.42, 0.115, 0.1, 0, 0.0), (0.52, 0.12, 0.1, 0, 0.0),
                             (0.62, 0.13, 0.1, 0, 0.0), (0.68, 0.115, 0.085, 0, 0.0), (0.72, 0.06, 0.05, 0, 0.0)], coat, segs=18, caps=(False, True),
                    shape=lambda i, a: (0.9 if (math.sin(a) < -0.85 and i <= 2) else 1.0) + (0.03 * math.sin(8 * a) if i == 0 else 0)))
    o.append(F.loft("Vest", [(0.36, 0.05, 0.02, 0, -0.095), (0.46, 0.06, 0.02, 0, -0.098), (0.58, 0.06, 0.02, 0, -0.1), (0.66, 0.04, 0.02, 0, -0.08)], vest, segs=10, subsurf=1))
    for k, z in enumerate((0.42, 0.5, 0.58)):
        o.append(F.ellipsoid(f"VestBtn{k}", (0, -0.12, z), (0.01, 0.006, 0.01), brass, segs=6, rings=4))
    o.append(F.ellipsoid("Jabot", (0, -0.095, 0.66), (0.035, 0.025, 0.04), shirt, segs=10, rings=6))
    for s in (1, -1):
        o.append(F.sweep(f"Lapel{s}", [(0.03 * s, -0.08, 0.7), (0.06 * s, -0.1, 0.6), (0.06 * s, -0.11, 0.48), (0.05 * s, -0.105, 0.36)],
                         [(0.018, 0.007), (0.024, 0.008), (0.02, 0.008), (0.016, 0.007)], coat, segs=6, subsurf=0))
    # --- coffre-fort portatif dans le dos : large, haut, cerclé de laiton, fente à pièces
    cx, cy, cz = 0.0, 0.2, 0.6
    o.append(F.box("Chest", (cx, cy, cz), (0.36, 0.2, 0.3), chest, bevel=0.02))
    o.append(F.box("ChestLid", (cx, cy, cz + 0.17), (0.37, 0.21, 0.05), chest, bevel=0.02))
    for k, z in enumerate((cz - 0.09, cz + 0.09)):
        o.append(F.box(f"ChestBand{k}", (cx, cy, z), (0.375, 0.215, 0.025), brass, bevel=0.005))
    for sx in (1, -1):
        for sz in (1, -1):
            o.append(F.ellipsoid(f"Corner{sx}{sz}", (cx + 0.17 * sx, cy - 0.095, cz + 0.13 * sz), (0.022, 0.012, 0.022), brass, segs=8, rings=5))
    o.append(F.box("CoinSlot", (cx, cy, cz + 0.196), (0.08, 0.02, 0.006), hair))
    for k, (x, z) in enumerate(((0.025, 0.21), (-0.02, 0.215))):
        o.append(F.cylinder(f"Coin{k}", (cx + x, cy - 0.006, cz + z), (cx + x, cy + 0.006, cz + z), 0.022, copper, segs=12))
    for s in (1, -1):
        o.append(F.sweep(f"Strap{s}", [(0.09 * s, 0.1, 0.48), (0.1 * s, -0.04, 0.6), (0.09 * s, -0.04, 0.7), (0.08 * s, 0.07, 0.74), (0.08 * s, 0.11, 0.72)],
                         [(0.018, 0.006)] * 5, leather, segs=6, subsurf=0, ref=Vector((1, 0, 0))))
    # --- bras : les deux mains tiennent le boulier devant la poitrine
    bx, by, bz = 0.0, -0.2, 0.47
    for s in (1, -1):
        sh, el, wr = Vector((0.12 * s, 0.0, 0.66)), Vector((0.17 * s, -0.05, 0.5)), Vector((0.13 * s, -0.17, 0.47))
        o.append(F.ellipsoid(f"Shoulder{s}", tuple(sh), (0.05, 0.05, 0.045), coat, segs=10, rings=7))
        o.append(F.sweep(f"Sleeve{s}", [sh, sh.lerp(el, 0.5), el, el.lerp(wr, 0.5), wr], [0.04, 0.038, 0.036, 0.036, 0.04], coat, segs=10, caps=(True, False)))
        o.append(F.torus(f"Cuff{s}", tuple(wr), 0.038, 0.01, shirt, segs=12, rsegs=4, rot=F.align(wr - el)))
        o.append(F.ellipsoid(f"Hand{s}", (0.125 * s, -0.2, 0.47), (0.026, 0.026, 0.032), skin, segs=10, rings=7))
    # boulier : cadre de bois, cinq tringles, perles de cuivre (dans le plan de l'image)
    w, h = 0.24, 0.16
    for k, (a, b) in enumerate((((-w / 2, 0, -h / 2), (w / 2, 0, -h / 2)), ((-w / 2, 0, h / 2), (w / 2, 0, h / 2)),
                                 ((-w / 2, 0, -h / 2), (-w / 2, 0, h / 2)), ((w / 2, 0, -h / 2), (w / 2, 0, h / 2)))):
        o.append(F.cylinder(f"Frame{k}", (bx + a[0], by, bz + a[2]), (bx + b[0], by, bz + b[2]), 0.012, wood, segs=8))
    for r in range(4):
        z = bz - h / 2 + h * (r + 1) / 5
        o.append(F.cylinder(f"Rod{r}", (bx - w / 2, by, z), (bx + w / 2, by, z), 0.003, brass, segs=5))
        n_left = (2, 4, 1, 3)[r]          # perles poussées à gauche : un calcul en cours
        for k in range(6):
            x = bx - w / 2 + 0.024 + 0.022 * k if k < n_left else bx + w / 2 - 0.024 - 0.022 * (5 - k)
            o.append(F.ellipsoid(f"Bead{r}{k}", (x, by, z), (0.011, 0.013, 0.013), copper, segs=8, rings=5))
    # --- tête étroite, long nez pointu, monocle, moustache en crocs
    hz, hy = 0.81, -0.005
    head = []
    head.append(F.loft("Neck", [(0.7, 0.032, 0.03), (0.76, 0.03, 0.03)], skin, segs=10, caps=(False, False), subsurf=0))
    head.append(F.ellipsoid("Head", (0, hy, hz), (0.088, 0.095, 0.11), skin, segs=18, rings=12,
                            deform=lambda p: Vector((p.x * (1 - 0.2 * max(0.0, -p.z) / 0.11), p.y, p.z))))
    head.append(F.sweep("Nose", [(0, hy - 0.085, hz + 0.02), (0, hy - 0.13, hz - 0.01), (0, hy - 0.16, hz - 0.03)],
                        [(0.016, 0.016), (0.014, 0.013), (0.004, 0.004)], nose, segs=10))
    for s in (1, -1):
        ex = 0.036 * s
        # yeux plissés de calcul ; l'œil gauche (à l'écran) derrière le monocle, un peu plus ouvert
        k = 1.0 if s < 0 else 0.6
        head.append(F.ellipsoid(f"Eye{s}", (ex, hy - 0.083, hz + 0.022), (0.02, 0.01, 0.016 * k), eye_w, segs=10, rings=6))
        head.append(F.ellipsoid(f"Pupil{s}", (ex, hy - 0.092, hz + 0.02), (0.01, 0.005, 0.011 * k), pupil, segs=8, rings=5))
        head.append(F.sweep(f"Brow{s}", [(0.014 * s, hy - 0.088, hz + 0.045 + 0.01 * (s < 0)), (0.038 * s, hy - 0.088, hz + 0.055 + 0.015 * (s < 0)), (0.062 * s, hy - 0.075, hz + 0.05)],
                            [0.006, 0.007, 0.004], hair, segs=6, subsurf=0))
        head.append(F.sweep(f"Stache{s}", [(0.0, hy - 0.112, hz - 0.035), (0.03 * s, hy - 0.11, hz - 0.04), (0.06 * s, hy - 0.098, hz - 0.03), (0.075 * s, hy - 0.092, hz - 0.012)],
                            [0.008, 0.009, 0.006, 0.002], hair, segs=6, subsurf=0))
        head.append(F.ellipsoid(f"Ear{s}", (0.088 * s, hy + 0.005, hz), (0.016, 0.024, 0.032), skin, segs=8, rings=6))
        head.append(F.ellipsoid(f"Side{s}", (0.08 * s, hy + 0.02, hz + 0.02), (0.022, 0.05, 0.045), hair, segs=8, rings=6))
    head.append(F.sweep("Mouth", [(-0.02, hy - 0.092, hz - 0.058), (0.0, hy - 0.097, hz - 0.06), (0.022, hy - 0.092, hz - 0.052)],
                        [(0.004, 0.003), (0.005, 0.004), (0.004, 0.003)], mouth, segs=6, subsurf=0))
    # monocle cerclé de laiton et chaînette vers le gilet
    head.append(F.torus("Monocle", (-0.036, hy - 0.098, hz + 0.02), 0.026, 0.005, brass, segs=16, rsegs=4, rot=(math.pi / 2, 0, 0)))
    head.append(F.ellipsoid("MonocleGlass", (-0.036, hy - 0.097, hz + 0.02), (0.022, 0.003, 0.022), glass, segs=10, rings=5))
    head.append(F.sweep("MonocleChain", [(-0.058, hy - 0.095, hz + 0.005), (-0.075, hy - 0.08, hz - 0.08), (-0.06, hy - 0.1, hz - 0.2), (-0.03, hy - 0.115, 0.56)],
                        [0.003] * 4, brass, segs=4, subsurf=0))
    # haut-de-forme très haut, ruban à boucle cuivrée, rejeté en arrière pour dégager le visage en caméra de jeu
    nhat = len(head)
    head.append(F.ellipsoid("Brim", (0, hy, hz + 0.085), (0.13, 0.125, 0.012), hat, segs=22, rings=5,
                            deform=lambda p: Vector((p.x, p.y, p.z + 0.25 * p.x * p.x / 0.13))))
    head.append(F.cylinder("Crown", (0, hy, hz + 0.08), (0, hy, hz + 0.33), 0.082, hat, segs=18, bevel=0.012, r1=0.09))
    head.append(F.torus("HatBand", (0, hy, hz + 0.115), 0.085, 0.014, copper, segs=18, rsegs=4))
    head.append(F.box("HatBuckle", (0, hy - 0.098, hz + 0.115), (0.03, 0.01, 0.028), brass, bevel=0.004))
    F.transform(head[nhat:], (0, hy + 0.07, hz + 0.085), (math.radians(-14), 0, 0))
    F.transform(head, (0, 0, 0.72), (math.radians(4), 0, math.radians(6)))
    o += head
    return o


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    F.run(ASSET, build, ROOT, height_hint="petit ~0,9 u, haut-de-forme ~1,15 u (aventurier : 1,22 u)",
          portrait_target=(0.0, -0.05, 0.8), portrait_cam=(14, 6, 1.9), target_tris=None, renders="--no-renders" not in argv)
