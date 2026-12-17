"""Phoenix story Reel builder.
python3 build.py spec.json out.mp4 [--logo logo.png] [--preview 1.0,5.0,...] [--classic]
Since Dec 10, 2026 (Ardalan approved): the scene animation comes from engine.html, and the captions, speaker tags,
scene-cut light leaks and zoom punches come from Remotion (engine/remotion). --classic = old burned-in subtitles.
If Remotion fails for any reason, the build falls back to the classic look automatically.
Needs: node + npm (Remotion installs itself into engine/remotion/node_modules on first run), kokoro-onnx + soundfile (pip), model files (downloaded to ~/.kokoro on first run), playwright + google-chrome, ffmpeg.
"""
import json, os, sys, shutil, subprocess, base64, tempfile, argparse, urllib.request
import numpy as np, soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL_DIR = os.path.expanduser("~/.kokoro")
MODEL_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
VOICES = {"N": ("am_michael", 1.02), "JAY": ("am_puck", 1.05), "MAYA": ("af_heart", 1.0), "ROSE": ("af_nicole", 0.95),
          "MARCUS": ("am_onyx", 1.0), "LILY": ("af_bella", 1.03), "SAM": ("am_eric", 1.02),
          # Dec 14, 2026: historical money figures
          "ROCKEFELLER": ("am_adam", 0.95), "CARNEGIE": ("bm_george", 0.95), "FRANKLIN": ("bm_lewis", 0.95),
          "FORD": ("am_liam", 0.98), "WALKER": ("af_sarah", 1.0), "HETTY": ("bf_emma", 0.97)}
MIN = {"hook": 2.6, "intro": 2.6, "talk": 2.4, "paycheck": 3.0, "drain": 4.5, "items": 3.5, "shock": 4.0, "save": 4.5, "jars": 4.5,
       "relief": 3.5, "versus": 4.0, "knockout": 4.5, "number": 3.5, "skip": 1.6, "moral": 5.5}
NOSUB = {"hook", "moral", "skip"}
SR, FPS = 24000, 30
GAP, LEAD, TAIL = 0.28, 0.25, 0.45

def kokoro():
    from kokoro_onnx import Kokoro
    os.makedirs(MODEL_DIR, exist_ok=True)
    for f in ("kokoro-v1.0.onnx", "voices-v1.0.bin"):
        p = os.path.join(MODEL_DIR, f)
        if not os.path.exists(p) or os.path.getsize(p) < 1_000_000:
            print("downloading", f); urllib.request.urlretrieve(MODEL_URL + f, p)
    return Kokoro(os.path.join(MODEL_DIR, "kokoro-v1.0.onnx"), os.path.join(MODEL_DIR, "voices-v1.0.bin"))

def music(dur):
    n = int(dur * SR); tt = np.arange(n) / SR
    bpm = 92; beat = 60 / bpm; bar = beat * 4
    chords = [[261.63, 329.63, 392.0], [196.0, 246.94, 293.66], [220.0, 261.63, 329.63], [174.61, 220.0, 261.63]]
    out = np.zeros(n, dtype=np.float32)
    for bi in range(int(dur / bar) + 1):
        ch = chords[bi % 4]; s = int(bi * bar * SR); e = min(n, int((bi + 1) * bar * SR))
        if s >= n: break
        x = tt[s:e] - bi * bar; envp = np.minimum(1, x / 0.4) * np.exp(-x * 0.35)
        for f in ch: out[s:e] += (0.6 * np.sin(2 * np.pi * f * x) + 0.25 * np.sin(4 * np.pi * f * x)) * envp * 0.08
        out[s:e] += np.sin(np.pi * ch[0] * x) * envp * 0.10
    rng = np.random.default_rng(1)
    for bi in range(int(dur / beat) + 1):
        s = int(bi * beat * SR)
        if s >= n: break
        L = min(int(0.25 * SR), n - s); x = np.arange(L) / SR
        if bi % 2 == 0: out[s:s + L] += np.sin(2 * np.pi * (55 + 90 * np.exp(-x * 30)) * x) * np.exp(-x * 14) * 0.35
        hs = s + int(beat / 2 * SR); HL = min(int(0.05 * SR), n - hs)
        if HL > 0: out[hs:hs + HL] += rng.normal(0, 1, HL) * np.exp(-np.arange(HL) / SR * 90) * 0.05
    return out * np.minimum(1, np.minimum(tt / 1.0, (dur - tt) / 1.5))

def music_bed(spec, total, env):
    """Spec "music": {"mood": hype|bounce|lift|drive|rise|bright|warm, "seed": n} uses engine/music.py (original, royalty free).
    Music sits under the voices (ducks while someone talks, comes up between lines). No "music" key = old built-in loop."""
    m = spec.get("music")
    n = int(total * SR)
    if not m: return music(total)[:n] * 0.35
    sys.path.insert(0, os.path.dirname(HERE)); import music as M
    st = M.compose(m.get("mood", "bounce"), total, m.get("seed", 7))
    mono = st.mean(1); src_t = np.arange(len(mono)) / M.SR
    bed = np.interp(np.arange(n) / SR, src_t, mono).astype(np.float32)
    bed /= np.max(np.abs(bed)) + 1e-9
    talk = np.repeat(np.array(env) > 0.08, SR // FPS)[:n].astype(np.float32)
    if len(talk) < n: talk = np.pad(talk, (0, n - len(talk)))
    k = np.ones(int(0.25 * SR)) / int(0.25 * SR); talk = np.clip(np.convolve(talk, k, "same") * 1.5, 0, 1)
    return bed * (0.42 - 0.24 * talk)

def hook_check(spec, tl):
    """FAST HOOK rule (Ardalan, Dec 16, 2026; GROWTH.md rule 0d). Prints what is off; the nightly task fixes it before scheduling."""
    sc, bad = spec["scenes"][0], []
    beats, secs = sc.get("beats") or [], tl["scenes"][0]["end"]
    if sc.get("type") != "hook": bad.append("first scene is not a hook")
    if len(beats) < 3: bad.append("needs 3 beats (topic, lean, flip), has %d" % len(beats))
    if len(beats) != len(sc.get("lines", [])): bad.append("needs one spoken line per beat")
    if any(not b.get("item") for b in beats): bad.append("every beat needs an item, so the topic is shown, not only said")
    ls = tl["scenes"][0]["lines"] + [secs]
    if len(ls) > 2 and max(b - a for a, b in zip(ls, ls[1:])) > 3.4: bad.append("one beat runs over 3.4 s, shorten that line")
    if secs > 8.5: bad.append("hook runs %.1f s, max 8.5" % secs)
    if any(len(b["text"].split()) > 11 for b in beats): bad.append("a beat has more than 11 words on screen")
    if not (spec.get("hook3") or {}).get("duh"): bad.append("no hook3 note (duh test not written down)")
    # NOVELTY + HOOK BANK (GROWTH.md rule 0d, Dec 17, 2026)
    nv = spec.get("novelty") or {}
    miss = [k for k in ("reveal", "contrast", "clock", "proof") if not nv.get(k)]
    if miss: bad.append("novelty note missing: " + ", ".join(miss))
    if not str(spec.get("hook_id", "")).startswith("H"): bad.append("no hook_id from HOOKS.md")
    print("HOOK CHECK: " + ("OK, %.1f s" % secs if not bad else "FIX: " + "; ".join(bad)))

def build_audio(spec, k):
    voice, scenes, segs, t = [], [], [], 0.0
    for si, sc in enumerate(spec["scenes"]):
        s0 = t; cur = s0 + (0.12 if si == 0 else LEAD); local = []
        for ln in sc.get("lines", []):
            v, sp = VOICES.get(ln["spk"], VOICES["N"])
            a, _ = k.create(ln["say"], voice=v, speed=sp, lang="en-us")
            nz = np.where(np.abs(a) > 0.008)[0]
            if len(nz): a = a[max(0, nz[0] - 400): nz[-1] + 1600]
            a = a.astype(np.float32); d = len(a) / SR
            segs.append({"spk": ln["spk"], "show": ln.get("show", ln["say"]), "start": round(cur, 3), "end": round(cur + d, 3), "scene": si})
            local.append(round(cur - s0, 3)); voice.append((cur, a)); cur += d + GAP
        end = max(s0 + sc.get("min", MIN.get(sc["type"], 3.0)), cur - GAP + TAIL)
        scenes.append({"start": round(s0, 3), "end": round(end, 3), "lines": local, "nosub": sc.get("nosub", sc["type"] in NOSUB)})
        t = end
    total = t
    wav = np.zeros(int(total * SR) + SR, dtype=np.float32)
    for st, a in voice: i = int(st * SR); wav[i:i + len(a)] += a
    wav = wav[:int(total * SR)]
    hop = SR // FPS
    env = np.array([np.sqrt(np.mean(wav[i:i + hop] ** 2)) if i < len(wav) else 0 for i in range(0, len(wav), hop)])
    ref = np.percentile(env[env > 0.002], 90) if np.any(env > 0.002) else 1
    env = np.clip(env / (ref + 1e-6), 0, 1)
    mix = wav + music_bed(spec, total, env)
    mix = mix / max(1e-6, np.max(np.abs(mix))) * 0.95
    return mix, {"spec": spec, "scenes": scenes, "segs": segs, "env": [round(float(e), 3) for e in env], "dur": round(total, 3)}

def render(work, out_mp4, dur, preview=None):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=shutil.which("google-chrome") or "/usr/bin/google-chrome", args=["--no-sandbox", "--allow-file-access-from-files"])
        pg = b.new_page(viewport={"width": 1080, "height": 1920})
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto("file://" + os.path.join(work, "engine.html"))
        pg.evaluate("document.fonts.load('700 40px P')"); pg.evaluate("document.fonts.load('40px PM')")
        pg.wait_for_timeout(800)
        if errs: raise SystemExit("page error: " + "; ".join(errs))
        if preview:
            outs = []
            for t in preview:
                pg.evaluate(f"draw({min(t, dur - 0.05)})")
                f = out_mp4.replace(".mp4", f"_t{t:05.1f}.png"); pg.locator("canvas").screenshot(path=f); outs.append(f)
            b.close(); return outs
        b.close()
    # Dec 16, 2026: frames are drawn by 2 Chrome pages at once (one per CPU core), each into its own segment, then joined.
    tmp = os.path.join(work, "silent.mp4")
    n = int(dur * FPS); parts = max(1, min(int(os.environ.get("REEL_JOBS", os.cpu_count() or 1)), 4))
    cuts = [n * i // parts for i in range(parts + 1)]
    import multiprocessing as mp
    ctx = mp.get_context("spawn")
    jobs = [ctx.Process(target=_render_part, args=(work, cuts[i], cuts[i + 1], os.path.join(work, "part%d.mp4" % i))) for i in range(parts)]
    for j in jobs: j.start()
    for j in jobs: j.join()
    if any(j.exitcode for j in jobs): raise SystemExit("frame render failed")
    lst = os.path.join(work, "parts.txt")
    open(lst, "w").write("".join("file '%s'\n" % os.path.join(work, "part%d.mp4" % i) for i in range(parts)))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", tmp], check=True)
    return tmp

def _render_part(work, f0, f1, out):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=shutil.which("google-chrome") or "/usr/bin/google-chrome", args=["--no-sandbox", "--allow-file-access-from-files"])
        pg = b.new_page(viewport={"width": 1080, "height": 1920})
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto("file://" + os.path.join(work, "engine.html"))
        pg.evaluate("document.fonts.load('700 40px P')"); pg.evaluate("document.fonts.load('40px PM')")
        pg.wait_for_timeout(800)
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS), "-c:v", "mjpeg", "-i", "-",
                               "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
        for i in range(f0, f1):
            data = pg.evaluate(f"(draw({i / FPS}), document.getElementById('c').toDataURL('image/jpeg', 0.92))")
            ff.stdin.write(base64.b64decode(data.split(",", 1)[1]))
        ff.stdin.close()
        b.close()
        if ff.wait() != 0 or errs: raise SystemExit("part failed: " + "; ".join(errs))

RM = os.path.join(os.path.dirname(HERE), "remotion")

def rm_cmd(args):
    if not os.path.isdir(os.path.join(RM, "node_modules", "remotion")):
        subprocess.run(["npm", "ci", "--no-audit", "--no-fund"], cwd=RM, check=True)
    chrome = shutil.which("google-chrome") or "/usr/bin/google-chrome"
    conc = str(max(1, min(4, os.cpu_count() or 1)))
    return subprocess.run(["npx", "remotion"] + args + ["--browser-executable=" + chrome, "--gl=swangle", "--concurrency=" + conc],
                          cwd=RM, capture_output=True, text=True)

def steps_of(tl):
    # STEP BADGE (Dec 10, 2026): a line is a step if it (or its scene) has "step": n, or its on-screen text starts with "1." "2." ...
    import re
    flat = [(si, sc, ln) for si, sc in enumerate(tl["spec"]["scenes"]) for ln in sc.get("lines", [])]
    steps = []
    for (si, sc, ln), g in zip(flat, tl["segs"]):
        n = ln.get("step") or sc.get("step")
        if n: steps.append({"n": int(n), "start": g["start"], "sceneEnd": tl["scenes"][si]["end"]}); continue
        txt = ln.get("show", ln["say"])  # "2. Check each name. 3. Tell your family" = step 2, then step 3 partway through the line
        for m in re.finditer(r"(?:^|\s)(\d)[.)]\s", txt):
            at = g["start"] + (g["end"] - g["start"]) * m.start(1) / max(1, len(txt))
            steps.append({"n": int(m.group(1)), "start": round(at, 3), "sceneEnd": tl["scenes"][si]["end"]})
    return steps

def rm_prepare(work, silent, wav, tl):
    pub = os.path.join(RM, "public")
    shutil.copy(silent, os.path.join(pub, "bg.mp4")); shutil.copy(wav, os.path.join(pub, "audio.wav"))
    steps = steps_of(tl)
    json.dump({"dur": tl["dur"], "scenes": tl["scenes"], "segs": tl["segs"], "types": [s["type"] for s in tl["spec"]["scenes"]], "steps": steps},
              open(os.path.join(pub, "timeline.json"), "w"))

def cover_frame(spec, out_png, logo=None):
    """Clean frame for the Reel cover (Dec 14, 2026): the spec's cover character alone on the Reel's own background,
    no captions or labels. engine/thumbnail.py then adds the big words. Uses spec["cover"]["who"] (else the hook's who)."""
    cv = spec.get("cover", {})
    who = cv.get("who") or spec["scenes"][0].get("who") or "JAY"
    if isinstance(who, list): who = who[0]
    sc = {"type": "talk", "who": who, "mood": cv.get("mood", "happy"), "nosub": True, "lines": [], "bg": cv.get("bg")}
    sc = {k: v for k, v in sc.items() if v is not None}
    tl = {"spec": {**spec, "scenes": [sc]}, "scenes": [{"start": 0, "end": 3}], "segs": [], "env": [0] * 200, "dur": 3}
    work = tempfile.mkdtemp(prefix="cover_")
    shutil.copy(os.path.join(HERE, "engine.html"), os.path.join(work, "engine.html"))
    if logo: shutil.copy(logo, os.path.join(work, "logo.png"))
    open(os.path.join(work, "timeline.js"), "w").write("window.TL = " + json.dumps(tl) + ";")
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=shutil.which("google-chrome") or "/usr/bin/google-chrome", args=["--no-sandbox", "--allow-file-access-from-files"])
        pg = b.new_page(viewport={"width": 1080, "height": 1920})
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto("file://" + os.path.join(work, "engine.html"))
        pg.evaluate("document.fonts.load('700 40px P')"); pg.wait_for_timeout(600)
        pg.evaluate("draw(2.0)"); pg.locator("canvas").screenshot(path=out_png)
        b.close()
        if errs: raise SystemExit("page error: " + "; ".join(errs))
    return out_png

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec"); ap.add_argument("out"); ap.add_argument("--logo"); ap.add_argument("--preview"); ap.add_argument("--cine", action="store_true"); ap.add_argument("--classic", action="store_true"); ap.add_argument("--remotion", action="store_true", help="old two-pass build with the Remotion caption layer")  # cinematic look is the default since Dec 9, 2026; flag kept for old commands
    ap.add_argument("--cover", help="also write a clean cover frame PNG here (no video build if --cover-only)"); ap.add_argument("--cover-only", action="store_true")
    a = ap.parse_args()
    spec = json.load(open(a.spec))
    if a.cover:
        print(cover_frame(spec, a.cover, a.logo))
        if a.cover_only: return
    if not a.classic:
        try: return build_remotion(a, spec) if a.remotion else build_onepass(a, spec)
        except Exception as e: print("BUILD FAILED (%s), using classic look:" % ("remotion" if a.remotion else "one pass"), e)
    work = tempfile.mkdtemp(prefix="story_")
    shutil.copy(os.path.join(HERE, "engine.html"), os.path.join(work, "engine.html"))
    if a.logo: shutil.copy(a.logo, os.path.join(work, "logo.png"))
    mix, tl = build_audio(spec, kokoro())
    open(os.path.join(work, "timeline.js"), "w").write("window.TL = " + json.dumps(tl) + ";")
    wav = os.path.join(work, "audio.wav"); sf.write(wav, mix, SR)
    if a.preview:
        ts = [round((x["start"] + x["end"]) / 2 + .6, 2) for x in tl["scenes"]] if a.preview == "auto" else [float(x) for x in a.preview.split(",")]
        if a.preview == "auto": ts = [0.0] + ts
        for f in render(work, a.out, tl["dur"], ts): print(f)
        return
    silent = render(work, a.out, tl["dur"])
    tmp_out = a.out.replace(".mp4", ".tmp.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-shortest", "-movflags", "+faststart", tmp_out], check=True)
    os.replace(tmp_out, a.out)
    print(json.dumps({"out": a.out, "seconds": tl["dur"], "scenes": [[s["start"], s["end"]] for s in tl["scenes"]]}))
    if tl["dur"] > 30.5: print("TOO LONG: %.1f s (max 30 s, Dec 14, 2026). Cut lines and rebuild." % tl["dur"])

def build_onepass(a, spec):
    """ONE PASS (Dec 16, 2026, Ardalan approved): engine.html draws the scenes AND the captions, speaker chip, step badge,
    cut zoom and cut light flash in the same frame (same look as the Remotion layer), so each Reel is rendered once.
    About 2.5 min for a 26 s Reel instead of 5 to 6.5. --remotion gives the old two-pass build."""
    import hashlib
    spec2 = json.loads(json.dumps(spec))
    for sc in spec2["scenes"]: sc["nosub"] = True
    eng = open(os.path.join(HERE, "engine.html"), "rb").read()
    key = hashlib.md5(json.dumps(spec2, sort_keys=True).encode() + eng + b"onepass").hexdigest()[:12]
    work = os.path.join(tempfile.gettempdir(), "op_" + spec2.get("id", "reel") + "_" + key)
    os.makedirs(work, exist_ok=True)
    shutil.copy(os.path.join(HERE, "engine.html"), os.path.join(work, "engine.html"))
    if a.logo: shutil.copy(a.logo, os.path.join(work, "logo.png"))
    wav, tlf = os.path.join(work, "audio.wav"), os.path.join(work, "tl.json")
    if not (os.path.exists(wav) and os.path.exists(tlf)):
        mix, tl = build_audio(spec2, kokoro())
        tl["onepass"] = True; tl["steps"] = steps_of(tl)
        sf.write(wav, mix, SR); json.dump(tl, open(tlf, "w"))
    tl = json.load(open(tlf))
    open(os.path.join(work, "timeline.js"), "w").write("window.TL = " + json.dumps(tl) + ";")
    hook_check(spec, tl)
    if a.preview:
        ts = [round((x["start"] + x["end"]) / 2 + .6, 2) for x in tl["scenes"]] if a.preview == "auto" else [float(x) for x in a.preview.split(",")]
        if a.preview == "auto": ts = [0.0] + ts
        for f in render(work, os.path.abspath(a.out), tl["dur"], ts): print(f)
        return
    silent = render(work, os.path.join(work, "x.mp4"), tl["dur"])
    out = os.path.abspath(a.out); tmp_out = out.replace(".mp4", ".tmp.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-shortest", "-movflags", "+faststart", tmp_out], check=True)
    os.replace(tmp_out, out)
    print(json.dumps({"out": out, "seconds": tl["dur"]}))
    if tl["dur"] > 30.5: print("TOO LONG: %.1f s (max 30 s, Dec 14, 2026). Cut lines and rebuild." % tl["dur"])

def build_remotion(a, spec):
    """Engine renders the scenes with no subtitles; Remotion adds word-by-word captions, speaker tags, light leaks and cut zooms.
    The silent engine render is cached per spec so --preview and the final build only render it once."""
    import hashlib
    spec2 = json.loads(json.dumps(spec))
    for sc in spec2["scenes"]: sc["nosub"] = True
    eng = open(os.path.join(HERE, "engine.html"), "rb").read()  # engine edits must bust the cache too
    key = hashlib.md5(json.dumps(spec2, sort_keys=True).encode() + eng).hexdigest()[:12]
    work = os.path.join(tempfile.gettempdir(), "rm_" + spec2.get("id", "reel") + "_" + key)
    silent, wav, tlf = (os.path.join(work, f) for f in ("silent.mp4", "audio.wav", "tl.json"))
    if not all(os.path.exists(f) for f in (silent, wav, tlf)):
        os.makedirs(work, exist_ok=True)
        shutil.copy(os.path.join(HERE, "engine.html"), os.path.join(work, "engine.html"))
        if a.logo: shutil.copy(a.logo, os.path.join(work, "logo.png"))
        mix, tl = build_audio(spec2, kokoro())
        open(os.path.join(work, "timeline.js"), "w").write("window.TL = " + json.dumps(tl) + ";")
        sf.write(wav, mix, SR)
        render(work, os.path.join(work, "x.mp4"), tl["dur"])
        json.dump(tl, open(tlf, "w"))
    tl = json.load(open(tlf))
    hook_check(spec, tl)
    rm_prepare(work, silent, wav, tl)
    if a.preview:
        ts = [round((x["start"] + x["end"]) / 2 + .6, 2) for x in tl["scenes"]] if a.preview == "auto" else [float(x) for x in a.preview.split(",")]
        if a.preview == "auto": ts = [0.0] + ts
        for t in ts:
            f = os.path.abspath(a.out.replace(".mp4", f"_t{t:05.1f}.png"))
            r = rm_cmd(["still", "src/index.ts", "Reel", f, "--frame=" + str(int(min(t, tl["dur"] - 0.1) * 30))])
            if r.returncode: raise RuntimeError(r.stderr[-800:])
            print(f)
        return
    out = os.path.abspath(a.out)
    r = rm_cmd(["render", "src/index.ts", "Reel", out, "--codec=h264", "--crf=23", "--x264-preset=veryfast"])
    if r.returncode or not os.path.exists(out): raise RuntimeError((r.stderr or r.stdout)[-800:])
    tmp = out.replace(".mp4", ".fs.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", out, "-c", "copy", "-movflags", "+faststart", tmp], check=True)
    os.replace(tmp, out)
    print(json.dumps({"out": out, "seconds": tl["dur"]}))
    if tl["dur"] > 30.5: print("TOO LONG: %.1f s (max 30 s, Dec 14, 2026). Cut lines and rebuild." % tl["dur"])


if __name__ == "__main__":
    main()
