---
name: publish-youtube
description: "Publishes finished works on YouTube with comments off: uploads them as private through the API, turns comments off in YouTube Studio with Chrome, then makes them public, commits the record and updates the work catalog. Takes one or more work names, plus `private` to stop before the last step. Triggers: publish on YouTube, YouTubeに公開, YouTubeにアップロード"
allowed-tools: Bash, Read, mcp__claude-in-chrome__*
---

# Publish on YouTube

The YouTube API cannot turn comments off, and uploads through it ignore the channel's default. So comments are turned off in YouTube Studio while the video is still private.

Publish only works the user named in this request. Never pick works yourself.

## 0. Check the browser first

Tested in Claude Code with Claude in Chrome. Before any upload, load the `mcp__claude-in-chrome__*` tools and call `tabs_context_mcp` with `createIfEmpty: true`. If the tools are missing or Chrome does not answer, stop here: upload nothing, and tell the user to run `/publish-youtube` in Claude Code with Claude in Chrome connected. Other agent apps (Antigravity) cannot do step 2, and would leave private videos behind. Do not use another browser connection instead.

## 1. Upload as private

```bash
uv run --group publish python scripts/publish.py youtube WORK [WORK ...] --dry-run
uv run --group publish python scripts/publish.py youtube WORK [WORK ...]
```

Read the descriptions in the dry run first. If one is wrong or hard to follow, upload that work alone with `--concept "..."`. Keep the video IDs that the upload prints. A work that is already uploaded as private goes straight to step 2.

## 2. Turn comments off (Claude in Chrome)

1. Open `https://studio.youtube.com/channel/UC6eG0VvnL8hMNnq4jsSTyvw/videos/upload` in a new tab
2. Tick only the uploaded videos. New ones are at the top, marked 非公開 (private). Take a screenshot: the number selected must equal the number of works, and every ticked title must be one of them
   Ticking the first one moves the list down, so take a new screenshot before ticking the next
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

## 4. Commit the record

The scripts noted the upload in `.agents/published.json` and updated `.agents/TASTE.md`. New works learn from these files, so they must reach `main`:

```bash
git branch --show-current   # on main: git switch -c chore/publish-$(date +%Y%m%d)
git add .agents/published.json .agents/TASTE.md
git commit -m "chore: record WORK as published on YouTube"
git push -u origin HEAD
```

Commit only these two files. Stay on the work's own branch if it is not merged yet: the record then goes into the same pull request. If that branch is already merged, start a new one from `main`.

## 5. Update the catalog

Skip this step if the user asked for `private`, because the catalog links to the video.

```bash
uv run python scripts/catalog.py --publish
```

It makes previews only for new or changed works and replaces the `catalog` branch on GitHub. It also adds works that were made but not published on YouTube. If it fails, the publishing still stands: report it and go on.

## 6. Report

For each work: the link, public or private, and whether comments are off. Say whether the record was pushed and the catalog updated. List what failed and what is left to do, such as merging the branch into `main`.
