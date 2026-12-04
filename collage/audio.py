"""Sound: paper sound effects made in code (one per element), music that dips under the voice, and a master
at -14 LUFS, true peak -1.5 dB."""
import json
import os
import subprocess
import tempfile

import numpy as np
import soundfile as sf
from scipy.signal import butter, lfilter

SR = 48000


def _bp(x, lo, hi, order=2):
    b, a = butter(order, [lo / (SR / 2), min(hi / (SR / 2), 0.99)], btype='band')
    return lfilter(b, a, x)


def _env(n, attack, decay):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(attack, 1e-4)) * np.exp(-t / decay)


def sfx(kind, rng, dur=None):
    """One paper sound. kind: tap (paper landing), whoosh (sliding in), pop, rip (a tear), scribble (a pen, dur seconds)."""
    if kind == 'tap':
        n = int(0.16 * SR); x = _bp(rng.normal(0, 1, n), 300, 4000) * _env(n, 0.002, 0.03)
        x += 0.6 * np.sin(2 * np.pi * 110 * np.arange(n) / SR) * _env(n, 0.001, 0.025)
        return 0.5 * x
    if kind == 'whoosh':
        n = int(0.42 * SR); t = np.linspace(0, 1, n)
        x = _bp(rng.normal(0, 1, n), 500, 3500) * np.sin(np.pi * t) ** 2
        return 0.35 * x
    if kind == 'pop':
        n = int(0.12 * SR); t = np.arange(n) / SR
        return 0.5 * np.sin(2 * np.pi * (520 - 2200 * t) * t) * _env(n, 0.001, 0.03)
    if kind == 'rip':
        n = int(0.7 * SR); x = rng.normal(0, 1, n) * (rng.random(n) < 0.35)
        x = _bp(x, 900, 7000) * np.concatenate([np.linspace(0.3, 1, n // 3), np.linspace(1, 0, n - n // 3)])
        return 0.9 * x
    if kind == 'scribble':
        n = int((dur or 0.8) * SR); x = np.zeros(n)
        pos = 0
        while pos < n - 2000:
            g = int(rng.uniform(0.04, 0.11) * SR); g = min(g, n - pos)
            x[pos:pos + g] += _bp(rng.normal(0, 1, g), 1800, 6500) * np.sin(np.linspace(0, np.pi, g))
            pos += g + int(rng.uniform(0.01, 0.05) * SR)
        return 0.16 * x
    return np.zeros(1)


def effects_track(events, length, seed=3, gain=1.0):
    """events: [(time, kind, duration_or_None)]. Element sounds stay quiet; tears are louder."""
    rng = np.random.default_rng(seed)
    out = np.zeros(int(length * SR) + SR)
    for t, kind, dur in events:
        if kind in (None, 'none'):
            continue
        x = sfx(kind, rng, dur) * (1.0 if kind == 'rip' else 0.55) * gain
        i = int(t * SR); j = min(len(out), i + len(x))
        out[i:j] += x[:j - i]
    return out[:int(length * SR)]


def load(path, mono=False):
    tmp = tempfile.mktemp(suffix='.wav')
    subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-i', path, '-ac', '1' if mono else '2', '-ar', str(SR), '-c:a', 'pcm_f32le', tmp], check=True)
    x = sf.read(tmp, dtype='float32')[0]; os.remove(tmp)
    return x


def duck(music, regions, duck_db=-10.0, merge_gap=1.5, down=70.0, up=18.0):
    """Music level that rides the voice: down under speech, back up only in pauses longer than merge_gap seconds."""
    n = len(music); fr = 100
    tgt = np.zeros(int(n / SR * fr) + 2)
    merged = []
    for s, e in sorted(regions):
        if merged and s - merged[-1][1] < merge_gap:
            merged[-1][1] = max(merged[-1][1], e)
        else:
            merged.append([s, e])
    for s, e in merged:
        tgt[max(0, int((s - 0.02) * fr)):int((e + 0.15) * fr)] = duck_db
    g = tgt.copy()
    for i in range(1, len(g)):
        g[i] = min(g[i], g[i - 1] + up / fr) if tgt[i] > g[i - 1] else tgt[i]
    for i in range(len(g) - 2, -1, -1):
        g[i] = min(g[i], g[i + 1] + down / fr)
    gain = 10 ** (np.interp(np.arange(n) / SR * fr, np.arange(len(g)), g) / 20)
    return music * (gain[:, None] if music.ndim > 1 else gain)


def lufs(x):
    tmp = tempfile.mktemp(suffix='.wav'); sf.write(tmp, x, SR, subtype='FLOAT')
    err = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', tmp, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    os.remove(tmp)
    return float([l for l in err.split('\n') if l.strip().startswith('I:')][-1].split()[1])


def master(stems, out, length, target=-14.0, tp=-1.5):
    """stems: list of (stereo array, gain_db). Sums, limits and brings the mix to target LUFS (two-pass loudnorm)."""
    n = int(length * SR)
    mix = np.zeros((n, 2), np.float32)
    for x, gdb in stems:
        x = x if x.ndim > 1 else np.stack([x, x], 1)
        m = min(n, len(x)); mix[:m] += x[:m] * 10 ** (gdb / 20)
    pre = tempfile.mktemp(suffix='.wav'); sf.write(pre, mix, SR, subtype='FLOAT')
    err = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', pre, '-af', f'alimiter=limit=0.95:level=false,loudnorm=I={target}:TP={tp}:LRA=11:print_format=json',
                          '-f', 'null', '-'], capture_output=True, text=True).stderr
    j = json.loads(err[err.rfind('{'):err.rfind('}') + 1])
    subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-i', pre, '-af',
                    f"alimiter=limit=0.95:level=false,loudnorm=I={target}:TP={tp}:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}"
                    f":measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true",
                    '-ar', str(SR), '-c:a', 'pcm_s24le', out], check=True)
    os.remove(pre)
    return out
