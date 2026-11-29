"""CH_PrudenceProductOwner — Prudence ProductOwner, maître de guilde, figurine peinte (DA V2, docs/22 ;
fiche docs/personnages/prudence-productowner.md).

  blender --background --factory-startup --python build.py [-- --no-renders]

Fiche : ocre doré, parchemin de backlog à roulettes, posture droite ; « Très intéressante, cette
princesse. Mais quelle est sa valeur métier ? » Silhouette en colonne : grande, très droite, robe longue
à plis verticaux (opposée au triangle évasé de Merlinda), fraise blanche, chignon haut cerclé d'or. Elle tire de la main droite (à l'écran) son rouleau de backlog monté sur deux roues ; la bande
déroulée traîne au sol derrière elle (la liste ne finit jamais). Poing gauche sur la hanche (autorité ;
un index levé avait été essayé puis retiré : à cette taille il se lisait comme un geste grossier).
Visage : long, pince-nez, sourcil levé, bouche pincée. Pas de plume tenue : c'est l'accessoire d'Alice.
Insigne de maître de guilde sur la poitrine. Toutes les cotes sont des choix de design : # inferred.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), "_figurines"))
import figurine as F  # noqa: E402
from mathutils import Vector  # noqa: E402

ASSET = "CH_PrudenceProductOwner"


def build():
    P = F.paint
    skin = P("skin", "#EBBF9C", dark="#A8705A", light="#FFE0C4", strokes=0.22, noise=14)
    blush = P("blush", "#E0998A", dark="#A0564C", light="#FFC4B6", strokes=0.2, noise=14)
    coat = P("coat", "#C99A50", dark="#7A5A26", light="#F0CF8A", strokes=0.38)
    under = P("under", "#6E5126", dark="#38280F", light="#9C7A48", strokes=0.32)
    gold = P("gold", "#E8C46E", dark="#9A7430", light="#FFF0B8", strokes=0.3)
    ruff = P("ruff", "#F2EAD8", dark="#B8AA8C", light="#FFFFFF", strokes=0.2, noise=16)
    hair = P("hair", "#B9B1A6", dark="#6E665C", light="#EAE4DA", strokes=0.42, noise=18)
    page = P("page", "#EFE3C4", dark="#B8A47A", light="#FFF8E6", strokes=0.25, noise=20)
    ink = P("ink", "#5A4A3A", dark="#2A2018", strokes=0.1)
    tick = P("tick", "#4E8A5A", dark="#24442A", strokes=0.1)
    wood = P("wood", "#8A5A34", dark="#43281A", light="#BE8A5C", strokes=0.4, noise=12)
    iron = P("iron", "#8C929A", dark="#454A52", light="#D2D8DE", strokes=0.3, noise=10)
    shoe = P("shoe", "#4A3420", dark="#22160C", light="#7A5A3A")
    quill = P("quill", "#F4EEE2", dark="#B8AE9A", light="#FFFFFF", strokes=0.2, noise=20)
    red = P("red", "#A8403A", dark="#5C201C", light="#D8786A")
    eye_w = P("eye_w", "#F4EEE2", flat=True)
    pupil = P("pupil", "#2E2418", flat=True)
    lash = P("lash", "#3A2A20", flat=True)
    mouth = P("mouth", "#8E4A44", flat=True)
    glass = P("glass", "#D6E4E8", flat=True)
    o = []
    # --- robe-colonne : très droite, plis verticaux réguliers, à peine évasée au sol
    def pleats(i, a):
        k = max(0.0, 1 - i / 5)
        return 1 + 0.045 * k * math.sin(12 * a)
    o.append(F.loft("Robe", [(0.0, 0.2, 0.17), (0.03, 0.2, 0.172), (0.2, 0.175, 0.15), (0.42, 0.145, 0.125),
                             (0.52, 0.125, 0.105), (0.62, 0.14, 0.11), (0.71, 0.15, 0.11), (0.79, 0.12, 0.09),
                             (0.84, 0.06, 0.055)], coat, segs=24, shape=pleats, caps=(False, True)))
    o.append(F.torus("Hem", (0, 0, 0.025), 0.2, 0.014, under, segs=30, rsegs=5, scale=(1, 0.86, 1)))
    # pan central sombre (sous-robe visible) bordé d'or : la colonne se lit aussi de face
    for s in (1, -1):
        pts = [(0.045 * s, -0.177, 0.03), (0.04 * s, -0.152, 0.2), (0.033 * s, -0.128, 0.42), (0.028 * s, -0.11, 0.52)]
        o.append(F.sweep(f"Trim{s}", pts, [(0.011, 0.006)] * 4, gold, segs=6, subsurf=0))
    o.append(F.loft("Panel", [(0.03, 0.04, 0.012, 0, -0.172), (0.2, 0.036, 0.012, 0, -0.148), (0.42, 0.03, 0.012, 0, -0.124),
                              (0.52, 0.026, 0.01, 0, -0.106)], under, segs=8, subsurf=0))
    for s in (1, -1):
        o.append(F.ellipsoid(f"Shoe{s}", (0.06 * s, -0.16, 0.022), (0.036, 0.06, 0.026), shoe, segs=10, rings=6))
    # ceinture haute, insigne de maître de guilde (médaillon doré à écu)
    o.append(F.torus("Belt", (0, 0, 0.53), 0.123, 0.016, under, segs=24, rsegs=5, scale=(1, 0.86, 1)))
    o.append(F.ellipsoid("Medal", (0.0, -0.118, 0.66), (0.042, 0.012, 0.042), gold, segs=14, rings=6))
    o.append(F.ellipsoid("MedalShield", (0.0, -0.13, 0.66), (0.022, 0.006, 0.026), red, segs=10, rings=5,
                         deform=lambda p: Vector((p.x * (1 - 0.35 * max(0.0, -p.z)), p.y, p.z))))
    o.append(F.sweep("MedalChain", [(-0.09, -0.06, 0.76), (-0.05, -0.11, 0.7), (0.0, -0.12, 0.69), (0.05, -0.11, 0.7), (0.09, -0.06, 0.76)],
                     [0.007] * 5, gold, segs=5, subsurf=0))
    # --- fraise plissée blanche (lecture immédiate en caméra iso : disque clair sous la tête)
    ring = []
    for k in range(33):
        a = 2 * math.pi * k / 32
        ring.append((0.095 * math.cos(a), 0.085 * math.sin(a) + 0.005, 0.84))
    o.append(F.sweep("Ruff", ring, [(0.045, 0.026)] * 33, ruff, segs=8, caps=(False, False), subsurf=0,
                     ref=Vector((0, 0, 1)), shape=lambda i, a: 1 + 0.18 * math.cos(2 * a) * (1 if i % 2 else -0.4)))
    # --- bras : droit (à l'écran) tire la poignée du chariot ; gauche, poing sur la hanche
    for s, sh, el, wr in ((1, Vector((0.15, 0.0, 0.75)), Vector((0.21, 0.0, 0.58)), Vector((0.255, -0.04, 0.45))),
                          (-1, Vector((-0.15, 0.0, 0.75)), Vector((-0.27, 0.03, 0.62)), Vector((-0.16, -0.05, 0.54)))):
        o.append(F.ellipsoid(f"Shoulder{s}", tuple(sh), (0.062, 0.06, 0.055), coat, segs=12, rings=8))
        o.append(F.sweep(f"Sleeve{s}", [sh, sh.lerp(el, 0.5), el, el.lerp(wr, 0.55), wr + (wr - el).normalized() * 0.005],
                         [(0.048, 0.045), (0.046, 0.044), (0.045, 0.043), (0.046, 0.044), (0.05, 0.048)], coat, segs=12, caps=(True, False)))
        o.append(F.torus(f"Cuff{s}", tuple(wr), 0.05, 0.012, gold, segs=14, rsegs=4, rot=F.align(wr - el)))
    o.append(F.ellipsoid("HandR", (0.262, -0.045, 0.43), (0.032, 0.03, 0.036), skin, segs=10, rings=7))
    o.append(F.ellipsoid("HandL", (-0.14, -0.06, 0.535), (0.034, 0.03, 0.034), skin, segs=10, rings=7))
    # --- chariot du backlog : rouleau de parchemin sur essieu, deux roues à rayons, poignée
    ax = Vector((0.39, 0.06, 0.125))
    cart = []
    for s in (1, -1):
        wx = ax.x + 0.1 * s
        cart.append(F.torus(f"Wheel{s}", (wx, ax.y, ax.z), 0.112, 0.016, wood, segs=22, rsegs=5, rot=(0, math.pi / 2, 0)))
        cart.append(F.torus(f"Tyre{s}", (wx + 0.004 * s, ax.y, ax.z), 0.124, 0.007, iron, segs=22, rsegs=4, rot=(0, math.pi / 2, 0)))
        for k in range(4):
            a = math.pi * k / 4
            d = Vector((0, math.cos(a), math.sin(a))) * 0.108
            cart.append(F.cylinder(f"Spoke{s}{k}", tuple(Vector((wx, ax.y, ax.z)) - d), tuple(Vector((wx, ax.y, ax.z)) + d), 0.008, wood, segs=6))
        cart.append(F.ellipsoid(f"Hub{s}", (wx + 0.01 * s, ax.y, ax.z), (0.018, 0.022, 0.022), iron, segs=8, rings=5))
    cart.append(F.cylinder("Roll", (ax.x - 0.085, ax.y, ax.z), (ax.x + 0.085, ax.y, ax.z), 0.09, page, segs=18, bevel=0.01))
    for s in (1, -1):
        cart.append(F.ellipsoid(f"RollEnd{s}", (ax.x + 0.087 * s, ax.y, ax.z), (0.013, 0.05, 0.05), wood, segs=10, rings=6))
    # bande déroulée : part du dessous du rouleau, file vers l'arrière au sol, se recourbe au bout
    strip = [(ax.x, ax.y - 0.05, ax.z - 0.075), (ax.x, ax.y + 0.02, ax.z - 0.118), (ax.x, ax.y + 0.12, 0.006),
             (ax.x - 0.02, ax.y + 0.26, 0.004), (ax.x - 0.05, ax.y + 0.37, 0.006), (ax.x - 0.06, ax.y + 0.42, 0.03), (ax.x - 0.055, ax.y + 0.4, 0.06)]
    cart.append(F.sweep("Strip", strip, [(0.075, 0.004)] * len(strip), page, segs=4, subsurf=0, ref=Vector((1, 0, 0))))
    # lignes du backlog : cases (certaines cochées) et traits d'encre, sans texte lisible (DA)
    for k, yy in enumerate((0.17, 0.23, 0.29)):
        cart.append(F.box(f"Box{k}", (ax.x - 0.03 - 0.02 * (yy - 0.17) / 0.12, ax.y + yy, 0.011), (0.016, 0.016, 0.004), tick if k == 0 else ink))
        cart.append(F.box(f"Line{k}", (ax.x + 0.012 - 0.02 * (yy - 0.17) / 0.12, ax.y + yy, 0.011), (0.06, 0.007, 0.004), ink))
    # poignée : de l'essieu à la main droite, avec traverse
    cart.append(F.cylinder("Handle", (ax.x, ax.y - 0.03, ax.z + 0.03), (0.262, -0.045, 0.41), 0.011, wood, segs=8))
    cart.append(F.cylinder("HandleBar", (0.24, -0.045, 0.43), (0.29, -0.045, 0.43), 0.012, wood, segs=8))
    o += cart
    # --- tête : visage long, menton fin, nez droit ; port de tête haut (léger recul)
    hz, hy = 1.0, 0.0
    head = []
    head.append(F.loft("Neck", [(0.82, 0.04, 0.04, 0, 0.01), (0.9, 0.038, 0.038, 0, 0.005)], skin, segs=10, caps=(False, False), subsurf=0))

    def longface(p):
        if p.z < 0:
            p.x *= 1 - 0.22 * min(1.0, -p.z / 1.0)
        return p
    head.append(F.ellipsoid("Head", (0, hy, hz), (0.105, 0.105, 0.13), skin, segs=20, rings=14, deform=longface))
    head.append(F.sweep("Nose", [(0, hy - 0.098, hz + 0.02), (0, hy - 0.12, hz - 0.015), (0, hy - 0.128, hz - 0.035)],
                        [(0.014, 0.014), (0.018, 0.016), (0.014, 0.013)], skin, segs=10))
    for s in (1, -1):
        ex = 0.043 * s
        head.append(F.ellipsoid(f"Eye{s}", (ex, hy - 0.092, hz + 0.018), (0.028, 0.013, 0.02), eye_w, segs=12, rings=7))
        head.append(F.ellipsoid(f"Pupil{s}", (ex + 0.003 * s, hy - 0.102, hz + 0.016), (0.013, 0.005, 0.015), pupil, segs=8, rings=5))
        # paupière haute droite (regard évaluateur), sourcil droit (à l'écran) levé
        head.append(F.sweep(f"Lid{s}", [(ex - 0.026 * s, hy - 0.092, hz + 0.024), (ex, hy - 0.104, hz + 0.03), (ex + 0.028 * s, hy - 0.09, hz + 0.026)],
                            [(0.006, 0.005), (0.007, 0.006), (0.004, 0.004)], lash, segs=6, subsurf=0))
        lift = 0.028 if s > 0 else 0.0
        head.append(F.sweep(f"Brow{s}", [(0.018 * s, hy - 0.1, hz + 0.05 + lift * 0.4), (0.045 * s, hy - 0.1, hz + 0.06 + lift), (0.072 * s, hy - 0.085, hz + 0.05 + lift * 0.6)],
                            [0.007, 0.009, 0.005], under, segs=6, subsurf=0))
        head.append(F.ellipsoid(f"Blush{s}", (0.06 * s, hy - 0.078, hz - 0.03), (0.026, 0.016, 0.018), blush, segs=10, rings=6))
        head.append(F.ellipsoid(f"Ear{s}", (0.104 * s, hy + 0.01, hz), (0.016, 0.026, 0.036), skin, segs=8, rings=6))
        # pince-nez : deux verres cerclés d'or sur le nez
        head.append(F.torus(f"Rim{s}", (0.043 * s, hy - 0.115, hz + 0.014), 0.03, 0.0045, gold, segs=16, rsegs=4, rot=(math.pi / 2, 0, 0)))
        head.append(F.ellipsoid(f"Lens{s}", (0.043 * s, hy - 0.114, hz + 0.014), (0.027, 0.003, 0.027), glass, segs=10, rings=5))
    head.append(F.sweep("Bridge", [(-0.012, hy - 0.117, hz + 0.016), (0, hy - 0.124, hz + 0.02), (0.012, hy - 0.117, hz + 0.016)], [0.0035] * 3, gold, segs=4, subsurf=0))
    head.append(F.sweep("Cord", [(-0.064, hy - 0.11, hz + 0.01), (-0.09, hy - 0.08, hz - 0.08), (-0.08, hy - 0.08, hz - 0.16), (-0.05, hy - 0.1, hz - 0.2)], [0.003] * 4, gold, segs=4, subsurf=0))
    # bouche pincée, coin relevé d'un côté (réserve polie)
    head.append(F.sweep("Mouth", [(-0.022, hy - 0.092, hz - 0.07), (0.0, hy - 0.098, hz - 0.072), (0.022, hy - 0.093, hz - 0.066)],
                        [(0.005, 0.004), (0.007, 0.005), (0.004, 0.003)], mouth, segs=6, subsurf=0))
    # chevelure argentée tirée en arrière, chignon haut cerclé d'or (des épingles à perle avaient été essayées :
    # vues de face elles se lisaient comme des antennes)
    head.append(F.ellipsoid("HairCap", (0, hy + 0.014, hz + 0.03), (0.113, 0.112, 0.112), hair, segs=18, rings=10,
                            deform=lambda p: Vector((p.x, p.y, p.z if (p.y > -0.4 or p.z > 0.6) else 0.6))))
    for s in (1, -1):
        head.append(F.sweep(f"Sweep{s}", [(0.02 * s, hy - 0.1, hz + 0.09), (0.08 * s, hy - 0.06, hz + 0.07), (0.105 * s, hy + 0.01, hz + 0.04), (0.08 * s, hy + 0.07, hz + 0.08)],
                            [0.016, 0.02, 0.018, 0.012], hair, segs=8))
    head.append(F.ellipsoid("Bun", (0, hy + 0.05, hz + 0.16), (0.07, 0.065, 0.065), hair, segs=16, rings=10))
    head.append(F.torus("BunBand", (0, hy + 0.05, hz + 0.115), 0.05, 0.011, gold, segs=16, rsegs=4))
    # port de tête : menton légèrement levé (assurance), regard vers le spectateur
    F.transform(head, (0, 0, 0.84), (math.radians(-5), 0, math.radians(-6)))
    o += head
    return o


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    F.run(ASSET, build, ROOT, height_hint="grande et droite, chignon compris ~1,3 u (aventurier : 1,22 u)",
          portrait_target=(0.0, -0.03, 1.0), portrait_cam=(12, 6, 1.95), target_tris=None, renders="--no-renders" not in argv)
