# Short-form silent explainer craft — research findings

Research pass for Q24 (one-shot authoring: craft rules become checkable, not
prose), 2026-08-17. Every finding is traced to a primary source — the spec,
paper, or documentation that owns the claim — and, where it applies, to the
pilot rework it would have prevented (decision-ledger Q numbers in
`docs/video-pipeline.md`). Claims that could not be verified against a primary
source are marked **UNVERIFIED** rather than dropped or asserted.

**Tags.** **RULE-CANDIDATE** = mechanically checkable; could be enforced in
`lint.py` / `timing.py` (some need the storyboard or builder to *declare* a
number lint can read — noted per finding). **GUIDANCE** = judgment call;
belongs in the `/soul-video` authoring skill's instructions.

**Already mechanically checked** (so these findings don't re-propose them):
per-scene read-rate minimum (BASE_HOLD + WORD_RATE x words, incl. declared
`custom` text vs `duration`), word/bullet/line caps, reveal-step fit, budget +
warn line, explicit holds never below computed minimum, denylist scan, SVG
`<text>` trap, single-file custom builders. The gaps the findings target:
nothing is checked *inside* a custom scene's timeline — per-element timing,
gaps, concurrency, easing, stagger, emphasis count, exit behaviour.

---

## 1. Reading time and text holds (silent on-screen text)

Silent video makes on-screen text the only verbal channel, so subtitle/caption
standards — engineered for "viewer must read this while other things move" —
are the closest published norms.

**F1. The read-rate constant is right: 0.33–0.375 s per word.**
**RULE-CANDIDATE** (already enforced — keep; do not relitigate).
The BBC Subtitle Guidelines, section 4 "Timing": "The recommended subtitle
speed is 160-180 words-per-minute (WPM) or 0.33 to 0.375 second per word", and
4.1 "Target minimum timing": "you should aim to leave a subtitle on screen for
a minimum period of around 0.3 seconds per word (e.g. 1.2 seconds for a 4-word
subtitle)." `timing.py`'s WORD_RATE = 0.35 sits mid-band.
Source: BBC Subtitle Guidelines, https://www.bbc.co.uk/accessibility/forproducts/guides/subtitles/
(the BBC's published editorial standard for its own output; fetched
2026-08-17 — the old bbc.github.io mirror is currently 404).

**F2. Every text element needs its own timing floor — max(≈0.85 s, rate x
words) — not just the scene aggregate.** **RULE-CANDIDATE** (new check:
today a custom scene is linted on total declared words vs total duration, so a
builder can starve one line and lint passes).
Netflix's delivery spec sets a per-event floor and the BBC rate is per
subtitle: "Minimum duration: 5/6 (five-sixths) second per subtitle event."
Rework link: **Q18** — the triage question first held only 1.4 s inside a
passing scene; an element-level floor fails that draft mechanically.
Requires builders/storyboards to declare per-element (or per-beat) text with
its window — an extension of the existing `text:` contract.
Source: Netflix Timed Text Style Guide — General Requirements,
https://partnerhelp.netflixstudios.com/hc/en-us/articles/219375728 (the
binding spec Netflix enforces on all delivery partners).

**F3. Holds also have a ceiling: ~7 s per text event; warn when hold exceeds
read time + ~2.5 s.** **RULE-CANDIDATE** (warn, not fail — mirrors the
WARN_SKILL pattern).
Netflix: "Maximum duration: 7 seconds per subtitle event." A line held far
past its read time reads as stalled.
Rework link: **Q18** — the first revision's ~5 s hold on the question was
called "2–3s too long" at the draft watch; read time (~2 s) + stillness
(~2 s) ≈ 4 s is what draft2 settled on. **Q16** — v1's 51.5 s was "stacked
static holds", i.e. systematic over-holding.
Source: Netflix TTSG (above).

**F4. One text block = at most 2 lines of ~42 characters.** **RULE-CANDIDATE**
(lintable over declared `text:` strings).
Netflix: "2 lines maximum", "42 characters per line for most Latin alphabet
languages"; BBC section 3.3 allows up to three lines for hard cases. The
pilot re-derived this by hand: Q22 draft4's "two-line cap" on example
descriptions.
Rework link: **Q22** (draft4 note).
Sources: Netflix TTSG; BBC Subtitle Guidelines §3.3.

**F5. Leave >= 1.0 s — preferably 1.5 s — of gap between text events; anything
shorter reads jerky.** **RULE-CANDIDATE** (per-beat gap, declarable and
checkable the same way as F2).
BBC §4.5 "Gaps": "you may leave a gap between the subtitles - but this must be
a minimum of one second, preferably a second and a half. Anything shorter than
this produces a very jerky effect."
Rework link: **Q18** (the settled pattern is exactly this: ~2 s stillness,
then self-fade — and the bare 0.4 s scene fade "read abrupt"); **Q22** draft4
(+1 s read per tag beat; exit break re-tuned by hand). A published gap floor
would have set these numbers before the first draft watch.
Source: BBC Subtitle Guidelines §4.5.

**F6. Text changes land on beat boundaries; never straddle a visual cut, and
never vanish right after one.** **GUIDANCE**.
BBC §6.1–6.3: subtitle and shot changes at the same time are "less tiring for
the viewer"; "Avoid creating subtitles that straddle a shot change"; if one
must hang over, "do not remove it too soon after the cut."
Rework link: **Q18** — the beat's fix was moving the exit fade *into* the
builder so text and world leave together, softly.
Source: BBC Subtitle Guidelines §6.

**F7. Weight command/code tokens heavier than prose words in the read-rate
arithmetic.** **RULE-CANDIDATE** (change to `lint._words()`: a token
containing `/`, `.`, `_`, or backticks counts as >= 2 words; exact weight is
ours to calibrate — the weighting *principle*, not the factor, is sourced).
Ground: reading-rate ceilings drop when material is unfamiliar — DCMP
Captioning Key caps presentation at 130/140/160 wpm by audience level (all
below the BBC's 180 verbatim ceiling), and the BBC allows rate adjustment to
match content. `/soul-capture <tag>` is two whitespace words but is read like
six.
Rework link: indirect — **Q16/Q22**: the tag beats gained +1 s each because
chip-plus-ID content read slower than its word count predicted.
Sources: DCMP Captioning Key (presentation rate),
https://dcmp.org/learn/captioningkey/601 (funded by the U.S. Dept. of
Education; the de-facto U.S. educational captioning standard); BBC §4.

---

## 2. Beats, segmenting, and structure (multimedia-learning evidence)

Primary source read in full: Mayer & Moreno (2003), "Nine Ways to Reduce
Cognitive Load in Multimedia Learning", *Educational Psychologist* 38(1),
43–52 — the authors' own summary of the 12-year UCSB experimental program,
with median effect sizes per method (their Table 3). Effect size (ES) here =
standardized difference on problem-solving transfer tests; ~0.8+ is large.

**F8. Segment into bite-size beats: one idea, one-to-two short lines, ~6–10 s
of animation each.** **RULE-CANDIDATE** for the beat-length band (warn when a
declared beat runs under ~4 s or over ~12 s); the *count* stays GUIDANCE.
Segmenting is the largest effect in the program (ES 1.36): "allow time between
successive bite-size segments." Their reference segmentation (Mayer &
Chandler 2001): "Each segment contained one or two sentences of narration and
approximately 8 to 10 sec of animation." Derived arithmetic (ours, not
theirs): a 35–45 s skill video carries 4–6 such beats. Note the pilot
converged on exactly this: Q22's three identical tag beats + hook + close.
Industry "beats per explainer video" norms: **UNVERIFIED** — no primary
source found; every number in circulation traces to marketing pages.
Rework link: **Q16** (v1 "rushed-unclear" when compressed; right-sized beats
are the alternative to both stacking and rushing).
Source: Mayer & Moreno 2003, p. 47 and Table 3.

**F9. Pre-train the shape before the walkthrough: names and roles of the
parts first, causal story second.** **GUIDANCE**.
Pretraining, ES 1.00: "Provide pretraining in names and characteristics of
components" — learners who know the parts can spend capacity on the mechanism.
Rework link: **Q21/Q22** — v1 dove deep into one mode and never showed the
instrument's shape; the accepted restructure (command heading + three tag
lines + pinned store rail *before* the per-tag beats) is pretraining,
re-derived across two draft watches.
Source: Mayer & Moreno 2003, pp. 47–48 and Table 3.

**F10. Weed ruthlessly: interesting-but-extraneous material costs transfer.**
**GUIDANCE** (checkable proxy: every beat maps to one line of the stage-1
brief; a beat with no brief line is presumptively weeded).
Coherence/weeding, ES 0.90: "eliminate interesting but extraneous material to
reduce processing of extraneous material."
Rework link: **Q21/Q22** — the inheritance tail, second/third threads,
terminal replay, and card glide were all cut by hand across drafts; each was
interesting and none served the adopt/don't-adopt decision (Q1).
Source: Mayer & Moreno 2003, p. 48 and Table 3.

**F11. Signal: exactly one emphasized key term per beat.** **RULE-CANDIDATE**
(count emphasis spans — GLOW / t2c / t2w — per beat; fail on >1; already a
project rule, now sourceable and lintable).
Signaling, ES 0.74: "provide cues for how to process the material" — in their
signaled condition, "(a) selecting words by stressing key words … (b)
selecting images by adding red and blue arrows".
Rework link: **Q20** verbatim ("the main word could have emphasis" arrived as
draft-watch feedback; one-term-per-beat was then invented locally — the
literature had it).
Source: Mayer & Moreno 2003, p. 48 and Table 3.

**F12. Place words inside the graphic, next to what they describe — never in
a separate zone the eye must shuttle to.** **GUIDANCE**.
Spatial contiguity/aligning, ES 0.48: separated presentation forces visual
scanning ("incidental processing"); integrated presentation — "the text within
the graphic, next to the elements it is describing" — frees capacity.
Rework link: **Q22** draft4 — example description stacked *below its chip*
(not in a caption zone), chips dock *beside their stores*; both are integrated
presentation, re-derived by hand.
Source: Mayer & Moreno 2003, p. 49 and Table 3.

**F13. Words and the motion they describe run simultaneously, not
sequentially.** **GUIDANCE** (bounded by F15 — the motion that overlaps a
line's read window must be the thing the line describes).
Temporal contiguity/synchronizing, ES 1.30 (8 experiments): successive
presentation forces the viewer to hold one representation in working memory
while waiting for the other.
Rework link: **Q16**'s amendment is this finding: "motion overlaps reading
instead of queueing behind it" — v1 queued them.
Source: Mayer & Moreno 2003, p. 50 and Table 3.

**F14. A silent video is single-channel: on-screen text and animation compete
for the same visual channel — narration's advantages do not transfer.**
**GUIDANCE** (frames every other rule; the operational form is F15).
The modality effect (ES 1.17) works because narration moves words to the
auditory channel; with on-screen text "the eyes receive a lot of concurrent
information, but only some of that information can be selected for further
processing" (split-attention). A fully silent video (Q15) accepts this cost —
so the *visual* channel budget rules (F8, F11, F15, F16) do the work narration
would have done.
Source: Mayer & Moreno 2003, pp. 45–46 (Type 1 overload).

**F15. Protect the read window: while a new text element is being read, no
*essential* new motion starts outside that element's neighbourhood.**
**RULE-CANDIDATE** if beats declare element enter-times and read windows
(then: no other element's enter falls inside a text's window); otherwise the
sharpest single authoring rule in this document.
Direct consequence of F14's split-attention evidence plus F16's tracking
limit: eyes reading are eyes not watching.
Rework link: **Q18** draft1 — the triage question "competed with four live
elements and held 1.4s"; both halves of that failure are this rule.
Source: Mayer & Moreno 2003, pp. 45–46; Pylyshyn & Storm (F16).

**F16. At most 4 concurrently moving / newly appearing independent elements;
prefer fewer, or group them so they move as one.** **RULE-CANDIDATE** (same
declaration mechanism as F15: cap declared concurrent movers at 4, warn at 3).
Multiple-object-tracking (MOT) research: the visual system tracks a small
number of moving objects in parallel. Pylyshyn's own summary: the FINST
theory "postulates a small number (around 4) indexes or pointers that pick out
and stay attached to individual objects in the visual field … and thus allows
them to be tracked"; the canonical experiment tracks 4 targets among 8
identical movers; "MOT capacity increases when objects' speed decreases."
Rework link: **Q18** draft1 (question + four live elements = over budget);
**Q22**'s settled pattern — active row lit, others dimmed, rail never
animated — is capacity management by design.
Sources: Pylyshyn, Z. (2007) "Multiple object tracking", Scholarpedia
2(10):3326, http://www.scholarpedia.org/article/Multiple_object_tracking
(curated by Pylyshyn — the paradigm's originator); original study Pylyshyn &
Storm (1988), *Spatial Vision* 3(3), 179–197 (cited via the Scholarpedia
article; the paper itself is paywalled/mirror-404 — capacity quote above is
from the author's article, not the 1988 abstract).

**F17. Shorter wins, and succinct requires planning up front — length is the
strongest single engagement predictor measured.** **GUIDANCE**.
Guo, Kim & Rubin (2014), 6.9M MOOC viewing sessions: "median engagement time
is at most 6 minutes, regardless of total video length"; the 0–3 minute bucket
"had the highest engagement … 75% of sessions lasted over three quarters of
the video." Their producers' hypothesis, quoted: "it takes meticulous
planning to explain a concept succinctly, so shorter videos are engaging not
only due to length but also because they are better planned."
Rework link: **Q16** (the 35–40 s target is well inside the highest-engagement
bucket — defend it); **Q24/Q26** — the planning-buys-brevity observation is
the empirical case for the interview/brief stage.
Source: Guo, Kim & Rubin, "How Video Production Affects Student Engagement"
(L@S 2014), doi:10.1145/2556325.2566239, pp. 1, 4–5 read (largest published
study of video engagement).

---

## 3. Motion vs static, layering, and when to cut (animation evidence)

Primary source read in full: Tversky, Morrison & Bétrancourt (2002),
"Animation: can it facilitate?", *Int. J. Human-Computer Studies* 57,
247–262 — the standard critical review of animation for explanation.

**F18. Motion earns its slot only when it shows a mechanism step —
fine-grained actions a still frame cannot carry; otherwise use a static plus
a signal.** **GUIDANCE**.
Their Congruence Principle: "The structure and content of the external
representation should correspond to the desired structure and content of the
internal representation." Their survey verdict: apparent animation wins came
from animations carrying "the details of the microsteps … the minute
spatial-temporal actions of components" that the statics lacked (e.g. Park &
Gittelman 1992: "only the animated graphic showed the fine structure").
Animation that merely decorates an assertion adds nothing the evidence
credits.
Rework link: **Q14** — the pilot's largest rework. v1 "passed every machine
check and still read as animated slides … static cards can only *assert* a
mechanism, not show it." This 2002 finding predicts that failure exactly;
stated as a per-beat authoring question ("what moves from where to where, and
why?") it prevents the class.
Source: Tversky et al. 2002, pp. 252–254, 257.

**F19. Apprehension: motion must be slow, clear, schematic, and annotated —
or it will not be perceived.** **GUIDANCE**.
Their Apprehension Principle: "The structure and content of the external
representation should be readily and accurately perceived and comprehended."
Operationally, verbatim: "animations must be slow and clear enough for
observers to perceive movements, changes, and their timing … animations
should lean toward the schematic and away from the realistic … It also may
mean annotation, using arrows or highlighting or other devices to direct
attention to the critical changes and relations."
Rework link: **Q16** ("rushed-unclear"), **Q19/Q20** (draw clarity, one lit
term = annotation), and the theme's schematic filament style is already
compliant.
Source: Tversky et al. 2002, pp. 255–258.

**F20. Discrete concepts get discrete steps — a repeated, identical beat
pattern is the researched form for step-wise content.** **GUIDANCE**.
Verbatim: "people may conceive of [continuous motion] as composed of discrete
steps … the natural way of conveying it is to portray it in discrete steps",
as in pictorial instructions "where each step is portrayed in a separate
frame and the frames are ordered by the sequence of steps."
Rework link: **Q22** — the Body's restructure ("three IDENTICAL per-tag
beats … teaches the instrument's SHAPE") is this form; the literature would
have proposed it before draft 3.
Source: Tversky et al. 2002, p. 256.

**F21. Coexist-and-transform when the next beat reuses an element; hard-cut
only at idea boundaries; keep orienting context pinned, never re-established.**
**GUIDANCE** — *synthesis*: no single primary source states this rule; it is
the composition of F12 (integrated presentation), F9 (the parts stay
nameable), F6 (changes land on boundaries), and Mayer's representational-
holding cost (holding a vanished element in memory is load, ES rationale
p. 45). Marked accordingly.
Rework link: **Q21** ("the list is made of the world, not shown after it";
a scene boundary would clear the live card), **Q22** ("One scene by
necessity: a scene boundary clears the pinned rail"; stores "never animated
out"). Two rounds of rework re-derived this; as an authoring rule it reads:
*a scene boundary is a memory wipe — spend one only when you mean it.*
Sources: as listed; composition is ours.

---

## 4. Timing/easing/stagger rules that template tools encode (Material Design, WCAG)

Material Design is the strongest *published* motion spec. The m3.material.io
pages are JS-rendered (unfetchable here), so token values were verified
against Google's own shipped implementations of the spec: the Jetpack Compose
Material 3 token file and the Material Components Android motion doc — both
Google-authored primary sources. The absolute milliseconds are UI-scale;
what transfers to a full-frame video canvas is the *structure*: a small fixed
duration vocabulary, easing roles, exits faster than enters, duration scaling
with distance.

**F22. Use a fixed duration-token vocabulary, not per-play improvisation:
short 50–200 ms (small utility), medium 250–400 ms (standard element),
long 450–600 ms (large/complex, full-frame), extra-long 700–1000 ms
(largest).** **RULE-CANDIDATE** (define the tokens in `timing.py`; lint that
builder `run_time`s — visible via AST or a declared beat plan — take token
values, exactly as holds already may only take computed values).
Verified values: DurationShort1–4 = 50/100/150/200, Medium1–4 =
250/300/350/400, Long1–4 = 450/500/550/600, ExtraLong1–4 = 700/800/900/1000
(ms). Guidance rule, verbatim: "duration should increase as the
area/traversal of an animation increases." Manim's default run_time (1.0 s,
verified) sits at the top of the scale — right for stage-size traversals,
wrong as a default for micro-moves.
Rework link: **Q18** — the fixed 0.4 s scene fade "alone read abrupt": 400 ms
is Material's *standard element* range, while a whole-frame change belongs at
long/extra-long — though note the accepted fix was mostly F5's gap, not a
longer fade.
Sources: androidx Compose M3 `MotionTokens.kt`
(https://github.com/androidx/androidx/blob/androidx-main/compose/material3/material3/src/commonMain/kotlin/androidx/compose/material3/tokens/MotionTokens.kt);
Material Components Android `docs/theming/Motion.md`; Manim
`Animation` reference (run_time default).

**F23. Easing has roles: decelerate for enters, accelerate for exits,
standard/emphasized for on-screen moves; linear only for non-spatial change.**
**RULE-CANDIDATE** (AST-lintable in builders: flag `rate_func=linear` on
spatial animations; flag ease-in on enters / ease-out on exits).
Verbatim role assignments (Google's Motion.md): Standard Decelerate — "Easing
used for utility focused animations that enter the screen"; Standard
Accelerate — "… that exit the screen"; Standard — "… that begin and end on
screen." Verified curves: standard cubic-bezier(0.2,0,0,1), standard-
decelerate (0,0,0,1), standard-accelerate (0.3,0,1,1), emphasized-decelerate
(0.05,0.7,0.1,1), emphasized-accelerate (0.3,0,0.8,0.15). Manim's default
`rate_func=smooth` (verified) is a both-ends ease ≈ the "standard" role, and
its docs point at the standard easing list ("Please find a standard list at
easings.net"), so role-correct variants exist in
`manim.utils.rate_functions` (`ease_out_*` enter, `ease_in_*` exit).
Rework link: preventive — the pilot happened to ride Manim's good default;
this pins it against regression.
Sources: Motion.md and MotionTokens.kt (above); Manim rate_functions and
Animation reference, https://docs.manim.community/en/stable/reference/manim.utils.rate_functions.html.

**F24. Exits are faster and simpler than enters.** **RULE-CANDIDATE** (lint:
declared exit/fade-out duration <= the element class's enter duration).
Verified instance in Google's spec code/doc: container transforms default to
"300ms (incoming) and 250ms (outgoing)". The M2-era enter/exit pair
(225 ms/195 ms) circulates widely but the page is JS-dead: **UNVERIFIED**.
Rework link: **Q22** draft4 — "exit break to the outro tightened ~0.8s";
**Q18** — the self-fade exit is deliberately soft-but-brief. The asymmetry
was re-found by taste twice.
Source: Material Components Android `Motion.md` (container transform
durations).

**F25. Stagger is a declared choice, never an inherited default — Manim ships
three different ones.** **RULE-CANDIDATE** (AST-lint: any `Create` on a
multi-submobject group must pass an explicit `lag_ratio`; glow-stack draws
require `lag_ratio=0`; sequential reveals use the storyboard's REVEAL_STEP,
which lint already bounds).
Verified defaults: `Animation.lag_ratio = 0.0`; `Create.lag_ratio = 1.0`
(fully sequential across submobjects); `LaggedStart` defaults to 0.05 — "the
next animation will begin when 5% of the current animation has played." The
same visual intent hits three different timings depending on which class the
author reached for. A published per-item stagger interval in ms (the
"20–50 ms" figure often quoted for list cascades): **UNVERIFIED** — not in
any fetched primary source.
Rework link: **Q19** verbatim — "Create's default lag_ratio=1.0 gave each of
the five stacked copies of a path its own time slice — every line visibly
redrew itself."
Sources: Manim reference — Animation, Create, LaggedStart pages,
docs.manim.community/en/stable/reference/.

**F26. Nothing flashes more than three times per second.** **RULE-CANDIDATE**
(lint declared pulse/blink frequencies in builders; a glow theme needs this
backstop).
WCAG 2.2 SC 2.3.1, verbatim: "Web pages do not contain anything that flashes
more than three times in any one second period, or the flash is below the
general flash and red flash thresholds." Intent: photosensitive seizure
safety.
Rework link: none — preventive; the luminous-dark theme (Q17) makes pulsing
filaments likely in future videos.
Source: W3C, Understanding SC 2.3.1,
https://www.w3.org/WAI/WCAG22/Understanding/three-flashes-or-below-threshold.html.

---

## 5. Manim CE specifics (official docs, verified verbatim)

**F27. Transform keeps the *source* mobject on stage; ReplacementTransform
keeps the *target* — in a persistent-world scene, always reference the
survivor.** **GUIDANCE** (a wrong-identity bug is silent until an element
"stops responding" beats later).
Verified: `Transform`'s `replace_mobject_with_target_in_scene` defaults so
that "target_mobject is never added and mobject just takes its shape"; the
quickstart states the contrast explicitly ("Transform(mob1, mob2) transforms
the points (as well as other attributes like color) of mob1 into" mob2's).
Rework link: preventive for the **Q22** scene shape — one long scene with a
pinned rail maximizes exposure to identity bugs.
Sources: Manim reference `Transform`; tutorial quickstart "Transform vs
ReplacementTransform", docs.manim.community/en/stable/tutorials/quickstart.html.

**F28. `.animate` interpolates start-state to end-state — it does not perform
the method; use the dedicated animation for paths (Rotate, MoveAlongPath).**
**GUIDANCE** (AST-flaggable: warn on `.animate.rotate` — but the general form
is judgment).
Verified, quickstart verbatim: "When using .animate, Manim actually takes a
Mobject's starting state and its ending state and interpolates the two … The
starting and ending states of a Mobject rotated 180 degrees are the same, so
.animate tries to interpolate two identical objects … consider using
conventional animation methods like … Rotate."
Rework link: none recorded — the class of "motion carries mechanism" beats
(Q14) is exactly where a degenerate interpolation would misrepresent the
mechanism it must show.
Source: Manim quickstart (above).

**F29. One `play()` owns one mobject's motion; updaters maintain
relationships.** Two halves:
(a) **RULE-CANDIDATE** (AST-lintable): never pass two animations of the same
mobject to one `play()` — docs, verbatim: "Passing multiple animations for the
same Mobject in one call to play() is discouraged and will most likely not
work properly" (chain on one `.animate` instead).
(b) **GUIDANCE**: attachments ride updaters, not parallel animations —
"Update functions … are functions that are applied to the Mobject in every
frame"; the documented pattern (`NextToUpdater`) keeps a label pinned
`next_to` a moving dot while a single animation drives the dot.
Rework link: **Q22** draft4's "stamps riding" store glide is pattern (b);
doing it as parallel animations is the documented failure (a).
Sources: Manim reference `Mobject.animate` (warning) and
`Mobject.add_updater`, docs.manim.community/en/stable/reference/manim.mobject.mobject.Mobject.html.

---

## 6. Matt Pocock's `teach` skill — what transfers to a 20–60 s orientation

Source: https://raw.githubusercontent.com/mattpocock/skills/main/skills/productivity/teach/SKILL.md
(the author's own skill file; fetched 2026-08-17). Its frame is interactive
multi-lesson teaching, so most machinery (lesson files, retrieval practice)
does not transfer. What does:

**F30. Orientation is knowledge-acquisition, not skill-building — minimize
difficulty, don't exercise the viewer.** **GUIDANCE**.
The skill splits skills ("effortful retrieval" via feedback loops) from
knowledge (minimize difficulty). A prospective adopter watching 40 s is
strictly in the knowledge lane: benefit-first lines, zero mechanics — which
is Q1's "orient, don't teach" and Q21's "three benefit-first lines" with a
source behind them.

**F31. Tie every element to the viewer's mission, and interrogate the gap
first.** **GUIDANCE**.
The skill anchors all lessons to a MISSION.md and instructs: if the mission is
unclear, "your first job should be to question the user on why they want to
learn this." Transposed: the video's mission is Q1's adoption decision — each
beat must answer "does this help a developer decide?"; and the
question-the-owner-first move is **Q26**'s interview stage, independently
converged on.

**F32. Keep one glossary; respect working memory per unit.** **GUIDANCE**.
Glossaries are "an essential reference … adhered to in every lesson"; units
are "short, and completable very quickly" to respect working-memory limits.
Transposed: one term vocabulary across all seven videos (the theme/token file
as visual glossary; the same store names, chip shapes, and tag tokens every
time — Q22's identical beats already do this within one video), and F8's beat
sizing does the working-memory half.

---

## Top 5 by expected rework prevented

Ranked by the size of the recorded rework each would have absorbed, largest
first:

1. **F18 (+F19) — motion must show a mechanism step; slow, schematic,
   annotated.** Q14 was the pilot's structural redirect (half the video
   reworked); Tversky 2002 predicts it verbatim. Belongs at the top of the
   authoring skill's scene-writing instructions.
2. **F15 + F16 — protect the read window; <= 4 concurrent movers.** Q18's
   three rounds began as exactly this violation, and Q22's dim-the-rest
   pattern is its fix. Lintable once beats declare element timelines — the
   single highest-value schema extension.
3. **F2 + F3 + F5 — per-element floors, hold ceilings, >= 1–1.5 s gaps.**
   Q18's hold oscillation (1.4 s → 5 s → read+2 s) and Q22 draft4's +1 s and
   exit-break tuning were all hand-searches for numbers the BBC and Netflix
   specs publish. Pure `lint.py`/`timing.py` work; no judgment required.
4. **F9 + F8 (+F20) — pretrain the shape, then 6–10 s identical discrete
   beats.** The Q21→Q22 restructure — two full draft cycles — landed on the
   form the learning literature specifies for step-wise content.
5. **F25 (+F22, F24) — stagger and duration are declared tokens, never
   inherited defaults; exits shorter than enters.** Q19's redraw incident and
   the twice-re-derived exit asymmetry disappear when the builder must state
   `lag_ratio` and pick durations from a token table lint can see.
