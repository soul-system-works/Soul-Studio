# Witness — Soul-Studio

Append-only. Sequential IDs (STUDIO-1, STUDIO-2, …). Re-read the tail before
appending. Entry format follows the imported contract's conventions.

---
ID:           STUDIO-1
WHEN:         2026-08-17 / first session after the split (commit a0dcf73)
WHERE:        videos/render/tests/smoke_test.py; videos/manifest.json vs /mnt/d/Projects/Soul-System
WHAT:         Post-split verification ran clean: smoke test passed all checks
              (byte-identical double render, 7/7 timings, 39.9s <= 60s budget,
              chapters muxed) and all three soul-capture manifest hashes match
              their sources, including upstream SKILL.md.
TYPE:         Council Note
CONSEQUENCE:  none — split confirmed working; closed.

---
ID:           STUDIO-2
WHEN:         2026-08-17 / same session as STUDIO-1
WHERE:        videos/render/ (lint, timing, theme, render, tests);
              .claude/skills/soul-video/; docs/video-pipeline.md Q24-Q27;
              docs/research/short-form-explainer-craft.md
WHAT:         Q24-Q27 landed in one session: sourced craft research, timeline
              lint rules with weighted floors, the brief/interview stage, and
              the theme override cascade. Two adversarial reviews returned
              ACCEPT-WITH-FIXES; all seven actionable findings were fixed with
              the pilot byte-identical throughout (HEAD-worktree diff).
TYPE:         Council Note
CONSEQUENCE:  none yet — the one-shot claim is untested until handoff-resume
              runs the new pipeline; open.

---
ID:           STUDIO-3
WHEN:         2026-08-17 / gate-2 session for handoff-resume (video 2)
WHERE:        videos/soul-system/handoff-resume/ (five drafts);
              .claude/skills/soul-video/SKILL.md storyboard step 5
WHAT:         Gate 2 ran five drafts: two layout rejections exposed that no
              session looked at frames before the Body did (an eyes-on-frames
              step was added to the skill mid-gate); the "not compelling"
              rejection was F18 violated — fades asserting the mechanism.
              Drafts 4-5 rebuilt on chip flights and landed "ok, not great —
              definitely could use human editing."
TYPE:         Felt Wrong
CONSEQUENCE:  one-shot-to-finished-mp4 unproven after five rounds; the Body
              floated a pivot (STUDIO-I001, NLE-editable template output);
              gate 2 open — unresolved.
