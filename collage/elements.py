"""The things you put on a page. Each builder returns an Element: an SVG body drawn around (0, 0), its size,
and how it enters. Positions are on the 1920 x 1080 canvas (formats.py re-lays pages out for vertical and square);
(x, y) is the element's centre."""
import base64
import io
import random
from dataclasses import dataclass, field
from typing import Optional

from PIL import Image, ImageFilter

from . import paper as P
from . import shapes as S
from . import text as T


@dataclass
class Element:
    kind: str
    body: str                     # SVG of the paper / object part (casts a shadow)
    w: float
    h: float
    x: float = 960
    y: float = 540
    rot: float = 0.0
    depth: int = 3                # shadow size: 0 none, 1 flat paper ... 5 lifted
    ink: str = ''                 # SVG drawn on top without shadow; written on with the pen when enter == 'write'
    ink_lines: list = field(default_factory=list)   # [(x0, y0, x1, y1)] in element coords, in writing order
    on: Optional[str] = None      # cue: the word it enters on
    enter: str = 'slide'          # slide, drop, pop, place, fade, write
    id: str = ''
    sound: Optional[str] = None   # tap, whoosh, pop, rip, scribble, none (default by kind)


def _tape_over(w, h, theme, seed, where='top'):
    r = random.Random(seed)
    if where == 'top':
        return f'<g transform="translate({r.uniform(-w*0.15, w*0.15):.1f} {-h/2:.1f}) rotate({r.uniform(-8, 8):.1f})">{P.tape(min(140, w*0.45), 36, theme.tape, seed)}</g>'
    if where == 'corners':
        return (f'<g transform="translate({-w/2+10:.1f} {-h/2+10:.1f}) rotate(-38)">{P.tape(110, 32, theme.tape, seed)}</g>'
                f'<g transform="translate({w/2-10:.1f} {h/2-10:.1f}) rotate(-38)">{P.tape(110, 32, theme.tape, seed+1)}</g>')
    return ''


def prop(theme, name, x, y, w=None, rot=0, on=None, depth=3, tape=None, enter='slide', seed=0, **kw):
    """A drawn prop from shapes.PROPS (envelope, stamp, ticket, polaroid, star, arrow, phone, card, coin, ...)."""
    fn = S.PROPS[name]
    args = dict(seed=seed, **kw)
    if w:
        args['w'] = w
    body, pw, ph = fn(theme, **args)
    if tape:
        body += _tape_over(pw, ph, theme, seed, tape)
    return Element('prop', body, pw, ph, x, y, rot, depth, on=on, enter=enter)


def paper_piece(theme, x, y, w, h, color=None, kind='plain', rot=0, depth=2, on=None, seed=0, enter='slide', tape=None):
    """A torn paper scrap, for building the middle layer of a page."""
    c = color or theme.paper(seed)
    body = P.sheet(w, h, c, kind, seed)
    if tape:
        body += _tape_over(w, h, theme, seed, tape)
    return Element('paper', body, w, h, x, y, rot, depth, on=on, enter=enter)


def title(theme, text_, x, y, size=72, rot=0, paper=None, on=None, depth=2, seed=0, enter='drop', pad=(44, 26)):
    """A title on its own strip of paper. Flat lettering, no full stop."""
    tw = T.width(text_, theme.font_title, size); ch = T.cap_height(theme.font_title, size)
    w, h = tw + pad[0] * 2, ch + pad[1] * 2
    body = P.sheet(w, h, paper or theme.paper(2), 'plain', seed, amp=3)
    ink = T.svg(0, ch / 2, text_, theme.font_title, size, theme.ink, 'middle')
    return Element('title', body, w, h, x, y, rot, depth, ink=ink, on=on, enter=enter)


def label(theme, text_, x, y, size=46, rot=0, paper=None, on=None, depth=3, seed=0, tape=False, enter='write'):
    """A short handwritten label on a paper strip: written on with the pen."""
    lines = text_ if isinstance(text_, list) else [text_]
    return _hand(theme, lines, x, y, size, rot, paper, on, depth, seed, tape, enter, 'label')


def note(theme, lines, x, y, w=None, size=44, rot=0, paper=None, on=None, depth=4, seed=0, tape=True, enter='write'):
    """A handwritten note: a few lines on lined paper or a sticky note."""
    lines = lines if isinstance(lines, list) else T.wrap(lines, theme.font_hand, size, (w or 420) - 60)
    return _hand(theme, lines, x, y, size, rot, paper or theme.note_papers[seed % len(theme.note_papers)], on, depth, seed, tape, enter, 'note', w)


def _hand(theme, lines, x, y, size, rot, paper, on, depth, seed, tape, enter, kind, w=None):
    f = theme.font_hand; lh = size * 1.12
    tw = max(T.width(s, f, size) for s in lines)
    w = w or tw + 60; h = lh * len(lines) + size * 0.7
    kindp = 'lined' if paper == 'lined' else ('kraft' if paper == 'kraft' else 'plain')
    color = '#FFFFFF' if paper in (None, 'lined') else (P.KRAFT if paper == 'kraft' else paper)
    body = P.sheet(w, h, color, kindp, seed, amp=3.5, margin=(kind == 'note'))
    if tape:
        body += _tape_over(w, h, theme, seed, 'top')
    ink, rects = '', []
    y0 = -h / 2 + size * 0.35
    for i, s in enumerate(lines):
        base = y0 + lh * (i + 0.78)
        ink += T.svg(0, base, s, f, size, theme.ink, 'middle')
        lw = T.width(s, f, size)
        rects.append((-lw / 2 - 4, base - size * 0.85, lw / 2 + 4, base + size * 0.3))
    return Element(kind, body, w, h, x, y, rot, depth, ink=ink, ink_lines=rects, on=on, enter=enter)


def sticker(theme, image_path, x, y, w, rot=0, on=None, depth=3, border=12, enter='place'):
    """Any image with transparency, given a white die-cut edge."""
    im = Image.open(image_path).convert('RGBA')
    im = im.resize((int(w), int(w * im.height / im.width)), Image.LANCZOS)
    pad = border * 2
    cv = Image.new('RGBA', (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0)); cv.alpha_composite(im, (pad, pad))
    a = cv.getchannel('A').filter(ImageFilter.MaxFilter(border * 2 + 1)).filter(ImageFilter.GaussianBlur(1))
    white = Image.new('RGBA', cv.size, (255, 255, 255, 0)); white.putalpha(a)
    out = Image.new('RGBA', cv.size, (0, 0, 0, 0)); out.alpha_composite(white); out.alpha_composite(cv)
    buf = io.BytesIO(); out.save(buf, 'PNG')
    uri = 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode()
    body = f'<image href="{uri}" x="{-out.width/2}" y="{-out.height/2}" width="{out.width}" height="{out.height}"/>'
    return Element('sticker', body, out.width, out.height, x, y, rot, depth, on=on, enter=enter)


def caption(theme, text_, size=40, y=1010, max_w=1500, cx=960):
    """The on-screen line that carries the story when there is no narration. Words appear as they are 'said'."""
    f = theme.font_text
    lines = T.wrap(text_, f, size, max_w)
    lh = size * 1.25
    w = max(T.width(s, f, size) for s in lines) + 70; h = lh * len(lines) + size * 0.55
    body = P.sheet(w, h, '#FFFFFF', 'plain', 7, amp=2.5)
    ink, words = '', []
    for i, s in enumerate(lines):
        base = -h / 2 + size * 0.3 + lh * (i + 0.8)
        x = -T.width(s, f, size) / 2
        for wd in s.split(' '):
            ww = T.width(wd, f, size)
            ink += T.svg(x, base, wd, f, size, theme.ink)
            words.append((wd, (x - 2, base - size * 0.9, x + ww + 2, base + size * 0.3)))
            x += ww + T.width(' ', f, size)
    e = Element('caption', body, w, h, cx, y - h / 2, 0, 2, ink=ink, enter='fade')
    e.ink_lines = [r for _, r in words]
    e.words = [wd for wd, _ in words]
    return e
