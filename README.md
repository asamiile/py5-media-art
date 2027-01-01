## Media Art Works

### Generate Art Works

- Install ffmpeg (once)

```bash
brew install ffmpeg
```

- Run a Sketch

```bash
uv run python sketch/{work_name}/main.py
```

- Check Portfolio Diversity & Anti-Bias Rules

```bash
uv run python scripts/check_diversity.py plan              # 5-axis diversity prescription for the next work
uv run python scripts/check_diversity.py check {work_name} # audit a sketch against naming/template/palette bias
```

- Learn from the Works You Publish

Works you publish become the quality bar for new ones; there is nothing to rate by hand. The creation command checks the YouTube playlist by itself, at most once a day (needs `yt-dlp`). Adobe Stock refuses scripts, so works published only there are recorded with a command:

```bash
uv run python scripts/taste.py sync                          # check YouTube now
uv run python scripts/taste.py add adobe_stock {work_name}   # works published only on Adobe Stock
uv run python scripts/registry.py search lichen terrace      # has a similar work been made?
```

- Autonomous artwork creation via Claude Code / Antigravity

Open this repository and run:

```
/create-video-artwork              # 1 work: video (15-30s @ 60fps) + still
/create-video-artwork image        # still only
/create-video-artwork video 3      # video only, 3 works
/create-video-artwork loop         # until stopped
/create-video-artwork lite         # lightweight mode for slow proxy routes (e.g. NVIDIA API)
```

Options can be combined in any order, for example `image 5 lite`.

### Automation Pipeline

What `/create-video-artwork` does for each work. The full definition is in [.agents/skills/shared/workflow.md](.agents/skills/shared/workflow.md).

```mermaid
flowchart TD
    A[Taste check<br/>what was published?] --> B[Diversity prescription<br/>genre, composition, motion, palette]
    B --> C[Planner<br/>Creative Brief]
    C --> D[Artist<br/>main.py]
    D --> E[Check and render<br/>still / video]
    E --> F{Critic<br/>compare with published works}
    F -- revise, max 2 --> D
    F -- still not good enough --> G[Shelve<br/>log and discard]
    F -- approve --> H[README and WORKS.md]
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
| Check and render | Rejects banned layouts and names before rendering; blank frames and sudden flashes after | `scripts/check_diversity.py check`, `scripts/check_output.py` |
| Review | Compares the work with published ones; revises it up to 2 times (1 with `lite`), then approves or shelves it | `critic` skill |
| Document | Writes the work's README, registers it, and archives old entries to `docs/archive/` | `scripts/registry.py archive` |
| Commit and upload | Pushes to `feature/works-YYYYMMDD`, then sends the outputs to Google Drive | `scripts/upload_to_drive.py` |
| Contribute | If the work needed a reusable algorithm that [logic-lab](https://github.com/asamiile/logic-lab) lacks, opens a pull request there with an example, README, test and manifest entry. logic-lab checks, reviews and merges it automatically, and reports to Discord | `contribute-logic-lab` skill |

Everything up to the upload is automatic. Choosing works stays with you. Publishing the chosen ones on YouTube is one command, `/publish-youtube` (see "Publish on YouTube"); Adobe Stock is done by hand or with Claude Desktop.

### Shaders (optional)

Sketches can use GLSL shaders via `lib/shaders.py` (finishing pass: bloom, tone map, grain; GPU fragment-shader fields). Requires the `P2D`/`P3D` renderer and py5 >= 0.10.11a0. Check that shaders work on this machine:

```bash
uv run python scripts/check_shaders.py
```

### Google Drive upload

Finished outputs go to Google Drive, one folder per work: stills are copied (they stay in the repository), videos are moved (the local copy is deleted after a checksum-verified upload). The artwork skills run this automatically after commit & push.

```bash
brew install rclone
rclone config create gdrive drive scope=drive   # Log in to Google Drive in the browser
cp .env.example .env                            # then set PY5_UPLOAD_REMOTE
```

| Variable | Description |
| --- | --- |
| `PY5_UPLOAD_REMOTE` | Upload destination (e.g. `gdrive:Media/py5-media-art`). No upload if unset |
| `PY5_UPLOAD` | Set to `0` to skip uploading |
| `PY5_UPLOAD_TRANSFERS` | Parallel uploads (default `8`) |
| `PY5_UPLOAD_CHUNK_SIZE` | Drive upload chunk size (default `64M`; uses this much memory per parallel upload) |

```bash
uv run python scripts/upload_to_drive.py {work_name}          # upload one work
uv run python scripts/upload_to_drive.py --all                # move every video left in sketch/
uv run python scripts/upload_to_drive.py --fetch {work_name}  # download a work's videos back
```

rclone's shared client ID is being retired in 2026. Create [your own client ID](https://rclone.org/drive/#making-your-own-client-id) and set it with `rclone config update gdrive client_id=... client_secret=...`.

### Publish on YouTube

```bash
/publish-youtube {work_name} [...]          # publish with comments off
/publish-youtube {work_name} [...] private  # stop before making them public, to check them first
```

1. Uploads the video from Google Drive as **private**, with the title from the work name and the description from `Theme` in the work's README, and adds it to the "Generative Art" playlist
2. Turns comments off in YouTube Studio with Claude in Chrome. The API cannot do this, and uploads through it ignore the channel's default
3. Makes the video public

Uploads are recorded in `.agents/published.json`, so nothing is uploaded twice, and public works are learned from. The API allows 100 uploads a day. The command needs Claude in Chrome, signed in to YouTube. Without it, run steps 1 and 3 yourself and turn comments off by hand in between:

```bash
uv run --group publish python scripts/publish.py youtube {work_name} --dry-run       # show title, description and file
uv run --group publish python scripts/publish.py youtube {work_name} [...]           # upload as private
uv run --group publish python scripts/publish.py release {work_name} --comments-off  # make public
```

Setup (once), in the [Google Cloud console](https://console.cloud.google.com/):

1. Create a project and enable **YouTube Data API v3**
2. **Google Auth Platform**: set up the app as **External**, then **publish the app** (while it is in "Testing", the login expires every 7 days). Home page: this repository; privacy policy: [docs/PRIVACY.md](docs/PRIVACY.md); leave the logo empty
3. **Clients**: create an OAuth client of type **Desktop app**, download its JSON, and save it as `~/.config/py5-media-art/client_secret.json`
4. Sign in and choose the channel that owns the playlist:

```bash
uv run --group publish python scripts/publish.py login
```

Google shows an "unverified app" warning, because the app is your own. The login is stored in `~/.config/py5-media-art/`, never in the repository.

### Generate Article

- Generate a Medium draft article for a sketch

```
/write-medium-article {work_name}
```

The generated Markdown file is saved to `medium/`. Paste the contents into Medium's editor to publish.

## License

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## Support

If you find this helpful, consider supporting the work:

[![BuyMeACoffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-ffdd00?style=for-the-badge&logo=buy-me-a-coffee&logoColor=black)](https://buymeacoffee.com/asamiile)


## Author

[Asami.K](https://asami.tokyo/)
