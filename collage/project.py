"""A project file (YAML) describes the whole video: theme, pages, what each page says and what's on it.
build() turns it into page plans for one format (landscape, vertical or square); make() renders the video, the
sound, and joins them; check() reports layout problems in every format."""
import os
import subprocess

import numpy as np
import yaml

from . import audio as A
from . import elements as E
from . import formats as F
from . import music as M
from . import render as R
from . import theme as TH
from . import timing as TM
from . import video as V

TYPES = ('prop', 'sticker', 'paper', 'title', 'note', 'label')
TEXT_SIZE = {'title': 72, 'label': 46, 'note': 44}       # default text sizes in px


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
    el.text_px = spec.get('size', TEXT_SIZE[kind]) if kind in TEXT_SIZE else None
    return el


def for_format(spec, fmt):
    """The element's entry for one format: its `vertical:` / `square:` block (if any) laid over the landscape values."""
    s = {k: v for k, v in spec.items() if k not in F.FORMATS}
    s.update(spec.get(fmt, None) or {})
    return s


def scaled(spec, el, x, y, k):
    """The entry with its position moved to (x, y) and its size scaled by k."""
    kind = next(k for k in spec if k in TYPES)
    s = dict(spec); s['at'] = [round(x, 1), round(y, 1)]
    if kind in TEXT_SIZE:
        s['size'] = round(s.get('size', TEXT_SIZE[kind]) * k, 1)
        if kind == 'note' and (s.get('w') or isinstance(s['note'], str)):
            s['w'] = round((s.get('w') or 420) * k, 1)
    elif kind in ('prop', 'sticker'):
        s['w'] = round((s.get('w') or el.w) * k, 1)
    elif kind == 'paper':
        v = dict(s['paper'] or {}); v['w'] = v.get('w', 500) * k; v['h'] = v.get('h', 320) * k; s['paper'] = v
    return s


def page_elements(theme, pg, p, k, fmt, caption_el):
    """A page's elements for a format. Landscape: as written. Vertical and square: by hand where the page has
    `vertical:` / `square:` blocks, otherwise re-laid out automatically inside the safe area."""
    specs = pg.get('elements', [])
    base = [for_format(sp, fmt.name) for sp in specs]
    els = [element(theme, sp, p, i + 10 * k) for i, sp in enumerate(base)]
    by_hand = fmt.name == 'landscape' or any(isinstance(sp, dict) and sp.get(fmt.name) for sp in specs)
    if by_hand or not els:
        return els
    plan = F.layout(els, F.content_box(fmt, caption_el), fmt.max_scale)
    return [element(theme, scaled(sp, el, x, y, s), p, i + 10 * k)
            for i, (sp, el, (x, y, s)) in enumerate(zip(base, els, plan))]


def select(p, pages):
    """Keep only some pages: '3-5', '2', '1,4-6' (1-based). Returns the indices kept."""
    n = len(p['pages'])
    if not pages:
        return list(range(n))
    keep = []
    for part in str(pages).split(','):
        a, _, b = part.strip().partition('-')
        lo, hi = int(a), int(b or a)
        keep += [i for i in range(lo - 1, hi) if 0 <= i < n and i not in keep]
    if not keep:
        raise ValueError(f'no pages in {pages!r} (the project has {n})')
    return keep


def default_sound(el):
    if el.sound:
        return el.sound
    if el.enter == 'slide':
        return 'whoosh'
    if el.enter == 'pop':
        return 'pop'
    return 'tap'


def build(p, progress=True, fmt='landscape', pages=None):
    """Page plans, sound events, voice regions and total length for a project, in one format, optionally only
    some pages (for a short cut from a longer video)."""
    fmt = F.get(fmt) if isinstance(fmt, str) or fmt is None else fmt
    F.use(fmt)
    theme = TH.load(_path(p, p['theme']) if isinstance(p.get('theme'), str) and p['theme'].endswith(('.yaml', '.yml')) else p.get('theme'))
    voice_words = TM.read_words(_path(p, p['words'])) if p.get('words') else None
    captions = p.get('captions', voice_words is None)
    keep = select(p, pages)
    plans, events, regions = [], [], []
    t, wi = 0.0, 0
    p['_voice_offset'] = 0.0
    for k, pg in enumerate(p['pages']):
        say = pg.get('say', '')
        if k not in keep:                                   # skipped page: only move past its words
            wi += len(say.split()) if voice_words is not None else 0
            continue
        first = not plans
        if progress:
            print(f'page {k + 1}/{len(p["pages"])}', flush=True)
        lead = 0.6 if first else V.TEAR + 0.15
        if voice_words is not None:
            n = len(say.split())
            words = voice_words[wi:wi + n]; wi += n
            if first and words and k > 0:                   # a cut that starts mid-video: move the voice to 0
                off = max(0.0, words[0]['s'] - lead)
                p['_voice_offset'] = off
                voice_words = [dict(w, s=w['s'] - off, e=w['e'] - off) for w in voice_words]
                words = voice_words[wi - n:wi]
            start = t
        else:
            start = t
            words = TM.paced(say, start + lead, p.get('wpm', 165)) if say else []
        ce = E.caption(theme, say, fmt.caption_size, fmt.caption_y, fmt.caption_w, F.caption_x(fmt)) if captions and say else None
        els = page_elements(theme, pg, p, k, fmt, ce)
        times = TM.schedule(els, words, start + (lead - 0.3 if not first else 0))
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
        if ce is not None:
            cap = V.Item(R.Sprite(ce, theme, seed=900 + k), start)
            cap.words = [(w['s'], w['e']) for w in words][:len(ce.words)]
        last_word = words[-1]['e'] if words else start + 1.0
        end = max(last_word + pg.get('hold', 1.2), max((it.end for it in items), default=start) + 0.8)
        plan = V.PagePlan(R.backdrop(theme, seed=pg.get('seed', k + 1)), items, start, end, cap)
        plan.number, plan.elements, plan.caption_el = k + 1, els, ce
        plans.append(plan)
        if not first:
            events.append((start + 0.02, 'rip', None))
        if voice_words is not None:
            regions += [(w['s'], w['e']) for w in words]
        t = end
    return plans, events, regions, theme


def out_name(p, path, fmt, pages):
    """demo.mp4 for landscape, demo.vertical.mp4, demo.square.p2-3.mp4 for a cut of pages 2-3, ..."""
    base, ext = os.path.splitext(p.get('output', os.path.splitext(os.path.basename(path))[0] + '.mp4'))
    tag = ('' if fmt == 'landscape' else f'.{fmt}') + (f'.p{pages}'.replace(',', '_') if pages else '')
    return _path(p, base + tag + (ext or '.mp4'))


def make(path, out=None, progress=True, fmt=None, pages=None):
    """Render a project to MP4 with sound, in one format, optionally only some pages. Returns the output path."""
    p = load(path)
    fmt = fmt or p.get('format', 'landscape')
    out = out or out_name(p, path, fmt, pages)
    plans, events, regions, theme = build(p, progress, fmt, pages)
    silent = out + '.video.mp4'
    total = V.render(plans, silent, p.get('fps', 30), progress=progress)
    stems = []
    if p.get('voice'):
        v = A.load(_path(p, p['voice']), mono=True)
        off = int(p.get('_voice_offset', 0) * A.SR)
        v = v[off:off + int(total * A.SR)]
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


def stills(path, outdir, progress=True, fmt=None, pages=None, guides=False):
    """Each page fully built, as a PNG, for review before rendering the video. guides: draw the safe area."""
    p = load(path)
    fmt = F.get(fmt or p.get('format', 'landscape'))
    plans, _, _, _ = build(p, progress, fmt, pages)
    os.makedirs(outdir, exist_ok=True)
    files = []
    for pg in plans:
        f = os.path.join(outdir, f'page_{pg.number:02d}.png')
        im = pg.frame(pg.end - 1e-3).convert('RGB')
        if guides:
            from PIL import ImageDraw
            ImageDraw.Draw(im).rectangle(fmt.safe, outline=(230, 0, 140), width=4)
        im.save(f)
        files.append(f)
    return files


def problems(plan, fmt):
    """What would go wrong on a phone: elements outside the safe area, under the caption, or text too small."""
    out = []
    x0, y0, x1, y1 = fmt.safe
    cap = F.bbox(plan.caption_el) if plan.caption_el is not None else None
    for el in plan.elements:
        name = el.kind if el.kind != 'prop' else 'prop'
        b = F.bbox(el)
        what = f'{name} at ({el.x:.0f}, {el.y:.0f})'
        over = max(x0 - b[0], y0 - b[1], b[2] - x1, b[3] - y1)
        if over > 4:
            out.append(f'{what} goes {over:.0f} px outside the safe area')
        if cap and b[0] < cap[2] and b[2] > cap[0] and b[1] < cap[3] and b[3] > cap[1]:
            out.append(f'{what} overlaps the caption')
        if getattr(el, 'text_px', None) and el.text_px < fmt.min_text:
            out.append(f'{what}: text {el.text_px:.0f} px, below {fmt.min_text} px (hard to read on a phone)')
    return out


def check(path, fmts=None, pages=None):
    """Lay the project out in each format and list problems per page. Returns {format: {page: [problems]}}."""
    p = load(path)
    report = {}
    for name in fmts or list(F.FORMATS):
        fmt = F.get(name)
        plans, _, _, _ = build(p, False, fmt, pages)
        report[name] = {pg.number: problems(pg, fmt) for pg in plans}
    return report
