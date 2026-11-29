"""CH_GerardDev — Gérard Dev, figurine peinte (DA V2, docs/22 ; fiche docs/personnages/gerard-dev.md).

  blender --background --factory-startup --python build.py [-- --no-renders]

Fiche : tunique brique, casque cabossé, marteau Hotfix ; silhouette trapue ; « C'est corrigé. »
Lecture caricaturale : gros nez rond, moustache en brosse, sourire satisfait, sourcil levé, mains
énormes, ventre en tonneau, jambes courtes. Le marteau surdimensionné est tenu debout à sa droite
(lecture « en production » sans posture de combat ; fiche : pas de marteau comme arme).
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

ASSET = "CH_GerardDev"


def build():
    P = F.paint
    skin = P("skin", "#E7AF86", dark="#A8604A", light="#FFD9B5", strokes=0.25, noise=14)
    nose = P("nose", "#E08C72", dark="#9C4A3C", light="#FFC4A8", strokes=0.2, noise=14)
    tunic = P("tunic", "#A4473A", dark="#5C2820", light="#D9785E", strokes=0.38)
    trim = P("trim", "#D8AE65", dark="#8A6430", light="#F4D9A0")
    pants = P("pants", "#5E4A3A", dark="#2E2219", light="#8C7458")
    leather = P("leather", "#7A4E2D", dark="#3B2717", light="#A9754A", strokes=0.32)
    boot = P("boot", "#4E3322", dark="#22150C", light="#7A563A", strokes=0.35)
    iron = P("iron", "#9AA3AE", dark="#4A4E58", light="#DCE2E8", strokes=0.35, noise=10)
    wood = P("wood", "#9A6A40", dark="#4E321C", light="#C99868", strokes=0.4, noise=12)
    hair = P("hair", "#7A4A28", dark="#3A2212", light="#B07A48", strokes=0.4, noise=18)
    eye_w = P("eye_w", "#F4EEE2", flat=True)
    pupil = P("pupil", "#2A1C14", flat=True)
    mouth = P("mouth", "#5A2420", flat=True)
    tooth = P("tooth", "#F2E8D2", flat=True)
    o = []
    # --- jambes courtes et bottes énormes (assise trapue)
    for s in (1, -1):
        o.append(F.loft(f"Boot{s}", [(0.0, 0.085, 0.12, 0.11 * s, -0.035), (0.03, 0.092, 0.13, 0.11 * s, -0.04),
                                       (0.085, 0.085, 0.115, 0.11 * s, -0.03), (0.13, 0.078, 0.08, 0.11 * s, 0.0),
                                       (0.17, 0.082, 0.08, 0.105 * s, 0.0)], boot, segs=12))
        o.append(F.torus(f"BootCuff{s}", (0.105 * s, 0.0, 0.165), 0.083, 0.02, leather, segs=16, rsegs=5))
        o.append(F.loft(f"Leg{s}", [(0.15, 0.072, 0.072, 0.105 * s), (0.24, 0.08, 0.078, 0.1 * s),
                                     (0.32, 0.09, 0.085, 0.09 * s)], pants, segs=12, caps=(False, True)))
    # --- torse en tonneau : tunique brique, ventre en avant
    tor = [(0.25, 0.215, 0.185, 0, -0.01), (0.30, 0.235, 0.205, 0, -0.025), (0.40, 0.25, 0.225, 0, -0.04),
           (0.50, 0.245, 0.21, 0, -0.03), (0.60, 0.225, 0.175, 0, -0.005), (0.67, 0.19, 0.14, 0, 0.0),
           (0.715, 0.11, 0.095, 0, 0.005)]
    # plis sculptés de la jupe de tunique (ondulation sur le bas uniquement)
    o.append(F.loft("Torso", tor, tunic, segs=18,
                    shape=lambda i, a: 1 + (0.035 * math.sin(7 * a) if i <= 1 else 0)))
    o.append(F.torus("Hem", (0, -0.012, 0.255), 0.214, 0.016, trim, segs=26, rsegs=6, scale=(1, 0.87, 1)))
    o.append(F.torus("Collar", (0, 0.0, 0.69), 0.135, 0.028, trim, segs=18, rsegs=6, scale=(1, 0.8, 1)))
    # ceinture et grosse boucle
    o.append(F.torus("Belt", (0, -0.035, 0.405), 0.248, 0.032, leather, segs=26, rsegs=6, scale=(1, 0.9, 0.85)))
    o.append(F.box("Buckle", (0, -0.24, 0.405), (0.085, 0.03, 0.07), iron, bevel=0.01))
    o.append(F.box("BuckleIn", (0, -0.255, 0.405), (0.045, 0.012, 0.036), leather, bevel=0.004))
    # sacoche à outils sur la hanche gauche, clé qui dépasse
    o.append(F.box("Pouch", (-0.2, -0.13, 0.33), (0.1, 0.06, 0.11), leather, bevel=0.018, rot=(0, 0, 0.5)))
    o.append(F.box("PouchFlap", (-0.205, -0.155, 0.375), (0.105, 0.035, 0.05), boot, bevel=0.012, rot=(0.2, 0, 0.5)))
    o.append(F.cylinder("Wrench", (-0.22, -0.13, 0.36), (-0.25, -0.13, 0.5), 0.012, iron, segs=8))
    o.append(F.torus("WrenchHead", (-0.252, -0.13, 0.52), 0.026, 0.01, iron, segs=12, rsegs=5, rot=(math.pi / 2, 0, 0.3)))
    # --- bras : droit tient le marteau debout, gauche poing sur la hanche (assurance)
    sh_r, el_r, wr_r = Vector((0.215, 0.0, 0.61)), Vector((0.33, -0.03, 0.47)), Vector((0.355, -0.09, 0.375))
    sh_l, el_l, wr_l = Vector((-0.215, 0.0, 0.61)), Vector((-0.34, 0.03, 0.47)), Vector((-0.245, -0.06, 0.395))
    for tag, sh, el, wr in (("R", sh_r, el_r, wr_r), ("L", sh_l, el_l, wr_l)):
        mid = sh.lerp(el, 0.5)
        o.append(F.sweep(f"Sleeve{tag}", [sh + Vector((0, 0, 0.02)), mid, el + (el - sh).normalized() * 0.02],
                         [(0.09, 0.085), (0.085, 0.08), (0.08, 0.075)], tunic, segs=12, caps=(True, False)))
        o.append(F.sweep(f"Forearm{tag}", [el, el.lerp(wr, 0.5), wr], [0.068, 0.066, 0.06], skin, segs=10))
        o.append(F.torus(f"Bracer{tag}", tuple(el.lerp(wr, 0.78)), 0.062, 0.016, leather, segs=14, rsegs=5,
                         rot=_align(wr - el)))
        o.append(F.ellipsoid(f"Shoulder{tag}", tuple(sh + Vector((0.01 if tag == 'R' else -0.01, 0, 0.0))),
                             (0.1, 0.1, 0.085), tunic, segs=12, rings=8))
    # mains surdimensionnées (moufles + pouce)
    o.append(F.ellipsoid("HandR", (0.358, -0.1, 0.33), (0.07, 0.065, 0.075), skin, segs=14, rings=10))
    o.append(F.ellipsoid("ThumbR", (0.318, -0.15, 0.35), (0.028, 0.026, 0.04), skin, segs=10, rings=6, rot=(0.3, 0, 0.6)))
    o.append(F.ellipsoid("HandL", (-0.245, -0.07, 0.385), (0.065, 0.06, 0.07), skin, segs=14, rings=10))
    o.append(F.ellipsoid("ThumbL", (-0.2, -0.115, 0.41), (0.026, 0.024, 0.038), skin, segs=10, rings=6, rot=(0.3, 0, -0.6)))
    # --- marteau Hotfix : manche debout dans la main droite, tête énorme près de la tête
    hx, hy, hz_ = 0.36, -0.105, 0.9
    o.append(F.cylinder("Handle", (hx, hy, 0.02), (hx, hy, hz_ - 0.02), 0.03, wood, segs=10, bevel=0.008, r1=0.026))
    for k, z in enumerate((0.27, 0.3, 0.37, 0.4)):
        o.append(F.torus(f"Grip{k}", (hx, hy, z), 0.032, 0.008, leather, segs=12, rsegs=4))
    o.append(F.cylinder("HammerHead", (hx - 0.18, hy, hz_), (hx + 0.18, hy, hz_), 0.095, iron, segs=16, bevel=0.025))
    for xx in (-0.1, 0.1):
        o.append(F.torus(f"HammerBand{xx}", (hx + xx, hy, hz_), 0.098, 0.015, wood, segs=18, rsegs=5, rot=(0, math.pi / 2, 0)))
    # rustine rivetée sur le dessus (réparation express, comique), cale du manche
    o.append(F.box("Patch", (hx + 0.03, hy - 0.02, hz_ + 0.082), (0.08, 0.06, 0.014), trim, bevel=0.004, rot=(0.25, 0, 0.2)))
    o.append(F.ellipsoid("HammerWedge", (hx, hy, hz_ + 0.08), (0.03, 0.03, 0.02), wood, segs=10, rings=6))
    # --- tête : large, mâchoire carrée, cou épais (presque absent)
    o.append(F.loft("Neck", [(0.68, 0.085, 0.08), (0.76, 0.08, 0.075)], skin, segs=12, caps=(False, False), subsurf=0))

    def jaw(p):  # bas du visage plus large (mâchoire carrée, joues)
        if p.z < 0:
            k = 1 + 0.22 * min(1.0, -p.z / 0.8)
            p.x *= k
        if p.y < 0:
            p.y *= 1.06
        return p
    hz = 0.86
    o.append(F.ellipsoid("Head", (0, 0.0, hz), (0.142, 0.135, 0.15), skin, segs=20, rings=14, deform=jaw))
    o.append(F.ellipsoid("Nose", (0, -0.155, hz - 0.01), (0.052, 0.05, 0.047), nose, segs=14, rings=9))
    o.append(F.ellipsoid("Chin", (0, -0.1, hz - 0.115), (0.085, 0.06, 0.05), skin, segs=12, rings=7))
    for s in (1, -1):
        o.append(F.ellipsoid(f"Ear{s}", (0.155 * s, 0.0, hz), (0.03, 0.045, 0.055), skin, segs=12, rings=8, rot=(0, 0, 0.3 * s)))
        o.append(F.ellipsoid(f"Cheek{s}", (0.085 * s, -0.11, hz - 0.035), (0.05, 0.035, 0.04), nose, segs=12, rings=8))
        # yeux ronds, un peu écartés ; pupilles regardant vers le spectateur
        ex = 0.058 * s
        o.append(F.ellipsoid(f"Eye{s}", (ex, -0.122, hz + 0.025), (0.03, 0.016, 0.033), eye_w, segs=12, rings=7))
        o.append(F.ellipsoid(f"Pupil{s}", (ex - 0.004 * s, -0.136, hz + 0.022), (0.014, 0.006, 0.017), pupil, segs=8, rings=5))
        # sourcils broussailleux : droit levé (sceptique et satisfait), gauche bas
        lift = 0.022 if s > 0 else 0.0
        o.append(F.sweep(f"Brow{s}", [(0.02 * s, -0.135, hz + 0.062 + lift * 0.4), (0.06 * s, -0.14, hz + 0.075 + lift),
                                      (0.1 * s, -0.117, hz + 0.066 + lift * 0.6)], [0.017, 0.022, 0.014], hair, segs=7, subsurf=0))
        # moustache en brosse : deux mèches épaisses qui retombent
        o.append(F.sweep(f"Stache{s}", [(0.0, -0.18, hz - 0.045), (0.045 * s, -0.172, hz - 0.055), (0.09 * s, -0.14, hz - 0.075),
                                        (0.115 * s, -0.115, hz - 0.1)], [0.024, 0.03, 0.024, 0.01], hair, segs=8, subsurf=0))
    # sourire satisfait sous la moustache (bouche + dents)
    o.append(F.sweep("Mouth", [(-0.06, -0.135, hz - 0.08), (0.0, -0.148, hz - 0.098), (0.062, -0.133, hz - 0.075)],
                     [(0.012, 0.007), (0.02, 0.009), (0.012, 0.007)], mouth, segs=8, subsurf=0))
    o.append(F.sweep("Teeth", [(-0.035, -0.146, hz - 0.087), (0.0, -0.155, hz - 0.093), (0.037, -0.145, hz - 0.083)],
                     [(0.008, 0.005), (0.009, 0.005), (0.008, 0.005)], tooth, segs=6, subsurf=0))
    # cheveux qui dépassent du casque (nuque, tempes)
    o.append(F.ellipsoid("HairBack", (0, 0.06, hz + 0.0), (0.15, 0.1, 0.11), hair, segs=14, rings=8))
    for s in (1, -1):
        o.append(F.ellipsoid(f"Sideburn{s}", (0.13 * s, -0.04, hz - 0.01), (0.03, 0.05, 0.065), hair, segs=10, rings=6))
    # --- casque cabossé, de travers, avec bord et crête rivetée
    tilt = (math.radians(-6), math.radians(9), 0)
    dent = Vector((0.09, -0.11, 0.1))   # coup sur l'avant gauche (côté droit à l'écran)

    def dented(p):
        d = (p - dent).length
        if d < 0.11:
            p = p - (p.normalized()) * (0.11 - d) * 0.55
        return p
    o.append(F.ellipsoid("Helmet", (0, 0, 0), (0.178, 0.17, 0.155), iron, segs=24, rings=12,
                         deform=lambda p: dented(Vector((p.x, p.y, max(p.z, -0.005))))))
    o.append(F.torus("Brim", (0, 0, 0.0), 0.185, 0.022, iron, segs=28, rsegs=6, scale=(1, 0.96, 1)))
    o.append(F.sweep("Crest", [(0, -0.17, 0.05), (0, -0.12, 0.13), (0, 0.0, 0.165), (0, 0.12, 0.13), (0, 0.17, 0.05)],
                     [0.018, 0.02, 0.02, 0.02, 0.018], iron, segs=6, subsurf=0))
    for k in range(6):
        a = math.pi * (0.15 + 0.14 * k)
        o.append(F.ellipsoid(f"Rivet{k}", (0.178 * math.cos(a + math.pi), 0.175 * math.sin(a + math.pi), 0.03),
                             (0.012, 0.012, 0.012), trim, segs=6, rings=4))
    helmet = [x for x in o if x.name.startswith(("Helmet", "Brim", "Crest", "Rivet"))]
    from mathutils import Euler, Matrix
    M = Matrix.Translation((0.0, 0.01, hz + 0.1)) @ Euler(tilt).to_matrix().to_4x4()
    for x in helmet:
        x.data.transform(M)
    return o


def _align(v):
    """Rotation Euler qui aligne l'axe Z local du tore sur v."""
    q = Vector(v).normalized().to_track_quat("Z", "Y")
    return tuple(q.to_euler())


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    F.run(ASSET, build, ROOT, height_hint="trapu, ~1,05 u + casque (aventurier : 1,22 u)",
          portrait_target=(0.0, -0.05, 0.84), portrait_cam=(-16, 6, 2.0), target_tris=None, renders="--no-renders" not in argv)
