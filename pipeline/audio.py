"""Music bed + sfx for Sketchy History Shorts (synthesized, no external assets).

make_bed(path, dur, cut_times, hit_times, opts)
  opts: {"file": "music.mp3"} to use a track instead of the synth loop,
        {"bpm": 120, "level": 0.16, "seed": 1, "mood": "quirky"|"tense"}
"""
import numpy as np, subprocess, wave

SR = 44100


def _env(n, a=0.005, d=0.25):
    t = np.arange(n) / SR
    e = np.minimum(1, t / a) * np.exp(-t / d)
    return e


def pluck(freq, dur, d=0.18):
    n = int(dur * SR); t = np.arange(n) / SR
    x = np.sin(2 * np.pi * freq * t) + 0.35 * np.sin(4 * np.pi * freq * t) + 0.12 * np.sin(6 * np.pi * freq * t)
    return x * _env(n, 0.003, d)


def bass(freq, dur):
    n = int(dur * SR); t = np.arange(n) / SR
    x = np.sin(2 * np.pi * freq * t) + 0.25 * np.sign(np.sin(2 * np.pi * freq * t))
    return x * _env(n, 0.01, 0.22) * 0.8


def kick(dur=0.3):
    n = int(dur * SR); t = np.arange(n) / SR
    f = 50 + 90 * np.exp(-t * 30)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 12)


def hat(dur=0.06, seed=0):
    n = int(dur * SR)
    return np.random.default_rng(seed).standard_normal(n) * np.exp(-np.arange(n) / SR * 70) * 0.25


def note(m):
    return 440 * 2 ** ((m - 69) / 12)


def synth_music(dur, bpm=120, seed=1, mood="quirky"):
    rng = np.random.default_rng(seed)
    beat = 60 / bpm
    out = np.zeros(int((dur + 1) * SR))
    if mood == "tense":
        prog = [[45, 48, 52], [45, 48, 52], [41, 45, 48], [44, 47, 52]]
        scale = [57, 59, 60, 62, 64, 65, 68, 69]
    else:
        prog = [[48, 52, 55], [45, 48, 52], [41, 45, 48], [43, 47, 50]]
        scale = [60, 62, 64, 67, 69, 72, 74, 76]
    nbeats = int(dur / beat) + 2
    mel = [scale[i] for i in rng.integers(0, len(scale), 16)]
    for b in range(nbeats):
        t0 = int(b * beat * SR)
        ch = prog[(b // 4) % 4]
        def add(sig, at):
            e = min(len(out), at + len(sig)); out[at:e] += sig[:e - at]
        add(bass(note(ch[0] - 12), beat * 0.9) * 0.5, t0)
        if b % 2 == 0:
            add(kick() * 0.6, t0)
        add(hat(seed=b) * (0.6 if b % 2 else 0.3), t0 + int(beat * 0.5 * SR))
        for k, m in enumerate(ch):  # off-beat stab
            add(pluck(note(m + 12), beat * 0.4, 0.08) * 0.12, t0 + int(beat * 0.5 * SR))
        m = mel[b % 16]
        if rng.random() < 0.8:
            add(pluck(note(m), beat * 0.6, 0.15) * 0.22, t0)
        if rng.random() < 0.4:
            add(pluck(note(mel[(b + 5) % 16]), beat * 0.4, 0.1) * 0.15, t0 + int(beat * 0.75 * SR))
    return out[:int(dur * SR)]


def whoosh(dur=0.35, seed=0):
    n = int(dur * SR); t = np.arange(n) / SR
    x = np.random.default_rng(seed).standard_normal(n)
    # sweep band via moving average with changing width (cheap)
    env = np.sin(np.pi * t / dur) ** 2
    y = np.convolve(x, np.ones(12) / 12, mode="same") - np.convolve(x, np.ones(60) / 60, mode="same")
    return y * env * 0.9


def boom(dur=0.6):
    n = int(dur * SR); t = np.arange(n) / SR
    f = 40 + 60 * np.exp(-t * 15)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 6)
    nz = np.random.default_rng(9).standard_normal(n) * np.exp(-t * 25) * 0.3
    return (s + nz) * 0.9


def make_bed(path, dur, cut_times, hit_times, opts):
    opts = opts or {}
    n = int(dur * SR)
    if opts.get("file"):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", opts["file"], "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                             capture_output=True, check=True).stdout
        m = np.frombuffer(raw, np.float32).astype(np.float64)
        if len(m) < n:
            m = np.tile(m, n // len(m) + 1)
        m = m[:n] / (np.abs(m).max() + 1e-9)
    else:
        m = synth_music(dur, opts.get("bpm", 120), opts.get("seed", 1), opts.get("mood", "quirky"))
        m = m / (np.abs(m).max() + 1e-9)
    mix = m * opts.get("level", 0.16)
    fade = int(0.25 * SR); mix[-fade:] *= np.linspace(1, 0, fade)
    for i, c in enumerate(cut_times):
        w = whoosh(seed=i) * 0.22; a = max(0, int((c - 0.15) * SR)); e = min(n, a + len(w)); mix[a:e] += w[:e - a]
    for c in hit_times:
        b = boom() * 0.30; a = int(c * SR); e = min(n, a + len(b)); mix[a:e] += b[:e - a]
    mix = np.clip(mix, -1, 1)
    st = np.repeat((mix * 32767).astype(np.int16)[:, None], 2, axis=1)
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(st.tobytes())
