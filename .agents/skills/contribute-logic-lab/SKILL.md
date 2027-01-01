---
name: contribute-logic-lab
description: "Adds a reusable algorithm from a finished work to the logic-lab repository, so that later works can find it through the logic-lab MCP server. Writes the example, README, test and manifest entry, runs the checks, and opens a pull request that logic-lab reviews and merges automatically. Takes a work name. Triggers: add to logic-lab, contribute algorithm, logic-labに追加"
allowed-tools: Bash, Read, Write, Edit, mcp__logic-lab__get_manifest, mcp__logic-lab__search_algorithms
---

# Contribute to Logic Lab

Logic Lab is the algorithm library that the Planner searches. This skill gives back what a work had to build for itself.

Location: `LOGIC_LAB_DIR` from the environment or `.env`, or `../logic-lab` next to this repository. If it is not there, skip this skill and say so.

## 1. Decide

Add an algorithm only if all of these hold. Most works add nothing, and that is a normal result.

- The work was kept (no fault or broken promise left) and uses the algorithm at its core
- **Missing**: no entry in `.agents/art_manifest.json` on `origin/main` covers it (search by algorithm name, by other names for it, and by purpose), and no open pull request does (`gh pr list` in logic-lab)
- **Reusable**: it can be named and explained without mentioning the work, and would serve works that look different
- **Not just a setting**: a new palette, parameter choice or mix of algorithms already listed does not count

At most one per work.

## 2. Write

Work in a separate worktree on a new branch, so that the user's checkout stays untouched:

```bash
git -C {logic-lab} fetch origin
git -C {logic-lab} worktree add -b algorithm/{algorithm-name} {temporary folder}/logic-lab-{algorithm-name} origin/main
```

Read `AGENTS.md` and `CONTRIBUTING.md` in logic-lab first; they win over this file. Then create:

```text
src/logic_lab/{domain}/{algorithm_name}/
├── {algorithm_name}.py   # smallest clear example, 640×480 or 640×360
├── README.md             # short; format in logic-lab's .agents/README_FORMAT_GUIDE.md
└── __init__.py           # empty
tests/test_{algorithm_name}.py
```

- Name it after the algorithm, never after the work. Use an existing domain
- Write a teaching version, not a copy of `main.py`: pure functions for the algorithm, separate from drawing, and `py5.run_sketch()` under `if __name__ == "__main__":` so that tests can import it
- Do not add the work's composition, palette or images
- Cover the edges the documentation promises (empty, flat, negative, from outside): the review looks for them
- Test what makes the algorithm correct (a known answer, or a comparison with brute force), not only that it runs

## 3. Register and check

```bash
cd {worktree}
uv run python .agents/update_art_manifest.py --write
uv run pytest tests/test_{algorithm_name}.py tests/test_mcp_server.py tests/test_update_art_manifest.py -q --no-cov
uv run ruff check src/ tests/ && uv run black --check src/ tests/
```

Then rewrite the generated manifest entry so that it can be found: real `concepts` (with other names for the algorithm), a specific `visual_use`, and `good_for`. Run the example once and look at a frame. If the script added entries for files you did not create, remove those entries.

If a check still fails after one fix, remove the worktree and its branch, and report it. A failure here never blocks or undoes the artwork.

## 4. Open a pull request

Stage only your own files, by path, and open a pull request to `main`. Never push to `main` and never merge it yourself. A branch named `algorithm/*` with a title that starts with `feat: add` is checked, reviewed by Claude and merged by logic-lab's own workflow, which reports to Discord; the rules are in its `README.md`.

```bash
git add .agents/art_manifest.json src/logic_lab/{domain}/{algorithm_name} tests/test_{algorithm_name}.py
git commit -m "feat: add {algorithm name}"
git push -u origin algorithm/{algorithm-name}
gh pr create --base main --title "feat: add {algorithm name}" --body "{what it does, what was missing, how it was tested}"
git -C {logic-lab} worktree remove {worktree}
```

- In the work's README, set **Logic Lab Reference** to `{domain}/{algorithm_name} (added from this work)`
- Report the algorithm, the check results and the pull request link. Do not wait for the merge
- If the workflow later refuses it, its comment says why. Fix it only when the user asks
