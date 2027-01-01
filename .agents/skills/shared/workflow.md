# Canonical Artwork Creation Pipeline

`create-video-artwork` follows this pipeline. Its options set three parameters:

| Parameter | Value | Meaning |
| --- | --- | --- |
| **Output** | video + still (default) | Animation (`15–30s @ 60fps`): `{work_name}.mp4`, with its preview frame as the still `{work_name}.png` |
| | `image` | Still only: `{work_name}.png`, no animation |
| | `video` | Animation; `{work_name}.png` is kept in the repository only as the thumbnail for review and the registry, and is not uploaded |
| **Count** | 1 (default), `N`, `loop` | Number of iterations; `loop` repeats until stopped |
| **Depth** | Standard (default) | Planner → Artist → Critic, max 2 revisions |
| | `lite` | Inline brief and one concise self-critique, max 1 revision, no subagents |

A shelved work counts as one iteration, so `N` is the number of attempts, not of approved works. Report both at the end.

---

## Pre-Flight Setup (Once per invocation)

1. **Read Shared Conventions**:
   - `AGENTS.md`
   - `.agents/skills/shared/artwork-conventions.md`
   - `.agents/skills/shared/py5-templates.md`
   - `.agents/skills/shared/safety-and-aesthetics.md`
2. **Branch Setup**:
   - Check `git status --short`. If unrelated dirty changes make committing unsafe, stop and report.
   - Create or switch to branch `feature/works-YYYYMMDD` (using today's date). Never commit or push directly to `main`.
   - `.agents/published.json`, `.agents/TASTE.md` and `.agents/critic_log.jsonl` are updated by scripts: changes there are expected, and go into the next commit.

---

## Per-Work Iteration Pipeline

Run the following steps once per work, as many times as **Count** says:

### 1. Taste Check & Diversity Prescription
Check what the user has published since (at most once a day; if YouTube cannot be reached, go on with the existing `.agents/TASTE.md`), then run the diversity analyzer:
```bash
uv run python scripts/taste.py sync --max-age 1
uv run python scripts/check_diversity.py plan
```
Use the output to select:
- **Genre** (rotating across the 7 genre buckets; never repeating the last 3 works)
- **Composition Archetype** (rotating across the 6 spatial layouts)
- **Motion Archetype** (rotating across the 5 temporal curves; for animations, vary duration between `900` and `1800` frames at 60fps — never lock to `720` frames)
- **Tonal / Palette Family** (rotating across the 6 full-canvas tonal families)
- **Banned Subject Tokens** (zero token overlap with the last 10 works)

### 2. Concept Planning
- **Standard Depth**: Follow `.agents/skills/planner/SKILL.md`. Read `sketch/WORKS.md` (recent works) and `.agents/TASTE.md`, check the idea against all past works with `uv run python scripts/registry.py search <subject> <technique>`, optionally query the `logic-lab` MCP server for specific algorithms, and output a full Creative Brief matching the **Output** option.
- **Lite Depth**: Read `sketch/WORKS.md` and `.agents/TASTE.md`, run the same `registry.py search`, and write a concise inline Creative Brief (work name in 2–4 `snake_case` words, genre/composition/motion archetype, one-sentence visual theme, technique, 3–5 color palette, and differentiation from recent works).

### 3. Implementation
- Implement `sketch/{work_name}/main.py` following `.agents/skills/artist/SKILL.md` and `.agents/skills/shared/py5-templates.md`.
- **100% Pure Visual Canvas**: Zero `py5.text()`, zero `FIG. 01..08` telemetry flank cards, zero central medallions or museum borders, and zero signatures/hanko (落款・印章).
- Use `lib.preview` (`preview_filename`, `maybe_save_exit_on_frame`) for still works or `lib.animation` (`step_animation_frame`) for animations.

### 4. Programmatic Anti-Bias Check (Pre-Render)
Verify that the code and work name pass all anti-clustering rules before spending render time:
```bash
uv run python scripts/check_diversity.py check {work_name}
```
Fix any `[FAIL]` items immediately.

### 5. Render & Preview Generation
Run the sketch and ensure the process terminates cleanly:
```bash
uv run python sketch/{work_name}/main.py
```
- **Still works**: Verify `sketch/{work_name}/{work_name}.png` (and any `_p2.png`, etc.) exists and is non-blank.
- **Animation works**: Verify `sketch/{work_name}/{work_name}.mp4` and `sketch/{work_name}/{work_name}.png` exist and `frames/` is cleaned up.

Then check the output for blank frames and sudden flashes, and fix any `[FAIL]` (the README line is checked again in Step 7):
```bash
uv run python scripts/check_output.py {work_name}
```

### 6. Critique & Revision
- **Standard Depth**: Follow `.agents/skills/critic/SKILL.md`. Run `uv run python scripts/check_diversity.py check {work_name}`, inspect the generated preview image (`{work_name}.png`) and code, score all 5 axes, and return `APPROVE` or `REVISE` (up to 2 revisions).
- **Lite Depth**: Perform one concise self-critique using the 5 axes in `.agents/skills/critic/SKILL.md` (up to 1 revision if needed), including the exemplar comparison.
- **Record the verdict** of the final round with `uv run python scripts/taste.py log` (command in `critic/SKILL.md`).
- **Shelve weak works**: if the work is still `REVISE` after the last allowed revision, log it as `shelve`, delete the `sketch/{work_name}/` directory created in this iteration, skip Steps 7 to 9, and go on to Step 10. Never register, commit or upload a work that was not approved.

### 7. Documentation & Registry Update
- Create `sketch/{work_name}/README.md` using `.agents/skills/shared/readme-template.md`.
- Prepend the work's metadata entry to `sketch/WORKS.md`, with the same fields as the entry above it. Copy `Genre`, `Composition Archetype` and `Motion Archetype` word for word from the prescription: the next rotation and the taste profile read them.
- Run `uv run python scripts/registry.py archive` (moves entries beyond the newest 40 to `docs/archive/`) and `uv run python scripts/check_output.py {work_name}` (must be `[PASS]`).

### 8. Commit, Push & Upload
- Stage only the allowed files (`git add sketch/{work_name}/main.py sketch/{work_name}/README.md sketch/{work_name}/{work_name}*.png sketch/WORKS.md .agents/TASTE.md .agents/published.json .agents/critic_log.jsonl docs/archive`, plus `sketch/{work_name}/*.glsl` if the work has shaders). Never stage `.mp4` files or `frames/`.
- Commit (`feat: add {work_name} sketch`) and push to the `feature/works-YYYYMMDD` branch.
- Upload outputs to Google Drive (stills copied, videos moved):
  ```bash
  uv run python scripts/upload_to_drive.py {work_name}                # Output: video + still, or image
  uv run python scripts/upload_to_drive.py --videos-only {work_name}  # Output: video
  ```

### 9. Contribute to Logic Lab (only when something is missing there)
- **Standard Depth**: follow `.agents/skills/contribute-logic-lab/SKILL.md`. If the work's core algorithm is reusable and logic-lab lacks it, add it there in a pull request, which logic-lab reviews and merges automatically. Most works add nothing.
- **Lite Depth**: skip, but name the candidate in the final report.
- If a README line changed here, commit and push it with the work. A failure in this step never undoes the work.
- List every pull request opened there in the final report.

### 10. Next Iteration
- Stop after the requested **Count**. Otherwise start Step 1 for the next work without waiting for user confirmation.
- **Lite Depth**: wait 60–90 seconds first (proxy rate limits).
