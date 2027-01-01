# Artwork Conventions

Shared naming, file, and staging rules for py5 media art skills.

## Work Names

- Use concise, evocative 2–4 word `snake_case` names for new concepts (e.g., `vermilion_basalt_faults`, `sashiko_indigo_drift`, `mist_catenary_veil`).
- **Forbidden affixes**: Never prefix names with `kinetic_` and never suffix names with `_2d` or `_3d`. Avoid long 6–8 word academic/scientific jargon chains.
- One work has one name and one picture: no version or pattern suffixes (`_v2`, `_p1`). A new take on an old idea is a new work with its own name.
- Never overwrite an existing past work directory.

## Pure Visual Canvas (Zero Text / Zero Infographic Panels)

- Every sketch must be **100% pure visual media art** across the entire 3840×2160 frame.
- **Strictly forbidden on canvas**: `py5.text()`, title headers, footer captions, `FIG. 01..08` flank cards, telemetry dashboards, color swatch legends, historical timeline tables, oscillogram boxes, museum borders, and central circular compass/goniometer bezels.

## Preview Images

- Save the preview image as `{work_name}.png`. Works made before 2027 may still have `{work_name}_p1.png`; leave those as they are.
- Do not create or commit an unsuffixed `preview.png` for new works.
- `{work_name}.png` must exist before review. Pictures are not committed; they live on Google Drive.

## Work Directory

```text
sketch/
  {work_name}/
    main.py
    *.glsl                   # optional shaders (see shaders.md)
    README.md
    {work_name}.png          # not committed; copied to Google Drive
    {work_name}.mp4          # animation only; not committed, moved to Google Drive
    frames/                  # sequential PNGs, not committed
```

## Staging

Stage only intended files:

- `sketch/{work_name}/` (code, shaders and README; git ignores pictures and videos)
- `sketch/WORKS.md`
- `.agents/TASTE.md`, `.agents/published.json`, `.agents/critic_log.jsonl`, `docs/archive/` (written by the scripts)

Do not stage unrelated pending changes.

## Google Drive Upload

After commit and push, send the work's outputs to Google Drive (stills copied, videos moved) — see `.agents/skills/shared/drive-upload.md`.

## Taste Signal

Nobody rates works by hand. What the user publishes on YouTube or Adobe Stock is the signal; `scripts/taste.py` reads it into `.agents/TASTE.md`.
