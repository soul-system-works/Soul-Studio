# Craft rules — script & storyboard stages

Distilled from `docs/research/short-form-explainer-craft.md` (every rule is
sourced there; F-numbers refer to its findings, Q-numbers to the decision
ledger's recorded rework). The mechanical half of these rules lives in
`lint.py`; this page is the judgment half — apply it while writing, don't
rediscover it at the draft watch. That is the point (Q24): the pilot spent
multiple draft cycles re-deriving what is written below.

## Script stage — beats

1. **Every beat serves the mission.** The mission is Q1's adoption decision:
   "does this help a developer decide?" A beat that is interesting but doesn't
   serve it gets cut — weeding is worth more than any polish (F10, F31).
2. **Pretrain the shape.** Name the parts — command, modes, where things land —
   before walking any one path. Viewers who know the parts can spend attention
   on the mechanism (F9; the Q21→Q22 restructure re-derived this over two
   draft cycles).
3. **One idea per beat, ~6–10 s each.** A 35–45 s video carries 4–6 beats plus
   hook and close (F8 — segmenting is the largest measured effect in the
   multimedia-learning program).
4. **Step-wise content gets identical, repeated beats.** Same layout, same
   rhythm, different content — the repetition teaches the instrument's shape
   (F20; Q22's three tag beats).
5. **Motion must show a mechanism step.** Ask of every beat: *what moves from
   where to where, and why?* No answer → the beat is a static plus a signal,
   not an animation. Animated slides are the recorded failure mode (F18; Q14 —
   the pilot's largest rework).
6. **Shorter wins, and succinct is planned.** Over budget → cut beats at this
   stage, never compress them later; "rushed-unclear" is the other ditch (F17;
   Q16).

## Storyboard stage — timing and motion

7. **Declare the timeline.** New custom scenes declare `timeline:` (per-element
   enter/exit). Undeclared timing is unchecked timing — the linter can only
   protect what the storyboard states (F2/F15/F16 enforcement rides on it).
8. **Protect the read window.** While a text is being read, nothing else
   enters — unless it IS the thing the text describes, declared with `with:`.
   Eyes reading are eyes not watching (F15; Q18's three rounds started here).
9. **At most 4 things moving or appearing at once; prefer fewer.** Dim what
   isn't active; group what moves together so it reads as one (F16; Q22's
   lit-row pattern is the fix in the wild).
10. **Words sit next to what they describe** — inside the graphic, never in a
    separate zone the eye must shuttle to (F12; Q22 draft4 re-derived it).
11. **Text and the motion it describes run together, not queued** (F13; Q16's
    amendment — motion overlaps reading instead of waiting behind it).
12. **Text lands on beat boundaries.** Never straddle a visual cut; never
    remove a line right after one (F6; Q18's settled exit pattern).
13. **Aim for ≤2 lines, ~42 characters per line, per text block.** A subtitle
    norm; our canvas is looser, so treat it as a smell threshold, not a wall
    (F4; Q22 draft4's two-line cap).
14. **A scene boundary is a memory wipe — spend one only when you mean it.**
    If the next beat reuses an element, stay in the scene and transform;
    keep orienting context pinned, never re-established (F21; Q21/Q22).
15. **Motion is slow, schematic, annotated.** Arrows, highlight, one lit term
    per beat direct the eye to the change; unannotated motion is unperceived
    motion (F19, F11; Q20).
16. **Exits are faster and simpler than enters** (F24; re-found by taste twice
    — Q18, Q22 draft4).
17. **Easing has roles.** Decelerate in, accelerate out, smooth for on-screen
    moves; linear only for non-spatial change. Manim's default `smooth` is the
    on-screen role — enters and exits deserve their own curves (F23).
18. **Stagger is declared, never inherited.** Every `Create`/`LaggedStart`
    states `lag_ratio` explicitly — Manim ships three different defaults for
    the same intent (F25; Q19's redraw incident; lint-enforced).
19. **Manim identity traps.** `Transform(a, b)` keeps *a* on stage wearing b's
    shape — reference the survivor (F27). `.animate` interpolates start→end
    states, it does not perform the method — a 180° rotation degenerates; use
    `Rotate` (F28). One `play()` owns one mobject's motion; attachments ride
    updaters, not parallel animations (F29).
20. **Nothing flashes more than three times per second** — WCAG 2.3.1; the
    glow theme makes pulsing filaments likely, so this backstop is load-bearing
    (F26).
