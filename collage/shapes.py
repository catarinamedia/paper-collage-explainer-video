"""Cut-out props drawn in code, in a flat cut-paper style. Each returns (svg, width, height), centred on 0,0.

Every prop takes the theme (for ink and accents), a width, and a seed. Add your own: any function with the same
signature can be registered in PROPS, or use an image as a sticker (see elements.sticker).
"""
import math
import random

from . import paper as P
from . import text as T


def _o(t, sw=3):        # outline style
    return f'stroke="{t.ink}" stroke-width="{sw}" stroke-linejoin="round" stroke-linecap="round"'


def envelope(t, w=360, seed=0, color=None):
    h = w * 0.62; c = color or t.paper(2)
    s = f'<rect x="{-w/2}" y="{-h/2}" width="{w}" height="{h}" rx="6" fill="{c}" {_o(t)}/>'
    s += f'<path d="M{-w/2},{-h/2} L0,{h*0.08} L{w/2},{-h/2}" fill="{P.shade(c, -0.06)}" {_o(t)}/>'
    s += f'<path d="M{-w/2},{h/2} L{-w*0.12},{-h*0.02} M{w/2},{h/2} L{w*0.12},{-h*0.02}" fill="none" {_o(t)} opacity="0.6"/>'
    s += f'<circle cx="0" cy="{h*0.06}" r="{w*0.07}" fill="{t.accent(0)}" {_o(t)}/>'
    return s, w, h


def stamp(t, w=150, seed=0, label=''):
    h = w * 1.2; r = random.Random(seed); bump = w / 14
    pts = []
    for side, (x0, y0, x1, y1) in enumerate(((-w/2, -h/2, w/2, -h/2), (w/2, -h/2, w/2, h/2), (w/2, h/2, -w/2, h/2), (-w/2, h/2, -w/2, -h/2))):
        L = math.hypot(x1 - x0, y1 - y0); n = int(L / bump)
        for i in range(n):
            pts.append((x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n))
    s = ''.join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{bump*0.42:.1f}" fill="#FFFFFF"/>' for x, y in pts)
    s = f'<rect x="{-w/2}" y="{-h/2}" width="{w}" height="{h}" fill="#FFFFFF"/>' + s
    a = t.accent(1 + seed % 2)
    s += f'<rect x="{-w/2+12}" y="{-h/2+12}" width="{w-24}" height="{h-24}" fill="{a}"/>'
    s += f'<circle cx="0" cy="{-h*0.06}" r="{w*0.22}" fill="{P.shade(a, 0.35)}"/>'
    if label:
        s += T.svg(0, h * 0.36, label, t.font_title, w * 0.16, '#FFFFFF', 'middle')
    return s, w, h


def ticket(t, w=330, seed=0, line1='ADMIT ONE', line2=''):
    h = w * 0.42; a = t.accent(seed % 3); n = w * 0.07
    d = (f'M{-w/2},{-h/2} H{w/2} V{-n} A{n},{n} 0 0 0 {w/2},{n} V{h/2} H{-w/2} V{n} A{n},{n} 0 0 0 {-w/2},{-n} Z')
    s = f'<path d="{d}" fill="{a}" {_o(t)}/>'
    s += f'<line x1="{w*0.22}" y1="{-h/2+8}" x2="{w*0.22}" y2="{h/2-8}" stroke="#FFFFFF" stroke-width="3" stroke-dasharray="8 8"/>'
    s += T.svg(-w * 0.12, 6, line1, t.font_title, h * 0.22, '#FFFFFF', 'middle', 2)
    if line2:
        s += T.svg(-w * 0.12, h * 0.3, line2, t.font_text, h * 0.13, '#FFFFFF', 'middle')
    return s, w, h


def polaroid(t, w=260, seed=0, caption='', scene='sun'):
    h = w * 1.18; inner = w * 0.86; r = random.Random(seed)
    s = f'<rect x="{-w/2}" y="{-h/2}" width="{w}" height="{h}" fill="#FFFFFF"/>'
    x0, y0 = -inner / 2, -h / 2 + w * 0.07
    cid = P.uid('pc')
    sky = P.shade(t.accent(1), 0.55)
    art = f'<rect x="{x0}" y="{y0}" width="{inner}" height="{inner}" fill="{sky}"/>'
    if scene == 'sun':
        art += f'<circle cx="{x0+inner*0.7}" cy="{y0+inner*0.32}" r="{inner*0.12}" fill="{t.accent(2)}"/>'
        art += f'<path d="M{x0},{y0+inner*0.8} Q{x0+inner*0.3},{y0+inner*0.45} {x0+inner*0.55},{y0+inner*0.75} T{x0+inner},{y0+inner*0.6} V{y0+inner} H{x0} Z" fill="{P.shade(t.accent(1), -0.1)}"/>'
    elif scene == 'city':
        for i in range(6):
            bw = inner / 6; bh = inner * r.uniform(0.3, 0.75)
            art += f'<rect x="{x0+i*bw}" y="{y0+inner-bh}" width="{bw-3}" height="{bh}" fill="{P.shade(t.accent(1), -0.15 + 0.08*(i%2))}"/>'
    s += f'<clipPath id="{cid}"><rect x="{x0}" y="{y0}" width="{inner}" height="{inner}"/></clipPath><g clip-path="url(#{cid})">{art}</g>'
    if caption:
        s += T.svg(0, h / 2 - w * 0.07, caption, t.font_hand, w * 0.13, t.ink, 'middle')
    return s, w, h


def star(t, w=120, seed=0, color=None):
    c = color or t.accent(2); R, r_ = w / 2, w / 4.6
    pts = [((R if i % 2 == 0 else r_) * math.sin(math.pi * i / 5), -(R if i % 2 == 0 else r_) * math.cos(math.pi * i / 5)) for i in range(10)]
    return f'<path d="{P.path(pts)}" fill="{c}" {_o(t)}/>', w, w


def arrow(t, w=220, seed=0, bend=0.35):
    h = w * 0.5
    d = f'M{-w/2},{h/4} Q0,{-h*bend*1.6} {w/2-12},{-h/6}'
    head = f'M{w/2-40},{-h/2+6} L{w/2-8},{-h/6} L{w/2-46},{h/10}'
    return f'<path d="{d}" fill="none" {_o(t, "6")}/><path d="{head}" fill="none" {_o(t, "6")}/>', w, h


def phone(t, w=200, seed=0, screen=None):
    h = w * 2.0; c = '#1E2124'
    s = f'<rect x="{-w/2}" y="{-h/2}" width="{w}" height="{h}" rx="{w*0.16}" fill="{c}"/>'
    sc = screen or t.paper(2)
    s += f'<rect x="{-w/2+10}" y="{-h/2+10}" width="{w-20}" height="{h-20}" rx="{w*0.12}" fill="{sc}"/>'
    s += f'<rect x="{-w*0.14}" y="{-h/2+18}" width="{w*0.28}" height="{w*0.07}" rx="{w*0.035}" fill="{c}"/>'
    for i in range(4):
        s += f'<rect x="{-w/2+28}" y="{-h*0.22+i*w*0.24}" width="{w-56}" height="{w*0.13}" rx="6" fill="{P.shade(t.accent(i % 3), 0.55)}"/>'
    return s, w, h


def card(t, w=340, seed=0, name='Your Name', role='What you do'):
    h = w * 0.58; a = t.accent(seed % 3)
    s = f'<rect x="{-w/2}" y="{-h/2}" width="{w}" height="{h}" rx="8" fill="#FFFFFF" {_o(t, "2")}/>'
    s += f'<rect x="{-w/2}" y="{-h/2}" width="{w*0.08}" height="{h}" fill="{a}"/>'
    s += T.svg(-w / 2 + w * 0.16, -h * 0.06, name, t.font_title, h * 0.15, t.ink)
    s += T.svg(-w / 2 + w * 0.16, h * 0.16, role, t.font_text, h * 0.10, P.shade(t.ink, 0.35))
    return s, w, h


def coin(t, w=110, seed=0, label='$'):
    c = t.accent(2)
    s = f'<circle r="{w/2}" fill="{c}" {_o(t)}/><circle r="{w*0.36}" fill="none" stroke="{P.shade(c, -0.25)}" stroke-width="3"/>'
    s += T.svg(0, w * 0.15, label, t.font_title, w * 0.42, P.shade(c, -0.45), 'middle')
    return s, w, w


def bubble(t, w=300, seed=0, label='', color=None):
    h = w * 0.55; c = color or '#FFFFFF'
    d = f'M{-w/2+20},{-h/2} H{w/2-20} Q{w/2},{-h/2} {w/2},{-h/2+20} V{h/2-40} Q{w/2},{h/2-20} {w/2-20},{h/2-20} H{-w*0.05} L{-w*0.2},{h/2} L{-w*0.16},{h/2-20} H{-w/2+20} Q{-w/2},{h/2-20} {-w/2},{h/2-40} V{-h/2+20} Q{-w/2},{-h/2} {-w/2+20},{-h/2} Z'
    s = f'<path d="{d}" fill="{c}" {_o(t)}/>'
    if label:
        s += T.svg(0, -2, label, t.font_hand, h * 0.3, t.ink, 'middle')
    return s, w, h


def bulb(t, w=140, seed=0):
    h = w * 1.4; c = t.accent(2)
    s = f'<circle cx="0" cy="{-h*0.12}" r="{w*0.42}" fill="{c}" {_o(t)}/>'
    s += f'<rect x="{-w*0.18}" y="{h*0.22}" width="{w*0.36}" height="{h*0.22}" rx="6" fill="#B8B2A6" {_o(t)}/>'
    for a in (-60, -25, 25, 60):
        rad = math.radians(a - 90)
        s += f'<line x1="{math.cos(rad)*w*0.56:.1f}" y1="{-h*0.12+math.sin(rad)*w*0.56:.1f}" x2="{math.cos(rad)*w*0.72:.1f}" y2="{-h*0.12+math.sin(rad)*w*0.72:.1f}" {_o(t, "5")}/>'
    return s, w, h


def magnifier(t, w=180, seed=0):
    r = w * 0.3
    s = f'<line x1="{r*0.7}" y1="{r*0.7}" x2="{w/2}" y2="{w/2}" stroke="{t.ink}" stroke-width="{w*0.09}" stroke-linecap="round"/>'
    s += f'<circle cx="{-w*0.08}" cy="{-w*0.08}" r="{r}" fill="{P.shade(t.accent(1), 0.7)}" {_o(t, w*0.05)}/>'
    return s, w, w


def pin(t, w=46, seed=0):
    c = t.accent(0)
    return f'<circle r="{w/2}" fill="{c}" {_o(t)}/><circle cx="{-w*0.14}" cy="{-w*0.14}" r="{w*0.12}" fill="#FFFFFF" opacity="0.7"/>', w, w


def clock(t, w=160, seed=0):
    s = f'<circle r="{w/2}" fill="#FFFFFF" {_o(t, "5")}/>'
    for i in range(12):
        a = math.radians(i * 30)
        s += f'<line x1="{math.sin(a)*w*0.38:.1f}" y1="{-math.cos(a)*w*0.38:.1f}" x2="{math.sin(a)*w*0.44:.1f}" y2="{-math.cos(a)*w*0.44:.1f}" {_o(t)}/>'
    s += f'<line x1="0" y1="0" x2="0" y2="{-w*0.3}" {_o(t, "5")}/><line x1="0" y1="0" x2="{w*0.22}" y2="{w*0.06}" {_o(t, "5")}/>'
    return s, w, w


PROPS = dict(envelope=envelope, stamp=stamp, ticket=ticket, polaroid=polaroid, star=star, arrow=arrow, phone=phone,
             card=card, coin=coin, bubble=bubble, bulb=bulb, magnifier=magnifier, pin=pin, clock=clock)
