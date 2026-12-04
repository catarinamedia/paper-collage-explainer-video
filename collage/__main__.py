"""Command line.

    python -m collage render project.yaml [-o out.mp4]   the finished video, with sound
    python -m collage stills project.yaml [-o stills/]   every page fully built, as PNGs, to review first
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
    ap.add_argument('command', choices=['render', 'stills', 'words', 'fonts', 'themes'])
    ap.add_argument('path', nargs='?')
    ap.add_argument('-o', '--out')
    a = ap.parse_args(argv)
    if a.command == 'render':
        from .project import make
        print('wrote', make(a.path, a.out))
    elif a.command == 'stills':
        from .project import stills
        for f in stills(a.path, a.out or 'stills'):
            print('wrote', f)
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
