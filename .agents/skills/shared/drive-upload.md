# Google Drive Upload

Finished pictures and videos live on Google Drive, not in git: the stills alone were 99% of the repository, and the videos once took ~40 GB.

## Flow

```text
render stills + video → review → commit code + README → upload
                                                           ├─ stills (*.png, *.jpg): copied  (the local copy stays, ignored by git)
                                                           └─ videos (*.mp4, *.mov, *.webm): moved (local copy deleted)
```

Destination: `<PY5_UPLOAD_REMOTE>/<work_name>/` — one Drive folder per work, mirroring `sketch/<work_name>/`.

## Commands

```bash
uv run python scripts/upload_to_drive.py {work_name}          # after commit & push
uv run python scripts/upload_to_drive.py --pending            # committed works whose upload failed (can be combined with a name)
uv run python scripts/upload_to_drive.py --fetch {work_name}  # download a work's videos back (e.g. export-mobile)
uv run python scripts/upload_to_drive.py --fetch-still {work_name}  # download a work's still back
uv run python scripts/upload_to_drive.py --all                # move every video still left in sketch/
uv run python scripts/upload_to_drive.py --enabled            # exit 0 when uploads are configured
```

## Rules

- Upload **after** commit & push, never before review: the Critic and verification steps need the local `{work_name}.mp4`.
- Implementation: `lib/drive_upload.py` (rclone). rclone verifies each upload by checksum and deletes the local video only after success. Videos that `ffprobe` cannot read stay local.
- Settings come from `.env` (gitignored; template in `.env.example`): `PY5_UPLOAD_REMOTE` (e.g. `gdrive:Media/py5-media-art`), `PY5_UPLOAD=0` to disable. Do not hardcode the Drive path in code.
- Tuning: `PY5_UPLOAD_TRANSFERS` (parallel uploads, default 8), `PY5_UPLOAD_CHUNK_SIZE` (Drive upload chunk, default 64M; memory use is about transfers × chunk size).
- When uploads are not configured (no `.env`, rclone missing, remote unknown), the command prints a notice and exits 1. Report it and continue — this is not a workflow failure; the outputs simply stay local, and nowhere else: say so.
- A failed upload exits 1 and lists the files that are only on this computer. The next work sends them again (`--pending`).
- `certificate is not trusted` or `signed by unknown authority`: the agent app sends traffic through its own proxy with its own certificate (Antigravity does). `lib/drive_upload.py` passes the file it names in `SSL_CERT_FILE` on to rclone. If the error stays, run the upload in a normal terminal. Never turn the check off (`--no-check-certificate`).
- Re-running an upload is safe: unchanged files are skipped, changed files are overwritten.
- Never delete files on Drive.
