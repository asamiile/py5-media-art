Execute `.agents/skills/publish-youtube/SKILL.md` for the works in `$ARGUMENTS` (work names, plus `private` to keep them private):

0. Check that Claude in Chrome is connected. If not, stop before uploading anything and tell the user to run this command in Claude Code
1. Upload as private via `uv run --group publish python scripts/publish.py youtube WORK ...`
2. Turn comments off in YouTube Studio with Claude in Chrome, and check each video
3. Make them public via `uv run --group publish python scripts/publish.py release WORK ... --comments-off` (skip with `private`)
4. Commit `.agents/published.json` and `.agents/TASTE.md` on a branch and push
5. Update the catalog via `uv run python scripts/catalog.py --publish` (skip with `private`)

If no work is named, ask which ones. Never choose them yourself.
