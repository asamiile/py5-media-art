---
name: publish-adobe-stock
description: "Prepares finished works for a hand upload to Adobe Stock: collects the video and the still, writes keywords, makes the CSV that fills in title, keywords and category, records the works as published and updates the catalog. Takes one or more work names. Triggers: Adobe Stock, Adobe Stockに登録, Adobe Stockにアップロード"
allowed-tools: Bash, Read, Write
---

# Publish works on Adobe Stock

Adobe Stock has no upload API, and SFTP is not available for this account. So the files are prepared here and the user drags them into the upload page. The command records the works and updates the catalog right away: the user does not have to report the submission.

Publish only works the user named in this request. Never pick works yourself.

## 1. Write the keywords

For each work, look at the still (`sketch/WORK/*.png`; if it is missing, get it with `uv run python scripts/upload_to_drive.py --fetch-still WORK`) and read the README's `Theme`. Write 25 to 40 English keywords into a JSON file in a temporary folder:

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

It checks the videos, leaves out stills under 4 megapixels and works already on Adobe Stock, and prints the folder (`stock/DATE-TIME/`). Do not rename the files afterwards: the CSV finds them by name.

## 3. Record

Record only the works that were prepared, not those listed under "Not completed":

```bash
uv run python scripts/taste.py add adobe_stock WORK [WORK ...]
git branch --show-current   # on main or a merged branch: start chore/publish-$(date +%Y%m%d) from main
git add .agents/published.json .agents/TASTE.md
git commit -m "chore: record WORK as published on Adobe Stock"
git push -u origin HEAD
```

Commit only these two files. Stay on the work's own branch if it is not merged yet.

## 4. Update the catalog

```bash
uv run python scripts/catalog.py --publish
```

If it fails, the rest still stands: report it and go on.

## 5. Hand over

Open the folder with `open FOLDER` and tell the user:

1. Drag the videos and stills (not the CSV) into https://contributor.stock.adobe.com/jp/uploads and wait until all of them are processed
2. Upload `adobe_stock.csv` with the CSV button on that page. It finds the files by name, so use the files of this folder
3. Set what the CSV cannot: no recognizable people or property for every file, file type イラスト for stills
4. Check and submit

Also say whether the record was pushed and the catalog updated, and what was not completed. The folder can be deleted after the upload; ask before deleting it.

To prepare a recorded work again, add `--again` to the command in step 2.
