"""Command line.

    python -m collage render project.yaml [-o out.mp4]   the finished video, with sound
    python -m collage stills project.yaml [-o stills/]   every page fully built, as PNGs, to review first
    python -m collage check project.yaml                 what would go wrong on a phone, in every format

    --format vertical | square | landscape | all         vertical for Shorts/Reels/TikTok, square for feeds
    --pages 3-5                                          only some pages: a short cut from a longer video
    --guides                                             (stills) draw the safe area on each page
    python -m collage words voice.wav [-o words.json]    word timings for a narration (needs faster-whisper)
    python -m collage fonts                              install the default fonts (Hanken Grotesk, Caveat)
    python -m collage themes                             list the themes
"""
import argparse
import os
import sys
import urllib.request


FONTS = {
    'HankenGrotesk[wght].ttf': 'https://github.com/google/fonts/raw/main/ofl/hankengrotesk/HankenGrotesk%5Bwght%5D.ttf',
    'Caveat[wght].ttf': 'https://github.com/google/fonts/raw/main/ofl/caveat/Caveat%5Bwght%5D.ttf',
}


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python -m collage', description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('command', choices=['render', 'stills', 'check', 'words', 'fonts', 'themes'])
    ap.add_argument('path', nargs='?')
    ap.add_argument('-o', '--out')
    ap.add_argument('-f', '--format', help='landscape (default), vertical, square, or all')
    ap.add_argument('-p', '--pages', help="only these pages, e.g. '3-5' or '1,4-6'")
    ap.add_argument('--guides', action='store_true', help='stills: draw the safe area')
    a = ap.parse_args(argv)
    from .formats import FORMATS
    fmts = list(FORMATS) if a.format == 'all' else [a.format]
    if a.command == 'render':
        from .project import make
        for f in fmts:
            print('wrote', make(a.path, a.out if len(fmts) == 1 else None, fmt=f, pages=a.pages))
    elif a.command == 'stills':
        from .project import stills
        for f in fmts:
            out = a.out or 'stills'
            out = out if len(fmts) == 1 and not f else os.path.join(out, f or 'landscape')
            for x in stills(a.path, out, fmt=f, pages=a.pages, guides=a.guides):
                print('wrote', x)
    elif a.command == 'check':
        from .project import check
        report = check(a.path, None if a.format in (None, 'all') else [a.format], a.pages)
        n = 0
        for f, pages in report.items():
            for page, issues in pages.items():
                for x in issues:
                    print(f'{f:9s}  page {page:2d}  {x}'); n += 1
        print('no problems found' if not n else f'{n} problem(s): move or enlarge those elements, or lay that page out by hand for the format (docs/formats.md)')
    elif a.command == 'words':
        from .timing import transcribe
        out = a.out or os.path.splitext(a.path)[0] + '.words.json'
        transcribe(a.path, out); print('wrote', out)
    elif a.command == 'fonts':
        d = os.path.expanduser('~/Library/Fonts' if sys.platform == 'darwin' else '~/.fonts')
        os.makedirs(d, exist_ok=True)
        for name, url in FONTS.items():
            dst = os.path.join(d, name)
            if not os.path.exists(dst):
                urllib.request.urlretrieve(url, dst); print('installed', dst)
        os.system('fc-cache -f >/dev/null 2>&1')
    elif a.command == 'themes':
        from .theme import THEMES
        for f in sorted(os.listdir(THEMES)):
            print(os.path.splitext(f)[0])


if __name__ == '__main__':
    main()
