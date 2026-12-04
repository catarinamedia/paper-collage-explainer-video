"""A simple original music bed made in code, so a video always has something under it: soft pad, plucked
arpeggio, light kick and hat. For real projects, bring your own track (and fit it with music-edit-tools)."""
import numpy as np
from scipy.signal import butter, lfilter

SR = 48000
NOTES = {'C': 0, 'C#': 1, 'D': 2, 'D#': 3, 'E': 4, 'F': 5, 'F#': 6, 'G': 7, 'G#': 8, 'A': 9, 'A#': 10, 'B': 11}
PROGRESSION = [(0, 'maj'), (9, 'min'), (5, 'maj'), (7, 'maj')]           # I - vi - IV - V


def _hz(semi):
    return 440.0 * 2 ** ((semi - 9) / 12)          # semitones from C4


def _lp(x, hz):
    b, a = butter(2, hz / (SR / 2))
    return lfilter(b, a, x)


def bed(length, bpm=96, key='D', seed=0, volume=0.5):
    """Stereo music bed of `length` seconds that ends on its home chord and rings out."""
    rng = np.random.default_rng(seed)
    beat = 60 / bpm; bar = 4 * beat
    bars = max(2, int(np.ceil((length - 2.0) / bar)))
    n = int((bars * bar + 3.0) * SR)
    t = np.arange(n) / SR
    L = np.zeros(n); Rt = np.zeros(n)
    root = NOTES[key]
    for b_ in range(bars + 1):
        last = b_ == bars
        deg, q = PROGRESSION[0] if last else PROGRESSION[b_ % 4]
        chord = [0, 4, 7] if q == 'maj' else [0, 3, 7]
        i0 = int(b_ * bar * SR); dur = 3.0 if last else bar
        i1 = min(n, i0 + int(dur * SR) + int(0.3 * SR)); tt = t[i0:i1] - t[i0]
        env = np.minimum(1, tt / 0.35) * (np.exp(-tt / 1.4) if last else np.minimum(1, (dur + 0.3 - tt) / 0.4))
        for k, c in enumerate(chord):
            f = _hz(root + deg + c - 12)
            for det, side in ((0.997, 0), (1.003, 1)):
                saw = 2 * ((tt * f * det) % 1) - 1
                (L if side == 0 else Rt)[i0:i1] += 0.05 * saw * env
        if not last:                                   # plucked arpeggio, eighth notes
            arp = [0, 7, 12, 16 if q == 'maj' else 15, 12, 7, 4 if q == 'maj' else 3, 7]
            for s_ in range(8):
                j0 = i0 + int(s_ * beat / 2 * SR); m = int(0.5 * SR); j1 = min(n, j0 + m)
                tp = np.arange(j1 - j0) / SR
                f = _hz(root + deg + arp[s_])
                x = (np.sin(2 * np.pi * f * tp) + 0.3 * np.sin(4 * np.pi * f * tp)) * np.exp(-tp / 0.18) * 0.09
                pan = 0.35 + 0.3 * (s_ % 2)
                L[j0:j1] += x * (1 - pan); Rt[j0:j1] += x * pan
            for s_ in range(4):                       # kick on every beat, hat on the off-beats
                j0 = i0 + int(s_ * beat * SR); m = int(0.25 * SR); j1 = min(n, j0 + m); tk = np.arange(j1 - j0) / SR
                kick = np.sin(2 * np.pi * (55 + 90 * np.exp(-tk / 0.03)) * tk) * np.exp(-tk / 0.12) * 0.16
                L[j0:j1] += kick; Rt[j0:j1] += kick
                h0 = j0 + int(beat / 2 * SR); h1 = min(n, h0 + int(0.06 * SR))
                if h0 < n:
                    hat = rng.normal(0, 1, h1 - h0) * np.exp(-np.arange(h1 - h0) / SR / 0.015) * 0.025
                    L[h0:h1] += hat; Rt[h0:h1] += hat
    L, Rt = _lp(L, 6000), _lp(Rt, 6000)
    x = np.stack([L, Rt], 1)
    x = x / (np.abs(x).max() + 1e-9) * volume
    return x.astype(np.float32)
