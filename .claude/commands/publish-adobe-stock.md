Execute `.agents/skills/publish-adobe-stock/SKILL.md` for the works in `$ARGUMENTS` (work names):

1. Look at each work and write its keywords
2. Prepare the files and the CSV via `uv run python scripts/publish.py stock KEYWORDS.json`
3. Tell the user how to upload them, and record the works once the user says they were submitted

If no work is named, ask which ones. Never choose them yourself.
