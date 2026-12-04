"""The animation: pages build up element by element on their cue words, handwriting is written on, the camera
drifts toward what's being talked about, and pages tear away into the next one. Frames go straight to FFmpeg."""
import math
import subprocess
from dataclasses import dataclass, field

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

from . import render as R

W, H = R.W, R.H
ENTER = 0.55          # seconds an entrance takes
TEAR = 0.8            # seconds a page tear takes


def ease_out(p):
    return 1 - (1 - p) ** 3


def ease_back(p, s=1.6):
    p -= 1
    return 1 + (s + 1) * p ** 3 + s * p ** 2


def ease_io(p):
    return 3 * p * p - 2 * p ** 3


@dataclass
class Item:
    sprite: R.Sprite
    t0: float                       # entrance starts
    ink_t: list = field(default_factory=list)   # per ink rectangle: (start, end)
    end: float = 0.0                # fully settled (and written)
    words: list = field(default_factory=list)   # caption only: [(start, end)] per word


def write_times(el, t0):
    """The pen: each line takes time by its length, about 520 px a second."""
    out, t = [], t0
    for x0, y0, x1, y1 in el.ink_lines:
        d = max(0.3, (x1 - x0) / 520)
        out.append((t, t + d)); t += d + 0.08
    return out


def pose(enter, p, el):
    """(dx, dy, extra rotation, scale, alpha) for an entrance that is p of the way done."""
    if p >= 1:
        return 0, 0, 0, 1, 1
    a = min(1, p / 0.25)
    if enter == 'slide':
        vx, vy = el.x - W / 2, el.y - H / 2
        n = math.hypot(vx, vy) or 1
        k = 1 - ease_out(p)
        return vx / n * 320 * k, vy / n * 320 * k, 6 * k * (1 if vx > 0 else -1), 1, a
    if enter == 'drop':
        k = 1 - ease_back(p, 1.2)
        return 0, -150 * k, 0, 1 + 0.06 * k, a
    if enter == 'pop':
        return 0, 0, 0, max(0.05, 0.5 + 0.5 * ease_back(p, 1.8)), min(1, p / 0.15)
    if enter in ('place', 'write'):
        k = 1 - ease_out(p)
        return 0, -40 * k, 9 * k, 1 + 0.04 * k, a
    return 0, 0, 0, 1, ease_io(p)          # fade


def place(canvas, im, cx, cy, dx=0.0, dy=0.0, drot=0.0, scale=1.0, alpha=1.0):
    if alpha <= 0.01:
        return
    if abs(drot) > 0.05 or abs(scale - 1) > 0.002:
        w, h = im.size
        im = im.resize((max(1, int(w * scale)), max(1, int(h * scale))), Image.BILINEAR) if abs(scale - 1) > 0.002 else im
        im = im.rotate(-drot, resample=Image.BILINEAR, expand=True) if abs(drot) > 0.05 else im
    if alpha < 0.999:
        a = im.getchannel('A').point(lambda v: int(v * alpha))
        im = im.copy(); im.putalpha(a)
    canvas.alpha_composite(im, (int(round(cx + dx - im.width / 2)), int(round(cy + dy - im.height / 2))))


class PagePlan:
    def __init__(self, backdrop, items, start, end, caption=None):
        self.backdrop, self.items, self.start, self.end, self.caption = backdrop, items, start, end, caption
        self._cache, self._baked = None, set()
        self.focus = (W / 2, H / 2)

    def frame(self, t):
        """The page at time t (before the camera)."""
        if self._cache is None:
            self._cache = self.backdrop.copy()
        out = None
        live = []
        for i, it in enumerate(self.items):
            if i in self._baked or t < it.t0:
                continue
            if t >= it.end:
                s = it.sprite
                place(self._cache, s.paper, s.cx, s.cy)
                if s.ink is not None:
                    place(self._cache, s.ink, s.cx, s.cy)
                self._baked.add(i)
            else:
                live.append(it)
        out = self._cache.copy()
        for it in live:
            s, el = it.sprite, it.sprite.el
            p = min(1, (t - it.t0) / ENTER)
            dx, dy, dr, sc, al = pose(el.enter, p, el)
            place(out, s.paper, s.cx, s.cy, dx, dy, dr, sc, al)
            if s.ink is not None:
                if it.ink_t:                                    # handwriting: written on with the pen
                    upto = sum(min(1, max(0, (t - a) / (b - a))) for a, b in it.ink_t)
                    if upto > 0:
                        place(out, s.ink_at(upto), s.cx, s.cy, dx, dy, dr, sc, al)
                else:                                           # printed text arrives with its paper
                    place(out, s.ink, s.cx, s.cy, dx, dy, dr, sc, al)
        if self.caption is not None:
            c = self.caption
            al = min(1, max(0, (t - self.start) / 0.3))
            place(out, c.sprite.paper, c.sprite.cx, c.sprite.cy, alpha=al)
            upto = sum(1 for a, b in c.words if t >= a)       # whole words, as they are 'said'
            if upto > 0:
                place(out, c.sprite.ink_at(upto), c.sprite.cx, c.sprite.cy)
        return out

    def camera(self, im, t):
        """A slow push-in toward the newest element."""
        started = [it for it in self.items if it.t0 <= t]
        if started:
            fx, fy = started[-1].sprite.cx, started[-1].sprite.cy
            self.focus = (self.focus[0] + (fx - self.focus[0]) * 0.03, self.focus[1] + (fy - self.focus[1]) * 0.03)
        prog = (t - self.start) / max(0.1, self.end - self.start)
        z = 1 + 0.035 * ease_io(min(1, max(0, prog)))
        cw, ch = W / z, H / z
        cx = min(max(W / 2 + (self.focus[0] - W / 2) * 0.25, cw / 2), W - cw / 2)
        cy = min(max(H / 2 + (self.focus[1] - H / 2) * 0.25, ch / 2), H - ch / 2)
        box = (cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2)
        return im.resize((W, H), Image.BILINEAR, box=box)


def tear_masks(seed=0):
    """A jagged tear down the page, as two masks (left piece, right piece) plus their torn white edges."""
    rng = np.random.default_rng(seed)
    ys = np.linspace(0, H, 60)
    xs = W / 2 + np.cumsum(rng.normal(0, 14, len(ys))) + rng.normal(0, 6, len(ys))
    pts = [(float(x), float(y)) for x, y in zip(xs, ys)]
    left = Image.new('L', (W, H), 0)
    ImageDraw.Draw(left).polygon([(0, 0)] + pts + [(0, H)], fill=255)
    right = ImageChops.invert(left)
    edge = lambda m: ImageChops.subtract(m, m.filter(ImageFilter.MinFilter(9)))
    return left, right, edge(left), edge(right)


def tear(prev_img, next_img, p, masks):
    """The previous page splits along the tear and both halves fly apart, showing the next page."""
    left, right, el, er = masks
    out = next_img.copy()
    k = ease_io(p)
    for m, e, sgn in ((left, el, -1), (right, er, 1)):
        piece = prev_img.copy(); piece.putalpha(m)
        white = Image.new('RGBA', (W, H), (250, 247, 240, 255)); white.putalpha(e)
        piece.alpha_composite(white)
        piece = piece.rotate(sgn * -7 * k, resample=Image.BILINEAR, center=(W / 2, H))
        out.alpha_composite(piece, (int(sgn * k * W * 0.75), int(k * 60)))
    return out


def render(pages, out_path, fps=30, fade_out=0.8, progress=True):
    """pages: [PagePlan] back to back (each page's start is the previous page's end). Writes an MP4 without sound."""
    total = pages[-1].end + fade_out
    n = int(round(total * fps))
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(fps), '-i', '-',
                            '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out_path],
                           stdin=subprocess.PIPE)
    masks = tear_masks(7)
    last_frames = {}
    for f in range(n):
        t = f / fps
        k = next((i for i, pg in enumerate(pages) if t < pg.end), len(pages) - 1)
        pg = pages[k]
        img = pg.camera(pg.frame(min(t, pg.end - 1e-3)), min(t, pg.end))
        if k > 0 and t - pg.start < TEAR:
            if k - 1 not in last_frames:
                prev = pages[k - 1]
                last_frames[k - 1] = prev.camera(prev.frame(prev.end - 1e-3), prev.end)
            img = tear(last_frames[k - 1], img, (t - pg.start) / TEAR, masks)
        if t > pages[-1].end:
            fade = 1 - min(1, (t - pages[-1].end) / fade_out)
            img = Image.fromarray((np.asarray(img.convert('RGB')).astype(np.float32) * fade).astype(np.uint8))
        enc.stdin.write(img.convert('RGB').tobytes())
        if progress and f % (fps * 2) == 0:
            print(f'  frame {f}/{n}', flush=True)
    enc.stdin.close(); enc.wait()
    if enc.returncode:
        raise RuntimeError('ffmpeg failed')
    return total
