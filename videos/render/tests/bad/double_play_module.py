"""Negative fixture: two animations of one mobject in a single play() (F29a).

Not a shipping builder. Manim's docs call this out verbatim — it "will most
likely not work properly" — and it fails silently in the frame, not in a
traceback, which is why the AST check exists.
"""

from manim import FadeIn, Rotate


def build(scene, theme, components, duration):
    # Two DIFFERENT mobjects sharing a named constant in their method chains —
    # a legitimate pattern, and the regression bait for the check's subject
    # extraction: a reading that takes any call's first argument would blame
    # 'RAIL_K' here and never reach the real defect below.
    RAIL_K = 0.8
    a = components.file_card("witness.md")
    b = components.file_card("findings/")
    scene.play(a.animate.scale(RAIL_K), b.animate.scale(RAIL_K))

    card = components.file_card("ideas.md")
    scene.play(FadeIn(card), Rotate(card, 0.4), run_time=duration)
