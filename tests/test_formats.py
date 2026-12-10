import os
import shutil
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from collage import formats as F, project as PJ  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEMO = os.path.join(HERE, 'examples/demo/project.yaml')
needs_tools = pytest.mark.skipif(not (shutil.which('fc-match') and shutil.which('rsvg-convert')), reason='fontconfig or librsvg missing')


def test_formats_and_safe_areas():
    for name, f in F.FORMATS.items():
        x0, y0, x1, y1 = f.safe
        assert 0 <= x0 < x1 <= f.w and 0 <= y0 < y1 <= f.h
        assert f.caption_y <= y1
    with pytest.raises(ValueError):
        F.get('portrait')


def test_select_pages():
    p = {'pages': [{}] * 6}
    assert PJ.select(p, None) == list(range(6))
    assert PJ.select(p, '2-3') == [1, 2]
    assert PJ.select(p, '1,4-5') == [0, 3, 4]
    with pytest.raises(ValueError):
        PJ.select(p, '9')


def test_format_block_overrides_landscape_values():
    spec = {'label': 'hi', 'at': [100, 100], 'size': 46, 'vertical': {'at': [500, 900], 'size': 60}}
    assert PJ.for_format(spec, 'vertical') == {'label': 'hi', 'at': [500, 900], 'size': 60}
    assert PJ.for_format(spec, 'square') == {'label': 'hi', 'at': [100, 100], 'size': 46}


@needs_tools
def test_demo_fits_every_format():
    report = PJ.check(DEMO)
    assert set(report) == set(F.FORMATS)
    assert all(not issues for pages in report.values() for issues in pages.values()), report


@needs_tools
def test_vertical_stills_size_and_pages(tmp_path):
    files = PJ.stills(DEMO, str(tmp_path), progress=False, fmt='vertical', pages='2-3', guides=True)
    assert [os.path.basename(f) for f in files] == ['page_02.png', 'page_03.png']
    from PIL import Image
    assert Image.open(files[0]).size == (1080, 1920)
