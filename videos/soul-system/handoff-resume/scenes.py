"""Motion for handoff-resume — the two `custom` beats of script.md (v2).

The video's argument (brief.md, gate 1 2026-08-17): a session's thread stops
mid-lane and its light dies — the working state is the casualty (beat 2). One
thin cursor card is written AT the break point and takes the dead thread's
light; the state marks the thread carried fade as the card's fields appear —
the cursor absorbs them (beat 3). A second thread then draws OUT of that
card, continuing toward the right edge under the words that describe it
(beat 4). The finished picture holds, the close line lands, and the world
self-fades (beat 5).

Draft-3 restructure (Body's gate-2 notes + the first eyes-on-frames review,
2026-08-17): the thread uses 72% of the safe column (draft 2's 54% span
jammed its captions together — measured, not guessed: captions are 1.2–2.0u
wide, mark gaps are now 1.85/2.06u); the top-left label stack is GONE — the
command lines ride the single bottom text zone, one statement at a time, so
nothing can overlap by construction; the marks leave entirely at the absorb
(dim tick remnants read as noise); the card grew to hold its fields legibly.

Beats 2–5 are ONE scene: the dead thread, the break point, and the cursor
card must persist across the halves, and a scene boundary clears live
objects (Q22; craft rule 14). The storyboard's `timeline:` declares this shot
list; lint checks the declaration.

One file, per the custom-scene contract in videos/render/components.py. The
cursor card shows the skill's own template field names (three of its five),
never invented content. Frame counts are the shot list; _spend() closes the
slot exactly (contract rule 1).
"""

import numpy as np

import theme  # must precede manim: sets FONTCONFIG_FILE before Pango starts

from manim import BOLD, DOWN, LEFT, RIGHT, FadeIn, FadeOut, VGroup

# The scene's fixed geography (Manim units, y from frame centre; safe column
# measured at 10.24 x 6.08).
LANE1_Y = 1.7          # the dying session's thread
LANE2_Y = -1.35        # the successor's thread — paired close under the card
                       # so the two lanes read as the same kind of thing; the
                       # zone below keeps 1.35u of air (frames check: at -1.95
                       # it sandwiched between name and statement and read as
                       # a divider rule, not a lane)
SPAN_FRAC = 0.66       # thread one's width as a fraction of the safe column —
                       # wide enough to seat three captions (clearance 0.31u,
                       # measured) while leaving the successor a 3.5u lane
                       # that reads as a lane, not an underline (frames check)
CARD_W = 3.2           # holds the widest field line (2.38u) with air
CARD_H = 1.8
CARD_Y = 0.2           # card centre — bridging the lanes at the break x
ZONE_Y = -2.7          # THE text zone: statements and command lines take
                       # turns here; nothing else ever writes to it (F11/F16)
DEAD_LEVEL = 0.30      # what remains of the dead thread's opacities

# The cursor card's field lines — the handoff skill's own template names,
# three of its five (abbreviated, not invented).
FIELDS = ("WHERE WE ARE", "NEXT STEP", "POINTERS")

# The three statements, in order, with their one lit term (F11). Draft 5 cut
# "One thin cursor — pointers, not prose.": the flights already SHOW state
# becoming pointers, and the zone was churning through too many headings in
# the resume stretch (Body's draft-4 note).
STATEMENTS = [
    ("The next session starts from zero.", "zero"),
    ("It continues — nothing re-derived.", "continues"),
    ("The work survives the session.", "survives"),
]


def _spend(scene, comp, frames, where):
    """Hold whatever is left of the slot, and refuse to have overrun it."""
    if frames < 0:
        raise ValueError(
            f"{where}: the shot list overran its slot by {-frames} frame(s) "
            f"({-frames / theme.FPS:.3f}s) — shorten a gesture, do not lengthen "
            f"the storyboard's duration past the runtime budget")
    if frames:
        scene.wait(comp.hold_time(frames), frozen_frame=True)


def _statements(comp):
    """The four statements, pre-built at ONE size on ONE baseline in the zone.

    Built together so the longest line sets a common scale, and each seated by
    baseline — the zone must not change size or height between beats (the
    draft-1 "text not aligning on the bottom" note).
    """
    lines = [comp.serif(text, theme.SIZE_KINETIC, theme.INK, BOLD,
                        t2c={accent: theme.GLOW})
             for text, accent in STATEMENTS]
    max_w, _ = comp.safe_size()
    k = min(1.0, max_w / max(line.width for line in lines))
    out = {}
    for (text, _accent), line in zip(STATEMENTS, lines):
        line.scale(k)
        lift = comp._baseline_lift(text, theme.SIZE_KINETIC, BOLD) * k
        line.move_to(np.array([0.0, ZONE_Y + lift, 0.0]))
        out[text] = line
    return out


def _cmd_line(comp, command, tail):
    """A command with its when-you-run-it clause, as one centred zone line."""
    mono = comp.mono(command, theme.SIZE_SUB, theme.INK)
    words = comp.serif(tail, theme.SIZE_SUB, theme.MUTED)
    line = VGroup(mono, words).arrange(RIGHT, buff=0.35)
    line.move_to(np.array([0.0, ZONE_Y, 0.0]))
    return line


def _extinguish(life):
    """The light goes out; the filament and its marks stay, dimmed.

    Unlike Lifeline.end() — which removes the thread — the break must leave a
    visibly DEAD thread on screen: the empty lane is part of the final
    picture. Halos die entirely; everything else drops to DEAD_LEVEL of its
    build-time opacity (multiplicative, so members keep their own ratios).
    One list of animations, one play, no member driven twice (F29).
    """
    halo_members = set()
    for halo in life.halos:
        halo_members.update(halo.family_members_with_points())
    for mark in life.marks:
        halo = getattr(mark, "halo", None)
        if halo is not None:
            halo_members.update(halo.family_members_with_points())

    anims = []
    for member in life.group.family_members_with_points():
        if member in halo_members:
            anims.append(member.animate.set_stroke(opacity=0.0)
                                       .set_fill(opacity=0.0))
        else:
            anims.append(
                member.animate
                .set_stroke(opacity=member.get_stroke_opacity() * DEAD_LEVEL)
                .set_fill(opacity=member.get_fill_opacity() * DEAD_LEVEL))
    return anims


def hook(scene, th, comp, duration):
    """Beat 1 — the universal claim lands, then the two commands by name."""
    total_f = comp.frames_for(duration)
    sub_f = comp.frames_for(0.4)

    groups = ["Your session", "ends before", "the work does."]
    line = comp.kinetic_line(scene, groups, y=0.5, accents=("ends",))
    used = comp.kinetic_frames(groups)

    sub = comp.mono("/soul-handoff · /soul-resume", th.SIZE_SUB, th.MUTED)
    sub.next_to(line, DOWN, buff=th.LINE_GAP * 1.8)
    scene.play(FadeIn(sub), run_time=comp.run_time(sub_f))
    used += sub_f

    _spend(scene, comp, total_f - used, "hook")


def handoff_resume(scene, th, comp, duration):
    """Beats 2–5 — break, handoff, resume, close: one continuous world.

    Draft 4: the flush is SHOWN, not asserted (F18 — the Body's gate-2 note:
    "more use of Manim's capability"). Each state mark lifts off the dead
    thread as a chip, FLIES into the cursor card, and becomes its field line
    — the pilot's proven fly_card gesture, carrying this video's mechanism.

    Shot list, in frames (30fps), matching the storyboard's timeline. Every
    piece of prose passes through the one bottom zone in strict sequence:
      135 thread draws (66% span, three marks) · 12 still · 24 light dies ·
      72 "starts from zero" · 30 gap · 12 handoff line in · 42 read ·
      24 card written under it · 12 card named · 15 still ·
      3 x (6 mark lifts off · 30 chip flies home · 9 becomes its field ·
           21 still) · 12 handoff line out · 30 gap ·
      12 resume line in · 24 read · 60 thread two draws under it ·
      15 still · 12 line out · 30 gap · 90 "nothing re-derived" ·
      30 gap · 15 close in · 36 hold · 24 world self-fades · rest dark
    """
    total_f = comp.frames_for(duration)
    used = 0
    max_w, _max_h = comp.safe_size()
    x_left = -max_w / 2.0
    x_stop = x_left + SPAN_FRAC * max_w
    statements = _statements(comp)

    # --- beat 2: the break --------------------------------------------------
    life = comp.thread(scene, 4.5, y=LANE1_Y, x_left=x_left,
                       width=SPAN_FRAC * max_w, marks=[
                           {"at": 0.22, "label": "where we are"},
                           {"at": 0.50, "label": "the plan"},
                           {"at": 0.78, "label": "the next step"},
                       ])
    used += comp.frames_for(4.5)

    scene.wait(comp.hold_time(12), frozen_frame=True)
    used += 12

    scene.play(*_extinguish(life), run_time=comp.run_time(24))
    used += 24

    ov2 = statements["The next session starts from zero."]
    scene.play(FadeIn(ov2), run_time=comp.run_time(12))
    scene.wait(comp.hold_time(48), frozen_frame=True)
    scene.play(FadeOut(ov2), run_time=comp.run_time(12))
    used += 72

    scene.wait(comp.hold_time(30), frozen_frame=True)   # the F5 gap, exactly 1s
    used += 30

    # --- beat 3: the handoff — the flush, shown ----------------------------
    cmd1 = _cmd_line(comp, "/soul-handoff", "— run as the session ends")
    scene.play(FadeIn(cmd1), run_time=comp.run_time(12))
    used += 12
    scene.wait(comp.hold_time(42), frozen_frame=True)
    used += 42

    # Written while its command line holds below — the motion the line
    # describes (timeline: with:). The card is quick; the flights are the show.
    card = comp.file_card(None, width=CARD_W, height=CARD_H)
    card.move_to(np.array([x_stop, CARD_Y, 0.0]))
    scene.play(FadeIn(card, scale=0.92), run_time=comp.run_time(24))
    used += 24
    # The name waits out the command line's read window (F15 — lint caught
    # the earlier ordering), then sits LEFT of the card in the middle band.
    scene.wait(comp.hold_time(15), frozen_frame=True)
    used += 15

    card_name = comp.mono(".soul/handoff.md", th.SIZE_CARD, th.MUTED)
    card_name.next_to(card, LEFT, buff=0.4)
    scene.play(FadeIn(card_name), run_time=comp.run_time(12))
    used += 12
    scene.wait(comp.hold_time(15), frozen_frame=True)
    used += 15

    # Field lines are laid out up front, revealed one per landing chip.
    fields = VGroup(*[comp.mono(f, th.SIZE_CARD, th.TERMINAL_DIM)
                      for f in FIELDS])
    fields.arrange(DOWN, buff=0.24, aligned_edge=LEFT)
    fields.scale(min(1.0, (CARD_W - 0.5) / fields.width))
    fields.move_to(card.get_center())

    # The flush: state leaves the thread and becomes the cursor's fields.
    # Each mark lifts off (its whole assembly fades as the chip departs), the
    # chip flies the pilot's proven arc into the card, and lands AS its field
    # line. Cadence 69f so no chip enters a just-revealed field's read window.
    for mark, spec, field in zip(life.marks,
                                 ("where we are", "the plan", "the next step"),
                                 fields):
        origin = mark.get_center()
        scene.play(FadeOut(mark), run_time=comp.run_time(6))
        chip = comp.fly_card(scene, spec, origin, field, 1.0)
        scene.play(FadeOut(chip), FadeIn(field), run_time=comp.run_time(9))
        scene.wait(comp.hold_time(21), frozen_frame=True)
        used += 6 + comp.frames_for(1.0) + 9 + 21

    scene.play(FadeOut(cmd1), run_time=comp.run_time(12))
    used += 12
    scene.wait(comp.hold_time(30), frozen_frame=True)
    used += 30

    # --- beat 4: the resume — mirroring the handoff's pattern ---------------
    # The command line holds while its own motion runs (with: — same shape as
    # the card write): /soul-resume shows up, and the successor thread drawing
    # out of the card IS its description (Body's draft-4 note).
    cmd2 = _cmd_line(comp, "/soul-resume", "— run as the next one starts")
    scene.play(FadeIn(cmd2), run_time=comp.run_time(12))
    scene.wait(comp.hold_time(24), frozen_frame=True)
    used += 36

    successor = comp.thread(scene, 2.0, y=LANE2_Y, x_left=x_stop)
    used += comp.frames_for(2.0)

    scene.wait(comp.hold_time(15), frozen_frame=True)
    scene.play(FadeOut(cmd2), run_time=comp.run_time(12))
    used += 27

    scene.wait(comp.hold_time(30), frozen_frame=True)
    used += 30

    # THE takeaway lands over the finished mechanism.
    ov4 = statements["It continues — nothing re-derived."]
    scene.play(FadeIn(ov4), run_time=comp.run_time(12))
    scene.wait(comp.hold_time(66), frozen_frame=True)
    scene.play(FadeOut(ov4), run_time=comp.run_time(12))
    used += 90

    scene.wait(comp.hold_time(30), frozen_frame=True)
    used += 30

    # --- beat 5: the close --------------------------------------------------
    close = statements["The work survives the session."]
    scene.play(FadeIn(close), run_time=comp.run_time(15))
    used += 15
    scene.wait(comp.hold_time(36), frozen_frame=True)
    used += 36

    # life.LINE, not life.group: the marks were FadeOut'd during the flights,
    # but FadeOut restores a mobject's opacity as it removes it — playing an
    # animation on the whole group would RE-ADD them for the fade and the
    # dead captions would flash back at the very end (Body's draft-4 note,
    # confirmed at the frame check).
    world = [life.line, successor.group, card, card_name, fields, close]
    scene.play(*[FadeOut(m) for m in world], run_time=comp.run_time(24))
    used += 24

    _spend(scene, comp, total_f - used, "handoff_resume")   # a breath of dark
