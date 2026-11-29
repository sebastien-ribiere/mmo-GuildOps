"""CH_AliceUX — Alice UX, figurine peinte (DA V2, docs/22 ; fiche docs/personnages/alice-ux.md).

  blender --background --factory-startup --python build.py [-- --no-renders]

Fiche : bleu pétrole clair, carnet d'entretiens et plume géante ; « Avant de sauver le dragon, qu'est-ce
que « être sauvé » signifie pour lui ? » Médiatrice qui écoute. Silhouette : petite et ronde (tunique
courte bouffante, jambes visibles, bottines), dominée par une plume d'oie géante tenue debout comme un
bâton de pèlerin, plus haute qu'elle : le trait vertical se lit de loin. Carnet ouvert contre la
poitrine. Grosse écharpe corail (contraste chaud). Visage : grands yeux attentifs, sourcils hauts, sourire
ouvert, tête penchée (elle écoute). Carré brun à frange, crayon sur l'oreille. Cotes : # inferred.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), "_figurines"))
import figurine as F  # noqa: E402
from mathutils import Vector  # noqa: E402

ASSET = "CH_AliceUX"


def build():
    P = F.paint
    skin = P("skin", "#E2A982", dark="#9C5E44", light="#FFD6B4", strokes=0.22, noise=14)
    blush = P("blush", "#E58A7C", dark="#A0564C", light="#FFC0B0", strokes=0.2, noise=14)
    tunic = P("tunic", "#5FA3A8", dark="#2F5E62", light="#A6D6D6", strokes=0.38)
    tunic_d = P("tunic_d", "#376165", dark="#1A3436", light="#5E8E90", strokes=0.32)
    legs = P("legs", "#4A4E5E", dark="#22242E", light="#767C90", strokes=0.3)
    boot = P("boot", "#7A4E2D", dark="#3B2717", light="#A9754A", strokes=0.35)
    scarf = P("scarf", "#E07A5F", dark="#94402E", light="#FFB49A", strokes=0.42, noise=16)
    hair = P("hair", "#5A3824", dark="#2A160C", light="#8E6040", strokes=0.42, noise=18)
    feather = P("feather", "#F4EEE2", dark="#B8AE9A", light="#FFFFFF", strokes=0.25, noise=22)
    tip = P("tip", "#5FA3A8", dark="#2F5E62", light="#A6D6D6", strokes=0.3, noise=22)
    nib = P("nib", "#3A3A44", dark="#18181E", light="#6E6E7A", strokes=0.2)
    cover = P("cover", "#8A5A34", dark="#43281A", light="#BE8A5C", strokes=0.38)
    page = P("page", "#F2E8CE", dark="#BCA87E", light="#FFFAEA", strokes=0.22, noise=20)
    ink = P("ink", "#4A5A6A", dark="#22303A", strokes=0.1)
    pencil = P("pencil", "#E8B848", dark="#9A7020", light="#FFE29A", strokes=0.2)
    eye_w = P("eye_w", "#F4EEE2", flat=True)
    pupil = P("pupil", "#2A2A34", flat=True)
    shine = P("shine", "#FFFFFF", flat=True)
    lash = P("lash", "#2A1A14", flat=True)
    mouth = P("mouth", "#9A3E40", flat=True)
    o = []
    # --- jambes fines et bottines rondes
    for s in (1, -1):
        x = 0.062 * s
        o.append(F.loft(f"Boot{s}", [(0.0, 0.048, 0.075, x, -0.025), (0.03, 0.052, 0.08, x, -0.028), (0.07, 0.046, 0.06, x, -0.01),
                                       (0.12, 0.042, 0.044, x, 0.0), (0.15, 0.046, 0.046, x, 0.0)], boot, segs=12))
        o.append(F.torus(f"BootCuff{s}", (x, 0.0, 0.145), 0.046, 0.012, boot, segs=14, rsegs=4))
        o.append(F.loft(f"Leg{s}", [(0.14, 0.036, 0.036, x), (0.26, 0.04, 0.04, x * 1.02), (0.36, 0.05, 0.048, x * 1.05)], legs, segs=10, caps=(False, True)))
    # --- tunique courte bouffante, ourlet festonné, ceinture-écharpe
    def scallop(i, a):
        return 1 + (0.05 * math.sin(9 * a) if i == 0 else 0.0)
    o.append(F.loft("Tunic", [(0.31, 0.175, 0.155), (0.36, 0.18, 0.16), (0.45, 0.175, 0.155), (0.53, 0.155, 0.135),
                              (0.6, 0.15, 0.125), (0.66, 0.135, 0.11), (0.7, 0.09, 0.075)], tunic, segs=20, shape=scallop, caps=(False, True)))
    o.append(F.torus("Hem", (0, 0, 0.318), 0.175, 0.013, tunic_d, segs=28, rsegs=5, scale=(1, 0.88, 1)))
    o.append(F.torus("Belt", (0, 0, 0.47), 0.17, 0.018, tunic_d, segs=26, rsegs=5, scale=(1, 0.88, 1)))
    # poche plaquée (côté gauche à l'écran)
    o.append(F.box("Pocket", (-0.1, -0.145, 0.39), (0.07, 0.02, 0.06), tunic_d, bevel=0.01, rot=(0.1, 0, 0.35)))
    # --- grosse écharpe corail : col enroulé + deux pans qui retombent devant
    o.append(F.torus("Scarf", (0, 0.0, 0.7), 0.085, 0.038, scarf, segs=20, rsegs=8, scale=(1, 0.95, 1)))
    o.append(F.torus("Scarf2", (0.005, -0.005, 0.735), 0.072, 0.032, scarf, segs=18, rsegs=7, scale=(1, 0.95, 1), rot=(0.1, -0.08, 0)))
    o.append(F.sweep("ScarfEnd1", [(0.05, -0.08, 0.7), (0.07, -0.13, 0.6), (0.08, -0.15, 0.5), (0.085, -0.16, 0.44)],
                     [(0.03, 0.01), (0.034, 0.011), (0.034, 0.011), (0.03, 0.01)], scarf, segs=6, subsurf=0))
    o.append(F.sweep("ScarfEnd2", [(0.02, -0.085, 0.69), (0.035, -0.135, 0.62), (0.04, -0.15, 0.55)],
                     [(0.028, 0.01), (0.03, 0.011), (0.028, 0.01)], scarf, segs=6, subsurf=0))
    for k in range(4):   # franges
        o.append(F.cylinder(f"Fringe{k}", (0.065 + 0.012 * k, -0.162, 0.44), (0.066 + 0.013 * k, -0.164, 0.41), 0.005, scarf, segs=5))
    # --- bras : droit (à l'écran) tient la plume géante ; gauche serre le carnet ouvert
    for s, sh, el, wr in ((1, Vector((0.14, 0.0, 0.64)), Vector((0.22, 0.0, 0.5)), Vector((0.25, -0.07, 0.56))),
                          (-1, Vector((-0.14, 0.0, 0.64)), Vector((-0.2, -0.02, 0.5)), Vector((-0.09, -0.16, 0.55)))):
        o.append(F.ellipsoid(f"Shoulder{s}", tuple(sh), (0.06, 0.058, 0.055), tunic, segs=12, rings=8))
        o.append(F.sweep(f"Sleeve{s}", [sh, sh.lerp(el, 0.5), el, el.lerp(wr, 0.6), wr],
                         [(0.05, 0.048), (0.054, 0.052), (0.05, 0.048), (0.048, 0.046), (0.042, 0.04)], tunic, segs=12, caps=(True, False)))
        o.append(F.torus(f"Cuff{s}", tuple(wr), 0.042, 0.011, tunic_d, segs=14, rsegs=4, rot=F.align(wr - el)))
    o.append(F.ellipsoid("HandR", (0.258, -0.08, 0.57), (0.032, 0.03, 0.036), skin, segs=10, rings=7))
    o.append(F.ellipsoid("HandL", (-0.07, -0.18, 0.56), (0.032, 0.028, 0.034), skin, segs=10, rings=7))
    # --- plume d'oie géante, debout : tuyau, rachis, barbes larges, pointe teintée, bec d'encre au sol
    fx, fy = 0.262, -0.08
    spine = [Vector((fx, fy, 0.03)), Vector((fx, fy, 0.3)), Vector((fx + 0.005, fy + 0.005, 0.6)), Vector((fx + 0.02, fy + 0.015, 0.9)),
             Vector((fx + 0.05, fy + 0.03, 1.15)), Vector((fx + 0.095, fy + 0.05, 1.36)), Vector((fx + 0.14, fy + 0.07, 1.48))]
    o.append(F.sweep("Shaft", spine[:4], [0.011, 0.012, 0.011, 0.009], feather, segs=8, subsurf=0))
    o.append(F.sweep("Nib", [(fx, fy, 0.0), (fx, fy, 0.045)], [0.003, 0.011], nib, segs=8, subsurf=0))
    # barbe continue, asymétrique (rachis décalé), bords irréguliers, deux fentes taillées par booléen ;
    # rachis sombre visible devant, pointe teintée. Essais écartés : barbes détachées (épines), barbe
    # lisse symétrique (rame), segments décalés (feuillage).
    vane_pts = [p + Vector((0.016 * math.sin(math.pi * k / 4), 0, 0)) for k, p in enumerate(spine[2:])]
    vane = F.sweep("Vane", vane_pts, [(w, 0.006) for w in (0.006, 0.052, 0.07, 0.066, 0.008)], feather, segs=10, subsurf=2,
                   shape=lambda i, a: 1 + 0.07 * math.sin(i * 2.3 + (1.2 if math.cos(a) > 0 else 0)))
    for k, (c, ang) in enumerate((((spine[3] + Vector((0.075, 0, 0.02))), -0.7), ((spine[4] + Vector((-0.02, 0, -0.03))), 0.8))):
        cut = F.box(f"Cut{k}", tuple(c), (0.07, 0.05, 0.007), None, rot=(0, ang, 0))
        cut.hide_render = True
        cut.display_type = "WIRE"
        b = vane.modifiers.new(f"Fente{k}", "BOOLEAN")
        b.operation = "DIFFERENCE"
        b.object = cut
    o.append(vane)
    o.append(F.sweep("VaneTip", vane_pts[-2:] + [vane_pts[-1] + (vane_pts[-1] - vane_pts[-2]) * 0.02], [(0.052, 0.0075), (0.009, 0.0075), (0.004, 0.006)], tip, segs=10, subsurf=1))
    o.append(F.sweep("Rachis", [p + Vector((0, -0.01, 0)) for p in spine[2:]], [0.0065, 0.006, 0.005, 0.004, 0.002], nib, segs=6, subsurf=0))
    # --- carnet d'entretiens ouvert, tenu contre la poitrine, pages lignées, signet
    book = []
    for s in (1, -1):
        book.append(F.box(f"Cover{s}", (0.06 * s, 0, 0), (0.12, 0.15, 0.012), cover, bevel=0.004))
        book.append(F.box(f"Pages{s}", (0.058 * s, 0, 0.012), (0.11, 0.14, 0.016), page, bevel=0.003))
        for b in book[-2:]:
            F.transform([b], (0, 0, 0), (0, math.radians(-14 * s), 0))
        for k in range(4):
            book.append(F.box(f"Ink{s}{k}", (0.058 * s, -0.045 + 0.028 * k, 0.021 + 0.008 * (s < 0)), (0.075 if k % 2 else 0.06, 0.006, 0.003), ink))
            F.transform([book[-1]], (0, 0, 0), (0, math.radians(-14 * s), 0))
    book.append(F.cylinder("Spine", (0, -0.075, 0.0), (0, 0.075, 0.0), 0.011, cover, segs=8))
    book.append(F.sweep("Ribbon", [(0.01, 0.075, 0.02), (0.02, 0.09, 0.0), (0.025, 0.095, -0.05)], [(0.007, 0.002)] * 3, scarf, segs=4, subsurf=0))
    F.transform(book, (0, 0, 0), (math.radians(55), 0, math.radians(8)), (-0.04, -0.215, 0.55))
    o += book
    # --- tête ronde, grands yeux, tête penchée vers l'interlocuteur
    hz, hy = 0.865, -0.005
    head = []
    head.append(F.loft("Neck", [(0.7, 0.038, 0.036, 0, 0), (0.78, 0.036, 0.034, 0, -0.005)], skin, segs=10, caps=(False, False), subsurf=0))
    head.append(F.ellipsoid("Head", (0, hy, hz), (0.122, 0.115, 0.122), skin, segs=20, rings=14,
                            deform=lambda p: Vector((p.x * (1 - 0.12 * max(0.0, -p.z)), p.y, p.z))))
    head.append(F.ellipsoid("Nose", (0, hy - 0.115, hz - 0.012), (0.018, 0.016, 0.016), skin, segs=10, rings=7))
    for s in (1, -1):
        ex = 0.047 * s
        head.append(F.ellipsoid(f"Eye{s}", (ex, hy - 0.1, hz + 0.02), (0.028, 0.014, 0.032), eye_w, segs=12, rings=8))
        head.append(F.ellipsoid(f"Pupil{s}", (ex - 0.003 * s, hy - 0.112, hz + 0.016), (0.016, 0.006, 0.02), pupil, segs=10, rings=6))
        head.append(F.ellipsoid(f"Shine{s}", (ex + 0.004 - 0.003 * s, hy - 0.117, hz + 0.026), (0.005, 0.003, 0.005), shine, segs=6, rings=4))
        head.append(F.sweep(f"Lash{s}", [(ex - 0.026 * s, hy - 0.1, hz + 0.038), (ex, hy - 0.112, hz + 0.054), (ex + 0.03 * s, hy - 0.096, hz + 0.044)],
                            [(0.005, 0.004), (0.006, 0.005), (0.004, 0.003)], lash, segs=6, subsurf=0))
        # sourcils hauts et arrondis : attention bienveillante
        head.append(F.sweep(f"Brow{s}", [(0.022 * s, hy - 0.112, hz + 0.075), (0.05 * s, hy - 0.11, hz + 0.088), (0.078 * s, hy - 0.094, hz + 0.078)],
                            [0.006, 0.008, 0.005], hair, segs=6, subsurf=0))
        head.append(F.ellipsoid(f"Blush{s}", (0.068 * s, hy - 0.088, hz - 0.03), (0.028, 0.016, 0.018), blush, segs=10, rings=6))
        head.append(F.ellipsoid(f"Ear{s}", (0.12 * s, hy + 0.005, hz - 0.005), (0.018, 0.028, 0.036), skin, segs=8, rings=6))
    head.append(F.sweep("Mouth", [(-0.03, hy - 0.1, hz - 0.052), (-0.012, hy - 0.11, hz - 0.066), (0.012, hy - 0.11, hz - 0.066), (0.03, hy - 0.1, hz - 0.05)],
                        [(0.005, 0.004), (0.009, 0.006), (0.009, 0.006), (0.005, 0.004)], mouth, segs=6, subsurf=0))
    # carré brun : calotte (ligne des cheveux au-dessus des sourcils), masse arrière coupée net à hauteur de
    # mâchoire qui couvre les oreilles, frange épaisse sur le front (lecture « carré » de loin)
    head.append(F.ellipsoid("HairCap", (0, hy + 0.012, hz + 0.025), (0.132, 0.126, 0.125), hair, segs=20, rings=12,
                            deform=lambda p: Vector((p.x, p.y, p.z if (p.y > -0.3 or p.z > 0.55) else 0.55))))
    head.append(F.ellipsoid("Bob", (0, hy + 0.035, hz - 0.005), (0.148, 0.118, 0.125), hair, segs=20, rings=12,
                            deform=lambda p: Vector((p.x * (1 + 0.05 * math.sin(9 * math.atan2(p.y, p.x))), p.y, max(p.z, -0.72)))))
    head.append(F.ellipsoid("Fringe", (0, hy - 0.083, hz + 0.098), (0.1, 0.048, 0.034), hair, segs=16, rings=8,
                            deform=lambda p: Vector((p.x, p.y, p.z - (0.12 * abs(math.sin(5 * p.x)) if p.z < 0 else 0)))))
    # crayon glissé sur l'oreille gauche (à l'écran, côté opposé à la plume)
    head.append(F.cylinder("Pencil", (-0.135, hy - 0.06, hz + 0.05), (-0.165, hy + 0.08, hz + 0.03), 0.009, pencil, segs=6))
    head.append(F.sweep("PencilTip", [(-0.135, hy - 0.06, hz + 0.05), (-0.131, hy - 0.075, hz + 0.052)], [0.008, 0.002], nib, segs=6, subsurf=0))
    # tête penchée vers l'épaule (écoute), légère rotation vers le spectateur
    F.transform(head, (0, 0, 0.75), (math.radians(4), math.radians(-12), math.radians(-6)))
    o += head
    return o


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    F.run(ASSET, build, ROOT, height_hint="petite ~1,0 u, plume géante ~1,45 u (aventurier : 1,22 u)",
          portrait_target=(-0.01, -0.03, 0.85), portrait_cam=(-14, 6, 1.95), target_tris=None, renders="--no-renders" not in argv)
