# Vertical and square cuts

One project makes three videos. You write each page once, on the 1920 × 1080 canvas, and the toolkit lays it out again for the other shapes:

| Format | Size | For | Safe area (x0, y0 → x1, y1) |
|---|---|---|---|
| `landscape` | 1920 × 1080 | YouTube, websites, presentations | 70, 50 → 1850, 1030 |
| `vertical` | 1080 × 1920 | YouTube Shorts, Instagram Reels, TikTok, Stories | 70, 250 → 930, 1500 |
| `square` | 1080 × 1080 | feeds, LinkedIn, Mastodon, Bluesky, X | 60, 60 → 1020, 1020 |

![The demo in vertical and square](demo-formats.jpg)

```bash
python -m collage stills project.yaml --format vertical --guides   # review: the safe area is drawn in pink
python -m collage check project.yaml                               # problems in every format, listed by page
python -m collage render project.yaml --format vertical            # project.vertical.mp4
python -m collage render project.yaml --format all                 # all three
python -m collage render project.yaml --format vertical --pages 3-5  # a short from pages 3 to 5: project.vertical.p3-5.mp4
```

A project can set its default with `format: vertical` at the top.

## The safe area

On a phone, the app draws over your video. Shorts, Reels and TikTok put the search bar and tabs over the top ~250 px, the like, comment and share buttons down the right ~150 px, and the account name, the post's text and the music line over the bottom ~420 px. Anything there is hidden or hard to read, so on vertical every element and the caption stay inside 70, 250 → 930, 1500. Captions are centred in the safe area, not the screen, so they clear the buttons.

## How a page is re-laid out

For vertical and square, each page is fitted into the safe area, minus the band its caption takes. Two layouts are tried and the one that lets everything be biggest wins (up to 1.3× the landscape size):

- **Fit:** the landscape arrangement, scaled as one picture. Wins when the page is already compact.
- **Stack:** titles stay on top, and groups that sat side by side go one under the other, left group first. Elements whose horizontal extents overlap form a group, so a stamp on an envelope, or a label under a prop, stays with it.

Text size, prop width, paper size and stickers scale together, so nothing changes its proportions. The backdrop is drawn for each canvas, not cropped.

## When to lay a page out by hand

The automatic layout keeps everything inside the safe area and readable, but it can't know meaning: an arrow pointing right still points right when its target moves underneath. For such a page, give its elements a block named after the format. Its values replace the landscape ones for that format only:

```yaml
- prop: arrow
  at: [930, 470]
  w: 230
  rot: 6
  vertical: {at: [540, 900], rot: 90}     # points down to the envelope below it
- prop: envelope
  at: [1270, 540]
  w: 430
  vertical: {at: [500, 1150], w: 520}
```

As soon as one element on a page has a `vertical:` block, that page is laid out by hand in vertical: every element uses its `vertical:` values where it has them, and its landscape values otherwise. Other pages are still laid out automatically. Coordinates are on the format's own canvas (1080 × 1920 for vertical).

## The check

`check` lays every page out in every format and reports:

- an element that goes more than 4 px outside the safe area;
- an element that overlaps the caption;
- text smaller than reads comfortably on a phone (titles, labels and notes below 40 px on vertical, 32 px on square, 26 px on landscape).

Fix by moving or enlarging the element, splitting the page in two, or laying that page out by hand. Run it after every change: a fix to a page fixes it in every format at once, because there is only one page.

## Cutting a short from a longer video

- `--pages` keeps only those pages, in order. With narration, the voice is moved so the short starts at its first page's words; the music and paper sounds are made for the cut.
- The first two seconds decide whether people keep watching. Start the short on the page with the most surprising line, not the introduction. If the order matters, make a small project file for the short that reuses the same pages.
- Keep most shorts under 60 seconds. YouTube counts vertical or square videos up to 3 minutes as Shorts.
- End on a page that says where the full video is ("The whole story is on our channel"), with `hold: 2.5` so it can be read.

## Review before rendering

1. `stills --format all --guides` and look at every page in every format, at phone size.
2. `check`: no problems.
3. Render, then watch the vertical one on a phone, with the sound on and off (most people watch muted at first: the captions must carry it).
