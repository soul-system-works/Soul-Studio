#!/usr/bin/env python3
"""Storyboard linter — schema, timing budget, and the anonymisation backstop.

Also the single place that computes holds: render.py imports build_plan from
here so the arithmetic the human reviews is the arithmetic that renders. The
plan is laid out in whole FRAMES, not seconds — Manim quantises every play and
wait to `np.arange(0, run_time, 1/fps)`, so a plan in raw seconds drifts and a
59.9s lint pass can render over budget.

Every malformed input must exit 1 with a message. A traceback out of here is a
bug in the linter, not a verdict on the storyboard.

Usage: lint.py <storyboard.yaml>   (exit 0 pass, 1 fail)
"""

import ast
import math
import os
import re
import sys
from pathlib import Path

import yaml

import theme
import timing

SCHEMA_VERSION = 1
FORMATS = {"skill": timing.BUDGET_SKILL, "overview": timing.BUDGET_OVERVIEW}
FRAME = 1.0 / theme.FPS

# The denylist location is overridable so tests never write through the Body's
# real list — losing it would silently disarm the anonymisation backstop.
DENYLIST_ENV = "SOUL_VIDEO_DENYLIST"

TOP_REQUIRED = {"video", "schema", "format", "inputs", "scenes"}
TOP_TYPES = {"video": str, "schema": int, "format": str,
             "inputs": list, "scenes": list}

# Per scene type: (required fields, optional fields). `narration` is reserved by
# the schema and ignored by the v1 renderer — accepted here so storyboards can
# carry it before any audio stage exists.
COMMON_OPTIONAL = {"transition", "hold", "chapter", "narration"}
SCENE_FIELDS = {
    "title":    ({"heading"}, {"sub"}),
    "bullets":  ({"heading", "items"}, set()),
    "code":     (set(), {"lang", "file", "source", "highlight"}),
    "terminal": ({"capture"}, {"reveal"}),
    "diagram":  ({"asset"}, {"heading"}),
    "outro":    ({"text"}, {"url"}),
    # `timeline` is additive and OPTIONAL (schema stays 1): a custom scene
    # without one lints exactly as it did before Q24.
    "custom":   ({"module", "name", "duration", "text"}, {"timeline"}),
}
FIELD_TYPES = {
    "id": str, "type": str, "heading": str, "sub": str, "text": str,
    "url": str, "lang": str, "file": str, "source": str, "capture": str,
    "asset": str, "transition": str, "reveal": str, "chapter": str,
    "narration": str, "items": list, "highlight": list, "hold": (int, float),
    "module": str, "name": str, "duration": (int, float), "timeline": list,
}
# Per-type overrides of FIELD_TYPES: `text` is one string on an outro and the
# list of every on-screen string on a custom scene.
SCENE_FIELD_TYPES = {"custom": {"text": list}}
PATH_FIELDS = ("capture", "file", "asset", "module")
TRANSITIONS = {"fade", "cut"}
REVEALS = {"line", "block"}

# One timeline event: exactly one of text/label, when it arrives, and how it
# relates to its neighbours. Anything else is a typo, not a feature.
TIMELINE_FIELDS = {"text", "label", "at", "until", "with", "emphasis"}
NUMBER = (int, float)

# Edge punctuation is not part of a token: "gone." is one prose word. The
# heaviness markers below are deliberately NOT in this set — `/soul-capture` is
# F7's own worked example, and stripping its slash would read it as one plain
# word, which is the miscount the finding exists to fix.
EDGE_PUNCT = "\"'“”‘’«»(){}[]<>,.;:!?*—–…"
HEAVY_CHARS = ("/", "_", "`")
HEAVY_DOT = re.compile(r"[A-Za-z0-9]\.[A-Za-z0-9]")   # ideas.md, not "gone."


class LintError(Exception):
    pass


def frames_up(seconds: float) -> int:
    """Whole frames, rounded UP — a computed minimum is never undercut."""
    return int(math.ceil(seconds * theme.FPS - 1e-9))


def _words(*parts) -> int:
    return sum(len(str(p).split()) for p in parts if p)


def _weighted_words(*parts) -> int:
    """Read-rate word count that charges code-ish tokens more than prose (F7).

    Reading rate drops on unfamiliar material (DCMP caps presentation well
    below the BBC's verbatim ceiling): `/soul-capture <tag>` is two whitespace
    words and reads like six.

    Used ONLY where the number it feeds is AUTHORED — a custom scene's
    `duration:` and the timeline floors below. `_words` and every standard
    scene's computed hold are left alone on purpose: reweighting them would
    re-time renders that have already shipped, while a raised floor on an
    authored duration can only fail lint — it can never move a frame.
    """
    total = 0
    for part in parts:
        if not part:
            continue
        for token in str(part).split():
            bare = token.strip(EDGE_PUNCT)
            heavy = any(c in bare for c in HEAVY_CHARS) or HEAVY_DOT.search(bare)
            total += timing.HEAVY_TOKEN_WEIGHT if heavy else 1
    return total


def _short(text: str, width: int = 36) -> str:
    """Quote an on-screen string in a message without pasting a paragraph."""
    text = str(text)
    return text if len(text) <= width else text[:width - 1] + "…"


def _typed(scene: dict, field: str, expected) -> None:
    value = scene[field]
    if isinstance(value, bool) or not isinstance(value, expected):
        names = getattr(expected, "__name__", None) or \
            " or ".join(t.__name__ for t in expected)
        raise LintError(f"scene '{scene.get('id', '?')}': {field} must be {names}, "
                        f"got {type(value).__name__}")


def resolve(sb_dir: Path, raw: str, what: str, root: Path | None = None) -> Path:
    """Resolve a reference and refuse to leave the repo (or the given root).

    An out-of-repo path leaks the machine's layout into the committed manifest
    (repo_key falls back to an absolute path, username included) and puts an
    unreviewed file in a public video.
    """
    root = root or theme.REPO_ROOT
    path = (sb_dir / str(raw)).resolve()
    if not path.is_relative_to(root):
        raise LintError(f"{what}: {raw} resolves outside the repo ({path})")
    if not path.exists():
        raise LintError(f"{what}: {raw} does not exist ({path})")
    return path


UPSTREAM_PREFIX = "upstream:"


def resolve_input(entry: str, what: str) -> Path:
    """A declared input, in this repo or the upstream Soul-System checkout.

    Post-split (Q23) the skill a video documents lives upstream; an input
    with the `upstream:` prefix resolves against theme.UPSTREAM_ROOT (env
    SOUL_UPSTREAM_ROOT, default the sibling ../Soul-System) under the same
    containment rule, so the staleness manifest keeps hashing the real source
    of meaning across the repo boundary instead of a copy that would drift.
    """
    entry = str(entry)
    if entry.startswith(UPSTREAM_PREFIX):
        return resolve(theme.UPSTREAM_ROOT, entry[len(UPSTREAM_PREFIX):],
                       what, root=theme.UPSTREAM_ROOT)
    return resolve(theme.REPO_ROOT, entry, what)


def _read_text(path: Path, what: str) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        raise LintError(f"{what}: {path} is not UTF-8 text")
    except OSError as exc:
        raise LintError(f"{what}: cannot read {path} ({exc})")


def code_source(scene: dict, sb_dir: Path) -> str:
    if ("file" in scene) == ("source" in scene):
        raise LintError(f"scene '{scene['id']}': code needs exactly one of file / source")
    if "file" in scene:
        path = resolve(sb_dir, scene["file"], f"scene '{scene['id']}' file")
        return _read_text(path, f"scene '{scene['id']}' file")
    return str(scene["source"])


def visible_lines(text: str) -> list[str]:
    """Trailing blank lines are not content and do not buy hold time."""
    lines = text.replace("\r\n", "\n").split("\n")
    while lines and not lines[-1].strip():
        lines.pop()
    return lines


def referenced_files(scene: dict, sb_dir: Path) -> list[Path]:
    return [(sb_dir / scene[k]).resolve() for k in PATH_FIELDS if k in scene]


def _check_scene_schema(scene, index: int) -> None:
    if not isinstance(scene, dict):
        raise LintError(f"scene #{index}: not a mapping")
    if "id" not in scene:
        raise LintError(f"scene #{index}: missing 'id'")
    sid = scene["id"]
    stype = scene.get("type")
    if stype not in SCENE_FIELDS:
        raise LintError(f"scene '{sid}': unknown type {stype!r}; "
                        f"expected one of {', '.join(sorted(SCENE_FIELDS))}")
    required, optional = SCENE_FIELDS[stype]
    allowed = {"id", "type"} | required | optional | COMMON_OPTIONAL
    if stype == "custom":
        # A custom scene's builder owns its whole slot; `hold` would be a second
        # source of truth for the same number and the drift check would fail on
        # whichever one the builder did not honour.
        allowed.discard("hold")
    unknown = set(scene) - allowed
    if unknown:
        raise LintError(f"scene '{sid}': unknown field(s) {', '.join(sorted(unknown))}"
                        + (" (custom scenes size themselves with duration:)"
                           if stype == "custom" and "hold" in unknown else ""))
    missing = required - set(scene)
    if missing:
        raise LintError(f"scene '{sid}': missing field(s) {', '.join(sorted(missing))}")

    types = {**FIELD_TYPES, **SCENE_FIELD_TYPES.get(stype, {})}
    for field in scene:
        if field in types:
            _typed(scene, field, types[field])
    if "items" in scene and not all(isinstance(i, str) for i in scene["items"]):
        raise LintError(f"scene '{sid}': items must all be strings")
    if stype == "custom" and not all(isinstance(t, str) for t in scene["text"]):
        raise LintError(f"scene '{sid}': text must be a list of strings "
                        f"(every on-screen string the scene shows; [] if none)")
    if "highlight" in scene and not all(
            isinstance(n, int) and not isinstance(n, bool) for n in scene["highlight"]):
        raise LintError(f"scene '{sid}': highlight must be a list of line numbers")
    if scene.get("transition", "fade") not in TRANSITIONS:
        raise LintError(f"scene '{sid}': transition must be fade | cut")
    if scene.get("reveal", "block") not in REVEALS:
        raise LintError(f"scene '{sid}': reveal must be line | block")


def _check_doc_schema(doc) -> None:
    if not isinstance(doc, dict):
        raise LintError("storyboard is not a mapping")
    unknown = set(doc) - TOP_REQUIRED
    if unknown:
        raise LintError(f"unknown top-level field(s): {', '.join(sorted(unknown))}")
    missing = TOP_REQUIRED - set(doc)
    if missing:
        raise LintError(f"missing top-level field(s): {', '.join(sorted(missing))}")
    for field, expected in TOP_TYPES.items():
        if isinstance(doc[field], bool) or not isinstance(doc[field], expected):
            raise LintError(f"{field} must be {expected.__name__}, "
                            f"got {type(doc[field]).__name__}")
    if doc["schema"] != SCHEMA_VERSION:
        raise LintError(f"schema {doc['schema']} unsupported; renderer speaks {SCHEMA_VERSION}")
    if doc["format"] not in FORMATS:
        raise LintError(f"format must be one of {', '.join(sorted(FORMATS))}")
    if not doc["inputs"]:
        raise LintError("inputs must be a non-empty list of repo-relative paths")
    if not doc["scenes"]:
        raise LintError("scenes must be a non-empty list")


def _check_asset(path: Path, sid: str) -> None:
    """Manim's SVGMobject drops <text>; without this the labels vanish silently."""
    text = _read_text(path, f"scene '{sid}' asset")
    # Comments are stripped first: an SVG whose comment merely mentions the
    # element is not an SVG that draws one.
    text = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)
    # Namespace prefixes are legal and common from Inkscape/Illustrator exports,
    # so <svg:text> must not slip past a bare "<text" substring match.
    if re.search(r"<(?:[A-Za-z0-9_.-]+:)?text(?:Path)?\b", text):
        raise LintError(
            f"scene '{sid}': {path.name} contains <text> elements, which Manim's "
            f"SVGMobject silently drops — every label would be missing from the "
            f"frame. Convert text to paths, rasterise, or use a text-free asset.")


def _parse_module(path: Path, sid: str) -> ast.Module:
    """Parse a custom builder once; every AST check below reads this tree."""
    src = _read_text(path, f"scene '{sid}' module")
    try:
        return ast.parse(src, filename=str(path))
    except SyntaxError as exc:
        raise LintError(f"scene '{sid}': {path.name} does not parse "
                        f"(line {exc.lineno}): {exc.msg}")


def _check_module_imports(tree: ast.Module, path: Path, sb_dir: Path, sid: str) -> None:
    """Custom builders are ONE file. Enforce it, because the gaps are silent.

    A local `from helpers import x` pulls in a file that is not a scanned
    surface (a real name in it reaches a public video unchecked) and not a
    hashed input (editing it leaves the video reported FRESH). Rather than
    chase the import graph, the graph is kept to one node: shared motion code
    graduates into components.py, which every video already hashes via the
    theme version.
    """
    def refuse(what: str) -> None:
        raise LintError(
            f"scene '{sid}': {path.name} imports {what} — custom builders are a "
            f"single file. A local helper is neither denylist-scanned nor hashed "
            f"into the staleness manifest, so editing it leaves the video falsely "
            f"FRESH and its strings unchecked. Inline it, or graduate the shared "
            f"part into videos/render/components.py.")

    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.level:
            refuse(f"relatively ('{'.' * node.level}{node.module or ''}')")
        roots = []
        if isinstance(node, ast.Import):
            roots = [alias.name.split(".")[0] for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and node.module:
            roots = [node.module.split(".")[0]]
        for root in roots:
            if (sb_dir / f"{root}.py").exists() or \
                    (sb_dir / root / "__init__.py").exists():
                refuse(f"sibling module '{root}'")


# Both ship a non-zero default lag_ratio, and the three Manim stagger defaults
# disagree (Animation 0.0, Create 1.0, LaggedStart 0.05) — so an inherited one
# is never a decision (F25).
STAGGERED = ("Create", "LaggedStart")


def _call_name(node: ast.Call) -> str | None:
    """`Create(...)` and `manim.Create(...)` are the same call to this check."""
    func = node.func
    if isinstance(func, ast.Name):
        return func.id
    if isinstance(func, ast.Attribute):
        return func.attr
    return None


def _check_module_motion(tree: ast.Module, path: Path, sid: str) -> None:
    """Two motion traps the AST can see and a draft watch pays for (F25, F29).

    Neither crashes: the frame renders, it just renders wrong, so nothing but a
    reader catches them today. Only the declared builder is scanned —
    components.py is shared, reviewed code and is out of scope here.
    """
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        name = _call_name(node)

        if name in STAGGERED and not any(kw.arg == "lag_ratio"
                                         for kw in node.keywords):
            raise LintError(
                f"scene '{sid}': {path.name} line {node.lineno} calls {name}() "
                f"with no explicit lag_ratio= — the stagger defaults differ per "
                f"class (Animation 0.0, Create 1.0, LaggedStart 0.05), so the "
                f"inherited one is a coincidence, not a choice. Ledger Q19: "
                f"Create's default lag_ratio=1.0 gave each of five stacked glow "
                f"copies of a path its own time slice and every line visibly "
                f"redrew itself. Pass lag_ratio=0 to draw a lit line in one "
                f"pass, or state the stagger you want.")

        if not (isinstance(node.func, ast.Attribute) and node.func.attr == "play"):
            continue
        # Only constructor-style animations are traceable: FadeOut(card) is a
        # bare-Name call whose first arg IS its mobject. A method chain's last
        # call (`x.animate.scale(k)`) also has a first arg — k, which is not
        # the mobject — so attribute-func calls are skipped, not guessed at.
        subjects: dict[str, list[str]] = {}
        for arg in node.args:
            if not isinstance(arg, ast.Call) or not arg.args \
                    or not isinstance(arg.func, ast.Name):
                continue
            first = arg.args[0]
            if isinstance(first, ast.Name):
                subjects.setdefault(first.id, []).append(_call_name(arg) or "?")
        for target, anims in subjects.items():
            if len(anims) > 1:
                raise LintError(
                    f"scene '{sid}': {path.name} line {node.lineno} passes "
                    f"{len(anims)} animations of the same mobject '{target}' "
                    f"({', '.join(anims)}) to one play(). Manim's own docs: "
                    f"passing multiple animations for the same Mobject in one "
                    f"call to play() \"will most likely not work properly\" "
                    f"(F29) — chain them on one .animate instead, or give the "
                    f"attachment an updater.")


def _event_number(value, where: str, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, NUMBER):
        raise LintError(f"{where}: {field} must be a number (seconds), "
                        f"got {type(value).__name__}")
    return float(value)


def _event_str(value, where: str, field: str) -> str:
    if not isinstance(value, str):
        raise LintError(f"{where}: {field} must be a string, "
                        f"got {type(value).__name__}")
    return value


def _check_timeline(scene: dict, duration: float) -> list[dict]:
    """Validate `timeline:` and return its events, normalised.

    The declared `text:` list says WHAT a custom scene shows; a timeline says
    WHEN each of those strings — and each named motion — is on screen, which is
    the only way lint can see inside a beat (F2/F5/F11/F15/F16 all need it).
    It is optional and read by nothing but this file: render.py never sees it,
    so no rule here can move a frame.
    """
    sid = scene["id"]
    declared = list(scene["text"])
    events = []
    for i, ev in enumerate(scene["timeline"]):
        where = f"scene '{sid}' timeline[{i}]"
        if not isinstance(ev, dict):
            raise LintError(f"{where}: not a mapping")
        unknown = set(ev) - TIMELINE_FIELDS
        if unknown:
            raise LintError(f"{where}: unknown key(s) {', '.join(sorted(unknown))} "
                            f"— an event carries "
                            f"{', '.join(sorted(TIMELINE_FIELDS))}")
        if ("text" in ev) == ("label" in ev):
            raise LintError(f"{where}: needs exactly one of text: (one of the "
                            f"scene's declared on-screen strings) or label: "
                            f"(a name for a motion event)")

        if "text" in ev:
            text = _event_str(ev["text"], where, "text")
            if text not in declared:
                raise LintError(
                    f"{where}: text {_short(text)!r} is not one of the scene's "
                    f"declared text: entries — a timeline event names a string "
                    f"the scene already declares, character for character. Add "
                    f"it to text:, or fix the quote.")
            key = text
        else:
            key = _event_str(ev["label"], where, "label")
            text = None

        if "at" not in ev:
            raise LintError(f"{where}: missing 'at' (seconds from the scene's start)")
        at = _event_number(ev["at"], where, "at")
        if not -1e-9 <= at <= duration + 1e-9:
            raise LintError(f"{where}: at {at:.2f}s falls outside the scene's "
                            f"0..{duration:.2f}s slot")

        if "until" in ev:
            until = _event_number(ev["until"], where, "until")
            if until > duration + 1e-9:
                raise LintError(
                    f"{where}: until {until:.2f}s runs past the scene's duration "
                    f"({duration:.2f}s) — an element cannot outlive its beat; "
                    f"lengthen duration: or end the element earlier")
            if until <= at:
                raise LintError(f"{where}: until {until:.2f}s must come after at "
                                f"{at:.2f}s")
        else:
            until = duration   # default: the element stays for the rest of the beat

        emphasis = None
        if "emphasis" in ev:
            emphasis = _event_str(ev["emphasis"], where, "emphasis")
            if text is None:
                raise LintError(f"{where}: emphasis: belongs to a text event — a "
                                f"motion label has no term to light")
            if not emphasis.strip():
                raise LintError(f"{where}: emphasis: is empty — name the term "
                                f"to light, or drop the field")
            if emphasis not in text:
                raise LintError(f"{where}: emphasis {emphasis!r} is not a substring "
                                f"of the event's text {_short(text)!r}")

        partner = _event_str(ev["with"], where, "with") if "with" in ev else None
        events.append({"i": i, "key": key, "text": text, "at": at, "until": until,
                       "emphasis": emphasis, "with": partner, "where": where})

    for ev in events:
        if ev["with"] is not None and not any(
                other is not ev and other["key"] == ev["with"] for other in events):
            raise LintError(f"{ev['where']}: with: {_short(ev['with'])!r} names no "
                            f"other event — it must repeat another event's text: "
                            f"or label: exactly")
    return events


def _timeline_checks(scene: dict, duration: float, events: list[dict]) -> list[str]:
    """The per-element craft rules (Q24). Returns warnings; failures raise.

    Every rule is sourced in docs/research/short-form-explainer-craft.md. None
    of them changes a number the renderer reads — they fail, warn, or pass.
    """
    sid = scene["id"]
    warnings: list[str] = []
    texts = [e for e in events if e["text"] is not None]

    def read_time(e: dict) -> float:
        return max(timing.PER_TEXT_FLOOR,
                   timing.WORD_RATE * _weighted_words(e["text"]))

    # Coverage is a warning, not a failure: a partial timeline is still worth
    # checking, but the author should know which strings no rule can see.
    used = {e["text"] for e in texts}
    unseen = [t for t in scene["text"] if t not in used]
    if unseen:
        warnings.append(
            f"WARNING: scene '{sid}': timeline has no event for "
            f"{', '.join(repr(_short(t)) for t in unseen)} — those strings are "
            f"timed by nothing, so no per-element rule reaches them.")

    # F2 (Netflix TTSG, 5/6s per event): the scene's aggregate read-rate
    # minimum can be met while one line is starved. F3 is the same spec's
    # ceiling, as a warning — over-holding is taste, not a defect.
    for e in texts:
        window = e["until"] - e["at"]
        floor = read_time(e)
        if window + 1e-9 < floor:
            raise LintError(
                f"scene '{sid}' timeline[{e['i']}]: {_short(e['text'])!r} is on "
                f"screen {window:.2f}s, under its {floor:.2f}s read floor "
                f"(max(PER_TEXT_FLOOR, WORD_RATE x weighted words) — F2) — "
                f"lengthen the window or cut text")
        # Ambient text is exempt from the ceiling: a mark caption or card field
        # that leaves only when the WORLD leaves (the latest until any event
        # declares — a closing self-fade ends before the scene's dark tail) is
        # scenery, not a held statement. The Netflix ceiling is about subtitle
        # EVENTS, which end (first hit on the first timeline-authored video:
        # nine persistent labels each warned).
        if e["until"] >= max(ev["until"] for ev in events) - 1e-9:
            continue
        if window > floor + timing.HOLD_CEILING_SLACK + 1e-9:
            warnings.append(
                f"WARNING: scene '{sid}' timeline[{e['i']}]: {_short(e['text'])!r} "
                f"holds {window:.2f}s, {window - floor:.2f}s past its "
                f"{floor:.2f}s read time — beyond HOLD_CEILING_SLACK "
                f"({timing.HOLD_CEILING_SLACK}s) a line reads as stalled (F3). "
                f"Not a failure.")

    # F15: while a line is being read, nothing else may arrive. The escape is
    # `with:` — motion the line itself describes is one event to the viewer
    # (F13), and an identical `at` is a composite reveal, not a second thing.
    for t in texts:
        end = t["at"] + read_time(t)
        for e in events:
            if e is t or not (t["at"] + 1e-9 < e["at"] < end - 1e-9):
                continue
            if e["with"] == t["text"]:
                continue
            raise LintError(
                f"scene '{sid}' timeline[{e['i']}]: {_short(e['key'])!r} enters at "
                f"{e['at']:.2f}s, inside the read window of {_short(t['text'])!r} "
                f"({t['at']:.2f}-{end:.2f}s) — eyes reading are eyes not watching "
                f"(F15). Move it clear of the window, start it at the same at: as "
                f"a composite reveal, or declare with: \"{t['text']}\" if it is "
                f"the motion that line describes.")

    # F5 (BBC §4.5): between two successive lines, either butt-join them or
    # leave a full second. The sliver in between is what reads jerky. The gap
    # is measured against the LATEST line already gone when this one arrives —
    # a set-wise rule, so reordering the YAML cannot flip the verdict. Lines
    # that coexist are not a succession and are not this rule's business.
    for nxt in texts:
        gone = [p for p in texts
                if p is not nxt and p["until"] <= nxt["at"] + 1e-9]
        if not gone:
            continue
        prev = max(gone, key=lambda p: p["until"])
        gap = nxt["at"] - prev["until"]
        if FRAME + 1e-9 < gap < timing.TEXT_GAP_MIN - 1e-9:
            raise LintError(
                f"scene '{sid}' timeline[{nxt['i']}]: {gap:.2f}s of blank between "
                f"{_short(prev['text'])!r} leaving and {_short(nxt['text'])!r} "
                f"arriving — anything between one frame and TEXT_GAP_MIN "
                f"({timing.TEXT_GAP_MIN}s) reads jerky (F5, BBC §4.5). Butt-join "
                f"them, or leave a full {timing.TEXT_GAP_MIN}s.")

    # F16 (Pylyshyn MOT, ~4 tracked objects): a text event counts as a mover
    # while it is arriving (ENTER_WINDOW); motion counts for its whole span.
    spans = []
    for e in events:
        # A text stops being a mover when its enter settles OR when it leaves,
        # whichever is first — a sub-second caption must not count after it has
        # already gone.
        end = min(e["until"], e["at"] + timing.ENTER_WINDOW) \
            if e["text"] is not None else e["until"]
        spans.append((e["at"], end, e))
    warned_at: set[float] = set()
    for e in events:
        live = [o for start, end, o in spans
                if start <= e["at"] + 1e-9 and e["at"] < end - 1e-9]
        names = ", ".join(_short(o["key"], 18) for o in live)
        if len(live) > timing.MAX_MOVERS:
            raise LintError(
                f"scene '{sid}' at {e['at']:.2f}s: {len(live)} elements are moving "
                f"or newly appearing at once ({names}) — over MAX_MOVERS "
                f"({timing.MAX_MOVERS}), which is what the visual system tracks "
                f"in parallel (F16). Group them so they move as one, or stagger "
                f"them past each other.")
        if len(live) == timing.MAX_MOVERS and e["at"] not in warned_at:
            warned_at.add(e["at"])
            warnings.append(
                f"WARNING: scene '{sid}' at {e['at']:.2f}s: {len(live)} concurrent "
                f"movers ({names}) — at MAX_MOVERS ({timing.MAX_MOVERS}); prefer "
                f"fewer (F16). Not a failure.")

    # F11 (Mayer & Moreno signaling): one lit term at a time, or the cue stops
    # cueing.
    lit = [e for e in events if e["emphasis"] is not None]
    for a_i, a in enumerate(lit):
        for b in lit[a_i + 1:]:
            if a["at"] < b["until"] - 1e-9 and b["at"] < a["until"] - 1e-9:
                raise LintError(
                    f"scene '{sid}' timeline[{a['i']}] and timeline[{b['i']}]: "
                    f"{a['emphasis']!r} and {b['emphasis']!r} are lit at the same "
                    f"time ({max(a['at'], b['at']):.2f}s) — one lit term at a "
                    f"time (F11), or the signal stops signalling. Drop one "
                    f"emphasis, or separate the windows.")

    return warnings


def _check_limits(scene: dict, sb_dir: Path) -> tuple[float, int, int]:
    """Returns (computed_hold_seconds, line_count, reveal_count)."""
    sid, stype = scene["id"], scene["type"]

    if stype == "custom":
        module = resolve(sb_dir, scene["module"], f"scene '{sid}' module")
        if module.suffix != ".py":
            raise LintError(f"scene '{sid}': module {scene['module']} is not a .py file")
        tree = _parse_module(module, sid)
        _check_module_imports(tree, module, module.parent, sid)
        _check_module_motion(tree, module, sid)
        # The declared `text` is the whole readability contract for a custom
        # scene: the linter cannot see inside the builder, so the storyboard has
        # to declare what the frame will say, and the same read rate a title
        # scene gets is applied to it — weighted, because `duration:` is a
        # number an author typed and a raised floor can only fail lint (F7).
        words = _weighted_words(*scene["text"])
        minimum = timing.BASE_HOLD + timing.WORD_RATE * words
        duration = float(scene["duration"])
        if duration + 1e-9 < minimum:
            raise LintError(
                f"scene '{sid}': duration {duration:.2f}s is below the read-rate "
                f"minimum {minimum:.2f}s for its {words} weighted word(s) of "
                f"declared on-screen text (BASE_HOLD + WORD_RATE x words, "
                f"code-ish tokens counting {timing.HEAVY_TOKEN_WEIGHT}) — "
                f"lengthen the beat or cut text")
        return duration, 0, 0

    if stype in ("code", "terminal"):
        if stype == "code":
            text = code_source(scene, sb_dir)
        else:
            path = resolve(sb_dir, scene["capture"], f"scene '{sid}' capture")
            text = _read_text(path, f"scene '{sid}' capture")
        lines = visible_lines(text)
        if len(lines) > timing.MAX_CODE_LINES:
            raise LintError(f"scene '{sid}': {len(lines)} lines > MAX_CODE_LINES "
                            f"({timing.MAX_CODE_LINES})")
        if not lines:
            raise LintError(f"scene '{sid}': no visible lines")
        for n in scene.get("highlight", []) or []:
            if not 1 <= n <= len(lines):
                raise LintError(f"scene '{sid}': highlight line {n} outside 1..{len(lines)}")
        hold = timing.BASE_HOLD + timing.CODE_BASE + timing.CODE_LINE_RATE * len(lines)
        reveals = len([ln for ln in lines if ln.strip()]) \
            if stype == "terminal" and scene.get("reveal") == "line" else 0
        return hold, len(lines), reveals

    reveals = 0
    if stype == "bullets":
        items = scene["items"]
        if not items:
            raise LintError(f"scene '{sid}': items must be a non-empty list")
        if len(items) > timing.MAX_BULLETS:
            raise LintError(f"scene '{sid}': {len(items)} bullets > MAX_BULLETS "
                            f"({timing.MAX_BULLETS})")
        words = _words(scene["heading"], *items)
        reveals = len(items)
    elif stype == "title":
        words = _words(scene["heading"], scene.get("sub"))
    elif stype == "outro":
        words = _words(scene["text"], scene.get("url"))
    else:  # diagram — an optional heading is its only prose
        _check_asset(resolve(sb_dir, scene["asset"], f"scene '{sid}' asset"), sid)
        words = _words(scene.get("heading"))

    if words > timing.MAX_WORDS_SCENE:
        raise LintError(f"scene '{sid}': {words} words > MAX_WORDS_SCENE "
                        f"({timing.MAX_WORDS_SCENE})")
    return timing.BASE_HOLD + timing.WORD_RATE * words, 0, reveals


def build_plan(doc: dict, sb_dir: Path) -> dict:
    """Validate and lay the storyboard out on the frame grid. Raises LintError."""
    _check_doc_schema(doc)
    for entry in doc["inputs"]:
        resolve_input(entry, "declared input")

    reveal_frames = frames_up(theme.REVEAL_STEP)
    seen: set[str] = set()
    entries = []
    warnings: list[str] = []   # craft smells; they ride the report, never the plan
    clock = 0  # frames
    for i, scene in enumerate(doc["scenes"]):
        _check_scene_schema(scene, i)
        sid = scene["id"]
        if sid in seen:
            raise LintError(f"duplicate scene id '{sid}'")
        seen.add(sid)
        if "chapter" in scene and doc["format"] != "overview":
            raise LintError(f"scene '{sid}': chapter: is allowed only on format: overview")

        computed_s, n_lines, n_reveals = _check_limits(scene, sb_dir)
        if "timeline" in scene:
            duration = float(scene["duration"])
            warnings += _timeline_checks(
                scene, duration, _check_timeline(scene, duration))
        # theme.REVEAL_STEP is a theme knob; keep it provably inside the hold the
        # timing constants buy, rather than relying on the constants happening to
        # be generous (a raised REVEAL_STEP would otherwise kill a linted render).
        if n_reveals * theme.REVEAL_STEP > computed_s - 1.0 + 1e-9:
            raise LintError(
                f"scene '{sid}': {n_reveals} reveals x REVEAL_STEP "
                f"({theme.REVEAL_STEP}s) leave under 1.0s of the computed hold "
                f"({computed_s:.2f}s) — lower theme.REVEAL_STEP or cut content")

        computed_f = frames_up(computed_s)
        hold_f = computed_f
        if "hold" in scene:
            explicit_f = frames_up(float(scene["hold"]))
            if explicit_f < computed_f:
                raise LintError(
                    f"scene '{sid}': explicit hold {float(scene['hold'])}s below "
                    f"computed minimum {computed_f * FRAME:.3f}s — cut content, "
                    f"do not shrink holds")
            hold_f = explicit_f
            # F3's ceiling on the one hold an author sets by hand (custom scenes
            # cannot carry `hold` at all). A warning, not a failure: the slack is
            # taste calibrated (Netflix's 7s per event; Q18's "2-3s too long"),
            # and a diagram legitimately earns air its words do not buy.
            # Quantised on both sides, so the numbers here are the ones the plan
            # table above prints and not a sub-frame-different pair.
            if (hold_f - computed_f) * FRAME > timing.HOLD_CEILING_SLACK + 1e-9:
                warnings.append(
                    f"WARNING: scene '{sid}': explicit hold {hold_f * FRAME:.2f}s "
                    f"is {(hold_f - computed_f) * FRAME:.2f}s past the computed "
                    f"{computed_f * FRAME:.2f}s — beyond HOLD_CEILING_SLACK "
                    f"({timing.HOLD_CEILING_SLACK}s) a scene reads as stalled "
                    f"(F3). Not a failure.")
        if hold_f < n_reveals * reveal_frames:
            raise LintError(f"scene '{sid}': reveals do not fit inside the hold")

        trans = scene.get("transition", "fade")
        trans_f = frames_up(timing.TRANSITION_DUR) if trans == "fade" else 0

        entries.append({
            "id": sid, "type": scene["type"], "transition": trans,
            "transition_frames": trans_f, "computed_frames": computed_f,
            "hold_frames": hold_f, "reveal_frames": reveal_frames,
            "n_reveals": n_reveals, "lines": n_lines, "chapter": scene.get("chapter"),
            "transition_dur": trans_f * FRAME,
            "computed_hold": computed_f * FRAME, "hold": hold_f * FRAME,
            "start_frame": clock, "end_frame": clock + trans_f + hold_f,
            "start": clock * FRAME, "end": (clock + trans_f + hold_f) * FRAME,
            "scene": scene,
        })
        clock += trans_f + hold_f

    budget = FORMATS[doc["format"]]
    duration = clock * FRAME
    if duration > budget + 1e-9:
        raise LintError(f"runtime {duration:.2f}s over the {doc['format']} budget "
                        f"({budget}s) — cut scenes")

    return {"video": doc["video"], "format": doc["format"], "inputs": doc["inputs"],
            "scenes": entries, "frames": clock, "duration": duration,
            "budget": budget, "warnings": warnings}


def budget_warning(plan: dict) -> str | None:
    """Q16: skill videos target 35-40s. Over WARN_SKILL is a smell, not a defect.

    A warning rather than a failure because the number is taste calibrated on one
    video (pilot v1's 51.5s read long), while BUDGET_SKILL is the contract. The
    two must not be confused, so this never changes the exit code.
    """
    if plan["format"] != "skill":
        return None
    if plan["duration"] <= timing.WARN_SKILL + 1e-9:
        return None
    return (f"WARNING: runtime {plan['duration']:.2f}s over WARN_SKILL "
            f"({timing.WARN_SKILL}s) — the Q16 target is 35-40s of motion, not "
            f"stacked holds. Not a failure; the hard budget is "
            f"{timing.BUDGET_SKILL}s.")


def denylist_path() -> Path:
    override = os.environ.get(DENYLIST_ENV)
    return Path(override) if override else theme.REPO_ROOT / ".soul" / "denylist.txt"


def _denylist_scan(surfaces: list[tuple[Path, str]]) -> list[str]:
    """Q8 backstop. The list is gitignored; the names never enter the repo."""
    deny = denylist_path()
    if not deny.exists():
        print(f"WARNING: no denylist at {deny} — anonymisation unchecked "
              f"(the human gate is primary)", file=sys.stderr)
        return []
    names = [ln.strip() for ln in deny.read_text(encoding="utf-8").splitlines()
             if ln.strip() and not ln.startswith("#")]
    if not names:
        return []
    hits = []
    for path, text in surfaces:
        low = text.lower()
        for name in names:
            if name.lower() in low:
                hits.append(f"denylist hit in {path}: <redacted, {len(name)} chars>")
    return hits


def _scan_surfaces(plan: dict, sb_path: Path, raw: str,
                   overrides: list[Path]) -> list[tuple[Path, str]]:
    """Storyboard + script.md + every referenced text file (spec: gates section).

    Applied theme.yaml overrides join the list: they are hand-written text on
    the same public-video pathway, and a comment in one reaches nothing that
    would catch it otherwise.
    """
    sb_dir = sb_path.parent
    surfaces = [(sb_path, raw)]
    paths = list(overrides) + [sb_dir / "script.md"] + [
        f for e in plan["scenes"] for f in referenced_files(e["scene"], sb_dir)]
    for path in paths:
        if not path.exists():
            continue
        try:
            surfaces.append((path, path.read_text(encoding="utf-8")))
        except (OSError, UnicodeDecodeError) as exc:
            # Never skip silently: an unscanned surface is an unchecked surface.
            print(f"WARNING: {path} skipped (unreadable: {exc.__class__.__name__}) "
                  f"— not scanned against the denylist", file=sys.stderr)
    return surfaces


def format_table(plan: dict) -> str:
    rows = [f"{'scene':<16} {'type':<9} {'trans':<5} {'computed':>9} "
            f"{'hold':>7} {'start':>7} {'end':>7}"]
    rows.append("-" * 66)
    for e in plan["scenes"]:
        flag = "" if e["hold_frames"] == e["computed_frames"] else "  (explicit)"
        rows.append(f"{e['id']:<16} {e['type']:<9} {e['transition']:<5} "
                    f"{e['computed_hold']:>9.2f} {e['hold']:>7.2f} "
                    f"{e['start']:>7.2f} {e['end']:>7.2f}{flag}")
    rows.append("-" * 66)
    rows.append(f"{'TOTAL':<16} {plan['format']:<9} {'':<5} {'':>9} "
                f"{'':>7} {'':>7} {plan['duration']:>7.2f}  "
                f"/ {plan['budget']:.0f}s budget ({plan['frames']} frames "
                f"@ {theme.FPS}fps)")
    return "\n".join(rows)


def lint(path: Path) -> tuple[bool, dict | None, str]:
    """Returns (ok, plan, report). Never raises on storyboard content."""
    path = Path(path).resolve()
    if not path.is_relative_to(theme.REPO_ROOT):
        # Same rule as every other reference: outside the repo there is no
        # repo-relative key, and repo_key would fall back to an absolute path.
        return False, None, (f"FAIL {path}\n  storyboard resolves outside the "
                             f"repo ({theme.REPO_ROOT})")
    try:
        # The theme cascade first (Q27): build_plan reads theme tokens, so a
        # video's override has to be in place before anything is computed. The
        # override files are derived from `path`, which the containment check
        # above has already cleared — no second resolve rule is needed.
        overrides = theme.apply_theme_overrides(path)
        raw = path.read_text(encoding="utf-8")
        doc = yaml.safe_load(raw)
        plan = build_plan(doc, path.parent)
        surfaces = _scan_surfaces(plan, path, raw, overrides)
    except theme.ThemeError as exc:
        # A bad override is a storyboard defect like any other: one line, exit 1.
        return False, None, f"FAIL {path}\n  {exc}"
    except LintError as exc:
        return False, None, f"FAIL {path}\n  {exc}"
    except yaml.YAMLError as exc:
        return False, None, f"FAIL {path}\n  YAML parse error: {exc}"
    except (OSError, UnicodeDecodeError) as exc:
        return False, None, f"FAIL {path}\n  cannot read storyboard: {exc}"
    except Exception as exc:  # a linter that tracebacks gives no verdict at all
        return False, None, f"FAIL {path}\n  malformed storyboard: " \
                            f"{exc.__class__.__name__}: {exc}"

    hits = _denylist_scan(surfaces)
    report = format_table(plan)
    warning = budget_warning(plan)
    if warning:
        report += "\n\n" + warning
    # Craft warnings ride the report exactly as the budget warning does: printed
    # for the human, never touching the exit code.
    for extra in plan["warnings"]:
        report += "\n\n" + extra
    if hits:
        return False, plan, report + "\n\nFAIL — anonymisation:\n  " + "\n  ".join(hits)
    return True, plan, report + f"\n\nOK {path}"


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    ok, _plan, report = lint(Path(argv[1]))
    print(report)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
