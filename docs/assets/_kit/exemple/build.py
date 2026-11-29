"""Famille de référence du kit (exemple pour les familles) : caisse, tonneau, rocher.

  ~/opt/blender-4.5.17-linux-x64/blender --background --factory-startup --python docs/assets/_kit/exemple/build.py
"""
import math
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, ".."))
import kit as K  # noqa: E402
from mathutils import Vector  # noqa: E402


def caisse():
    """Caisse de 0,56 u : planches biseautées, cadre en bois sombre, coins de fer, croisillon."""
    s, h = 0.56, 0.52
    parts = []
    # caisson intérieur (masqué par les planches, évite les trous)
    parts.append(K.box("Core", (0, 0, h / 2), (s - 0.04, s - 0.04, h - 0.02), K.M("bois_sombre")))
    # planches horizontales sur les 4 faces, légèrement irrégulières
    n = 4
    for side in range(4):
        a = side * math.pi / 2
        nx, ny = math.sin(a), -math.cos(a)
        tx, ty = math.cos(a), math.sin(a)
        for k in range(n):
            z = 0.04 + (h - 0.08) * (k + 0.5) / n
            c = Vector((nx * s / 2, ny * s / 2, z))
            t = Vector((tx, ty, 0)) * (s / 2 - 0.02)
            parts.append(K.plank(f"P{side}{k}", c - t, c + t, 0.006 + (h - 0.1) / n, 0.035, K.M("bois", "x"),
                                 up=(nx, ny, 0), seed=side * 7 + k, bevel=0.01, wob=0))
    # couvercle : 4 planches
    for k in range(4):
        y = -s / 2 + s * (k + 0.5) / 4
        parts.append(K.plank(f"L{k}", (-s / 2, y, h), (s / 2, y, h), s / 4 - 0.01, 0.04, K.M("bois_clair", "x"), seed=20 + k))
    # montants d'angle (bois sombre) et coins de fer
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(K.box(f"Post{sx}{sy}", (sx * (s / 2 + 0.005), sy * (s / 2 + 0.005), h / 2), (0.07, 0.07, h + 0.03),
                               K.M("bois_sombre"), bevel=0.012))
            parts.append(K.box(f"Iron{sx}{sy}", (sx * (s / 2 + 0.012), sy * (s / 2 + 0.012), h + 0.005), (0.09, 0.09, 0.05),
                               K.M("fer"), bevel=0.01))
    # croisillon sur la face avant (lisible en caméra de jeu)
    for d in (-1, 1):
        parts.append(K.plank(f"X{d}", (-s / 2 + 0.05, -s / 2 - 0.03, 0.06), (s / 2 - 0.05, -s / 2 - 0.03, h - 0.06), 0.06, 0.025,
                             K.M("bois_sombre", "x"), up=(0, -1, 0), seed=30 + d) if d < 0 else
                     K.plank(f"X{d}", (-s / 2 + 0.05, -s / 2 - 0.03, h - 0.06), (s / 2 - 0.05, -s / 2 - 0.03, 0.06), 0.06, 0.025,
                             K.M("bois_sombre", "x"), up=(0, -1, 0), seed=30 + d))
    return parts


def tonneau():
    """Tonneau ventru : douelles (loft à côtes), deux cerclages de fer, couvercle à planches."""
    h, r0, r1 = 0.62, 0.21, 0.26

    def staves(i, a):
        return 1.0 - 0.035 * (0.5 + 0.5 * math.cos(a * 14))   # rainures entre douelles

    secs = [(0.0, r0, r0), (h * 0.25, r1 * 0.96, r1 * 0.96), (h * 0.5, r1, r1), (h * 0.75, r1 * 0.96, r1 * 0.96), (h, r0, r0)]
    body = K.loft("Body", secs, K.M("bois", "z"), segs=28, caps=(True, False), subsurf=0, shape=staves)
    parts = [body]
    parts.append(K.cylinder("Lid", (0, 0, h - 0.03), (0, 0, h - 0.01), r0 - 0.01, K.M("bois_clair", "x"), segs=24))
    for z, r in ((0.09, r0 * 1.06 + 0.012), (h - 0.09, r0 * 1.06 + 0.012), (h * 0.36, r1 * 0.99 + 0.012), (h * 0.64, r1 * 0.99 + 0.012)):
        parts.append(K.torus(f"Hoop{z:.2f}", (0, 0, z), r, 0.014, K.M("fer"), segs=24, rsegs=4, scale=(1, 1, 1.6)))
    parts.append(K.cylinder("Bung", (0, -r1 + 0.01, h * 0.5), (0, -r1 - 0.02, h * 0.5), 0.03, K.M("bois_sombre"), segs=10))
    return parts


def rocher():
    return [K.rock("Rock", (0, 0, 0.12), (0.34, 0.26, 0.22), K.M("pierre"), seed=3),
            K.rock("Rock2", (0.26, 0.12, 0.06), (0.14, 0.12, 0.1), K.M("pierre_sombre"), seed=8),
            K.blob("Moss", (-0.05, 0.02, 0.27), (0.18, 0.14, 0.05), K.M("mousse"), seed=2, lumps=0.3, subsurf=0)]


K.run_kit("KIT_Exemple", {"caisse": caisse, "tonneau": tonneau, "rocher": rocher}, ROOT, tex_res=512)
