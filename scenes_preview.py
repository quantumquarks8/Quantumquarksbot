"""Renders every scene into output/scenes_preview.jpg (a contact sheet) to eyeball the set."""
import os

from PIL import Image

import scenes

os.makedirs("output", exist_ok=True)
tile = 360
sheet = Image.new("RGB", (tile * 5, tile * 2))
for i, name in enumerate(scenes.SCENES):
    sheet.paste(scenes.draw(name, tile, tile, seed=7 + i), ((i % 5) * tile, (i // 5) * tile))
sheet.save(os.path.join("output", "scenes_preview.jpg"), quality=90)
print("saved output/scenes_preview.jpg")
