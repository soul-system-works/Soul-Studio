"""Negative fixture: a Create() with no explicit lag_ratio (F25 / ledger Q19).

Not a shipping builder — it exists so the AST check has something to refuse.
The call below renders happily and wrong: Create's default lag_ratio=1.0 gives
every submobject its own time slice, so a stacked glow line redraws itself once
per layer.
"""

from manim import Create


def build(scene, theme, components, duration):
    line = components.file_card("witness.md")
    scene.play(Create(line), run_time=duration)
