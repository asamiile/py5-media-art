---
name: create-video-artwork
description: "Autonomously creates py5 media art: by default one work with both a video and a still image. Options choose image only or video only, one work, a number of works or a continuous loop, and a lightweight mode. Covers branch setup, past-work research, implementation, review, commit, push, and upload. Triggers: create video artwork, create artwork, new animation, still image, batch artworks, continuous artworks, lite artwork"
argument-hint: "[image|video] [N|loop] [lite]"
allowed-tools: Bash, Read, Write, Edit
---

# Create Video Artwork Skill

The only creation command. It follows the canonical pipeline in `.agents/skills/shared/workflow.md`.

## Options

All are optional and may come in any order. Plain words work too ("画像のみ", "映像のみ", "3回", "止めるまで", "軽量").

| Option | Values | Default |
| --- | --- | --- |
| **Output** | `image` = still only · `video` = video only · (omitted) = video and still | video and still |
| **Count** | `N` = N works · `loop` = until stopped | 1 |
| **Depth** | `lite` = inline brief and one self-critique, for slow proxy routes | Standard |

```text
/create-video-artwork              # 1 work: video + still
/create-video-artwork image        # 1 work: still only
/create-video-artwork video 3      # 3 works: video only
/create-video-artwork loop         # video + still, until stopped
/create-video-artwork image 5 lite # 5 stills, lightweight mode
```

If an argument matches none of these, say so and ask; do not guess.

## Execution

1. State the resolved options in one line (for example: "Output: video + still, Count: 1, Depth: Standard").
2. Read `AGENTS.md`, `.agents/skills/shared/workflow.md`, `.agents/skills/shared/artwork-conventions.md`, and `.agents/skills/shared/py5-templates.md`.
3. Run the **Pre-Flight Setup** once, then the **Per-Work Iteration Pipeline** once per work.
4. Never commit `.mp4` files or `frames/`; videos are moved to Google Drive by `scripts/upload_to_drive.py`.
