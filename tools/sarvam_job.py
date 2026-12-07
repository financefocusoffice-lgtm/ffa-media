"""Run inside GitHub Actions: turn voice-jobs/*.json into voice-out/<job>/<i>.wav with Sarvam Bulbul.
Job file: {"lang": "en-IN" | "te-IN", "speaker": "shubh", "pace": 1.05, "lines": ["...", "..."]}
"""
import base64, glob, json, os, sys, urllib.request

KEY = os.environ["SARVAM_API_KEY"]
URL = "https://api.sarvam.ai/text-to-speech"

for jf in sorted(glob.glob("voice-jobs/*.json")):
    name = os.path.splitext(os.path.basename(jf))[0]
    out = os.path.join("voice-out", name)
    job = json.load(open(jf))
    if os.path.exists(os.path.join(out, "done.txt")):
        continue
    os.makedirs(out, exist_ok=True)
    for i, line in enumerate(job["lines"]):
        if not line.strip():
            continue
        body = {"text": line, "target_language_code": job.get("lang", "en-IN"), "speaker": job.get("speaker", "shubh"),
                "model": job.get("model", "bulbul:v3"), "pace": job.get("pace", 1.05), "speech_sample_rate": 24000}
        req = urllib.request.Request(URL, data=json.dumps(body).encode(), headers={"api-subscription-key": KEY, "Content-Type": "application/json"})
        try:
            res = json.load(urllib.request.urlopen(req, timeout=120))
        except urllib.error.HTTPError as e:
            msg = e.read().decode()[:500]
            open(os.path.join(out, "error.txt"), "w").write(f"line {i}: HTTP {e.code} {msg}")
            print("ERROR", e.code, msg); break
        audio = base64.b64decode(res["audios"][0])
        open(os.path.join(out, f"{i}.wav"), "wb").write(audio)
        print(name, i, len(audio))
    else:
        open(os.path.join(out, "done.txt"), "w").write("ok")
