# Posting the videos

What we learned putting one explainer and its cuts on every platform. Platform rules change often: the limits below were checked in December 2026.

## Which file goes where

| Platform | File | Limits worth knowing |
|---|---|---|
| YouTube (main video) | landscape | Set chapters in the description; test thumbnails with Test & Compare. |
| YouTube Shorts | vertical | Vertical or square up to 3 minutes counts as a Short. Links in a Short's description aren't clickable: link the full video with the **Related video** setting instead. |
| Instagram Reels | vertical | At most 5 hashtags. Reels over 3 minutes aren't recommended to people who don't follow you. Links in captions don't work: say "link in bio". |
| TikTok | vertical | Keep text out of the bottom and right edges (the check does this). |
| X | vertical or square | Free accounts can upload up to 140 seconds (2:20): cut longer videos with `--pages`. |
| Bluesky | square or vertical | Up to 10 minutes and 300 MB. |
| Mastodon | square | Big uploads fail on some servers (mastodon.social has had trouble around 68 MB): the square file is the smallest. Add alt text. |
| LinkedIn, Facebook, Reddit | landscape or square | Square fills more of the feed. |

To make a file smaller without changing how it looks at phone size:

```bash
ffmpeg -i video.square.mp4 -c:v libx264 -crf 26 -preset slow -c:a aac -b:a 128k -movflags +faststart video.square.small.mp4
```

## Writing the posts

- **Sound human.** Write like you'd tell a colleague: one plain sentence about what's surprising, then why it matters. No "Unlock", "Dive into" or a wall of emoji.
- **First line first.** Feeds cut the text after a line or two, so the hook goes there.
- **Specific hashtags.** People search for names and topics, not categories: `#SteveJobs #Apple #NFC` find viewers; `#history #video #fyp` don't. Three to five is plenty; Instagram allows five at most.
- **Point to the full video** from every short: in the description on YouTube (and the Related video link on Shorts), "link in bio" on Instagram and TikTok, a direct link elsewhere.
- **Titles** are for YouTube and Reddit: what the viewer will learn, under 60 characters, the key words first.

## Scheduling

- Stagger: the same video on six platforms in the same minute looks automated and splits your attention when comments come in. Space them by 15 to 30 minutes, or post one cut per day.
- Post when your audience is awake. For an audience in the US, late morning to early evening US Eastern time is a safe default; your own analytics will show when your viewers are on.
- Post the shorts after the main video is live, so their links work from the first view.

## After posting

- Give it a week before judging: Shorts and Reels are often shown to new people days later.
- On YouTube, look at the click-through rate (is the thumbnail and title working?) and the average view duration (is the video holding people?). They point to different fixes.
- One video is a sample of one. Consistency over many videos matters more than any single number.
