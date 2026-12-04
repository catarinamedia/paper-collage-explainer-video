"""Turn SVG into images: the page backdrop and one sprite per element (paper with its shadow, plus ink on its own)."""
import io
import math
import random
import subprocess

import numpy as np
from PIL import Image

from . import paper as P

W, H = 1920, 1080


def rasterize(svg_body, w, h, defs=''):
    doc = (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
           f'width="{w}" height="{h}" viewBox="0 0 {w} {h}"><defs>{defs}</defs>{svg_body}</svg>')
    out = subprocess.run(['rsvg-convert', '-f', 'png'], input=doc.encode(), capture_output=True)
    if out.returncode:
        raise RuntimeError(out.stderr.decode()[:500])
    return Image.open(io.BytesIO(out.stdout)).convert('RGBA')


def shadow_filter(fid, depth, color):
    """Two shadows, like paper on paper: a tight contact shadow and a soft ambient one."""
    if depth <= 0:
        return ''
    cb, co, ca = 0.8 + depth * 0.45, 1 + depth * 0.6, 0.26 + depth * 0.035
    ab, ao, aa = 3 + depth * 3.4, 3 + depth * 4.2, 0.16 + depth * 0.03
    return (f'<filter id="{fid}" x="-25%" y="-25%" width="150%" height="160%">'
            f'<feGaussianBlur in="SourceAlpha" stdDeviation="{cb:.2f}" result="a"/><feOffset in="a" dx="{co*0.5:.2f}" dy="{co:.2f}" result="b"/>'
            f'<feFlood flood-color="{color}" flood-opacity="{ca:.2f}"/><feComposite in2="b" operator="in" result="c"/>'
            f'<feGaussianBlur in="SourceAlpha" stdDeviation="{ab:.2f}" result="d"/><feOffset in="d" dx="{ao*0.5:.2f}" dy="{ao:.2f}" result="e"/>'
            f'<feFlood flood-color="{color}" flood-opacity="{aa:.2f}"/><feComposite in2="e" operator="in" result="f"/>'
            f'<feMerge><feMergeNode in="f"/><feMergeNode in="c"/><feMergeNode in="SourceGraphic"/></feMerge></filter>')


def grain(im, strength, seed=0):
    """Paper grain: a fine multiplicative noise, so flat colours look printed."""
    if strength <= 0:
        return im
    a = np.asarray(im).astype(np.float32)
    n = np.random.default_rng(seed).normal(0, 1, a.shape[:2]).astype(np.float32)
    k = 1 + n[..., None] * strength * 0.5
    a[..., :3] = np.clip(a[..., :3] * k, 0, 255)
    return Image.fromarray(a.astype(np.uint8), 'RGBA')


class Sprite:
    """An element rendered at its final rotation. (cx, cy): where the sprite's centre goes on the canvas."""
    def __init__(self, el, theme, seed=0):
        self.el = el
        rad = math.radians(el.rot)
        bw = abs(el.w * math.cos(rad)) + abs(el.h * math.sin(rad))
        bh = abs(el.w * math.sin(rad)) + abs(el.h * math.cos(rad))
        pad = 36 + el.depth * 12
        self.cw, self.ch = int(bw + 2 * pad), int(bh + 2 * pad)
        fid = P.uid('sh')
        tr = f'translate({self.cw/2:.1f} {self.ch/2:.1f}) rotate({el.rot:.2f})'
        body = f'<g filter="url(#{fid})"><g transform="{tr}">{el.body}</g></g>' if el.depth > 0 else f'<g transform="{tr}">{el.body}</g>'
        self.paper = grain(rasterize(body, self.cw, self.ch, shadow_filter(fid, el.depth, theme.shadow)), theme.grain, seed)
        self.ink = rasterize(f'<g transform="{tr}">{el.ink}</g>', self.cw, self.ch) if el.ink else None
        self.cx, self.cy = el.x, el.y

    def ink_mask(self, upto):
        """Alpha mask revealing the ink rectangles in order: upto = how much is written, in [0, len(rects)]."""
        from PIL import ImageDraw
        m = Image.new('L', (self.cw, self.ch), 0); d = ImageDraw.Draw(m)
        ox, oy = self.cw / 2, self.ch / 2
        for i, (x0, y0, x1, y1) in enumerate(self.el.ink_lines):
            f = max(0.0, min(1.0, upto - i))
            if f <= 0:
                break
            d.rectangle([ox + x0, oy + y0, ox + x0 + (x1 - x0) * f, oy + y1], fill=255)
        return m.rotate(-self.el.rot, resample=Image.BILINEAR, center=(ox, oy))

    def ink_at(self, upto):
        if self.ink is None:
            return None
        if upto >= len(self.el.ink_lines) or not self.el.ink_lines:
            return self.ink
        out = self.ink.copy()
        a = np.asarray(out.getchannel('A')).astype(np.uint16) * np.asarray(self.ink_mask(upto)).astype(np.uint16) // 255
        out.putalpha(Image.fromarray(a.astype(np.uint8)))
        return out


def backdrop(theme, seed=0, sheet=True):
    """The page behind everything: gradient and pattern, scraps peeking in from the edges, the big paper sheet."""
    r = random.Random(seed)
    svg = P.background(theme, W, H, seed)
    defs = ''
    spots = [(150, 90), (1770, 980), (1830, 150), (140, 960), (40, 540), (1880, 600), (960, 30), (960, 1060), (600, 1050), (1300, 30)]
    r.shuffle(spots)
    for i, (x, y) in enumerate(spots[:6]):
        w, h = r.uniform(360, 620), r.uniform(200, 340)
        kind = r.choice(['plain', 'plain', 'lined', 'grid', 'dots'])
        fid = P.uid('sh'); defs += shadow_filter(fid, 1 + i % 2, theme.shadow)
        svg += f'<g filter="url(#{fid})"><g transform="translate({x} {y}) rotate({r.uniform(-14, 14):.1f})">{P.sheet(w, h, theme.paper(i + seed), kind, seed * 7 + i)}</g></g>'
    if sheet:
        fid = P.uid('sh'); defs += shadow_filter(fid, 2, theme.shadow)
        svg += f'<g filter="url(#{fid})"><g transform="translate(960 530) rotate({r.uniform(-1.2, 1.2):.2f})">{P.sheet(1640, 860, theme.sheet, "plain", seed + 4, amp=5)}</g></g>'
        tx, ty, tr = r.choice((70, 1850)), r.choice((420, 560)), r.choice((-60, 60, 80))
        svg += f'<g transform="translate({tx} {ty}) rotate({tr})">{P.tape(170, 40, theme.tape, seed)}</g>'
    return grain(rasterize(svg, W, H, defs), theme.grain, seed + 1000)
