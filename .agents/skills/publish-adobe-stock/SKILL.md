---
name: publish-adobe-stock
description: "Prepares finished works for Adobe Stock: collects the video and the still, writes keywords and makes the CSV that fills in title, keywords and category. The user uploads and submits. Takes one or more work names. Triggers: Adobe Stock, Adobe Stockに登録, Adobe Stockにアップロード"
allowed-tools: Bash, Read, Write
---

# Prepare works for Adobe Stock

Adobe Stock has no upload API, and SFTP is not available for this account. So the files are prepared here and the user drags them into the upload page. Do not work around this in the browser.

Prepare only works the user named in this request. Never pick works yourself.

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

It checks the videos, leaves out stills under 4 megapixels and works already on Adobe Stock, and prints the folder (`stock/DATE-TIME/`). Do not rename the files afterwards: the CSV finds them by name.

## 3. Hand over

Open the folder with `open FOLDER` and tell the user:

1. Drag all videos and stills (not the CSV) into https://contributor.stock.adobe.com/jp/uploads and wait until they are processed
2. Once every file is processed, upload `adobe_stock.csv` with the CSV button on the same page.
3. Fill in what a CSV cannot: for all files, no recognizable people or property; for stills, file type イラスト (illustration)
4. Look everything over and submit

## 4. Record

Once the user says the works were submitted:

```bash
uv run python scripts/taste.py add adobe_stock WORK [WORK ...]
```

The folder in `stock/` is then no longer needed. Ask before deleting it.

## Open problem (2027-01-01)

Adobe Stock refused the CSV ("upload failed", no reason), also after its form was matched to the official sample, and the site then answered 401. Before going on, upload these one by one to find the cause: the official sample itself, one video with title only, the same with keywords and category, then with the still. If all of them work, the empty `Releases` column is the cause.
