import math
import os
import random
import struct
import wave

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "sfx")
os.makedirs(OUT_DIR, exist_ok=True)
SR = 44100


def save_wav(name, samples):
    path = os.path.join(OUT_DIR, name)
    peak = max((abs(s) for s in samples), default=1.0)
    scale = 0.88 / peak if peak > 0.88 else 1.0
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        frames = bytearray()
        for s in samples:
            v = max(-1.0, min(1.0, s * scale))
            frames += struct.pack("<h", int(v * 32767))
        wf.writeframes(frames)


def make_click():
    dur = 0.08
    n = int(SR * dur)
    rng = random.Random(1)
    out = []
    for i in range(n):
        t = i / SR
        env = math.exp(-t * 58.0)
        tone = 0.55 * math.sin(2 * math.pi * 420 * t) + 0.35 * math.sin(2 * math.pi * 920 * t)
        noise = (rng.uniform(-1, 1)) * math.exp(-t * 140.0) * 0.35
        out.append((tone + noise) * env * 0.65)
    save_wav("click.wav", out)


def make_select():
    dur = 0.09
    n = int(SR * dur)
    rng = random.Random(2)
    out = []
    for i in range(n):
        t = i / SR
        env = math.exp(-t * 48.0)
        tone = 0.5 * math.sin(2 * math.pi * 640 * t) + 0.35 * math.sin(2 * math.pi * 1280 * t)
        tap = rng.uniform(-1, 1) * math.exp(-t * 170.0) * 0.3
        out.append((tone + tap) * env * 0.55)
    save_wav("select.wav", out)


def make_move():
    dur = 0.22
    n = int(SR * dur)
    rng = random.Random(3)
    out = []
    lp = 0.0
    for i in range(n):
        t = i / SR
        # Gentle sandstone slide
        slide_env = math.sin(min(1.0, t / 0.14) * math.pi) * math.exp(-t * 8.0) if t < 0.15 else 0.0
        raw = rng.uniform(-1, 1)
        lp = lp * 0.78 + raw * 0.22
        slide = lp * slide_env * 0.35
        # Soft stone settle thud around t = 0.13s
        thud = 0.0
        if t >= 0.12:
            dt = t - 0.12
            thud_env = math.exp(-dt * 42.0)
            thud = (0.65 * math.sin(2 * math.pi * 195 * dt) + 0.30 * math.sin(2 * math.pi * 510 * dt)) * thud_env * 0.75
        out.append(slide + thud)
    save_wav("move.wav", out)


def make_win():
    # Warm historical marimba / bronze chime pentatonic chord
    notes = [(0.00, 392.00), (0.11, 493.88), (0.22, 587.33), (0.34, 783.99)]
    dur = 1.15
    n = int(SR * dur)
    out = [0.0] * n
    for start, freq in notes:
        s_idx = int(start * SR)
        for i in range(s_idx, n):
            dt = (i - s_idx) / SR
            env = (1.0 - math.exp(-dt * 120.0)) * math.exp(-dt * 4.2)
            val = (
                0.65 * math.sin(2 * math.pi * freq * dt)
                + 0.22 * math.sin(2 * math.pi * freq * 2.0 * dt) * math.exp(-dt * 7.0)
                + 0.10 * math.sin(2 * math.pi * freq * 3.0 * dt) * math.exp(-dt * 12.0)
            )
            out[i] += val * env * 0.42
    save_wav("win.wav", out)


def make_draw():
    notes = [(0.00, 440.0), (0.16, 349.23)]
    dur = 0.75
    n = int(SR * dur)
    out = [0.0] * n
    for start, freq in notes:
        s_idx = int(start * SR)
        for i in range(s_idx, n):
            dt = (i - s_idx) / SR
            env = (1.0 - math.exp(-dt * 100.0)) * math.exp(-dt * 5.5)
            val = 0.70 * math.sin(2 * math.pi * freq * dt) + 0.20 * math.sin(2 * math.pi * freq * 2.0 * dt)
            out[i] += val * env * 0.45
    save_wav("draw.wav", out)


if __name__ == "__main__":
    make_click()
    make_select()
    make_move()
    make_win()
    make_draw()
    print("Generated all 5 sound effects in:", OUT_DIR)
