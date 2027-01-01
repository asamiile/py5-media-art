Execute `.agents/skills/publish-youtube/SKILL.md` for the works in `$ARGUMENTS` (work names, plus `private` to keep them private):

1. Upload as private via `uv run --group publish python scripts/publish.py youtube WORK ...`
2. Turn comments off in YouTube Studio with Claude in Chrome, and check each video
3. Make them public via `uv run --group publish python scripts/publish.py release WORK ... --comments-off` (skip with `private`)

If no work is named, ask which ones. Never choose them yourself.
