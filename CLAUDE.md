@/mnt/d/Projects/Soul-System/operations/CLAUDE.md

**Register: plain** — plain language: use a Soul or project term only when it
earns its place, gloss it on first use in a session, and introduce vocabulary
gradually. (Other value: `fluent`.)

# Soul-Studio — the explainer-video studio

Split out of Soul-System on 2026-08-17 (this repo's ledger Q23; Soul-System
witness SOUL-177). This repo holds the video PIPELINE and per-video sources;
finished media never live here — mp4s ship to YouTube and release artifacts,
fonts are fetched, renders land in gitignored `videos/out/`.

- **Design contract + decision ledger (Q1–Q23):** `docs/video-pipeline.md` —
  read it before script or storyboard work. The `/soul-video` skill
  (`.claude/skills/soul-video/`) operates the pipeline.
- **Upstream seam:** the skills these videos document live in the Soul-System
  checkout at `/mnt/d/Projects/Soul-System` (override: `SOUL_UPSTREAM_ROOT`).
  Storyboard `inputs:` entries with the `upstream:` prefix resolve there and
  are content-hashed into the staleness manifest. No submodule in either
  direction — sibling checkouts + per-file hashes, by decision (Q23).
- **Render environment:** venv at `~/.cache/soul-video/` (ext4 — heavy IO
  never on /mnt/d). Regression bar:
  `~/.cache/soul-video/venv/bin/python videos/render/tests/smoke_test.py`.
- **Record stores** (`witness.md` · `ideas.md` · `findings/` · `amendments/`)
  live at THIS root per the imported contract; Soul-System-level lessons
  (about gates, instruments, the system itself) go upstream to Soul-System's
  `findings/`.
- **Public-surface rule carries over:** no real project or client names in any
  committed file OR commit message, reviewed case-insensitively before push
  (Soul-System's SOUL-169/175 incidents; the denylist backstop reads
  `.soul/denylist.txt`, per-machine, never committed).
