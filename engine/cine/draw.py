#!/usr/bin/env python3
"""Free anime pictures + depth maps for a cinematic Reel story, drawn on the CPU (no graphics card, no API, no cost).

python3 engine/cine/draw.py SPEC.json [SPEC2.json ...] [--out /tmp/cine_art] [--redraw name,name]

Draws every picture in the specs' "art" that is not in OUT or in the shared library (engine/cine/art). About 1 to 2 minutes a
picture on 4 CPUs plus the model download (about 7 GB, once per session). Needs huggingface.co and us.aws.cdn.hf.co allowed.
Pictures already on disk are skipped, so after a crash or timeout just run the same command again.
Models: Lykon/dreamshaper-xl-lightning (openrail++), Depth-Anything-V2-Small (Apache 2.0).
"""
import argparse, gc, json, os, subprocess, sys, time

os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")
HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.join(HERE, "art")
MODEL, DEPTH = "Lykon/dreamshaper-xl-lightning", "depth-anything/Depth-Anything-V2-Small-hf"
CAST = {
    "JAY": "young man with short messy dark hair, bare head, blue eyes, wearing a plain blue hoodie",
    "MAYA": "young Black woman with hair in a high bun wearing an orange cardigan over a white shirt",
    "LILY": "young woman with long dark hair wearing a purple sweater",
    "MARCUS": "Black man in his thirties with a short beard wearing a green jacket",
    "ROSE": "kind older woman with grey hair and round glasses wearing a red cardigan",
    "SAM": "middle aged man with glasses and a teal button up shirt",
}
PRE = "anime movie scene, detailed anime illustration, "
POST = ", cinematic anime film still, highly detailed background, dramatic volumetric lighting, rich color, movie studio quality, sharp"
NEG = ("text, letters, writing, signs, watermark, logo, signature, money, cash, extra fingers, deformed hands, blurry, low quality, "
       "nsfw, cleavage, open shirt, hood over head, two heads, photo, photorealistic, blood, weapon")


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


def draw(jobs, out):
    import torch
    from diffusers import DPMSolverMultistepScheduler, StableDiffusionXLPipeline
    p = StableDiffusionXLPipeline.from_pretrained(MODEL, variant="fp16", torch_dtype=torch.bfloat16)
    p.scheduler = DPMSolverMultistepScheduler.from_config(p.scheduler.config)
    p.set_progress_bar_config(disable=True)
    latents = []
    for name, a in jobs:
        t = time.time()
        latents.append((name, p(prompt(a["prompt"]), negative_prompt=NEG + (", " + a["neg"] if a.get("neg") else ""), width=768, height=1344,
                                num_inference_steps=5, guidance_scale=2.0, generator=torch.Generator().manual_seed(int(a.get("seed", 1))),
                                output_type="latent").images.clone()))
        print("drawn", name, "%ds" % (time.time() - t), flush=True)
    # The decoder and the drawing model do not fit in memory together, so let the big one go first.
    vae, ip = p.vae, p.image_processor
    p.unet = p.text_encoder = p.text_encoder_2 = None
    del p
    gc.collect()
    vae = vae.to(torch.float32)
    vae.enable_tiling()
    with torch.no_grad():
        for name, l in latents:
            im = vae.decode(l.float() / vae.config.scaling_factor).sample
            tmp = os.path.join(out, name + ".tmp.png")
            ip.postprocess(im, output_type="pil")[0].save(tmp)
            os.replace(tmp, os.path.join(out, name + ".png"))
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
