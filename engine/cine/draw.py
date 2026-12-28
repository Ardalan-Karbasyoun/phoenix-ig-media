#!/usr/bin/env python3
"""Free realistic photo-look pictures + depth maps for a cinematic Reel story, drawn on the CPU (no graphics card, no API, no cost).
Ardalan switched from anime to this look on Dec 26, 2026. The anime version is in git history before that day.

python3 engine/cine/draw.py SPEC.json [SPEC2.json ...] [--out /tmp/cine_art] [--redraw name,name]

Draws every picture in the specs' "art" that is not in OUT or in the shared library (engine/cine/art_real). About 1 to 2 minutes a
picture on 4 CPUs plus the model download (about 7 GB, once per session). Needs huggingface.co and us.aws.cdn.hf.co allowed.
Every picture is kept on disk as it is drawn, so after a crash or timeout just run the same command again.
Two people in one picture: instead of "prompt" give {"left": "{MARCUS} ...", "right": "{LILY} ...", "scene": "place and light, both people",
"neg_left": "", "neg_right": "", "split": 0.5,
"back": "#wall color", "window": "#color", "table": "#color"}. Each half is drawn from its own description over a rough sketch, so clothes, hair and glasses don't mix.
Models: Lykon/dreamshaper-xl-lightning (openrail++), Depth-Anything-V2-Small (Apache 2.0).
"""
import argparse, gc, hashlib, json, os, subprocess, sys, time

os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")
HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.join(HERE, "art_real")
MODEL, DEPTH = "Lykon/dreamshaper-xl-lightning", "depth-anything/Depth-Anything-V2-Small-hf"
CAST = {
    "JAY": "young man with short messy dark hair, bare head, blue eyes, wearing a plain blue hoodie",
    "MAYA": "young Black woman with hair in a high bun wearing an orange cardigan over a white shirt",
    "LILY": "young woman with long dark hair wearing a purple sweater",
    "MARCUS": "Black man in his thirties with a short beard wearing a green jacket",
    "ROSE": "kind older Black woman with short grey hair and round glasses wearing a red cardigan",
    "ANDRE": "young Black man in his twenties with short black twists hair, clean shaven, wearing a yellow jacket",
    "SAM": "middle aged man with glasses and a teal button up shirt",
    "BEN": "young man with short curly red hair and freckles wearing a mustard yellow t-shirt",
}
# skin, hair, clothes, hair falls below the shoulders: only for the rough layout sketch of a two-person picture
COLORS = {"JAY": ("#d9a98a", "#2a2220", "#3f66a8", 0), "MAYA": ("#7a4b33", "#1f1715", "#d9772b", 0), "LILY": ("#e3b799", "#3a2822", "#7d4fa0", 1),
          "MARCUS": ("#6b4430", "#1c1614", "#46543a", 0), "ROSE": ("#7a4b33", "#b5b0aa", "#b3262b", 0), "ANDRE": ("#6b4430", "#1c1614", "#d8ab33", 0),
          "SAM": ("#d9a98a", "#5b4a40", "#2f8a8a", 0), "BEN": ("#e3b799", "#a5481f", "#c9982e", 0)}
PRE = "RAW photo, candid documentary photograph, "
POST = ", 50mm lens, natural light, real skin texture, film grain, sharp focus"
NEG = ("text, letters, writing, signs, watermark, logo, signature, money, cash, extra fingers, deformed hands, blurry, low quality, "
       "nsfw, cleavage, open shirt, hood over head, two heads, blood, weapon, "
       "anime, cartoon, illustration, drawing, painting, 3d render, cgi, plastic skin, airbrushed, waxy skin, doll, oversaturated, distorted face")


def find(name, out):
    for p in (os.path.join(out, name + ".png"), os.path.join(LIB, name + ".jpg")):
        if os.path.exists(p):
            return p


def prompt(text):
    for k, v in CAST.items():
        text = text.replace("{%s}" % k, v)
    if "{" in text:
        raise SystemExit("unknown cast name in: " + text)
    return PRE + text + POST


def number_format():
    """Cloud machines differ. Without bfloat16 hardware a picture takes 8 minutes in bfloat16 and 2.5 in float32; with it, about 30 seconds."""
    import torch
    try:
        flags = open("/proc/cpuinfo").read()
    except OSError:
        flags = ""
    return torch.bfloat16 if "avx512_bf16" in flags or "amx_bf16" in flags else torch.float32


def words(jobs):
    """The prompts as numbers. Done alone and freed, so the drawing model has the memory to itself."""
    import torch
    from diffusers import StableDiffusionXLPipeline
    p = StableDiffusionXLPipeline.from_pretrained(MODEL, variant="fp16", torch_dtype=torch.bfloat16, unet=None, vae=None)
    enc = lambda text, neg: p.encode_prompt(prompt(text), device="cpu", do_classifier_free_guidance=True, negative_prompt=(neg + ", " if neg else "") + NEG)
    with torch.no_grad():
        return {name: [enc(a["left"] + ", " + a["scene"], a.get("neg_left")), enc(a["right"] + ", " + a["scene"], a.get("neg_right")),
                       enc("two people side by side, " + a["scene"], "")] if "left" in a else [enc(a["prompt"], a.get("neg"))] for name, a in jobs}


def sketch(a):
    """Two rough colored figures, blurred. Without it the two halves melt into one person in the middle (tried Dec 26)."""
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter
    im = Image.new("RGB", (768, 1344), a.get("back", "#b9a88c"))
    d = ImageDraw.Draw(im)
    if a.get("window"): d.rectangle((250, 60, 520, 620), fill=a["window"])
    for side, x, y in (("left", 215, a.get("top_left", 430)), ("right", 560, a.get("top_right", 520))):
        skin, hair, clothes, long = COLORS[a[side].split("{")[1].split("}")[0]]
        d.ellipse((x - 118, y - 170, x + 118, y + 110), fill=hair)
        if long: d.rounded_rectangle((x - 124, y - 20, x + 124, y + 400), 70, fill=hair)
        d.rounded_rectangle((x - 230, y + 235, x + 230, 1500), 130, fill=clothes)
        d.rectangle((x - 48, y + 80, x + 48, y + 260), fill=skin)
        d.ellipse((x - 90, y - 115, x + 90, y + 150), fill=skin)
    if a.get("table"): d.rectangle((0, 1170, 768, 1344), fill=a["table"])
    # uneven light and soft blotches: a flat sketch gives a flat, plain picture
    rs = np.random.default_rng(int(a.get("seed", 1)))
    o = np.asarray(im.filter(ImageFilter.GaussianBlur(9))).astype("float32")
    for cells, k in ((6, .22), (24, .20), (96, .16)):
        b = Image.fromarray((rs.random((cells * 7 // 4, cells)) * 255).astype("uint8")).resize((768, 1344), Image.BICUBIC)
        o *= 1 + k * (np.asarray(b).astype("float32")[..., None] / 127.5 - 1)
    return Image.fromarray(o.clip(0, 255).astype("uint8"))


def two_people(p, emb, a, kind, start):
    """Starts from the sketch under heavy noise. Each step the left half follows the left description and the right half the right one,
    with a soft seam between them. The first two steps also listen to the scene, so it stays one place."""
    import torch
    (lc, ln, lpc, lpn), (rc, rn, rpc, rpn), (sc, _, spc, _) = [[x.to(kind) for x in e] for e in emb]
    w, h, s = 768, 1344, p.scheduler
    s.set_timesteps(5)
    steps = s.timesteps[1:]
    s.set_begin_index(1)
    x = s.add_noise(start.to(kind), torch.randn(start.shape, generator=torch.Generator().manual_seed(int(a.get("seed", 1))), dtype=kind), steps[:1])
    size = torch.tensor([[h, w, 0, 0, h, w]], dtype=kind)
    m = ((torch.arange(w // 8) / (w // 8) - a.get("split", .5)) / .08 + .5).clamp(0, 1).view(1, 1, 1, -1).to(kind)
    with torch.no_grad():
        for i, t in enumerate(steps):
            xi = s.scale_model_input(x, t)
            see = lambda e, pe: p.unet(xi, t, encoder_hidden_states=e, added_cond_kwargs={"text_embeds": pe, "time_ids": size}).sample
            yes = see(lc, lpc) * (1 - m) + see(rc, rpc) * m
            if i < 2: yes = .7 * yes + .3 * see(sc, spc)
            no = see(ln, lpn) * (1 - m) + see(rn, rpn) * m
            x = s.step(no + 2.0 * (yes - no), t, x).prev_sample
    s.set_begin_index(None)
    return x


def latent(name, a, out):
    """Half-finished picture on disk, so a stopped run goes on where it was. The key changes when the prompt does."""
    key = hashlib.sha1(json.dumps({k: v for k, v in a.items() if k != "look"}, sort_keys=True).encode()).hexdigest()[:10]
    return os.path.join(out, "%s.%s.pt" % (name, key))


def draw(jobs, out):
    import torch
    from diffusers import AutoencoderKL, DPMSolverMultistepScheduler, StableDiffusionXLPipeline
    from diffusers.image_processor import VaeImageProcessor
    todo = [(n, a) for n, a in jobs if not os.path.exists(latent(n, a, out))]
    if todo:
        kind = number_format()
        emb = words(todo)
        starts = {}
        if any("left" in a for _, a in todo):
            vae = AutoencoderKL.from_pretrained(MODEL, subfolder="vae", variant="fp16", torch_dtype=torch.float32)
            with torch.no_grad():
                starts = {n: vae.encode(VaeImageProcessor(vae_scale_factor=8).preprocess(sketch(a))).latent_dist.mode() * vae.config.scaling_factor
                          for n, a in todo if "left" in a}
            del vae
        gc.collect()
        p = StableDiffusionXLPipeline.from_pretrained(MODEL, variant="fp16", torch_dtype=kind, text_encoder=None, text_encoder_2=None, vae=None)
        p.scheduler = DPMSolverMultistepScheduler.from_config(p.scheduler.config)
        p.set_progress_bar_config(disable=True)
        print("drawing %d pictures in %s" % (len(todo), kind), flush=True)
        for name, a in todo:
            t = time.time()
            if "left" in a:
                l = two_people(p, emb[name], a, kind, starts[name])
            else:
                e, ne, pe, npe = [x.to(kind) for x in emb[name][0]]
                l = p(prompt_embeds=e, negative_prompt_embeds=ne, pooled_prompt_embeds=pe, negative_pooled_prompt_embeds=npe, width=768, height=1344,
                      num_inference_steps=5, guidance_scale=2.0, generator=torch.Generator().manual_seed(int(a.get("seed", 1))), output_type="latent").images
            f = latent(name, a, out)
            torch.save(l.float().clone(), f + ".tmp")
            os.replace(f + ".tmp", f)
            print("drawn", name, "%ds" % (time.time() - t), flush=True)
        del p, emb
        gc.collect()
    vae = AutoencoderKL.from_pretrained(MODEL, subfolder="vae", variant="fp16", torch_dtype=torch.float32)
    vae.enable_tiling()
    ip = VaeImageProcessor(vae_scale_factor=8)
    with torch.no_grad():
        for name, a in jobs:
            f = latent(name, a, out)
            im = vae.decode(torch.load(f) / vae.config.scaling_factor).sample
            tmp = os.path.join(out, name + ".tmp.png")
            ip.postprocess(im, output_type="pil")[0].save(tmp)
            os.replace(tmp, os.path.join(out, name + ".png"))
            os.remove(f)
            print("saved", name, flush=True)


def depth(names, out):
    todo = []
    for n in names:
        src, d = find(n, out), os.path.join(out, "d_" + n + ".png")
        if os.path.exists(os.path.join(LIB, "d_" + n + ".png")) and src.startswith(LIB):
            continue
        if not os.path.exists(d) or os.path.getmtime(d) < os.path.getmtime(src):
            todo.append((src, d))
    if not todo:
        return
    import numpy as np
    from PIL import Image
    from transformers import pipeline
    p = pipeline("depth-estimation", model=DEPTH)
    for src, dst in todo:
        d = np.array(p(Image.open(src).convert("RGB"))["depth"]).astype("float32")
        d = (d - d.min()) / (np.ptp(d) + 1e-6)
        Image.fromarray((d * 255).astype("uint8")).save(dst)


def sheet(names, out):
    from PIL import Image, ImageDraw
    s = Image.new("RGB", (6 * 256, -(-len(names) // 6) * 448))
    for i, n in enumerate(names):
        im = Image.open(find(n, out)).convert("RGB").resize((256, 448))
        ImageDraw.Draw(im).text((8, 8), n, fill=(255, 255, 0), stroke_width=2, stroke_fill=(0, 0, 0))
        s.paste(im, (i % 6 * 256, i // 6 * 448))
    s.save(os.path.join(out, "sheet.jpg"), quality=88)
    print("LOOK AT", os.path.join(out, "sheet.jpg"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("specs", nargs="+")
    ap.add_argument("--out", default="/tmp/cine_art")
    ap.add_argument("--redraw", default="")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    art, used = {}, []
    for f in a.specs:
        s = json.load(open(f))
        for n, v in s.get("art", {}).items():
            if art.setdefault(n, v) != v:
                raise SystemExit("picture '%s' is described in two different ways" % n)
        used += [c[0] for l in s["lines"] for c in l.get("shots", [])]
    used = list(dict.fromkeys(used))
    missing = [n for n in used if n not in art and not find(n, a.out)]
    if missing:
        raise SystemExit("no prompt and not in the library: " + ", ".join(missing))
    redraw = [n for n in a.redraw.split(",") if n]
    jobs = [(n, art[n]) for n in used if n in art and (n in redraw or not find(n, a.out))]
    if jobs:
        try:
            import diffusers, torch, transformers  # noqa: F401
        except ImportError:
            # torch comes from PyPI: the pytorch.org CPU download redirects to a host our network settings block. No GPU libraries needed.
            subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--break-system-packages", "torch", "--no-deps"], check=True)
            subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--break-system-packages", "diffusers", "transformers", "accelerate", "numpy", "pillow",
                            "sympy", "networkx", "jinja2", "fsspec", "filelock", "typing-extensions", "setuptools"], check=True)
            os.execv(sys.executable, [sys.executable] + sys.argv)
        draw(jobs, a.out)
    depth(used, a.out)
    sheet(used, a.out)


if __name__ == "__main__":
    main()
