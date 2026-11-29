"""CH_HermineSecOps — Hermine SecOps, figurine peinte (DA V2, docs/22 ; fiche docs/personnages/hermine-secops.md).

  blender --background --factory-startup --python build.py [-- --no-renders]

Fiche : gris acier, touches rouges, armure de cadenas et trousseau de 47 clés ; « J'ai sécurisé le donjon.
Plus personne ne peut entrer, nous compris. » Gardienne. Silhouette en T inversé : épaulières énormes en
forme de cadenas (anse en arc au-dessus de chaque épaule), plastron frappé d'un grand cadenas, bras croisés
(« on ne passe pas »), jambes droites et écartées. Le trousseau pend à la hanche : grand anneau et une
couronne de clés (on en compte une douzaine ; les 47 ne se liraient pas). Touches rouges : cape courte,
ceinture, plumet. Visage : un œil plissé, sourcils froncés, bouche en ligne ; coiffe de mailles et natte.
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

ASSET = "CH_HermineSecOps"


def padlock(name, center, w, h, d, body_mat, shackle_mat, key_mat, rot=(0, 0, 0)):
    """Cadenas : corps arrondi, anse en arc au-dessus, trou de serrure sur la face avant (-Y)."""
    parts = [F.box(name + "Body", (0, 0, 0), (w, d, h), body_mat, bevel=min(w, h) * 0.22, segs=2),
             F.torus(name + "Shackle", (0, 0, h * 0.5), w * 0.3, w * 0.075, shackle_mat, segs=16, rsegs=5, rot=(math.pi / 2, 0, 0),
                     scale=(1, 1.25, 1)),
             F.ellipsoid(name + "Hole", (0, -d * 0.5 - 0.001, h * 0.08), (w * 0.09, 0.004, w * 0.09), key_mat, segs=8, rings=5),
             F.box(name + "Slot", (0, -d * 0.5 - 0.001, -h * 0.12), (w * 0.06, 0.006, h * 0.22), key_mat)]
    # on garde la moitié haute de l'anse seulement : le bas est dans le corps
    sh = parts[1]
    for v in sh.data.vertices:
        if v.co.z < h * 0.5:
            v.co.z = h * 0.5 - (h * 0.5 - v.co.z) * 0.15
    return F.transform(parts, (0, 0, 0), rot, center)


def build():
    P = F.paint
    skin = P("skin", "#E6B496", dark="#A06A52", light="#FFDCC4", strokes=0.22, noise=14)
    blush = P("blush", "#E09486", dark="#A0564C", light="#FFC0B2", strokes=0.2, noise=14)
    steel = P("steel", "#9EA8B2", dark="#4E5660", light="#E6ECF2", strokes=0.3, noise=10)
    steel_d = P("steel_d", "#50565C", dark="#26292D", light="#868D94", strokes=0.3, noise=10)
    mail = P("mail", "#868E98", dark="#4A5058", light="#C2CAD2", strokes=0.24, noise=22)
    red = P("red", "#B23A34", dark="#5E1A16", light="#E2746A", strokes=0.36)
    brass = P("brass", "#D8AE65", dark="#8A6430", light="#F4D9A0", strokes=0.3)
    iron = P("iron", "#6A6E74", dark="#303236", light="#A4A8AE", strokes=0.3)
    leather = P("leather", "#5E3E26", dark="#2A1A0E", light="#8A6444", strokes=0.35)
    hair = P("hair", "#D8C49A", dark="#8A7650", light="#F4E6C2", strokes=0.42, noise=18)
    brow = P("brow", "#7A5A34", dark="#3E2A14", light="#A88250", strokes=0.2)
    keyhole = P("keyhole", "#1E1A1A", flat=True)
    eye_w = P("eye_w", "#F4EEE2", flat=True)
    pupil = P("pupil", "#22303A", flat=True)
    lash = P("lash", "#2A2020", flat=True)
    mouth = P("mouth", "#8A3E40", flat=True)
    o = []
    # --- jambes droites, écartées ; jambières et solerets d'acier
    for s in (1, -1):
        x = 0.1 * s
        o.append(F.loft(f"Boot{s}", [(0.0, 0.062, 0.1, x, -0.025), (0.03, 0.066, 0.104, x, -0.028), (0.08, 0.058, 0.07, x, -0.01),
                                       (0.2, 0.056, 0.058, x, 0.0), (0.24, 0.062, 0.062, x, 0.0)], steel, segs=12))
        o.append(F.torus(f"Knee{s}", (x, -0.02, 0.26), 0.05, 0.022, steel_d, segs=14, rsegs=5, rot=(math.pi / 2, 0, 0)))
        o.append(F.loft(f"Leg{s}", [(0.22, 0.056, 0.056, x), (0.32, 0.064, 0.062, x * 0.95), (0.4, 0.075, 0.07, x * 0.85)], mail, segs=12, caps=(False, True)))
    # --- jupe de mailles, cuirasse, plastron au grand cadenas
    o.append(F.loft("Skirt", [(0.32, 0.19, 0.16), (0.36, 0.185, 0.155), (0.44, 0.17, 0.145), (0.48, 0.16, 0.135)], mail, segs=20, caps=(False, False),
                    shape=lambda i, a: 1 + (0.04 * math.sin(10 * a) if i == 0 else 0)))
    o.append(F.loft("Cuirass", [(0.44, 0.16, 0.135), (0.5, 0.17, 0.145), (0.6, 0.19, 0.16), (0.7, 0.2, 0.16), (0.76, 0.17, 0.13), (0.8, 0.09, 0.07)],
                    steel, segs=20))
    o.append(F.torus("Belt", (0, 0, 0.46), 0.165, 0.02, red, segs=24, rsegs=5, scale=(1, 0.86, 1)))
    o.append(F.box("Buckle", (0, -0.142, 0.46), (0.045, 0.016, 0.04), brass, bevel=0.006))
    # tabard rouge sur le devant de la cuirasse (casse le monochrome gris), grand cadenas en emblème
    o.append(F.sweep("Tabard", [(0, -0.13, 0.79), (0, -0.168, 0.7), (0, -0.168, 0.6), (0, -0.152, 0.5), (0, -0.165, 0.42), (0, -0.19, 0.3)],
                     [(0.07, 0.008), (0.1, 0.01), (0.11, 0.01), (0.105, 0.01), (0.11, 0.01), (0.115, 0.009)], red, segs=6, subsurf=1, ref=Vector((1, 0, 0))))
    o += padlock("Chest", (0, -0.185, 0.64), 0.13, 0.1, 0.03, steel, brass, keyhole)
    # cape courte rouge dans le dos
    o.append(F.loft("Cape", [(0.78, 0.2, 0.06, 0, 0.12), (0.62, 0.23, 0.07, 0, 0.17), (0.42, 0.25, 0.07, 0, 0.2)], red, segs=16, caps=(False, False),
                    shape=lambda i, a: 1 + (0.05 * math.sin(7 * a) if i == 2 else 0)))
    # --- épaulières-cadenas, anses au-dessus des épaules (silhouette)
    for s in (1, -1):
        o += padlock(f"Pauldron{s}", (0.24 * s, 0.0, 0.76), 0.17, 0.15, 0.17, steel, steel_d, keyhole, rot=(0, 0.25 * s, 0))
    # --- bras croisés sur la poitrine (avant-bras superposés devant le plastron, sous le cadenas)
    for s in (1, -1):
        sh, el = Vector((0.23 * s, 0.0, 0.68)), Vector((0.24 * s, -0.1, 0.5))
        wr = Vector((-0.1 * s, -0.2, 0.55 + 0.03 * s))
        o.append(F.sweep(f"Arm{s}", [sh, sh.lerp(el, 0.5), el], [0.06, 0.058, 0.056], mail, segs=12))
        o.append(F.sweep(f"Forearm{s}", [el, el.lerp(wr, 0.5), wr], [0.058, 0.056, 0.05], steel, segs=12))
        o.append(F.torus(f"Vambrace{s}", tuple(el.lerp(wr, 0.7)), 0.056, 0.012, red, segs=14, rsegs=4, rot=F.align(wr - el)))
        o.append(F.ellipsoid(f"Gauntlet{s}", tuple(wr + (wr - el).normalized() * 0.03), (0.042, 0.04, 0.044), steel_d, segs=12, rings=8))
    # --- trousseau : grand anneau de fer à la hanche droite (à l'écran) et couronne de clés en éventail
    rx, ry, rz = 0.22, -0.08, 0.34
    o.append(F.sweep("KeyStrap", [(0.16, -0.06, 0.46), (0.2, -0.08, 0.42), (rx, ry, rz + 0.075)], [0.012, 0.012, 0.01], leather, segs=6, subsurf=0))
    o.append(F.torus("KeyRing", (rx, ry, rz), 0.07, 0.01, iron, segs=24, rsegs=5, rot=(math.pi / 2, 0, 0.3)))
    for k in range(12):
        a = math.radians(200 + 140 * k / 11)          # éventail sous l'anneau
        d = Vector((math.cos(a), 0, math.sin(a)))
        base = Vector((rx, ry, rz)) + d * 0.07
        tip = base + d * (0.07 + 0.02 * (k % 3))
        m = brass if k % 3 else iron
        o.append(F.cylinder(f"Key{k}", tuple(base), tuple(tip), 0.006, m, segs=5))
        o.append(F.torus(f"KeyBow{k}", tuple(base + d * 0.012), 0.014, 0.005, m, segs=8, rsegs=4, rot=(math.pi / 2, 0, 0)))
        o.append(F.box(f"KeyBit{k}", tuple(tip - d * 0.008 + Vector((0.008, 0, 0)).cross(Vector((0, 1, 0))) * 0), (0.016, 0.008, 0.012), m,
                       rot=(0, -a, 0)))
    # --- tête : coiffe de mailles, natte blonde, visage méfiant
    hz, hy = 0.96, 0.0
    head = []
    head.append(F.loft("Neck", [(0.8, 0.05, 0.048), (0.86, 0.048, 0.046)], skin, segs=10, caps=(False, False), subsurf=0))
    head.append(F.ellipsoid("Head", (0, hy, hz), (0.11, 0.108, 0.122), skin, segs=20, rings=14,
                            deform=lambda p: Vector((p.x * (1 - 0.18 * max(0.0, -p.z)), p.y, p.z))))
    head.append(F.sweep("Nose", [(0, hy - 0.1, hz + 0.01), (0, hy - 0.122, hz - 0.02), (0, hy - 0.124, hz - 0.03)],
                        [(0.014, 0.014), (0.018, 0.016), (0.013, 0.012)], skin, segs=10))
    for s in (1, -1):
        ex = 0.045 * s
        squint = 0.55 if s > 0 else 1.0           # œil droit (à l'écran) plissé : méfiance
        head.append(F.ellipsoid(f"Eye{s}", (ex, hy - 0.094, hz + 0.02), (0.026, 0.012, 0.02 * squint), eye_w, segs=12, rings=7))
        head.append(F.ellipsoid(f"Pupil{s}", (ex - 0.004 * s, hy - 0.105, hz + 0.019), (0.012, 0.005, 0.013 * squint), pupil, segs=8, rings=5))
        head.append(F.sweep(f"Lid{s}", [(ex - 0.026 * s, hy - 0.095, hz + 0.02 + 0.016 * squint), (ex, hy - 0.106, hz + 0.024 + 0.016 * squint), (ex + 0.026 * s, hy - 0.093, hz + 0.02 + 0.014 * squint)],
                            [(0.005, 0.004), (0.006, 0.005), (0.004, 0.003)], lash, segs=6, subsurf=0))
        # sourcils froncés : bas vers le nez
        head.append(F.sweep(f"Brow{s}", [(0.015 * s, hy - 0.105, hz + 0.042), (0.045 * s, hy - 0.104, hz + 0.056), (0.075 * s, hy - 0.088, hz + 0.06)],
                            [0.009, 0.01, 0.006], brow, segs=6, subsurf=0))
    for s in (1, -1):
        head.append(F.ellipsoid(f"Blush{s}", (0.06 * s, hy - 0.08, hz - 0.028), (0.024, 0.014, 0.016), blush, segs=8, rings=5))
    head.append(F.sweep("Mouth", [(-0.026, hy - 0.094, hz - 0.068), (0.0, hy - 0.1, hz - 0.07), (0.026, hy - 0.094, hz - 0.072)],
                        [(0.005, 0.004), (0.006, 0.005), (0.005, 0.004)], mouth, segs=6, subsurf=0))
    # coiffe de mailles : capuche ouverte sur le visage (l'avant est rentré derrière la face ; seuils en mètres,
    # le deform reçoit des coordonnées déjà mises à l'échelle), qui retombe sur les épaules
    head.append(F.ellipsoid("Coif", (0, hy + 0.012, hz + 0.01), (0.128, 0.124, 0.138), mail, segs=20, rings=12,
                            deform=lambda p: Vector((p.x, p.y * 0.2, p.z)) if (p.y < -0.035 and -0.13 < p.z < 0.07) else p))
    head.append(F.loft("CoifMantle", [(hz - 0.16, 0.16, 0.14, 0, hy + 0.01), (hz - 0.11, 0.135, 0.12, 0, hy + 0.02), (hz - 0.06, 0.12, 0.115, 0, hy + 0.025)],
                       mail, segs=18, caps=(False, False), shape=lambda i, a: 0.72 if math.sin(a) < -0.6 and i > 0 else 1.0))
    head.append(F.torus("Circlet", (0, hy + 0.005, hz + 0.075), 0.124, 0.012, steel_d, segs=22, rsegs=4, rot=(-0.12, 0, 0)))
    # mèche blonde sur le front, natte dans le dos qui sort de la coiffe
    head.append(F.ellipsoid("Bangs", (0.03, hy - 0.098, hz + 0.075), (0.06, 0.02, 0.022), hair, segs=10, rings=6, rot=(0, 0, -0.3)))
    braid = [Vector((0, hy + 0.12, hz - 0.03)), Vector((0, hy + 0.16, hz - 0.14)), Vector((0.01, hy + 0.17, hz - 0.28))]
    for k in range(6):
        t = k / 5
        p = braid[0].lerp(braid[1], t * 2) if t < 0.5 else braid[1].lerp(braid[2], t * 2 - 1)
        r = 0.026 - 0.008 * t
        head.append(F.ellipsoid(f"Braid{k}", tuple(p), (r, r, r * 1.3), hair, segs=10, rings=6, rot=(0, 0.5 * (-1) ** k, 0)))
    head.append(F.torus("BraidTie", tuple(braid[2] + Vector((0, 0, 0.01))), 0.016, 0.006, red, segs=10, rsegs=4))
    # plumet rouge sur le haut de la coiffe (touche rouge visible en caméra iso)
    head.append(F.sweep("Plume", [(0.0, hy + 0.02, hz + 0.13), (0.02, hy + 0.06, hz + 0.2), (0.05, hy + 0.14, hz + 0.23), (0.07, hy + 0.2, hz + 0.21)],
                        [(0.012, 0.012), (0.03, 0.018), (0.028, 0.016), (0.008, 0.008)], red, segs=8))
    F.transform(head, (0, 0, 0.82), (math.radians(-4), 0, math.radians(-8)))
    o += head
    return o


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    F.run(ASSET, build, ROOT, height_hint="moyenne, plumet compris ~1,2 u (aventurier : 1,22 u)",
          portrait_target=(0.0, -0.05, 0.92), portrait_cam=(-16, 6, 2.0), target_tris=None, renders="--no-renders" not in argv)
