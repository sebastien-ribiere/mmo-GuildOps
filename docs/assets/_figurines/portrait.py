"""Portrait de registre dérivé du modèle : python3 portrait.py <rendu_brut.png> <sortie.webp> <teinte_hex>

Le rendu Cycles (fond transparent, même modèle que le GLB) est posé sur un fond de carnet peint
(dégradé radial chaud + touche de la couleur du personnage), recadré au format du blason (7:8).
Aucune ressource externe ; aucune retouche du personnage lui-même.
"""
import math, random, sys
from PIL import Image, ImageFilter
src, out, tint = sys.argv[1], sys.argv[2], sys.argv[3]
W, H = 448, 512
fig = Image.open(src).convert("RGBA").resize((W, H), Image.LANCZOS)
tr = tuple(int(tint.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
bg = Image.new("RGBA", (W, H))
px = bg.load()
c0, c1 = (244, 230, 200), (196, 164, 116)
for y in range(H):
    for x in range(W):
        d = min(1.0, math.hypot((x - W * 0.5) / (W * 0.62), (y - H * 0.42) / (H * 0.62)))
        base = tuple(round(c0[i] * (1 - d) + c1[i] * d) for i in range(3))
        t = 0.18 * d
        px[x, y] = tuple(round(base[i] * (1 - t) + tr[i] * t) for i in range(3)) + (255,)
# grain de papier léger (déterministe)
random.seed(7)
noise = Image.effect_noise((W // 4, H // 4), 22).resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(2))
bg = Image.composite(bg, Image.blend(bg, Image.merge("RGBA", [noise] * 3 + [Image.new("L", (W, H), 255)]), 0.06), Image.new("L", (W, H), 255))
bg = Image.blend(bg, Image.merge("RGBA", [noise] * 3 + [Image.new("L", (W, H), 255)]), 0.05)
# ombre portée douce sous la figurine (contact avec le fond, pas d'éclairage peint sur le modèle)
sh = Image.new("RGBA", (W, H), (60, 40, 20, 0))
sh.putalpha(fig.split()[3].point(lambda a: a * 0.35).filter(ImageFilter.GaussianBlur(10)))
bg.alpha_composite(sh, (6, 8))
bg.alpha_composite(fig)
bg.convert("RGB").resize((224, 256), Image.LANCZOS).save(out, "WEBP", quality=86, method=6)
print(out)
