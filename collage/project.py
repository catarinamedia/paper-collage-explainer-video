"""A project file (YAML) describes the whole video: theme, pages, what each page says and what's on it.
build() turns it into page plans; make() renders the video, the sound, and joins them."""
import os
import subprocess

import numpy as np
import yaml

from . import audio as A
from . import elements as E
from . import music as M
from . import render as R
from . import theme as TH
from . import timing as TM
from . import video as V

TYPES = ('prop', 'sticker', 'paper', 'title', 'note', 'label')


def load(path):
    with open(path) as f:
        p = yaml.safe_load(f)
    p['_dir'] = os.path.dirname(os.path.abspath(path))
    return p


def _path(p, rel):
    return rel if os.path.isabs(rel) else os.path.join(p['_dir'], rel)


def element(theme, spec, p, i):
    """One element from its YAML entry. The key that names it says what it is: title, label, note, prop, paper, sticker."""
    kind = next((k for k in spec if k in TYPES), None)   # the first key says what it is (a note may have a `paper:` option)
    if kind is None:
        raise ValueError(f'element needs one of {TYPES}: {spec}')
    s = dict(spec); val = s.pop(kind)
    if True in s:                       # YAML reads a bare `on:` key as true; `cue:` is the key to use
        s['cue'] = s.pop(True)
    x, y = s.pop('at', (960, 540))
    common = dict(rot=s.pop('rot', 0), on=s.pop('cue', None), seed=s.pop('seed', i))
    if 'depth' in s: common['depth'] = s.pop('depth')
    if 'enter' in s: common['enter'] = s.pop('enter')
    sound = s.pop('sound', None)
    if kind == 'title':
        el = E.title(theme, val, x, y, size=s.pop('size', 72), paper=s.pop('paper', None), **common)
    elif kind == 'label':
        el = E.label(theme, val, x, y, size=s.pop('size', 46), paper=s.pop('paper', None), tape=s.pop('tape', False), **common)
    elif kind == 'note':
        el = E.note(theme, val, x, y, w=s.pop('w', None), size=s.pop('size', 44), paper=s.pop('paper', None), tape=s.pop('tape', True), **common)
    elif kind == 'prop':
        el = E.prop(theme, val, x, y, w=s.pop('w', None), tape=s.pop('tape', None), **common, **s); s = {}
    elif kind == 'paper':
        val = val or {}
        el = E.paper_piece(theme, x, y, val.get('w', 500), val.get('h', 320), val.get('color'), val.get('kind', 'plain'), tape=s.pop('tape', None), **common)
    else:
        el = E.sticker(theme, _path(p, val), x, y, s.pop('w', 300), rot=common['rot'], on=common['on'])
    if s:
        raise ValueError(f'unknown keys {sorted(s)} in {spec}')
    el.sound = sound
    return el


def default_sound(el):
    if el.sound:
        return el.sound
    if el.enter == 'slide':
        return 'whoosh'
    if el.enter == 'pop':
        return 'pop'
    return 'tap'


def build(p, progress=True):
    """Page plans, sound events, voice regions and total length for a project."""
    theme = TH.load(_path(p, p['theme']) if isinstance(p.get('theme'), str) and p['theme'].endswith(('.yaml', '.yml')) else p.get('theme'))
    voice_words = TM.read_words(_path(p, p['words'])) if p.get('words') else None
    captions = p.get('captions', voice_words is None)
    plans, events, regions = [], [], []
    t, wi = 0.0, 0
    for k, pg in enumerate(p['pages']):
        if progress:
            print(f'page {k + 1}/{len(p["pages"])}', flush=True)
        say = pg.get('say', '')
        lead = 0.6 if k == 0 else V.TEAR + 0.15
        if voice_words is not None:
            n = len(say.split())
            words = voice_words[wi:wi + n]; wi += n
            start = t
        else:
            start = t
            words = TM.paced(say, start + lead, p.get('wpm', 165)) if say else []
        els = [element(theme, spec, p, i + 10 * k) for i, spec in enumerate(pg.get('elements', []))]
        times = TM.schedule(els, words, start + (lead - 0.3 if k else 0))
        items = []
        for el, t0 in zip(els, times):
            spr = R.Sprite(el, theme, seed=k * 100 + len(items))
            it = V.Item(spr, t0)
            if el.ink and el.ink_lines and el.enter == 'write':
                it.ink_t = V.write_times(el, t0 + 0.35)
                it.end = max(t0 + V.ENTER, it.ink_t[-1][1])
                events.append((t0 + 0.35, 'scribble', it.ink_t[-1][1] - t0 - 0.35))
            else:
                it.end = t0 + V.ENTER
            events.append((t0, default_sound(el), None))
            items.append(it)
        cap = None
        if captions and say:
            ce = E.caption(theme, say)
            cap = V.Item(R.Sprite(ce, theme, seed=900 + k), start)
            cap.words = [(w['s'], w['e']) for w in words][:len(ce.words)]
        last_word = words[-1]['e'] if words else start + 1.0
        end = max(last_word + pg.get('hold', 1.2), max((it.end for it in items), default=start) + 0.8)
        plans.append(V.PagePlan(R.backdrop(theme, seed=pg.get('seed', k + 1)), items, start, end, cap))
        if k > 0:
            events.append((start + 0.02, 'rip', None))
        if voice_words is not None:
            regions += [(w['s'], w['e']) for w in words]
        t = end
    return plans, events, regions, theme


def make(path, out=None, progress=True):
    """Render a project to MP4 with sound. Returns the output path."""
    p = load(path)
    out = out or _path(p, p.get('output', os.path.splitext(os.path.basename(path))[0] + '.mp4'))
    plans, events, regions, theme = build(p, progress)
    silent = out + '.video.mp4'
    total = V.render(plans, silent, p.get('fps', 30), progress=progress)
    stems = []
    if p.get('voice'):
        v = A.load(_path(p, p['voice']), mono=True)
        stems.append((v, -16 - A.lufs(v)))
    fx = A.effects_track(events, total)
    stems.append((fx, -2.0))
    mus = p.get('music', 'auto')
    if mus and mus != 'none':
        m = M.bed(total, bpm=p.get('bpm', 96), key=p.get('key', 'D')) if mus == 'auto' else A.load(_path(p, mus))
        m = m[:int(total * A.SR)]
        m = np.pad(m, ((0, max(0, int(total * A.SR) - len(m))), (0, 0)))
        fade = int(0.8 * A.SR); m[-fade:] *= np.linspace(1, 0, fade)[:, None]
        if regions:
            m = A.duck(m, regions)
        target = -22 if regions else -17
        stems.append((m, target - A.lufs(m)))
    wav = out + '.mix.wav'
    A.master(stems, wav, total)
    subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-i', silent, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
                    '-c:a', 'aac', '-b:a', '320k', '-shortest', '-movflags', '+faststart', out], check=True)
    os.remove(silent); os.remove(wav)
    return out


def stills(path, outdir, progress=True):
    """Each page fully built, as a PNG, for review before rendering the video."""
    p = load(path)
    plans, _, _, _ = build(p, progress)
    os.makedirs(outdir, exist_ok=True)
    files = []
    for k, pg in enumerate(plans):
        f = os.path.join(outdir, f'page_{k + 1:02d}.png')
        pg.frame(pg.end - 1e-3).convert('RGB').save(f)
        files.append(f)
    return files
