# How it works

```
project.yaml ─► project.build() ─► pages: backdrop + sprites + entrance times ─► video.render() ─► frames ─► FFmpeg
                     │                                                                                       │
                     └─► sound events, voice regions ─► audio: effects, music (ducked), master ─────────────┴─► MP4
```

1. **Timing** (`timing.py`). The words are the timeline. With narration, the word timings come from faster-whisper. Without one, `paced()` reads the caption text at a natural pace, with pauses after commas and full stops. Each element's `cue` is found among its page's words; elements without one follow the previous element.
2. **Pages** (`elements.py`, `paper.py`, `shapes.py`). Everything is drawn as SVG around (0, 0): torn paper outlines with small irregular teeth, ruled and grid lines clipped to the paper, tape with zigzag ends, props in flat colours with an ink outline. Handwriting and titles are a separate ink layer, so the pen can write it on.
3. **Sprites** (`render.py`). Each element is rasterised once by `rsvg-convert` at its final angle, with its shadow baked in: a tight contact shadow plus a wider soft one, tinted by the theme. The ink is rasterised separately, without a shadow. Paper grain is added to every sprite and the backdrop.
4. **Animation** (`video.py`). For each frame, the page is the backdrop plus every element that has finished arriving (cached), plus the ones still moving (slide, drop, pop, place). The handwriting is revealed rectangle by rectangle at about 520 px a second. The camera pushes in 3.5% over the page, leaning toward the newest element. Page changes tear the old page along a jagged line, with white torn edges, and both halves fly apart. Frames are piped to FFmpeg as raw RGB.
5. **Sound** (`audio.py`, `music.py`). Paper sounds are synthesised from filtered noise: taps, whooshes, pops, a scribble made of short pen strokes, a rip. Element sounds sit low, tears louder. Music is levelled, dipped 10 dB under speech (pauses shorter than 1.5 s stay down), then everything is limited and loudness-normalised in two passes to −14 LUFS, −1.5 dB true peak.

## Formats

`formats.py` sets the canvas (1920 × 1080, 1080 × 1920 or 1080 × 1080) and its safe area. For vertical and square, each page's elements are first built at their landscape size to measure them, then `layout()` tries two arrangements (the whole page scaled as one, or titles on top and side-by-side groups stacked) and keeps the one that lets everything be biggest inside the safe area above the caption. The elements are then built again at their new size, so text stays sharp. The backdrop, the camera, the tear and the slide-in directions all follow the canvas size.

## Speed

On a laptop, stills take a few seconds per page, and a render takes about 1.5× the video's length: most of the time goes into compositing frames. Pages render once and are cached, so long videos scale linearly.

## Extending

- **A new prop:** a function returning `(svg, width, height)` added to `shapes.PROPS`.
- **A new entrance:** add a branch to `video.pose()` returning `(dx, dy, rotation, scale, alpha)` for progress `p`.
- **A new sound:** add a branch to `audio.sfx()` and name it in `sound:`.
- **A new theme:** a YAML file in `themes/`.
