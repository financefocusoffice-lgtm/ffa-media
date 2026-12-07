"""Render one day's creatives from a JSON spec (same content for every platform).

Usage: python3 tools/render.py spec.json OUTDIR
spec = {"name": "itr", "scenes": [ ...5-7 scenes... ]}
Outputs in OUTDIR:
  <name>_1.jpg ... <name>_N.jpg  Instagram carousel (1080x1350)
  <name>.pdf + <name>_cover.jpg  LinkedIn document carousel
  <name>.mp4                     9:16 reel (Instagram Reel, YouTube Short, LinkedIn video) with music, SFX,
                                 kinetic type, count-ups, icons, transitions (~4.6 s per scene)
Scene types (see motion.py docstring): hook, date, stat, list, steps, myth, warn, cta.
Voice: top-level "voice": {"provider": "sarvam", "lang": "en-IN" | "te-IN", "speaker": "shubh"} uses Sarvam
(via the repo's GitHub Actions workflow, needs a clone with push access); omit it for the local British voice.
Voice-over (automatic): give every scene a "vo" line (spoken text, 1-2 short sentences,
natural and conversational; abbreviations in capitals like GST, GSTR, TDS, never spaced letters).
Scene durations stretch to fit the voice. Optional "dur" (seconds) sets a minimum per scene.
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
    vo = None
    if any(s.get("vo") for s in sc):
        import voice
        v = spec.get("voice", {})
        lines = [s.get("vo", "") for s in sc]
        if v.get("provider") == "sarvam":
            repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            arrs = voice.sarvam_batch(lines, name, repo, lang=v.get("lang", "en-IN"), speaker=v.get("speaker", "shubh"), pace=v.get("pace", 1.05))
        else:
            arrs = [voice.say(l) if l.strip() else None for l in lines]
        vo = []
        for i, a in enumerate(arrs):
            if a is not None:
                vo.append((i, a))
                sc[i]["dur"] = max(float(sc[i].get("dur", 3.6)), round(len(a) / 44100 + 0.9, 2))
    print("video seconds:", motion.reel(sc, f"{out}/{name}.mp4", vo=vo))
print("done")
