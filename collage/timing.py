"""When things happen. The words are the timeline: from a voice recording (transcribed) or, without narration,
from the caption text read at a natural pace."""
import json
import re

_norm = lambda w: re.sub(r"[^\w']", '', w.lower())


def read_words(path):
    """Word timings from a JSON file: {"words": [{"w": "Before", "s": 0.0, "e": 0.3}, ...]} or a plain list."""
    d = json.load(open(path))
    d = d['words'] if isinstance(d, dict) else d
    return [dict(w=x['w'].strip(), s=float(x['s']), e=float(x['e'])) for x in d]


def transcribe(audio, out_json, model='small', language='en'):
    """Word timings for a voice recording, with faster-whisper (pip install faster-whisper)."""
    import subprocess
    import numpy as np
    from faster_whisper import WhisperModel
    raw = subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-i', audio, '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'],
                         capture_output=True, check=True).stdout
    segs, _ = WhisperModel(model, device='cpu', compute_type='int8').transcribe(np.frombuffer(raw, np.float32), word_timestamps=True, language=language)
    words = [dict(w=w.word.strip(), s=round(w.start, 3), e=round(w.end, 3)) for s in segs for w in s.words]
    json.dump({'words': words}, open(out_json, 'w'), indent=0)
    return words


def paced(text, start=0.0, wpm=165):
    """Pretend-read text: each word gets time by its length, with pauses after commas and full stops."""
    words, t = [], start
    base = 60.0 / wpm
    for w in text.split():
        d = base * (0.55 + 0.11 * len(_norm(w)))
        words.append(dict(w=w, s=round(t, 3), e=round(t + d, 3)))
        t += d + (0.42 if w.endswith(('.', '!', '?')) else 0.2 if w.endswith((',', ';', ':', '—')) else 0.02)
    return words


def cue(words, word, after=0.0):
    """Start time of the first word matching `word` (a word or the start of a phrase) at or after `after`."""
    target = [_norm(x) for x in word.split()]
    for i, w in enumerate(words):
        if w['s'] + 1e-6 < after:
            continue
        if all(i + k < len(words) and _norm(words[i + k]['w']).startswith(t) for k, t in enumerate(target)):
            return w['s']
    return None


def schedule(elements, words, start, gap=0.55, lead=0.12):
    """Entrance time for each element: on its cue word if it has one, else after the one before it."""
    times, prev = [], start + 0.3
    for el in elements:
        t = None
        if el.on:
            t = cue(words, el.on, start)
            if t is None:
                raise ValueError(f'cue word "{el.on}" not found in this page\'s words')
            t -= lead
        else:
            t = prev + gap
        t = max(start + 0.15, t)
        times.append(t)
        prev = t
    return times
