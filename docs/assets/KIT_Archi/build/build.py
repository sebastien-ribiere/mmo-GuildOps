"""Famille KIT_Archi : modules architecturaux (lot C) et démonstrations.

  ~/opt/blender-4.5.17-linux-x64/blender --background --factory-startup --python docs/assets/KIT_Archi/build/build.py
"""
import os
import sys

BUILD = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(BUILD)
sys.path.insert(0, ROOT)
import archi as A  # noqa: E402  (ajoute _kit au chemin)
import kit as K  # noqa: E402

K.run_kit("KIT_Archi", A.ITEMS, ROOT, tex_res=1024)
