"""One project, three shapes: landscape (YouTube), vertical (Shorts, Reels, TikTok) and square (feeds, Mastodon).

Pages are written once, on the 1920 x 1080 canvas. For vertical and square, each page is laid out again inside that
format's safe area: the part of the screen that no platform button, caption or profile line covers. A page can also
be laid out by hand for a format (a `vertical:` or `square:` block on its elements), and `check` reports anything
outside the safe area, under the captions or too small to read on a phone."""
import math
from dataclasses import dataclass

from . import render as R
from . import video as V


@dataclass(frozen=True)
class Format:
    name: str
    w: int
    h: int
    safe: tuple            # (x0, y0, x1, y1): where text and key elements must stay
    caption_y: int         # where the caption's bottom edge sits
    caption_size: int      # caption text size in px
    caption_w: int         # caption line length in px
    min_text: int          # smallest text that still reads, in px on this canvas
    max_scale: float = 1.3 # how much a page may grow when re-laid out


FORMATS = {
    # Landscape: a margin for TV overscan and the player's controls.
    'landscape': Format('landscape', 1920, 1080, (70, 50, 1850, 1030), 1010, 40, 1500, 26),
    # Vertical: Shorts, Reels and TikTok cover the top ~250 px (search, tabs), the right ~150 px (like, comment,
    # share) and the bottom ~420 px (account name, caption text, music line). Keep everything inside.
    'vertical': Format('vertical', 1080, 1920, (70, 250, 930, 1500), 1490, 46, 760, 40),
    # Square: small margins; feeds show it whole, but it is often seen small.
    'square': Format('square', 1080, 1080, (60, 60, 1020, 1020), 1000, 40, 860, 32),
}


def get(name):
    try:
        return FORMATS[name or 'landscape']
    except KeyError:
        raise ValueError(f'unknown format {name!r}: use one of {sorted(FORMATS)}')


def use(fmt):
    """Set the canvas size every module draws on."""
    R.W, R.H = fmt.w, fmt.h
    V.W, V.H = fmt.w, fmt.h


def bbox(el):
    """The element's box on the canvas, rotation included (without its shadow)."""
    rad = math.radians(el.rot)
    bw = abs(el.w * math.cos(rad)) + abs(el.h * math.sin(rad))
    bh = abs(el.w * math.sin(rad)) + abs(el.h * math.cos(rad))
    return (el.x - bw / 2, el.y - bh / 2, el.x + bw / 2, el.y + bh / 2)


def _union(boxes):
    return (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))


def _columns(idx, boxes, tol=0):
    """Group elements whose horizontal extents overlap into columns, left to right."""
    order = sorted(idx, key=lambda i: boxes[i][0])
    cols, right = [], None
    for i in order:
        if cols and boxes[i][0] <= right + tol:
            cols[-1].append(i); right = max(right, boxes[i][2])
        else:
            cols.append([i]); right = boxes[i][2]
    return cols


def layout(els, box, max_scale=1.3, gap=50):
    """New (x, y, scale) for each element so the page fits `box` (x0, y0, x1, y1).

    Two ways are tried and the one that lets everything be biggest wins:
    - fit: the whole landscape layout, scaled down as one picture;
    - stack: titles stay on top, and side-by-side groups go one under the other (what was left goes first).
    Inside a group, elements keep their arrangement, so a label stays next to its prop."""
    if not els:
        return []
    boxes = [bbox(e) for e in els]
    bx0, by0, bx1, by1 = box
    bw, bh = bx1 - bx0, by1 - by0

    def place(groups):
        """Stack groups vertically (each centred), then fit the stack into the box."""
        offs, y, width = {}, 0.0, 0.0
        for g in groups:
            u = _union([boxes[i] for i in g])
            for i in g:
                offs[i] = (u, y)
            y += (u[3] - u[1]) + gap
            width = max(width, u[2] - u[0])
        height = y - gap
        k = min(bw / width, bh / height, max_scale)
        out = {}
        for i, (u, gy) in offs.items():
            e = els[i]
            gx = (e.x - (u[0] + u[2]) / 2)                  # relative to the group's centre
            gy2 = gy + (e.y - u[1])                          # from the top of the stack
            out[i] = ((bx0 + bx1) / 2 + gx * k, (by0 + by1) / 2 + (gy2 - height / 2) * k, k)
        return k, [out[i] for i in range(len(els))]

    candidates = [place([list(range(len(els)))])]          # fit
    titles = [i for i, e in enumerate(els) if e.kind == 'title' and boxes[i][1] < _union(boxes)[1] + 0.35 * (_union(boxes)[3] - _union(boxes)[1])]
    rest = [i for i in range(len(els)) if i not in titles]
    if rest:
        cols = _columns(rest, boxes)
        if len(cols) > 1 or titles:
            groups = ([titles] if titles else []) + cols
            candidates.append(place(groups))
    k, best = max(candidates, key=lambda c: c[0])
    return best


def caption_x(fmt):
    """Captions sit centred in the safe area (not the screen: on vertical, the right edge has the buttons)."""
    return (fmt.safe[0] + fmt.safe[2]) / 2


def content_box(fmt, caption_el=None, margin=30, inset=10):
    """The safe area minus the band the caption takes, a little inside its edges."""
    x0, y0, x1, y1 = fmt.safe
    if caption_el is not None:
        y1 = min(y1, caption_el.y - caption_el.h / 2 - margin)
    return (x0 + inset, y0 + inset, x1 - inset, y1 - inset)
