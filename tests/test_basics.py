import os
import shutil
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from collage import paper as P, theme as TH, timing as TM, elements as E  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_themes_load():
    for f in os.listdir(os.path.join(HERE, 'themes')):
        t = TH.load(os.path.splitext(f)[0])
        assert t.papers and t.ink.startswith('#')


def test_unknown_theme_key():
    with pytest.raises(ValueError):
        TH.load({'nope': 1})


def test_torn_outline_closed_and_near_size():
    pts = P.torn_outline(400, 200, seed=1)
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    assert len(pts) > 40
    assert 190 < max(xs) < 210 and -210 < min(xs) < -190
    assert 90 < max(ys) < 110


def test_paced_words_increase_and_pause_after_full_stop():
    w = TM.paced('One two. Three four, five.')
    assert [x['w'] for x in w] == ['One', 'two.', 'Three', 'four,', 'five.']
    assert all(a['s'] < b['s'] for a, b in zip(w, w[1:]))
    assert w[2]['s'] - w[1]['e'] > w[1]['s'] - w[0]['e']


def test_cue_finds_word_and_phrase():
    w = TM.paced('A postman carries it across town, then a train.')
    assert TM.cue(w, 'train') == w[-1]['s']
    assert TM.cue(w, 'across town') == w[4]['s']
    assert TM.cue(w, 'bicycle') is None


needs_fonts = pytest.mark.skipif(not shutil.which('fc-match'), reason='fontconfig not installed')
needs_rsvg = pytest.mark.skipif(not shutil.which('rsvg-convert'), reason='librsvg not installed')


@needs_fonts
def test_elements_build():
    t = TH.load()
    for el in (E.title(t, 'A TITLE', 960, 300), E.label(t, 'a label', 500, 500), E.note(t, ['two', 'lines'], 800, 600),
               E.prop(t, 'envelope', 400, 400), E.caption(t, 'Words on the screen.')):
        assert el.w > 0 and el.h > 0 and el.body
    assert len(E.caption(t, 'Three words here.').words) == 3


@needs_fonts
@needs_rsvg
def test_demo_stills(tmp_path):
    from collage.project import stills
    files = stills(os.path.join(HERE, 'examples/demo/project.yaml'), str(tmp_path), progress=False)
    assert len(files) == 4
    from PIL import Image
    assert Image.open(files[0]).size == (1920, 1080)
