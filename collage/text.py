"""Fonts and text: measure text with the real font files, and write SVG text that rsvg-convert renders."""
import functools
import subprocess
from xml.sax.saxutils import escape

from PIL import ImageFont

WEIGHTS = {'thin': 100, 'extralight': 200, 'light': 300, 'regular': 400, 'medium': 500, 'semibold': 600,
           'bold': 700, 'extrabold': 800, 'black': 900}


def parse(spec):
    """'Hanken Grotesk:style=ExtraBold' -> ('Hanken Grotesk', 800)."""
    family, _, rest = spec.partition(':')
    style = rest.split('=', 1)[1] if '=' in rest else 'Regular'
    return family.strip(), WEIGHTS.get(style.replace(' ', '').lower(), 400)


@functools.lru_cache(maxsize=None)
def font_file(spec):
    out = subprocess.run(['fc-match', '-f', '%{file}', spec], capture_output=True, text=True).stdout.strip()
    if not out:
        raise RuntimeError(f'font not found: {spec} (run `python -m collage fonts` to install the defaults)')
    return out


@functools.lru_cache(maxsize=None)
def _pil(spec, size):
    f = ImageFont.truetype(font_file(spec), size)
    style = spec.partition('=')[2] or 'Regular'
    try:                                    # a variable font (as Google Fonts ships them): pick the named style
        names = [n.decode() if isinstance(n, bytes) else n for n in f.get_variation_names()]
        match = next((n for n in names if n.replace(' ', '').lower() == style.replace(' ', '').lower()), None)
        if match:
            f.set_variation_by_name(match)
    except (OSError, AttributeError):
        pass                                # a static font: nothing to pick
    return f


def width(s, spec, size):
    return _pil(spec, int(round(size * 4))).getlength(s) / 4


def cap_height(spec, size):
    box = _pil(spec, int(round(size * 4))).getbbox('H')
    return (box[3] - box[1]) / 4


def svg(x, y, s, spec, size, fill, anchor='start', spacing=0.0, opacity=1.0):
    family, weight = parse(spec)
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="{escape(family)}" font-weight="{weight}" font-size="{size:.1f}" '
            f'fill="{fill}" text-anchor="{anchor}" letter-spacing="{spacing}" opacity="{opacity}" xml:space="preserve">{escape(s)}</text>')


def wrap(s, spec, size, max_w):
    words, lines, cur = s.split(), [], ''
    for w in words:
        t = (cur + ' ' + w).strip()
        if cur and width(t, spec, size) > max_w:
            lines.append(cur); cur = w
        else:
            cur = t
    if cur:
        lines.append(cur)
    return lines
