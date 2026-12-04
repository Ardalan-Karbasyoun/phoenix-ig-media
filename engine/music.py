"""Original background music for Phoenix Reels (synthesized, royalty free, no samples).

python3 engine/music.py <in.mp4> <out.mp4> <mood> [seed]
moods: drive (punchy, debt/saving), rise (inspiring, growth), warm (emotional piano, protection), bright (light, general)
Writes a new mp4 with the original video stream copied and the music as AAC audio.
"""
import sys, subprocess, json, os, tempfile
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve

SR = 44100
NOTE = {n: i for i, n in enumerate(["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"])}

def hz(name, octave):
    return 440.0 * 2 ** ((NOTE[name] + 12 * (octave + 1) - 69) / 12)

def chord(root, kind, octave=3):
    iv = {"maj": [0, 4, 7, 12], "min": [0, 3, 7, 12], "maj7": [0, 4, 7, 11], "min7": [0, 3, 7, 10], "sus2": [0, 2, 7, 12]}[kind]
    base = hz(root, octave)
    return [base * 2 ** (i / 12) for i in iv]

def lp(x, fc, order=2):
    return sosfilt(butter(order, fc, "low", fs=SR, output="sos"), x)

def hp(x, fc, order=2):
    return sosfilt(butter(order, fc, "high", fs=SR, output="sos"), x)

def env(n, a, d, s, r, sustain_len):
    a, d, r = int(a * SR), int(d * SR), int(r * SR)
    e = np.zeros(n)
    sl = max(0, int(sustain_len * SR) - a - d)
    seg = np.concatenate([np.linspace(0, 1, max(a, 1)), np.linspace(1, s, max(d, 1)), np.full(sl, s), np.linspace(s, 0, max(r, 1))])
    m = min(n, len(seg)); e[:m] = seg[:m]
    return e

def pad_voice(f, dur, rng):
    n = int((dur + 1.5) * SR); t = np.arange(n) / SR; out = np.zeros(n)
    for det in (-0.12, 0.0, 0.12):
        ff = f * 2 ** (det / 12); ph = rng.uniform(0, 6.28)
        for h in range(1, 9):
            out += np.sin(2 * np.pi * ff * h * t + ph * h) / h
    out = lp(out, 1400) * env(n, 0.6, 0.4, 0.8, 1.2, dur)
    return out / 3

def key_voice(f, dur, bright=1.0):
    n = int((dur + 1.2) * SR); t = np.arange(n) / SR
    out = np.zeros(n)
    for h, amp in [(1, 1.0), (2, 0.45 * bright), (3, 0.18 * bright), (4, 0.08 * bright)]:
        out += amp * np.sin(2 * np.pi * f * h * t) * np.exp(-t * (2.2 + h * 1.4))
    out *= np.minimum(1, t / 0.004)
    return out

def bass_voice(f, dur):
    n = int((dur + 0.2) * SR); t = np.arange(n) / SR
    out = np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t)
    return out * env(n, 0.005, 0.08, 0.7, 0.08, dur)

def kick():
    n = int(0.35 * SR); t = np.arange(n) / SR
    f = 45 + 95 * np.exp(-t * 28)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9)

def clap(rng):
    n = int(0.22 * SR); t = np.arange(n) / SR
    x = hp(lp(rng.standard_normal(n), 5000), 900) * np.exp(-t * 22)
    return x * 0.8

def hat(rng, open_=False):
    n = int((0.18 if open_ else 0.05) * SR); t = np.arange(n) / SR
    return hp(rng.standard_normal(n), 7000) * np.exp(-t * (14 if open_ else 70)) * 0.35

def reverb(x, secs=1.6, rng=None):
    n = int(secs * SR); t = np.arange(n) / SR
    ir = (rng or np.random.default_rng(1)).standard_normal(n) * np.exp(-t * 4.0)
    ir = lp(ir, 5000); ir /= np.sqrt(np.sum(ir ** 2))
    return fftconvolve(x, ir)[: len(x)]

def place(buf, sig, start, gain=1.0):
    i = int(start * SR)
    if i >= len(buf): return
    m = min(len(sig), len(buf) - i); buf[i:i + m] += sig[:m] * gain

MOODS = {
    # bpm, progression (root, kind), key octave, style flags
    "drive":  dict(bpm=112, prog=[("A", "min"), ("F", "maj"), ("C", "maj"), ("G", "maj")], drums="four", arp="16th", pad=0.35, keys=0.5, bass=0.55),
    "rise":   dict(bpm=96,  prog=[("C", "maj"), ("G", "maj"), ("A", "min7"), ("F", "maj7")], drums="half", arp="8th", pad=0.5, keys=0.6, bass=0.5),
    "warm":   dict(bpm=74,  prog=[("F", "maj7"), ("C", "maj"), ("D", "min7"), ("A#", "maj")], drums="soft", arp="piano", pad=0.55, keys=0.75, bass=0.4),
    "bright": dict(bpm=104, prog=[("D", "maj"), ("A", "maj"), ("B", "min"), ("G", "maj")], drums="half", arp="8th", pad=0.4, keys=0.55, bass=0.5),
    # Dec 3, 2026: upbeat moods for story Reels (Ardalan: music sounded bland). Pop/house energy like trending finance Reels.
    "hype":   dict(bpm=122, prog=[("C#", "min"), ("A", "maj"), ("E", "maj"), ("B", "maj")], drums="four", arp="16th", pad=0.3, keys=0.5, bass=0.7),
    "bounce": dict(bpm=104, prog=[("G", "maj"), ("D", "maj"), ("E", "min7"), ("C", "maj7")], drums="four", arp="8th", pad=0.35, keys=0.6, bass=0.65),
    "lift":   dict(bpm=100, prog=[("F", "maj"), ("C", "maj"), ("D", "min7"), ("A#", "maj7")], drums="half", arp="16th", pad=0.45, keys=0.55, bass=0.6),
}

def compose(mood, total, seed=7):
    rng = np.random.default_rng(seed)
    m = MOODS[mood]; beat = 60 / m["bpm"]; bar = 4 * beat
    n = int((total + 2) * SR)
    music, drums, wet = np.zeros(n), np.zeros(n), np.zeros(n)
    bars = int(np.ceil(total / bar)) + 1
    for b in range(bars):
        root, kind = m["prog"][b % len(m["prog"])]
        t0 = b * bar
        ch = chord(root, kind, 3)
        for f in ch[:3]:
            place(wet, pad_voice(f, bar, rng), t0, m["pad"] * 0.22)
        place(music, bass_voice(hz(root, 2), bar * 0.45), t0, m["bass"])
        place(music, bass_voice(hz(root, 2), bar * 0.2), t0 + 2.5 * beat, m["bass"] * 0.8)
        notes = chord(root, kind, 4)
        if m["arp"] == "16th":
            seq = [0, 1, 2, 3, 2, 1, 2, 3] * 2; step = beat / 4
        elif m["arp"] == "8th":
            seq = [0, 2, 1, 3, 2, 1, 3, 2]; step = beat / 2
        else:  # piano: broken chord, quarter notes, plus top melody note
            seq = [0, 1, 2, 3]; step = beat
        for i, s in enumerate(seq):
            vel = 0.75 + 0.25 * rng.random()
            place(wet, key_voice(notes[s % len(notes)], step), t0 + i * step, m["keys"] * 0.32 * vel)
        if m["arp"] == "piano":
            place(wet, key_voice(notes[3] * (1.0 if b % 2 else 2 ** (2 / 12)), beat * 2, 0.6), t0 + 2.5 * beat, m["keys"] * 0.22)
        # drums
        intro = b == 0
        for q in range(4):
            tq = t0 + q * beat
            if m["drums"] == "four":
                place(drums, kick(), tq, 0.9)
                if q in (1, 3) and not intro: place(drums, clap(rng), tq, 0.5)
                place(drums, hat(rng), tq + beat / 2, 0.6)
                if not intro: place(drums, hat(rng), tq + beat / 4, 0.25); place(drums, hat(rng), tq + 3 * beat / 4, 0.25)
            elif m["drums"] == "half":
                if q in (0, 2) or (q == 3 and b % 2): place(drums, kick(), tq + (beat / 2 if q == 3 else 0), 0.85)
                if q in (1, 3) and not intro: place(drums, clap(rng), tq, 0.45)
                place(drums, hat(rng), tq, 0.3); place(drums, hat(rng), tq + beat / 2, 0.45)
            elif m["drums"] == "soft" and b >= 1:
                if q == 0: place(drums, kick(), tq, 0.55)
                if q == 2: place(drums, kick(), tq, 0.4)
                place(drums, hat(rng), tq + beat / 2, 0.22)
    mix = music + wet + 0.35 * reverb(wet, 2.0, rng) + 0.08 * reverb(music, 1.2, rng) + drums * 0.8
    # stereo widening via short delay on the wet bus
    d = int(0.012 * SR)
    L = mix + 0.15 * np.concatenate([np.zeros(d), wet[:-d]])
    R = mix + 0.15 * np.concatenate([wet[d:], np.zeros(d)])
    st = np.stack([L, R], 1)[: int(total * SR)]
    fi, fo = int(0.25 * SR), int(1.6 * SR)
    st[:fi] *= np.linspace(0, 1, fi)[:, None]; st[-fo:] *= np.linspace(1, 0, fo)[:, None]
    st /= np.max(np.abs(st)) + 1e-9
    return (st * 0.89).astype(np.float32)

def write_wav(path, x):
    import wave
    pcm = (np.clip(x, -1, 1) * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())

def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", path], capture_output=True, text=True).stdout
    return float(json.loads(out)["format"]["duration"])

if __name__ == "__main__":
    src, dst, mood = sys.argv[1], sys.argv[2], sys.argv[3]
    seed = int(sys.argv[4]) if len(sys.argv) > 4 else 7
    total = duration(src)
    wav = os.path.join(tempfile.mkdtemp(), "m.wav")
    write_wav(wav, compose(mood, total, seed))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-i", wav, "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
                    "-af", "loudnorm=I=-15:TP=-1.5:LRA=11", "-ar", "44100", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", dst], check=True)
