"""Render one day's creatives from a JSON spec (same content for every platform).

Usage: python3 tools/render.py spec.json OUTDIR
spec = {"name": "itr", "scenes": [ ...5-7 scenes... ]}
Outputs in OUTDIR:
  <name>_1.jpg ... <name>_N.jpg  Instagram carousel (1080x1350)
  <name>.pdf + <name>_cover.jpg  LinkedIn document carousel
  <name>.mp4                     9:16 reel (Instagram Reel, YouTube Short, LinkedIn video) with music, SFX,
                                 kinetic type, count-ups, icons, transitions (~4.6 s per scene)
Scene types (see motion.py docstring): hook, date, stat, list, steps, myth, warn, cta.
Rules: start with a "hook" scene, end with a "cta" scene. Keep text short: titles <= 8 words,
items <= 6 words. 5-7 scenes. stat.value is an int (use prefix "₹" / suffix "%").
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import motion

spec = json.load(open(sys.argv[1])); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
name, sc = spec["name"], spec["scenes"]
pages = motion.carousel(sc, name)
for i, p in enumerate(pages, 1):
    p.save(f"{out}/{name}_{i}.jpg", quality=92)
pages[0].save(f"{out}/{name}.pdf", save_all=True, append_images=pages[1:], resolution=150)
pages[0].save(f"{out}/{name}_cover.jpg", quality=90)
if not spec.get("no_video"):
    print("video seconds:", motion.reel(sc, f"{out}/{name}.mp4"))
print("done")
