# Project format

A project is one YAML file. Positions are on a 1920 × 1080 canvas, `at: [x, y]` is an element's centre, `rot` is degrees clockwise. Vertical and square versions are laid out from it automatically ([formats.md](formats.md)).

## Top level

| Key | Default | What it does |
|---|---|---|
| `theme` | `neutral` | A theme name from `themes/`, a path to your own `.yaml`, or an inline mapping |
| `output` | project name + `.mp4` | Where the video goes (relative to the project file) |
| `fps` | `30` | Frame rate |
| `voice` | none | A narration recording (WAV, MP3, M4A) |
| `words` | none | Word timings for the narration, from `python -m collage words voice.wav` |
| `captions` | on without a voice | Show each page's `say` text on screen, word by word |
| `wpm` | `165` | Reading pace for the captions when there's no voice |
| `music` | `auto` | `auto` (an original bed made in code), a path to your track, or `none` |
| `bpm`, `key` | `96`, `D` | Tempo and key of the `auto` music |
| `format` | `landscape` | The default format: `landscape`, `vertical` (Shorts, Reels, TikTok) or `square`. `--format` overrides it |
| `pages` | | The pages, in order |

## Pages

| Key | What it does |
|---|---|
| `say` | What this page says: the narration's words for this page, or the caption |
| `seed` | Picks the backdrop's arrangement (scraps, sheet angle, tape). Give neighbouring pages different seeds |
| `hold` | Seconds to stay on the page after its last word (default 1.2) |
| `elements` | What's on the page, in order. The first key of each entry says what it is. Any element can carry a `vertical:` or `square:` block with its own `at`, `w`, `size` or `rot` for that format ([formats.md](formats.md)) |

With narration, pages take their words from the recording in order: page 1 gets as many words as its `say` has, and so on. Keep `say` identical to what's spoken.

## Elements

Every element takes `at`, `rot`, `cue` (the word or short phrase it enters on), `enter` (how it enters), `depth` (shadow size, 0–5), `seed` (varies torn edges and tape) and `sound` (override its sound). Without a `cue`, an element enters about half a second after the one before it.

| Element | Example | Options |
|---|---|---|
| `title` | `title: "HOW A LETTER TRAVELS"` | `size` (72), `paper` (colour). Flat lettering on a paper strip; leave out the full stop |
| `label` | `label: "a long way to go"` | `size` (46), `paper`, `tape`. Handwritten, written on with the pen |
| `note` | `note: ["Dear Ana,", "wish you were here!"]` | `w`, `size` (44), `paper` (`lined`, `kraft` or a colour), `tape` (on by default). A string is wrapped to `w` |
| `prop` | `prop: envelope` | `w`, `tape` (`top` or `corners`), plus the prop's own options below |
| `paper` | `paper: {w: 520, h: 300, kind: grid}` | `color`, `kind` (`plain`, `lined`, `grid`, `dots`, `kraft`), `tape`. A torn scrap for the middle layer |
| `sticker` | `sticker: images/teapot.png` | `w`. Your own picture with transparency, given a white die-cut edge |

### Props and their options

| Prop | Options |
|---|---|
| `envelope` | `color` |
| `stamp` | `label` (text at the bottom) |
| `ticket` | `line1`, `line2` |
| `polaroid` | `caption`, `scene` (`sun` or `city`) |
| `card` | `name`, `role` |
| `coin` | `label` (default `$`) |
| `bubble` | `label`, `color` |
| `star` | `color` |
| `arrow` | `bend` |
| `phone`, `bulb`, `magnifier`, `pin`, `clock` | none |

Add your own: write a function `def teapot(theme, w=200, seed=0): return svg, width, height` and add it to `collage.shapes.PROPS`.

### Entrances

| `enter` | Looks like | Default for |
|---|---|---|
| `slide` | Slides in from the nearest edge, settling its angle | props, paper pieces |
| `drop` | Drops in from above with a little bounce | titles |
| `pop` | Grows from half size with a bounce | |
| `place` | Set down by hand: a small twist and lift | stickers |
| `write` | Placed, then the handwriting is written on, line by line | labels, notes |
| `fade` | Fades in | |

### Sounds

Each element makes one sound when it enters: `whoosh` for slides, `tap` for drops and placements, `pop`, and a pen `scribble` while handwriting is written on. Page tears get a `rip`. Use `sound: none` to keep an element quiet.

## Themes

```yaml
name: mine
background: ['#2D6E9E', '#1F5179']      # backdrop gradient, top to bottom
pattern: waves                          # dots, grid, lines, stripes, waves, none
pattern_color: '#FFFFFF'
pattern_opacity: 0.10
papers: ['#FFFFFF', '#E8F1F8', '#D5E6F3']   # scraps and paper pieces cycle through these
accents: ['#F2B134', '#E5604A', '#1F5179']  # props use these
ink: '#14202B'
note_papers: ['lined', '#FFF1B8']
tape: '#F1E7CF'
shadow: '#0A2347'                       # tint of the paper shadows
sheet: '#FFFFFF'                        # the big sheet each page is built on
font_title: 'Hanken Grotesk:style=ExtraBold'
font_text: 'Hanken Grotesk:style=Regular'
font_hand: 'Caveat:style=Regular'
grain: 0.05
```

Fonts are fontconfig names: any font installed on your computer works.
