"""KIT_Sol — cases de sol peintes (DA V2) : herbe ×2, chemin pavé ×2, eau de la mare.

  ~/opt/blender-4.5.17-linux-x64/blender --background --factory-startup --python docs/assets/KIT_Sol/build/build.py

Une case = 0,94 × 0,94 u (l'écart de 0,06 entre cases matérialise la grille de déplacement, comme
avant). Épaisseur 0,2 : le jeu abaisse la case de 0,2 pour que son dessus soit au niveau du sol (y = 0)
(le kit ancre tout au-dessus de z = 0). Le jeu les dessine instanciées (un appel par variante).
"""
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "..", "_kit"))
import kit as K  # noqa: E402

S, H = 0.94, 0.2
# Sol : tons proches de l'ancien damier (#63865a / #577b50, chemin #b99c66) pour garder le contraste
# avec les personnages ; éclaircissement zénithal quasi nul (les cases sont plates et vues de dessus).
_SOLDEF = {
    "herbe_a": lambda: K.kpaint("sol_herbe_a", "#5F8455", "#3E5E3A", "#7FA068", strokes=0.3, zen=0.04, ao=0.4),
    "herbe_b": lambda: K.kpaint("sol_herbe_b", "#557A4E", "#385634", "#769660", strokes=0.3, zen=0.04, ao=0.4),
    "touffe": lambda: K.kpaint("sol_touffe", "#6E9258", "#466A3C", "#90B070", strokes=0.25, zen=0.06),
    "touffe2": lambda: K.kpaint("sol_touffe2", "#4A6E44", "#2E4A2C", "#668A58", strokes=0.25, zen=0.06),
    "terre": lambda: K.kpaint("sol_terre", "#A88A5A", "#6E5638", "#C8AA78", strokes=0.3, zen=0.04, ao=0.5),
    "pave": lambda: K.kpaint("sol_pave", "#B9A98E", "#7D7064", "#D6C8AC", strokes=0.22, zen=0.08, ao=0.6),
    "pave2": lambda: K.kpaint("sol_pave2", "#A39582", "#6A6058", "#C2B49E", strokes=0.22, zen=0.08, ao=0.6),
    "eau": lambda: K.kpaint("sol_eau", "#3F7F9A", "#28566C", "#6EA8BE", strokes=0.2, zen=0.05, edge=0.0),
}


class _Sol(dict):
    """Matériaux créés à la demande, après la remise à zéro de la scène par run_kit."""
    def __missing__(self, k):
        self[k] = _SOLDEF[k]()
        return self[k]


SOL = _Sol()


def dalle(name, mat, top=H, bevel=0.03):
    return K.box(name, (0, 0, top / 2), (S, S, top), mat, bevel=bevel, segs=1)


def herbe(seed):
    def build():
        parts = [dalle(f"H{seed}", SOL["herbe_a" if seed == 1 else "herbe_b"])]
        # touches de pinceau : quelques plaques d'herbe plus claire / plus sombre à peine en relief
        for i in range(3):
            a = seed * 1.7 + i * 2.4
            r = 0.12 + 0.22 * ((i * 37 + seed * 11) % 10) / 10
            x, y = math.cos(a) * r, math.sin(a) * r
            parts.append(K.ellipsoid(f"T{seed}{i}", (x, y, H), (0.13 + 0.04 * (i % 2), 0.1, 0.012),
                                     SOL["touffe" if (i + seed) % 2 else "touffe2"], segs=6, rings=2, rot=(0, 0, a)))
        return parts
    return build


def chemin(seed):
    def build():
        parts = [dalle(f"C{seed}", SOL["terre"], top=H + 0.005)]
        # pavés plats irréguliers en relief (taille de pierre), joints de sable
        k = 0
        for gy in range(3):
            for gx in range(3):
                if (gx + gy * 3 + seed) % 4 == 3:
                    continue   # trous : sable visible, aspect de chemin de terre battue
                x = -0.3 + gx * 0.3 + (0.08 if gy % 2 else 0) + 0.04 * math.sin(seed + k)
                y = -0.3 + gy * 0.3 + 0.03 * math.cos(seed * 2 + k)
                if abs(x) > 0.34:
                    x = math.copysign(0.32, x)
                parts.append(K.rock(f"P{seed}{k}", (x, y, H + 0.01), (0.12, 0.11, 0.022),
                                    SOL["pave" if (k + seed) % 3 else "pave2"], seed=seed * 9 + k, segs=7, rings=4,
                                    rough=0.18, cuts=2))
                k += 1
        return parts
    return build


def eau():
    o = K.box("E", (0, 0, 0.06), (1.0, 1.0, 0.12), SOL["eau"], segs=1)
    return [o]


K.run_kit("KIT_Sol", {"herbe_a": herbe(1), "herbe_b": herbe(2), "chemin_a": chemin(1), "chemin_b": chemin(2), "eau": eau},
          ROOT, tex_res=512, occl_dist=0.05,
          meta={"role": "cases de sol peintes (instanciées par le jeu, un appel par variante)"})
