"""Bandeau rapide des vues de revue : python3 strip.py <dossier-asset> <sortie.png>"""
import os, sys
from PIL import Image
root, out = sys.argv[1], sys.argv[2]
a = os.path.basename(os.path.normpath(root))
ims = [Image.open(f"{root}/review/{a}_{k}.png") for k in ["face", "trois-quarts", "profil", "dos", "jeu"]]
s = Image.new("RGBA", (sum(i.width for i in ims), 640), (60, 80, 70, 255))
x = 0
for i in ims:
    s.alpha_composite(i, (x, 0)); x += i.width
s.convert("RGB").resize((s.width // 2, 320)).save(out)
