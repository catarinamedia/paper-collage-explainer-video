# paper-collage-explainer-video

Make cut-paper collage explainer videos from a text file. You write what each page says and what's on it; the toolkit builds the paper pages, animates every element in on the word that names it, writes the handwriting on with a pen, tears each page away into the next, adds paper sounds and music, and masters the sound to −14 LUFS.

![Four pages of the demo](docs/demo-pages.jpg)

The demo above is [`examples/demo/project.yaml`](examples/demo/project.yaml): 30 seconds, no narration. The captions carry the story. Watch it: [`examples/demo/demo.mp4`](examples/demo/demo.mp4).

## What it does

- **Paper made in code.** Torn edges, ruled, grid, dotted and kraft papers, tape, paper grain, and soft two-layer shadows like paper lying on paper. No image files needed.
- **Pages in layers.** Every page gets a finished backdrop: gradient and pattern, scraps peeking in from the edges, a big sheet. On top go your titles, handwritten notes and labels, props, paper pieces and your own images as die-cut stickers.
- **The words are the timeline.** Each element enters on its cue word, from a narration (transcribed with faster-whisper) or, without one, from the captions read at a natural pace.
- **Motion that feels like paper.** Elements slide, drop, pop or settle into place; handwriting is written on line by line; the camera drifts gently toward what's new; pages tear in two and fly apart into the next one.
- **Sound.** One paper sound per element (taps, whooshes, a pen scribbling, a rip for each tear), music that dips under the voice, and a master at −14 LUFS / −1.5 dB true peak.
- **Themes.** Colours, papers and fonts live in a small YAML file: `neutral` (kraft and cream, the default), `ocean`, `sunny`, or your own.
- **Vertical and square too.** The same project renders as a vertical video for Shorts, Reels and TikTok and a square one for feeds. Each page is laid out again inside the area no app button covers, and `check` lists anything outside it, under the captions or too small to read on a phone.

## Quick start

```bash
# system tools: FFmpeg and librsvg
brew install ffmpeg librsvg            # macOS
sudo apt install ffmpeg librsvg2-bin   # Debian / Ubuntu

pip install -r requirements.txt
python -m collage fonts                 # installs Hanken Grotesk and Caveat (open-licensed, from Google Fonts)

python -m collage stills examples/demo/project.yaml   # every page, fully built, as PNGs to review
python -m collage render examples/demo/project.yaml   # the finished video, with sound
```

## A project file

```yaml
theme: neutral
music: auto                  # an original bed made in code, a path to your track, or none
pages:
  - seed: 3                  # changes the backdrop's arrangement
    say: "Before email, every message was a piece of paper with a long way to go."
    elements:
      - title: "HOW A LETTER TRAVELS"
        at: [960, 250]
        rot: -2
      - prop: envelope
        at: [700, 580]
        w: 440
        tape: top
        cue: message         # enters on this word
      - label: "a long way to go"
        at: [1340, 700]
        cue: long
```

With narration, add `voice: voice.wav` and `words: voice.words.json` (made with `python -m collage words voice.wav`); each page's `say` is then matched to the recording, word for word.

The full format, every element and prop, themes and motion: [`docs/project-format.md`](docs/project-format.md). How it works inside: [`docs/how-it-works.md`](docs/how-it-works.md).

## Vertical and square cuts

![The demo in vertical and square](docs/demo-formats.jpg)

```bash
python -m collage stills project.yaml --format vertical --guides      # review, with the safe area drawn
python -m collage check project.yaml                                  # problems in every format
python -m collage render project.yaml --format all                    # landscape, vertical and square
python -m collage render project.yaml --format vertical --pages 3-5   # a short made from pages 3 to 5
```

Pages are re-laid out automatically; any page can be laid out by hand for a format with a `vertical:` or `square:` block on its elements. Safe areas, the layout rules and cutting shorts: [`docs/formats.md`](docs/formats.md). Which file goes to which platform and how to write the posts: [`docs/posting.md`](docs/posting.md).

## Props

`envelope`, `stamp`, `ticket`, `polaroid`, `star`, `arrow`, `phone`, `card`, `coin`, `bubble`, `bulb`, `magnifier`, `pin`, `clock`. All are drawn in code in a flat cut-paper style and coloured by the theme. For anything else, use your own picture as a sticker: `sticker: images/teapot.png` (a PNG with transparency gets a white die-cut edge).

## Workflow tips

- Review stills before rendering: `stills` takes seconds, a render about a minute and a half per minute of video. For vertical and square, add `--guides` and run `check`.
- Fix a page once: every format is made from the same page, so a fix shows up in all of them.
- One idea per page. If a page needs more than four or five elements, it's two pages.
- Titles on paper read best flat and without a full stop.
- Keep cue words distinct within a page, so each element lands on the right one.
- For fitting real music to the video's length, see [music-edit-tools](https://github.com/catarinamedia/music-edit-tools).

## Licence

MIT, see [LICENSE](LICENSE). The fonts it installs are under the SIL Open Font License. The demo's music is generated by the toolkit itself.

Made by [catarina.media](https://catarina.media).
