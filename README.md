# py5 Media Art

Generative video and still works made with [py5](https://py5coding.org/). Claude Code plans, writes, checks and renders them on its own; choosing which ones to publish stays with a person.

- [Commands](#commands)
- [Setup](#setup)
- [Make works](#make-works)
- [Choose works](#choose-works)
- [Publish](#publish)
- [Other tools](#other-tools)

## Commands

Open this repository in Claude Code or Antigravity and run:

| Command | What it does |
| --- | --- |
| `/create-video-artwork` | Makes new works, from the idea to Google Drive |
| `/publish-youtube {work_name}` | Publishes chosen works on YouTube with comments off |
| `/polish {work_name}` | Makes an improved version of an existing work |
| `/export-mobile {work_name}` | Re-encodes a video for phones, landscape and portrait |
| `/write-medium-article {work_name}` | Drafts a Medium article in `medium/` (not committed) |
| `/contribute-logic-lab` | Adds a reusable algorithm to [logic-lab](https://github.com/asamiile/logic-lab) |

## Setup

### Basics

Needs [uv](https://docs.astral.sh/uv/), Java 17 or newer (for py5) and ffmpeg:

```bash
brew install ffmpeg
uv sync
```

Shaders are optional. Check that they work on this machine:

```bash
uv run python scripts/check_shaders.py
```

### Google Drive upload

Finished outputs go to Google Drive, one folder per work. Without this setup, videos stay in `sketch/`.

```bash
brew install rclone
rclone config create gdrive drive scope=drive   # log in to Google Drive in the browser
cp .env.example .env                            # then set PY5_UPLOAD_REMOTE
```

| Variable | Description |
| --- | --- |
| `PY5_UPLOAD_REMOTE` | Upload destination (e.g. `gdrive:Media/py5-media-art`). No upload if unset |
| `PY5_UPLOAD` | Set to `0` to skip uploading |
| `PY5_UPLOAD_TRANSFERS` | Parallel uploads (default `8`) |
| `PY5_UPLOAD_CHUNK_SIZE` | Drive upload chunk size (default `64M`; uses this much memory per parallel upload) |

rclone's shared client ID is being retired in 2026. Create [your own client ID](https://rclone.org/drive/#making-your-own-client-id) and set it with `rclone config update gdrive client_id=... client_secret=...`.

### Publish on YouTube

Once, in the [Google Cloud console](https://console.cloud.google.com/):

1. Create a project and enable **YouTube Data API v3**
2. **Google Auth Platform**: set up the app as **External**, then **publish the app** (while it is in "Testing", the login expires every 7 days). Home page: this repository; privacy policy: [docs/PRIVACY.md](docs/PRIVACY.md); leave the logo empty
3. **Clients**: create an OAuth client of type **Desktop app**, download its JSON, and save it as `~/.config/py5-media-art/client_secret.json`
4. Sign in and choose the channel that owns the playlist:

```bash
uv run --group publish python scripts/publish.py login
```

Google shows an "unverified app" warning, because the app is your own. The login is stored in `~/.config/py5-media-art/`, never in the repository.

## Make works

```
/create-video-artwork              # 1 work: video (15-30s @ 60fps) + still
/create-video-artwork image        # still only
/create-video-artwork video 3      # video only, 3 works
/create-video-artwork loop         # until stopped
/create-video-artwork lite         # lightweight mode for slow proxy routes (e.g. NVIDIA API)
```

Options can be combined in any order, for example `image 5 lite`.

### Automation pipeline

What the command does for each work. The full definition is in [.agents/skills/shared/workflow.md](.agents/skills/shared/workflow.md).

```mermaid
flowchart TD
    A[Taste check<br/>what was published?] --> B[Diversity prescription<br/>genre, composition, motion, palette]
    B --> C[Planner<br/>Creative Brief]
    C --> D[Artist<br/>main.py]
    D --> E[Check and render<br/>still / video]
    E --> F{Critic<br/>broken or not?}
    F -- fix, max 2 --> D
    F -- still broken --> G[Discard<br/>log it]
    F -- keep, with comments and a place in the viewing order --> H[README and WORKS.md]
    H --> I[Commit and push<br/>feature branch]
    I --> J[Upload to Google Drive]
    J --> L[Add a missing algorithm<br/>to logic-lab, if any]
    J --> K[Pick and publish<br/>YouTube / Adobe Stock]
    K -. learned from on the next run .-> A
```

| Step | What happens | Where |
| --- | --- | --- |
| Taste check | Reads the published works from YouTube (at most once a day) into `.agents/TASTE.md` | `scripts/taste.py sync` |
| Diversity prescription | Picks a genre, composition and motion that the last 3 works did not use | `scripts/check_diversity.py plan` |
| Plan | Writes a Creative Brief, after searching all past works for similar ones | `planner` skill, `scripts/registry.py search` |
| Implement | Writes `sketch/{work_name}/main.py` | `artist` skill |
| Check and render | Before the long render: rejects banned layouts and names, and a trial run that stays empty, starts white or stops with an error. After it: blank frames and sudden flashes. The same check stops a faulty video before YouTube | `scripts/check_diversity.py check`, `scripts/check_output.py --trial`, `scripts/check_output.py` |
| Review | Only faults and broken promises (text, signature, naming, safety) are sent back, up to 2 times (1 with `lite`). Expression is not graded: the Critic compares the work with published ones, comments, and sets the order in which you look | `critic` skill, `scripts/taste.py queue` |
| Document | Writes the work's README, registers it, and archives old entries to `docs/archive/` | `scripts/registry.py archive` |
| Commit and upload | Pushes to `feature/works-YYYYMMDD`, then sends the outputs to Google Drive | `scripts/upload_to_drive.py` |
| Contribute | If the work needed a reusable algorithm that [logic-lab](https://github.com/asamiile/logic-lab) lacks, opens a pull request there with an example, README, test and manifest entry. logic-lab checks, reviews and merges it automatically, and reports to Discord | `contribute-logic-lab` skill |

One work in five is an experiment that ignores the taste profile. A work can declare an intended exception, such as an empty start, in `INTENT` in its `main.py`.

### Run the steps by hand

```bash
uv run python scripts/check_diversity.py plan                 # suggestions for the next work
uv run python scripts/registry.py search lichen terrace       # has a similar work been made?
uv run python scripts/check_diversity.py check {work_name}    # name, layout and palette
uv run python scripts/check_output.py --trial {work_name}     # draw the first 5 seconds
uv run python sketch/{work_name}/main.py                      # render the work
uv run python scripts/check_output.py {work_name}             # check the finished files
uv run python scripts/upload_to_drive.py {work_name}          # upload one work
uv run python scripts/upload_to_drive.py --all                # move every video left in sketch/
uv run python scripts/upload_to_drive.py --fetch {work_name}  # download a work's videos back
```

Stills are copied to Google Drive and stay in the repository. Videos are moved: the local copy is deleted after a checksum-verified upload.

## Choose works

```bash
uv run python scripts/taste.py queue        # works you have not chosen from, the most promising first
uv run python scripts/catalog.py            # build catalog/, a local page with every work (not committed)
uv run python scripts/catalog.py --render   # also draw unpublished works that have no image or video (takes hours)
```

The catalog shows an animated preview, the name, the description, and where each work is published. It needs rclone, ffmpeg and img2webp (`brew install webp`). Only new or changed previews are made.

## Publish

### YouTube

```
/publish-youtube {work_name} [...]          # publish with comments off
/publish-youtube {work_name} [...] private  # stop before making them public, to check them first
```

1. Uploads the video from Google Drive as **private**, with the title from the work name and the description from `Theme` in the work's README, and adds it to the "Generative Art" playlist
2. Turns comments off in YouTube Studio with Claude in Chrome. The API cannot do this, and uploads through it ignore the channel's default
3. Makes the video public

The command needs Claude in Chrome, signed in to YouTube. The API allows 100 uploads a day. Without Claude in Chrome, run steps 1 and 3 yourself and turn comments off by hand in between:

```bash
uv run --group publish python scripts/publish.py youtube {work_name} --dry-run       # show title, description and file
uv run --group publish python scripts/publish.py youtube {work_name} [...]           # upload as private
uv run --group publish python scripts/publish.py release {work_name} --comments-off  # make public
uv run --group publish python scripts/publish.py sync                                # record what is public on the channel, also videos uploaded by hand
```

### Adobe Stock

Upload by hand or with Claude Desktop. Adobe Stock refuses scripts, so record what was published there:

```bash
uv run python scripts/taste.py add adobe_stock {work_name}
```

### What publishing teaches

Published works are recorded in `.agents/published.json`, so nothing is uploaded twice. They show new works what you enjoy; they are not a pass mark, and there is nothing to rate by hand. `/create-video-artwork` checks the YouTube playlist at most once a day (needs `yt-dlp`). To check now:

```bash
uv run python scripts/taste.py sync
```

## Other tools

- **Shaders**: sketches can use GLSL through `lib/shaders.py` (bloom, tone map, grain, GPU fragment-shader fields) with the `P2D` or `P3D` renderer. Guide: [.agents/skills/shared/shaders.md](.agents/skills/shared/shaders.md)
- **Work list**: [sketch/WORKS.md](sketch/WORKS.md) holds the newest 40 works, [docs/archive/](docs/archive/) the older ones

## License

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## Support

If you find this helpful, consider supporting the work:

[![BuyMeACoffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-ffdd00?style=for-the-badge&logo=buy-me-a-coffee&logoColor=black)](https://buymeacoffee.com/asamiile)

## Author

[Asami.K](https://asami.tokyo/)
