"""THE timing constants. Nothing else in the pipeline may hard-code a duration.

Holds are computed from these, not authored: the storyboard carries content and
order, the linter carries the arithmetic. An explicit `hold` may only raise a
scene above its computed minimum, never lower it. See docs/video-pipeline.md.
"""

BASE_HOLD       = 1.5    # s — every scene, before any text
WORD_RATE       = 0.35   # s per word of prose (headings, bullets, outro)
CODE_BASE       = 1.0    # s — extra settle time for code/terminal scenes
CODE_LINE_RATE  = 0.6    # s per visible code/terminal line
TRANSITION_DUR  = 0.4    # s (fade); cut = 0. Not counted against hold
MAX_WORDS_SCENE = 26     # one-idea-per-scene proxy (prose scenes)
MAX_BULLETS     = 4      # per bullets scene
MAX_CODE_LINES  = 12     # per code/terminal scene
WARN_SKILL      = 40.0   # s — lint warning, not failure; the Q16 target
BUDGET_SKILL    = 60.0   # s — hard lint failure
BUDGET_OVERVIEW = 180.0  # s — hard lint failure

# Per-element timing (Q24). The constants above size a whole scene; these size
# what happens INSIDE one — a scene can pass its aggregate read-rate minimum
# while starving a single line. Each is sourced in
# docs/research/short-form-explainer-craft.md; nothing here moves a frame, the
# linter only fails, warns, or passes on them.
PER_TEXT_FLOOR     = 5 / 6  # s — Netflix TTSG: minimum 5/6s per text event (F2)
TEXT_GAP_MIN       = 1.0    # s — BBC Subtitle Guidelines §4.5: gaps under 1s read jerky (F5)
HOLD_CEILING_SLACK = 2.5    # s past read time before a hold reads stalled (Netflix 7s max; Q18) (F3)
ENTER_WINDOW       = 1.0    # s an element counts as "newly appearing" (MOT proxy) (F16)
MAX_MOVERS         = 4      # concurrent movers cap — Pylyshyn multiple-object tracking (F16)
HEAVY_TOKEN_WEIGHT = 2      # words a code-ish token counts as (DCMP: unfamiliar material reads slower) (F7)
