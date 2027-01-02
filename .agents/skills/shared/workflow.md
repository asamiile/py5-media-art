# Canonical Artwork Creation Pipeline

`create-video-artwork` follows this pipeline. Its options set three parameters:

| Parameter | Value | Meaning |
| --- | --- | --- |
| **Output** | video + still (default) | Animation (`15–30s @ 60fps`): `{work_name}.mp4`, with its preview frame as the still `{work_name}.png` |
| | `image` | Still only: `{work_name}.png`, no animation |
| | `video` | Animation; `{work_name}.png` stays on this computer as the thumbnail for review, and is not uploaded |
| **Count** | 1 (default), `N`, `loop` | Number of iterations; `loop` repeats until stopped |
| **Depth** | Standard (default) | Planner → Artist → Critic, max 2 revisions |
| | `lite` | Inline brief and one concise self-critique, max 1 revision, no subagents |

A discarded (still broken) work counts as one iteration, so `N` is the number of attempts. Report both numbers at the end.

---

## Three Layers of Checking

Free work and automatic checks get along only if each check knows what it may decide.

| Layer | Question | Who decides |
| --- | --- | --- |
| **Fault** | Does the picture appear as its author meant it? | `check_output.py`: pass or fail |
| **Promise** | Does it keep the rules the user set? No text, no signature, no dashboard layout, naming, viewer safety | `check_diversity.py`, `safety.py`, Critic: pass or fail |
| **Expression** | Is it good? | The user. The Critic compares and comments, and only sets the order in which the user looks |

- **Intent comes before the check.** A work that means to start empty or to stay almost empty says so in the brief (Intent) and in `main.py`: `INTENT = {"empty_start": "why"}` `"mostly_empty"`, `"mostly_white"`, or `"keeps_depth"` for a 3D picture that means earlier frames to hide new lines. The finding is then listed as `[INTENDED]`. Never add it afterwards to get a broken work through.
- **No work is dropped for its expression.** Not for a low comparison, a repeated subject, an unusual length, color or pace.
- **New checks** are added only for a fault that really happened, never for how a work should look.
- **One work in five is an experiment** (`check_diversity.py plan` names the slot): no taste profile, no comparison, rotation optional.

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
It names the slot, **REGULAR** or **EXPERIMENT**, and suggests where to start. Leave a suggestion when the idea needs it, and say why in the brief:
- **Genre** (rotating across the 7 genre buckets)
- **Composition Archetype** (rotating across the 6 spatial layouts)
- **Motion Archetype** (rotating across the 5 temporal curves; for animations usually `900` to `1800` frames at 60fps)
- **Tonal / Palette Family** (rotating across the 6 full-canvas tonal families)
- **Recently used subjects** (better something else)

### 2. Concept Planning
- **Experiment slot**: do not read `.agents/TASTE.md`. Start from a question the other works never asked.
- **Standard Depth**: Follow `.agents/skills/planner/SKILL.md`. Read `sketch/WORKS.md` (recent works) and `.agents/TASTE.md`, check the idea against all past works with `uv run python scripts/registry.py search <subject> <technique>`, optionally query the `logic-lab` MCP server for specific algorithms, and output a full Creative Brief matching the **Output** option.
- **Lite Depth**: Read `sketch/WORKS.md` and `.agents/TASTE.md`, run the same `registry.py search`, and write a concise inline Creative Brief (work name in 2–4 `snake_case` words, genre/composition/motion archetype, one-sentence visual theme, technique, 3–5 color palette, and differentiation from recent works).

### 3. Implementation
- Implement `sketch/{work_name}/main.py` following `.agents/skills/artist/SKILL.md` and `.agents/skills/shared/py5-templates.md`.
- **100% Pure Visual Canvas**: Zero `py5.text()`, zero `FIG. 01..08` telemetry flank cards, zero central medallions or museum borders, and zero signatures/hanko (落款・印章).
- Use `lib.preview` (`preview_filename`, `maybe_save_exit_on_frame`) for still works or `lib.animation` (`step_animation_frame`) for animations.

### 4. Checks Before Rendering
Verify the promises before spending render time. `[HINT]` lines are questions to the artist, not faults:
```bash
uv run python scripts/check_diversity.py check {work_name}
```
Then draw the first 5 seconds and check them for an empty picture, a white or black moment at the start, and errors:
```bash
uv run python scripts/check_output.py --trial {work_name}
```
Fix any `[FAIL]` and run both again. **Do not start Step 5 before both print `[PASS]`**: the full render takes many minutes. After 3 failed attempts, discard the work as in Step 6.

### 5. Render & Preview Generation
Run the sketch and ensure the process terminates cleanly:
```bash
uv run python sketch/{work_name}/main.py
```
- **Still works**: Verify `sketch/{work_name}/{work_name}.png` (and any `_p2.png`, etc.) exists and is non-blank.
- **Animation works**: Verify `sketch/{work_name}/{work_name}.mp4` and `sketch/{work_name}/{work_name}.png` exist and `frames/` is cleaned up.

Then check the output for blank frames, a white start, sudden flashes and a picture larger than 4K, and fix any `[FAIL]` (the README line is checked again in Step 7):
```bash
uv run python scripts/check_output.py {work_name}
```

### 6. Critique & Viewing Order
- **Standard Depth**: Follow `.agents/skills/critic/SKILL.md`. It answers `FIX` only for a fault or a broken promise; otherwise it returns comments, and one suggestion that would bring the work closer to its own intent. The artist decides whether to take it (up to 2 rounds).
- **Lite Depth**: one concise self-critique with the same questions (up to 1 round).
- **Record the view** with `uv run python scripts/taste.py log` (command in `critic/SKILL.md`). It sets the place in `uv run python scripts/taste.py queue`, the list the user looks through from the top.
- **Discard only what is broken**: if a fault or a broken promise is still there after the last round, log it as `broken`, delete the `sketch/{work_name}/` directory created in this iteration, skip Steps 7 to 9, and go on to Step 10. Every other work goes on to Step 7, however it compared.

### 7. Documentation & Registry Update
- Create `sketch/{work_name}/README.md` using `.agents/skills/shared/readme-template.md`.
- Prepend the work's metadata entry to `sketch/WORKS.md`, with the same fields as the entry above it. Copy `Genre`, `Composition Archetype` and `Motion Archetype` word for word from the prescription: the next rotation and the taste profile read them.
- Run `uv run python scripts/registry.py archive` (moves entries beyond the newest 40 to `docs/archive/`) and `uv run python scripts/check_output.py {work_name}` (must be `[PASS]`).

### 8. Commit, Push & Upload
- Stage only the allowed files (`git add sketch/{work_name}/main.py sketch/{work_name}/README.md sketch/WORKS.md .agents/TASTE.md .agents/published.json .agents/critic_log.jsonl docs/archive`, plus `sketch/{work_name}/*.glsl` if the work has shaders). Pictures, videos and `frames/` are ignored by git: they live on Google Drive.
- Commit (`feat: add {work_name} sketch`) and push to the `feature/works-YYYYMMDD` branch.
- Upload outputs to Google Drive (stills copied, videos moved). `--pending` also sends earlier works again whose upload failed:
  ```bash
  uv run python scripts/upload_to_drive.py --pending {work_name}                # Output: video + still, or image
  uv run python scripts/upload_to_drive.py --pending --videos-only {work_name}  # Output: video
  ```
  If it exits 1, go on with the next work, but name the files that are not on Drive, and the error, at the top of the final report.

### 9. Contribute to Logic Lab (only when something is missing there)
- **Standard Depth**: follow `.agents/skills/contribute-logic-lab/SKILL.md`. If the work's core algorithm is reusable and logic-lab lacks it, add it there in a pull request, which logic-lab reviews and merges automatically. Most works add nothing.
- **Lite Depth**: skip, but name the candidate in the final report.
- If a README line changed here, commit and push it with the work. A failure in this step never undoes the work.
- List every pull request opened there in the final report.

### 10. Next Iteration
- Stop after the requested **Count**. Otherwise start Step 1 for the next work without waiting for user confirmation.
- **Lite Depth**: wait 60–90 seconds first (proxy rate limits).
