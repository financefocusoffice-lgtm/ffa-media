"""Render creatives from a JSON spec.
Usage: python3 tools/render.py spec.json OUTDIR
spec = {"name": "itr", "type": "carousel" | "pdf" | "video",
        "slides": [{"kicker": "...", "title": "...", "big": "...", "body": ["text", "• bullet"], "dark": true, "cta": true}, ...]}
carousel -> OUTDIR/<name>_1.jpg ... (1080x1350, Instagram)
pdf      -> OUTDIR/<name>.pdf + <name>_cover.jpg (LinkedIn document)
video    -> OUTDIR/<name>.mp4 (1080x1920, music + SFX + animations; use for Reels/Shorts/LinkedIn video)
Keep 5-7 slides. Title <= 8 words. Body lines short. Last slide = CTA (dark, cta=true).
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from design import slide
from video import make_video

spec = json.load(open(sys.argv[1])); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
name, kind, sl = spec["name"], spec["type"], spec["slides"]
if kind == "video":
    print(make_video(sl, f"{out}/{name}.mp4"))
else:
    pages = [slide((1080, 1350), i, len(sl), **s) for i, s in enumerate(sl, 1)]
    if kind == "carousel":
        for i, p in enumerate(pages, 1):
            p.save(f"{out}/{name}_{i}.jpg", quality=92)
    else:
        pages[0].save(f"{out}/{name}.pdf", save_all=True, append_images=pages[1:], resolution=150)
        pages[0].save(f"{out}/{name}_cover.jpg", quality=90)
print("done")
