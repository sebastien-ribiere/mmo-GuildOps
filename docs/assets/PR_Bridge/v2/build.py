"""PR_Bridge V2 — pont de la mare (quête « Le pont qui grince »), DA V2 livre illustré / figurines peintes.

  ~/opt/blender-4.5.17-linux-x64/blender --background --factory-startup --python docs/assets/PR_Bridge/v2/build.py

Remplace le pont V1 (palette 4×4, 592 triangles, ../build_bridge.py conservé pour l'historique) sans
changer son contrat de jeu :
- même gabarit : axe long = Y Blender (= z de la carte), 3,66 × 0,82 u, origine au sol au centre ;
- deux nœuds : `PR_Bridge` (statique) et `PR_Bridge_Plank`, la planche desserrée du milieu, origine en
  son centre (le jeu la soulève tant que le joueur n'a pas resserré les fixations) ;
- un seul matériau, une texture (atlas peint 512 px).
Ponceau légèrement cintré (tablier plus haut au milieu), culées de pierres taillées, longerons, planches
de tons variés, poteaux et main courante, clous de fer. La planche desserrée est plus claire (bois neuf)
et ses clous manquent : lisible quand elle est soulevée.
"""
import math
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, "..", "..", "_kit"))
import kit as K  # noqa: E402

L = 3.66          # longueur totale (Y)
DECK_W = 0.68     # largeur des planches (X)
RISE = 0.12       # cintrage du tablier au milieu
Z0 = 0.26         # dessus des planches aux extrémités
N_PLANKS = 23
MID = N_PLANKS // 2


def deck_z(y):
    """Hauteur du dessus du tablier en y (arc doux)."""
    u = y / (L / 2 - 0.25)
    return Z0 + RISE * max(0.0, 1 - u * u)


def plank_y(i):
    span = L - 0.62
    return -span / 2 + span * (i + 0.5) / N_PLANKS


def plank(i, name, mat, seed):
    y = plank_y(i)
    z = deck_z(y) - 0.02
    w = (L - 0.62) / N_PLANKS - 0.012
    jitter = 0.02 * math.sin(i * 2.3)
    return K.plank(name, (-DECK_W / 2 + jitter, y, z), (DECK_W / 2 + jitter, y, z), w, 0.045, mat, bevel=0.01,
                   seed=seed, wob=0.004)


def pont():
    parts = []
    # culées : pierres taillées sous chaque extrémité
    for sy in (-1, 1):
        y0 = sy * (L / 2 - 0.16)
        k = 0
        for row, (zc, hh) in enumerate(((0.06, 0.12), (0.17, 0.10))):
            xs = (-0.3, 0.0, 0.3) if row == 0 else (-0.16, 0.16)
            for x in xs:
                parts.append(K.rock(f"Cul{sy}{k}", (x, y0, zc), (0.17 if row == 0 else 0.19, 0.15, hh * 0.62),
                                    K.M("pierre" if (k + row) % 2 else "pierre_sombre"), seed=10 + k + 5 * sy, rough=0.12, cuts=3))
                k += 1
        parts.append(K.box(f"Seuil{sy}", (0, y0, 0.235), (0.8, 0.3, 0.06), K.M("pierre_chaude"), bevel=0.02, segs=1))
    # longerons cintrés (sous les planches)
    for sx in (-1, 1):
        pts = [(sx * 0.24, y, deck_z(y) - 0.08) for y in [(-L / 2 + 0.2) + (L - 0.4) * t / 8 for t in range(9)]]
        parts.append(K.sweep(f"Long{sx}", pts, [(0.045, 0.05)] * len(pts), K.M("bois_sombre", "y"), segs=6, subsurf=0))
    # planches (sauf celle du milieu, nœud séparé)
    tones = ["bois_gris", "bois", "bois_gris", "bois_clair", "bois", "bois_gris", "bois_sombre"]
    for i in range(N_PLANKS):
        if i == MID:
            continue
        parts.append(plank(i, f"Pl{i}", K.M(tones[(i * 3) % len(tones)], "x"), seed=i))
        for sx in (-1, 1):   # clous
            y = plank_y(i)
            parts.append(K.cylinder(f"Cl{i}{sx}", (sx * 0.24, y, deck_z(y) + 0.003), (sx * 0.24, y, deck_z(y) + 0.012), 0.014,
                                    K.M("fer"), segs=6))
    # poteaux et main courante
    posts = [-L / 2 + 0.22, -L / 4, 0.0, L / 4, L / 2 - 0.22]
    for sx in (-1, 1):
        x = sx * 0.37
        for j, y in enumerate(posts):
            z = deck_z(y)
            top = z + 0.44 + (0.05 if j in (0, 4) else 0.0)
            parts.append(K.box(f"Pot{sx}{j}", (x, y, (z - 0.12 + top) / 2), (0.075, 0.075, top - z + 0.12), K.M("bois_sombre", "z"),
                               bevel=0.012, segs=1))
            if j in (0, 4):
                parts.append(K.ellipsoid(f"Tete{sx}{j}", (x, y, top + 0.02), (0.05, 0.05, 0.04), K.M("bois"), segs=8, rings=5))
        pts = [(x, y, deck_z(y) + 0.40) for y in [posts[0] + (posts[-1] - posts[0]) * t / 8 for t in range(9)]]
        parts.append(K.sweep(f"Main{sx}", pts, [(0.035, 0.03)] * len(pts), K.M("bois", "y"), segs=6, subsurf=0))
        # croisillons entre poteaux (bas), un sur deux
        for j in range(0, 4, 2):
            ya, yb = posts[j], posts[j + 1]
            parts.append(K.plank(f"Cr{sx}{j}", (x, ya, deck_z(ya) + 0.05), (x, yb, deck_z(yb) + 0.32), 0.04, 0.03,
                                 K.M("bois_gris", "x"), up=(1, 0, 0), seed=40 + j, wob=0))
    return parts


def planche():
    """Planche desserrée : bois neuf plus clair, sans clous (ils sont tombés)."""
    return [plank(MID, "Loose", K.M("bois_clair", "x"), seed=99)]


y_mid = plank_y(MID)
K.run_kit("PR_Bridge", {"PR_Bridge": pont, "PR_Bridge_Plank": planche}, ROOT, tex_res=512,
          pivots={"PR_Bridge_Plank": (0.0, y_mid, deck_z(y_mid) - 0.02)},
          meta={"role": "cible de quête « Le pont qui grince » : nœud PR_Bridge_Plank animé par le jeu (soulevé/à plat)",
                "replaces": "PR_Bridge V1 (../build_bridge.py, palette 4×4, 592 triangles)"})
