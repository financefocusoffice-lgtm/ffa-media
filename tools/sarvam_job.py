"""Run inside GitHub Actions: turn voice-jobs/*.json into voice-out/<job>/<i>.wav with Sarvam Bulbul.
Job file: {"lang": "en-IN" | "te-IN", "speaker": "shubh", "pace": 1.05, "lines": ["...", "..."]}
"""
import base64, glob, json, os, sys, urllib.request

KEY = os.environ["SARVAM_API_KEY"]
URL = "https://api.sarvam.ai/text-to-speech"

# Credit guard (free credits must last): Bulbul v3 costs Rs 30 per 10K characters.
JOB_MAX = 700        # characters per job (one reel)  ~ Rs 2.1
MONTH_MAX = 24000    # characters per calendar month  ~ Rs 72
import datetime
LEDGER = "voice-usage.json"   # never delete: {"months": {"YYYY-MM": chars}, "jobs": [names]}
led = json.load(open(LEDGER)) if os.path.exists(LEDGER) else {"months": {}, "jobs": []}
month = datetime.date.today().strftime("%Y-%m")
def save(): json.dump(led, open(LEDGER, "w"), indent=1)

for jf in sorted(glob.glob("voice-jobs/*.json")):
    name = os.path.splitext(os.path.basename(jf))[0]
    out = os.path.join("voice-out", name)
    job = json.load(open(jf))
    if os.path.exists(os.path.join(out, "done.txt")) or name in led["jobs"]:
        continue
    os.makedirs(out, exist_ok=True)
    chars = sum(len(l.strip()) for l in job["lines"])
    used = led["months"].get(month, 0)
    if chars > JOB_MAX or used + chars > MONTH_MAX:
        open(os.path.join(out, "error.txt"), "w").write(f"BUDGET: job {chars} chars (max {JOB_MAX}), month used {used}/{MONTH_MAX}")
        print("BUDGET STOP", name, chars, used); continue
    led["jobs"].append(name)
    led["months"][month] = used + chars; save()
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
