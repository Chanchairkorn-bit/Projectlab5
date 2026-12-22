"""Crop the full-page web captures into readable regions (A inputs, B graphs+Q, C steps+warnings)."""
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent
RAW = ROOT  # full-page captures live next to this script: EE01.jpeg ... X3_invalid.jpeg
OUT = ROOT / "crops"
OUT.mkdir(exist_ok=True)

# name: (A_bottom, results_top, results_bottom, steps_top, warnings_bottom)  -- CSS px == screenshot px
RECTS = {
    "EE01": (729, 719, 1286, 1287, 1737),
    "EE02": (707, 697, 1264, 1265, 1838),
    "EE03": (784, 774, 1414, 1415, 2008),
    "EE04": (729, 719, 1286, 1287, 1792),
    "EE05": (707, 697, 1264, 1265, 1838),
    "EE06": (784, 774, 1414, 1415, 2040),
    "EE07": (729, 719, 1286, 1287, 1737),
    "EE07_cutoff": (729, 719, 1266, 1266, 1657),
    "EE08": (784, 774, 1393, 1393, 1986),
    "EE09": (707, 697, 1340, 1341, 1934),
    "X1_ohmic": (707, 697, 1264, 1265, 1870),
    "X3_invalid": (729, 719, 1258, 1259, 1649),
}

for name, (a_bottom, res_top, res_bottom, steps_top, warn_bottom) in RECTS.items():
    src = RAW / f"{name}.jpeg"
    with Image.open(src) as im:
        w, h = im.size
        boxes = {
            "A": (0, 0, min(990, w), min(a_bottom - 10, h)),
            "B": (16, max(0, res_top), min(966, w), min(res_bottom, h)),
            "C": (16, max(0, steps_top), min(966, w), min(warn_bottom, h)),
        }
        for part, box in boxes.items():
            crop = im.crop(box).convert("RGB")
            crop.save(OUT / f"{name}_{part}.jpg", quality=90, optimize=True)
            print(f"{name}_{part}.jpg {crop.size} <- {src.name} {box}")
