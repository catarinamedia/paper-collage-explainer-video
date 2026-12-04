"""Paper made in code: torn edges, ruled, grid and dotted papers, kraft. Everything is SVG drawn around (0, 0)."""
import itertools
import math
import random

_ids = itertools.count()


def uid(prefix='p'):
    return f'{prefix}{next(_ids)}'


def torn_outline(w, h, seed=0, amp=4.0, step=9.0):
    """Points of a rectangle w x h centred on 0,0 whose edges look torn: small irregular teeth."""
    r = random.Random(seed)
    pts = []
    corners = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    for (x0, y0), (x1, y1) in zip(corners, corners[1:] + corners[:1]):
        length = math.hypot(x1 - x0, y1 - y0)
        n = max(2, int(length / step))
        nx, ny = (y1 - y0) / length, -(x1 - x0) / length          # outward normal
        drift = 0.0
        for i in range(n):
            t = i / n
            drift = 0.6 * drift + r.uniform(-1, 1) * amp * 0.5
            d = drift + r.uniform(-amp, amp) * (0.35 if i % 2 else 1.0)
            pts.append((x0 + (x1 - x0) * t + nx * d, y0 + (y1 - y0) * t + ny * d))
    return pts


def path(pts, closed=True):
    s = 'M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in pts)
    return s + (' Z' if closed else '')


def shade(hex_color, k):
    """Lighten (k > 0) or darken (k < 0) a #RRGGBB colour."""
    c = hex_color.lstrip('#')
    r, g, b = (int(c[i:i + 2], 16) for i in (0, 2, 4))
    f = (lambda v: v + (255 - v) * k) if k > 0 else (lambda v: v * (1 + k))
    return '#%02X%02X%02X' % tuple(max(0, min(255, round(f(v)))) for v in (r, g, b))


KRAFT = '#C9A574'


def sheet(w, h, color='#FBF7EE', kind='plain', seed=0, torn=True, amp=4.0, line='#9DB7D3', margin=False):
    """A piece of paper. kind: plain, lined, grid, dots, kraft. Returns SVG centred on 0,0."""
    if kind == 'kraft':
        color = KRAFT
    outline = torn_outline(w, h, seed, amp) if torn else [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    cid = uid('clip')
    body = f'<path d="{path(outline)}" fill="{color}"/>'
    lines = ''
    if kind == 'lined':
        gap = max(22, h / 10)
        y = -h / 2 + gap * 1.4
        while y < h / 2 - 6:
            lines += f'<line x1="{-w/2}" y1="{y:.1f}" x2="{w/2}" y2="{y:.1f}" stroke="{line}" stroke-width="1.6" opacity="0.7"/>'
            y += gap
        if margin:
            lines += f'<line x1="{-w/2 + 0.12*w:.1f}" y1="{-h/2}" x2="{-w/2 + 0.12*w:.1f}" y2="{h/2}" stroke="#D98C8C" stroke-width="1.6" opacity="0.6"/>'
    elif kind == 'grid':
        gap = 24
        x = -w / 2 + gap
        while x < w / 2:
            lines += f'<line x1="{x:.1f}" y1="{-h/2}" x2="{x:.1f}" y2="{h/2}" stroke="{line}" stroke-width="1" opacity="0.45"/>'
            x += gap
        y = -h / 2 + gap
        while y < h / 2:
            lines += f'<line x1="{-w/2}" y1="{y:.1f}" x2="{w/2}" y2="{y:.1f}" stroke="{line}" stroke-width="1" opacity="0.45"/>'
            y += gap
    elif kind == 'dots':
        gap = 22
        for x in range(int(-w / 2 + gap), int(w / 2), gap):
            for y in range(int(-h / 2 + gap), int(h / 2), gap):
                lines += f'<circle cx="{x}" cy="{y}" r="1.6" fill="{line}" opacity="0.55"/>'
    elif kind == 'kraft':
        r = random.Random(seed + 99)
        for _ in range(int(w * h / 900)):
            x, y = r.uniform(-w / 2, w / 2), r.uniform(-h / 2, h / 2)
            lines += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r.uniform(0.6, 1.6):.1f}" fill="{shade(KRAFT, -0.25)}" opacity="0.35"/>'
    edge = f'<path d="{path(outline)}" fill="none" stroke="{shade(color, -0.10)}" stroke-width="1.2" opacity="0.8"/>'
    if lines:
        return (f'<clipPath id="{cid}"><path d="{path(outline)}"/></clipPath>{body}'
                f'<g clip-path="url(#{cid})">{lines}</g>{edge}')
    return body + edge


def tape(w=120, h=34, color='#E9DDBF', seed=0, opacity=0.82):
    """A strip of masking tape with zigzag ends, centred on 0,0."""
    r = random.Random(seed)
    pts = [(-w / 2, -h / 2), (w / 2, -h / 2)]
    for i in range(1, 6):
        pts.append((w / 2 + r.uniform(-3, 3) * (1 if i % 2 else -1), -h / 2 + h * i / 6))
    pts += [(w / 2, h / 2), (-w / 2, h / 2)]
    for i in range(5, 0, -1):
        pts.append((-w / 2 + r.uniform(-3, 3) * (1 if i % 2 else -1), -h / 2 + h * i / 6))
    return f'<path d="{path(pts)}" fill="{color}" opacity="{opacity}"/>'


def background(theme, W, H, seed=0):
    """The backdrop: the theme's gradient and pattern. SVG covering 0,0 to W,H."""
    gid, pid = uid('grad'), uid('pat')
    top, bottom = theme.background[0], theme.background[-1]
    s = (f'<defs><linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1">'
         f'<stop offset="0" stop-color="{top}"/><stop offset="1" stop-color="{bottom}"/></linearGradient></defs>'
         f'<rect width="{W}" height="{H}" fill="url(#{gid})"/>')
    c, op = theme.pattern_color, theme.pattern_opacity
    pat = {
        'dots': f'<pattern id="{pid}" width="26" height="26" patternUnits="userSpaceOnUse"><circle cx="13" cy="13" r="3" fill="{c}"/></pattern>',
        'grid': f'<pattern id="{pid}" width="40" height="40" patternUnits="userSpaceOnUse"><path d="M40 0 L0 0 0 40" fill="none" stroke="{c}" stroke-width="2"/></pattern>',
        'lines': f'<pattern id="{pid}" width="10" height="34" patternUnits="userSpaceOnUse"><line x1="0" y1="17" x2="10" y2="17" stroke="{c}" stroke-width="2"/></pattern>',
        'stripes': f'<pattern id="{pid}" width="24" height="24" patternUnits="userSpaceOnUse" patternTransform="rotate(35)"><line x1="0" y1="0" x2="0" y2="24" stroke="{c}" stroke-width="6"/></pattern>',
        'waves': f'<pattern id="{pid}" width="80" height="40" patternUnits="userSpaceOnUse"><path d="M0 20 Q20 0 40 20 T80 20" fill="none" stroke="{c}" stroke-width="3"/></pattern>',
    }.get(theme.pattern)
    if pat:
        s += f'<defs>{pat}</defs><rect width="{W}" height="{H}" fill="url(#{pid})" opacity="{op}"/>'
    return s
