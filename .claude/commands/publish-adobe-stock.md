Execute `.agents/skills/publish-adobe-stock/SKILL.md` for the works in `$ARGUMENTS` (work names):

1. Look at each work and write its keywords
2. Prepare the files and the CSV via `uv run python scripts/publish.py stock KEYWORDS.json`
3. Record the prepared works via `uv run python scripts/taste.py add adobe_stock WORK ...`, commit and push the record on a branch
4. Update the catalog via `uv run python scripts/catalog.py --publish`
5. Open the folder and tell the user how to upload

If no work is named, ask which ones. Never choose them yourself.
