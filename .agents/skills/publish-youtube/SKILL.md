---
name: publish-youtube
description: "Publishes finished works on YouTube with comments off: uploads them as private through the API, turns comments off in YouTube Studio with Chrome, then makes them public. Takes one or more work names, plus `private` to stop before the last step. Triggers: publish on YouTube, YouTubeに公開, YouTubeにアップロード"
allowed-tools: Bash, Read, mcp__claude-in-chrome__*
---

# Publish on YouTube

The YouTube API cannot turn comments off, and uploads through it ignore the channel's default. So comments are turned off in YouTube Studio while the video is still private.

Publish only works the user named in this request. Never pick works yourself.

## 1. Upload as private

```bash
uv run --group publish python scripts/publish.py youtube WORK [WORK ...] --dry-run
uv run --group publish python scripts/publish.py youtube WORK [WORK ...]
```

Read the descriptions in the dry run first. If one is wrong or hard to follow, upload that work alone with `--concept "..."`. Keep the video IDs that the upload prints. A work that is already uploaded as private goes straight to step 2.

## 2. Turn comments off (Claude in Chrome)

1. Open `https://studio.youtube.com/channel/UC6eG0VvnL8hMNnq4jsSTyvw/videos/upload` in a new tab
2. Tick only the uploaded videos. New ones are at the top, marked 非公開 (private). Take a screenshot: the number selected must equal the number of works, and every ticked title must be one of them
3. 編集 → コメント → set コメント to **オフ**. Change nothing else
4. 動画を更新 → tick the acknowledgement → 動画を更新. Wait until the "updating" bar is gone
5. Check each video: open `https://studio.youtube.com/video/VIDEO_ID/edit`, click 詳細設定を表示, and find the button named "コメント オフ"
6. Close the tab

The labels are in English if Studio is set to English (Edit, Comments, Off, Update videos). Find controls by name rather than by position. If Chrome is not connected, Studio asks for a login, or the page does not match these steps, stop: leave the videos private and give the user the links from step 5 to do it by hand.

## 3. Make public

Skip this step if the user asked for `private`. Run it only for videos that passed the check in step 2:

```bash
uv run --group publish python scripts/publish.py release WORK [WORK ...] --comments-off
```

Videos the user uploaded by hand are recorded with `uv run --group publish python scripts/publish.py sync`.

## 4. Report

For each work: the link, public or private, and whether comments are off. List what failed and what is left to do.
