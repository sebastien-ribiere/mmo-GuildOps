"""CH_MerlindaQA — Merlinda QA, figurine peinte (DA V2, docs/22 ; fiche docs/personnages/merlinda-qa.md).

  blender --background --factory-startup --python build.py [-- --no-renders]

Fiche : violet doux, chapeau ou capuche, livre et grenouille miniature ; « Le sort fonctionne sur ma
grenouille de recette. » Silhouette en triangle, opposée aux deux autres : robe évasée au sol, grand
chapeau pointu à large bord dont la pointe retombe. Elle tient son grimoire ouvert à deux mains ; la
grenouille témoin (surdimensionnée pour rester lisible) est assise sur la page. Deux fioles d'essai à
la ceinture. Visage : paupières mi-closes, un sourcil arqué, sourire en coin (ironie sèche).
Tresse cuivrée sur l'épaule : contraste chaud avec le violet. # inferred : toutes les cotes.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), "_figurines"))
import figurine as F  # noqa: E402
from mathutils import Vector  # noqa: E402

ASSET = "CH_MerlindaQA"


def build():
    P = F.paint
    skin = P("skin", "#EFC4A4", dark="#A86E58", light="#FFE2CA", strokes=0.22, noise=14)
    blush = P("blush", "#E59A8C", dark="#A0564C", light="#FFC4B6", strokes=0.2, noise=14)
    robe = P("robe", "#9A86C2", dark="#5B4C7C", light="#CBBDE6", strokes=0.38)
    robe_d = P("robe_d", "#5B4C7C", dark="#2E2444", light="#8B7AAE", strokes=0.32)
    hatm = P("hat", "#6E5A96", dark="#352950", light="#A08CC6", strokes=0.38)
    gold = P("gold", "#D8AE65", dark="#8A6430", light="#F4D9A0", strokes=0.3)
    hair = P("hair", "#B5552E", dark="#5E2812", light="#E58A58", strokes=0.42, noise=18)
    cover = P("cover", "#6B3A4A", dark="#341A24", light="#9C5C70", strokes=0.4)
    page = P("page", "#EFE3C4", dark="#B8A47A", light="#FFF8E6", strokes=0.25, noise=20)
    frog = P("frog", "#5FA04A", dark="#2E5A22", light="#A8D67E", strokes=0.3, noise=14)
    frog_b = P("frog_b", "#D6E39A", dark="#8FA05A", light="#F2F8D0", strokes=0.2)
    vial_a = P("vial_a", "#7FD0A8", dark="#3E8A66", light="#D2F4E2", strokes=0.15, zen=0.4)
    vial_b = P("vial_b", "#E68FB6", dark="#A04C72", light="#FAD2E4", strokes=0.15, zen=0.4)
    cork = P("cork", "#A87A4E", dark="#5E3E22")
    ribbon_r = P("ribbon_r", "#B8403A", dark="#6A201C")
    ribbon_g = P("ribbon_g", "#4E8A5A", dark="#24442A")
    shoe = P("shoe", "#3E2E48", dark="#1E1424", light="#6E5A7A")
    eye_w = P("eye_w", "#F4EEE2", flat=True)
    pupil = P("pupil", "#2E2440", flat=True)
    lash = P("lash", "#3A2030", flat=True)
    mouth = P("mouth", "#8A3A44", flat=True)
    o = []
    # --- robe évasée au sol, plis sculptés en bas, taille fine
    def folds(i, a):
        k = max(0.0, 1 - i / 3)
        return 1 + 0.06 * k * math.sin(7 * a + 0.4) + 0.025 * k * math.sin(13 * a)
    o.append(F.loft("Robe", [(0.0, 0.25, 0.22, 0, 0.0), (0.04, 0.255, 0.225, 0, 0.0), (0.2, 0.215, 0.19, 0, 0.0),
                             (0.38, 0.155, 0.135, 0, 0.0), (0.5, 0.118, 0.1, 0, 0.0), (0.6, 0.135, 0.11, 0, -0.005),
                             (0.68, 0.135, 0.1, 0, 0.0), (0.75, 0.1, 0.08, 0, 0.0), (0.8, 0.05, 0.05, 0, 0.0)],
                    robe, segs=20, shape=folds, caps=(False, True)))
    o.append(F.torus("Hem", (0, 0, 0.03), 0.252, 0.016, robe_d, segs=28, rsegs=5, scale=(1, 0.88, 1)))
    for s in (1, -1):
        o.append(F.ellipsoid(f"Shoe{s}", (0.07 * s, -0.2, 0.025), (0.04, 0.07, 0.03), shoe, segs=10, rings=6, rot=(0, 0, 0.2 * s)))
    # pèlerine sombre sur les épaules, bordure dorée
    o.append(F.loft("Capelet", [(0.6, 0.19, 0.155, 0, 0.0), (0.66, 0.175, 0.14, 0, 0.0), (0.74, 0.13, 0.105, 0, 0.0),
                                (0.79, 0.075, 0.07, 0, 0.0)], robe_d, segs=22, caps=(False, False),
                    shape=lambda i, a: 1 + (0.05 * math.sin(6 * a) if i == 0 else 0)))
    o.append(F.torus("CapeletTrim", (0, 0, 0.6), 0.19, 0.012, gold, segs=30, rsegs=4, scale=(1, 0.82, 1)))
    # ceinture tressée, fioles d'essai
    o.append(F.torus("Sash", (0, 0, 0.5), 0.12, 0.016, gold, segs=24, rsegs=5, scale=(1, 0.84, 1)))
    for k, (x, m) in enumerate(((0.1, vial_a), (0.135, vial_b))):
        y = -0.06 - 0.02 * k
        o.append(F.ellipsoid(f"Vial{k}", (x, y, 0.43), (0.022, 0.022, 0.032), m, segs=10, rings=7))
        o.append(F.cylinder(f"VialNeck{k}", (x, y, 0.455), (x, y, 0.485), 0.009, m, segs=8))
        o.append(F.cylinder(f"Cork{k}", (x, y, 0.48), (x, y, 0.5), 0.011, cork, segs=8))
    # --- bras en manches évasées, mains sous le grimoire
    for s in (1, -1):
        sh, el, wr = Vector((0.13 * s, 0, 0.72)), Vector((0.19 * s, -0.04, 0.55)), Vector((0.13 * s, -0.19, 0.56))
        o.append(F.sweep(f"Sleeve{s}", [sh, sh.lerp(el, 0.5), el, el.lerp(wr, 0.6), wr + (wr - el).normalized() * 0.01],
                         [(0.048, 0.045), (0.05, 0.047), (0.055, 0.052), (0.075, 0.07), (0.088, 0.082)], robe, segs=12, caps=(True, False)))
        o.append(F.torus(f"Cuff{s}", tuple(wr + (wr - el).normalized() * 0.008), 0.084, 0.011, gold, segs=16, rsegs=4, rot=F.align(wr - el)))
        o.append(F.ellipsoid(f"Hand{s}", (0.12 * s, -0.215, 0.575), (0.032, 0.04, 0.026), skin, segs=10, rings=7))
    # --- grimoire ouvert, incliné vers le spectateur
    book = []
    for s in (1, -1):
        rot = (0, 0, 0)
        book.append(F.box(f"Cover{s}", (0.085 * s, 0, 0), (0.17, 0.215, 0.014), cover, bevel=0.005))
        book.append(F.box(f"Pages{s}", (0.082 * s, 0, 0.016), (0.155, 0.2, 0.022), page, bevel=0.004))
        for b in book[-2:]:
            F.transform([b], (0, 0, 0), (0, math.radians(-12 * s), 0))
    book.append(F.cylinder("Spine", (0, -0.107, 0.0), (0, 0.107, 0.0), 0.014, cover, segs=8))
    book.append(F.box("Clasp", (0.17, 0.0, -0.002), (0.025, 0.05, 0.02), gold, bevel=0.003))
    book.append(F.sweep("RibbonR", [(0.02, 0.105, 0.025), (0.03, 0.125, 0.0), (0.035, 0.13, -0.06)], [(0.008, 0.002)] * 3, ribbon_r, segs=4, subsurf=0))
    book.append(F.sweep("RibbonG", [(-0.03, 0.105, 0.025), (-0.04, 0.12, 0.0), (-0.045, 0.125, -0.045)], [(0.008, 0.002)] * 3, ribbon_g, segs=4, subsurf=0))
    # grenouille témoin, assise sur la page droite (côté gauche à l'écran : la tresse est à droite)
    fx, fy, fz = 0.085, 0.01, 0.03
    nbook = len(book)
    book.append(F.ellipsoid("FrogBody", (fx, fy, fz + 0.035), (0.05, 0.048, 0.038), frog, segs=14, rings=9, rot=(0.25, 0, 0)))
    book.append(F.ellipsoid("FrogBelly", (fx, fy - 0.032, fz + 0.03), (0.034, 0.02, 0.026), frog_b, segs=10, rings=7))
    book.append(F.ellipsoid("FrogHead", (fx, fy - 0.018, fz + 0.075), (0.046, 0.038, 0.028), frog, segs=14, rings=8))
    for k in (1, -1):
        book.append(F.ellipsoid(f"FrogEye{k}", (fx + 0.025 * k, fy - 0.022, fz + 0.1), (0.017, 0.017, 0.017), frog, segs=10, rings=7))
        book.append(F.ellipsoid(f"FrogPupil{k}", (fx + 0.027 * k, fy - 0.037, fz + 0.104), (0.009, 0.005, 0.01), pupil, segs=8, rings=5))
        book.append(F.ellipsoid(f"FrogFoot{k}", (fx + 0.034 * k, fy - 0.045, fz + 0.008), (0.016, 0.022, 0.008), frog, segs=8, rings=5))
        book.append(F.ellipsoid(f"FrogLeg{k}", (fx + 0.045 * k, fy + 0.012, fz + 0.02), (0.018, 0.03, 0.018), frog, segs=8, rings=6))
    book.append(F.sweep("FrogMouth", [(fx - 0.03, fy - 0.05, fz + 0.067), (fx, fy - 0.056, fz + 0.062), (fx + 0.03, fy - 0.05, fz + 0.067)],
                        [(0.004, 0.003)] * 3, lash, segs=5, subsurf=0))
    frog_parts = book[nbook:]
    # sur la page gauche : un petit sceau doré (« validé ») ; aucun texte (DA)
    book.append(F.ellipsoid("Seal", (-0.085, -0.03, 0.032), (0.028, 0.028, 0.006), gold, segs=12, rings=5))
    F.transform(frog_parts, (fx, fy, fz), (0, 0, 0), (0, 0, 0))
    # grenouille assise bien droite (agrandie) : contre-rotation de l'inclinaison du livre
    F.transform(frog_parts, (fx, fy, fz), (math.radians(-38), 0, math.radians(-12)), (0, -0.01, 0))
    for p in frog_parts:
        p.data.transform(__import__("mathutils").Matrix.Translation((fx, fy, fz)) @ __import__("mathutils").Matrix.Scale(1.3, 4) @ __import__("mathutils").Matrix.Translation((-fx, -fy, -fz)))
    F.transform(book, (0, 0, 0), (math.radians(38), 0, 0), (0, -0.25, 0.6))
    o += book
    # --- tête en cœur, menton fin, nez retroussé
    hz, hy = 0.905, -0.01
    head = []
    head.append(F.loft("Neck", [(0.77, 0.045, 0.043, 0, 0), (0.84, 0.042, 0.04, 0, -0.005)], skin, segs=10, caps=(False, False), subsurf=0))

    def heart(p):
        if p.z < 0:
            p.x *= 1 - 0.3 * min(1.0, -p.z / 1.0)
        return p
    head.append(F.ellipsoid("Head", (0, hy, hz), (0.118, 0.112, 0.128), skin, segs=20, rings=14, deform=heart))
    head.append(F.sweep("Nose", [(0, hy - 0.1, hz + 0.0), (0, hy - 0.128, hz - 0.025), (0, hy - 0.135, hz - 0.03)],
                        [(0.017, 0.017), (0.02, 0.018), (0.012, 0.012)], skin, segs=10))
    for s in (1, -1):
        ex = 0.048 * s
        # yeux en amande, paupières mi-closes (trait de cils épais au-dessus)
        head.append(F.ellipsoid(f"Eye{s}", (ex, hy - 0.098, hz + 0.022), (0.03, 0.014, 0.016), eye_w, segs=12, rings=7, rot=(0, -0.12 * s, 0)))
        head.append(F.ellipsoid(f"Pupil{s}", (ex - 0.008 * s, hy - 0.11, hz + 0.019), (0.013, 0.005, 0.012), pupil, segs=8, rings=5))
        head.append(F.sweep(f"Lid{s}", [(ex - 0.032 * s, hy - 0.098, hz + 0.026), (ex, hy - 0.11, hz + 0.035), (ex + 0.036 * s, hy - 0.093, hz + 0.034)],
                            [(0.007, 0.006), (0.009, 0.007), (0.005, 0.004)], lash, segs=6, subsurf=0))
        # sourcil gauche (à l'écran : droite) arqué haut, l'autre droit : ironie
        lift = 0.03 if s < 0 else 0.0
        head.append(F.sweep(f"Brow{s}", [(0.02 * s, hy - 0.106, hz + 0.058 + lift * 0.3), (0.05 * s, hy - 0.107, hz + 0.066 + lift), (0.08 * s, hy - 0.09, hz + 0.058 + lift * 0.5)],
                            [0.008, 0.011, 0.006], hair, segs=6, subsurf=0))
        head.append(F.ellipsoid(f"Blush{s}", (0.068 * s, hy - 0.085, hz - 0.03), (0.03, 0.02, 0.02), blush, segs=10, rings=6))
        head.append(F.ellipsoid(f"Ear{s}", (0.115 * s, hy + 0.01, hz - 0.005), (0.018, 0.03, 0.04), skin, segs=8, rings=6))
    # sourire en coin (relevé d'un seul côté)
    head.append(F.sweep("Mouth", [(-0.03, hy - 0.098, hz - 0.068), (0.0, hy - 0.105, hz - 0.068), (0.028, hy - 0.1, hz - 0.055), (0.038, hy - 0.092, hz - 0.045)],
                        [(0.005, 0.004), (0.007, 0.005), (0.006, 0.004), (0.003, 0.003)], mouth, segs=6, subsurf=0))
    # chevelure cuivrée : calotte, mèches de face, masse dans le dos, tresse sur l'épaule
    head.append(F.ellipsoid("HairCap", (0, hy + 0.012, hz + 0.03), (0.128, 0.122, 0.118), hair, segs=18, rings=10,
                            deform=lambda p: Vector((p.x, p.y, p.z if (p.y > -0.35 or p.z > 0.55) else 0.55))))
    for s in (1, -1):
        head.append(F.sweep(f"Lock{s}", [(0.06 * s, hy - 0.1, hz + 0.1), (0.1 * s, hy - 0.08, hz + 0.04), (0.115 * s, hy - 0.06, hz - 0.04), (0.1 * s, hy - 0.05, hz - 0.1)],
                            [0.022, 0.026, 0.022, 0.01], hair, segs=8))
    head.append(F.loft("HairBack", [(hz - 0.17, 0.09, 0.05, 0, hy + 0.09), (hz - 0.05, 0.125, 0.07, 0, hy + 0.075), (hz + 0.06, 0.12, 0.08, 0, hy + 0.05)],
                       hair, segs=14, shape=lambda i, a: 1 + (0.08 * math.sin(6 * a) if i == 0 else 0)))
    braid = [Vector((0.1, hy + 0.02, hz - 0.08)), Vector((0.14, hy - 0.04, 0.73)), Vector((0.165, -0.11, 0.64)), Vector((0.17, -0.12, 0.54)), Vector((0.16, -0.12, 0.46))]
    for k in range(9):   # tresse : grains alternés le long de la courbe
        t = k / 8
        seg = min(3, int(t * 4))
        p = braid[seg].lerp(braid[seg + 1], t * 4 - seg)
        r = 0.032 - 0.012 * t
        head.append(F.ellipsoid(f"Braid{k}", tuple(p + Vector((0.008 * (-1) ** k, 0, 0))), (r, r, r * 1.25), hair, segs=10, rings=7, rot=(0, 0.5 * (-1) ** k, 0)))
    head.append(F.torus("BraidTie", tuple(braid[-1] + Vector((0, 0, 0.01))), 0.018, 0.007, gold, segs=10, rsegs=4))
    head.append(F.ellipsoid("BraidEnd", tuple(braid[-1] + Vector((0, 0, -0.035))), (0.02, 0.02, 0.035), hair, segs=8, rings=6))
    # --- chapeau pointu : large bord ondulé, cône dont la pointe retombe vers l'arrière-gauche
    hb = hz + 0.085
    nhead = len(head)
    head.append(F.ellipsoid("Brim", (0, hy, hb), (0.225, 0.21, 0.016), hatm, segs=24, rings=6,
                            deform=lambda p: Vector((p.x, p.y, p.z + 0.04 * (p.x * p.x + p.y * p.y) / 0.05))))
    cone = []
    for k in range(8):
        t = k / 7
        z = hb + 0.01 + 0.42 * t
        r = 0.135 * (1 - t) ** 1.15 + 0.012
        bend = 0.17 * t ** 2.4
        cone.append((z - 0.06 * t ** 3, r, r * 0.95, -bend * 0.55, hy + bend))
    head.append(F.loft("HatCone", cone, hatm, segs=16, shape=lambda i, a: 1 + (0.04 * math.sin(3 * a + i) if i > 2 else 0)))
    head.append(F.torus("HatBand", (0, hy + 0.003, hb + 0.03), 0.133, 0.016, gold, segs=24, rsegs=5))
    head.append(F.ellipsoid("HatBuckle", (0.0, hy - 0.135, hb + 0.03), (0.026, 0.01, 0.026), robe_d, segs=10, rings=6))
    # chapeau rejeté en arrière : le bord se relève devant et dégage le visage en caméra iso (35°)
    F.transform(head[nhead:], (0, hy + 0.1, hb), (math.radians(-22), 0, 0), (0, 0.0, 0.02))
    # tête légèrement inclinée (regard en coin vers le spectateur)
    F.transform(head, (0, 0, 0.8), (math.radians(4), math.radians(7), math.radians(10)))
    o += head
    return o


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    F.run(ASSET, build, ROOT, height_hint="moyenne, chapeau compris ~1,45 u (aventurier : 1,22 u)",
          portrait_target=(0.0, -0.04, 0.98), portrait_cam=(14, 6, 1.95), target_tris=None, renders="--no-renders" not in argv)
