Execute `.agents/skills/publish-adobe-stock/SKILL.md` for the works in `$ARGUMENTS` (work names):

1. Look at each work and write its keywords
2. Prepare the files and the CSV via `uv run python scripts/publish.py stock KEYWORDS.json`
3. Upload the files up to 10 MB with Claude in Chrome, and ask the user to drag in the larger ones
4. Upload the CSV, fill in what it cannot, and save
5. Submit only when the user says so, then record the works

If no work is named, ask which ones. Never choose them yourself.
