---
name: publish-adobe-stock
description: "Puts finished works on Adobe Stock: collects the video and the still, writes keywords, makes the CSV, uploads and fills in the form with Claude in Chrome. The user drags in files over 10 MB and decides on the submission. Takes one or more work names. Triggers: Adobe Stock, Adobe Stockに登録, Adobe Stockにアップロード"
allowed-tools: Bash, Read, Write, Skill, ToolSearch, mcp__claude-in-chrome__*
---

# Publish works on Adobe Stock

Adobe Stock has no upload API, and SFTP is not available for this account. So the files are prepared here and go through the upload page in the user's Chrome.

Publish only works the user named in this request. Never pick works yourself.

## 1. Write the keywords

For each work, look at the still (`sketch/WORK/*.png`) and read the README's `Theme`. Write 25 to 40 English keywords into a JSON file in a temporary folder:

```json
{"work_name": "keyword one, keyword two, ..."}
```

- Most important first: what a buyer sees (subject, shapes, colors, mood), then use (background, wallpaper, motion graphics), then style (generative art, abstract)
- Only what is visible. No algorithm names nobody searches for, no artist, brand or person names
- `loop` or `seamless` only if the video really loops

## 2. Prepare the files

```bash
uv run python scripts/publish.py stock KEYWORDS.json
```

It checks the videos, leaves out stills under 4 megapixels and works already on Adobe Stock, turns stills over 10 MB into JPEG, and prints the folder (`stock/DATE-TIME/`) and two lists: what Claude uploads and what the user drags in. Do not rename the files afterwards: the CSV finds them by name.

## 3. Upload

The skill `adobe-stock-upload:adobe-stock-upload` (a plugin of the user) knows the upload page: read it with the Skill tool for the login check, the upload and the hints on clicking. Where it differs, this file wins:

| | Here |
|---|---|
| Files | the folder from step 2, not `sketch/` or `_p1.png` |
| Title, keywords, category | from the CSV, do not click the suggested keywords |

1. Open https://contributor.stock.adobe.com/jp/uploads in Claude in Chrome. If the user is not signed in, stop and ask them to sign in
2. Upload the files listed under "Claude uploads", less than 10 MB per call. Check that none is there already, so nothing is uploaded twice
3. If there are files under "Drag in by hand", open the folder with `open FOLDER`, name them, and wait until the user says they are in. Never shrink a video to fit the limit

Without the plugin or Claude in Chrome, ask the user to drag in all files, and go on.

## 4. Fill in

1. Wait until every file is processed: the CSV only reaches files that are there
2. Upload `adobe_stock.csv` with the CSV button, reload after a while, and check title, keywords and category of each file
3. Set what the CSV cannot, checking the original file name in the panel first: for every file, recognizable people or property いいえ; for stills, file type イラスト
4. Save with 作品を保存

If the CSV is refused, fill in title, keywords and category by hand in the form, with the values from the CSV.

Stop and tell the user if the site shows an error, a sign-in page, 401 or a robot check. Do not retry or work around it.

## 5. Submit and record

Do not press the button that submits for review (審査に提出). Tell the user what is ready, and ask whether to submit. Submit only on a clear yes, and only these files; leave any agreement or statement the site asks for to the user.

Once the works were submitted:

```bash
uv run python scripts/taste.py add adobe_stock WORK [WORK ...]
```

Commit `.agents/published.json` and `.agents/TASTE.md` on a branch and push. The folder in `stock/` is then no longer needed. Ask before deleting it.
