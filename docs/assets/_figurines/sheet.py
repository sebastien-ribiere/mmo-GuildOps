"""Planche de contrôle d'une figurine : python3 sheet.py <dossier-asset> <portrait.webp> <sortie.png>

Rangée 1 : face, trois-quarts, profil, dos (rendus de revue Blender, éclairage de revue).
Rangée 2 : caméra du jeu (orthographique, 35,26°), puis le personnage aux tailles réelles à l'écran
(≈ 40 et 60 px de haut, mesurés sur les captures 1366×768 et 1920×1080) agrandies ×3 sans lissage
pour juger la lecture, à côté de l'aventurier V1 aux mêmes tailles ; portrait du registre ; mesures.
"""
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

root, portrait, out = sys.argv[1:4]
a = os.path.basename(os.path.normpath(root))
here = os.path.dirname(os.path.abspath(__file__))
m = json.load(open(os.path.join(root, "asset-manifest.json")))["technical"]
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
f_t, f_s = ImageFont.truetype(BOLD, 30), ImageFont.truetype(FONT, 19)
BG, INK = (58, 78, 70), (244, 236, 220)
W = 4 * 480 + 5 * 20
sheet = Image.new("RGBA", (W, 1120), BG + (255,))
d = ImageDraw.Draw(sheet)
d.text((20, 16), f"{a} — planche de contrôle (DA V2 : livre illustré + figurines peintes)", font=f_t, fill=INK)
for i, k in enumerate(["face", "trois-quarts", "profil", "dos"]):
    im = Image.open(f"{root}/review/{a}_{k}.png").convert("RGBA").resize((480, 480), Image.LANCZOS)
    x = 20 + i * 500
    sheet.alpha_composite(im, (x, 70))
    d.text((x + 6, 556), k, font=f_s, fill=INK)


def crop_alpha(im):
    return im.crop(im.split()[3].getbbox())


game = Image.open(f"{root}/review/{a}_jeu.png").convert("RGBA")
sheet.alpha_composite(game.resize((480, 480), Image.LANCZOS), (20, 600))
d.text((26, 1086), "caméra du jeu (ortho, 35,26°)", font=f_s, fill=INK)
# tailles réelles : hauteur du modèle en px = hauteur (u) x px par unité (capture : ≈ 33 px/u en 1366, 50 en 1920)
old = Image.open(os.path.join(here, "review", "adventurer_jeu.png")).convert("RGBA") if os.path.exists(os.path.join(here, "review", "adventurer_jeu.png")) else None
x = 540
for label, ppu in (("1366×768", 33), ("1920×1080", 50)):
    tile = Image.new("RGBA", (440, 230), (99, 134, 90, 255))
    dd = ImageDraw.Draw(tile)
    px = 4
    for src, h in ((old, 1.22), (game, m["height"])):
        if src is None:
            continue
        c = crop_alpha(src)
        th = max(8, round(h * ppu * 0.86))   # projection à 35° : la hauteur apparente ≈ 0,86 h (mesuré en jeu)
        tw = max(4, round(c.width * th / c.height))
        small = c.resize((tw, th), Image.LANCZOS).resize((tw * 3, th * 3), Image.NEAREST)
        tile.alpha_composite(small, (px, 225 - small.height))
        px += small.width + 30
    sheet.alpha_composite(tile, (x, 640))
    d.text((x + 6, 878), f"taille jeu {label}, ×3 : V1 | V2", font=f_s, fill=INK)
    x += 460
p = Image.open(portrait).convert("RGBA").resize((336, 384), Image.LANCZOS)
sheet.alpha_composite(p, (W - 356, 600))
d.text((W - 350, 990), "portrait registre (224×256)", font=f_s, fill=INK)
lines = [
    f"triangles : {m['triangles']}   (V1 aventurier : 2 982 ; cible docs/22 : 5 000–12 000)",
    f"GLB : {m['bytes'] / 1024:.0f} Kio   (V1 : 202 Kio ; repère docs/16 : 300 Kio)   matériaux : {m['materials']}   appels : {m['draw_calls']}",
    f"texture : {m['textures'][0]['px'][0]} px, JPEG embarqué   hauteur : {m['height']} u   origine au sol, face +Z glTF",
]
for i, t in enumerate(lines):
    d.text((540, 920 + i * 32), t, font=f_s, fill=INK)
sheet.convert("RGB").save(out, optimize=True)
print(out)
