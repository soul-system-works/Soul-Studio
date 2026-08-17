# Research — skill-video ecosystem survey (2026-08-17)

Question (the Body's): are there skills in the wild that autogenerate
descriptive videos for Claude skills — to use, adopt, or borrow from?
Method: skills.sh registry sweep (`npx skills find` across video / animation /
explainer / manim / remotion / demo / screencast / documentation queries) +
web search + per-candidate page reads. Done during the Soul-System pilot,
carried here at the repo split.

## Headline

**Nothing to adopt wholesale; several architectures worth borrowing; and the
specific niche — SKILL.md → descriptive video — is unoccupied.** The ecosystem
has per-artifact adapters (pull request → video, website → video) but no
skill-to-video, and none of the surveyed pipelines have the four properties
this repo's design accreted from incidents: byte-deterministic renders with a
content-hash manifest, staleness tracking against source docs, a fabrication
ban (frozen real runs only), and an anonymization gate.

## Adopt directly

- **[manimce-best-practices](https://skills.sh/adithya-s-k/manim_skill/manimce-best-practices)**
  (adithya-s-k/manim_skill, ~3K installs, ~1.1K-star repo) — Manim CE
  authoring guidance. Already named in `docs/video-pipeline.md`'s toolchain
  table as the Phase-2 authoring reference; never installed. Cheap win before
  authoring the remaining videos.

## Borrow ideas from

- **[HyperFrames](https://skills.sh/heygen-com/hyperframes/hyperframes-animation)**
  (heygen-com, open source, ~41K stars) — the most instructive find. Its
  [`pr-to-video`](https://skills.sh/heygen-com/hyperframes/pr-to-video)
  (~160K installs) runs a six-step flow that is structurally this pipeline:
  ingest source → generate a design system → storyboard/script → visual
  enrichment → frame rendering via a bounded worker pool → export; they
  independently landed on "no capture step, no real assets". Two transferable
  ideas: (1) the **base-engine + per-source-adapter family** (pr-to-video,
  website-to-video, faceless-explainer…) — if this repo ever generalizes,
  "skill-to-video" is the adapter and the renderer is the engine; (2) the
  **five-layer motion system** (atomic rules → multi-phase blueprints → scene
  transitions → motion patterns → runtime adapters) — a more principled
  version of components.py's graduation path. Their engine itself (GSAP /
  browser rendering, HeyGen narration tie-ins) fails this repo's determinism
  and fabrication constraints: borrow the architecture, not the renderer.
- **[Official Remotion skills](https://skills.sh/remotion-dev/skills/remotion-best-practices)**
  (remotion-dev, ~482K installs; viral Jan-2026 launch, 6M+ views) — proof of
  category demand at scale. Remotion renders via headless Chrome, so
  byte-determinism is weaker than the Cairo/ffmpeg path here; ledger Q12's
  choice of Manim CE stands. [`remotion-create`](https://skills.sh/remotion-dev/skills/remotion-create)
  is scaffolding only, not an authoring pipeline.
- **Manim explainer skills** —
  [`ecc@manim-video`](https://skills.sh/affaan-m/ecc/manim-video) (~6.4K),
  [`manim-composer`](https://skills.sh/adithya-s-k/manim_skill/manim-composer)
  (~1.9K), [Hermes' manim-video](https://skillselion.com/skills/nousresearch/hermes-agent/manim-video).
  Same engine as here; prompt → plan → render → stitch flows with a
  research-the-concept-first phase (this repo's stricter analogue: read the
  declared inputs, never memory). None have determinism guarantees, staleness
  tracking, human gates, or a fabrication ban.
- **[record-tui](https://skills.sh/antjanus/skillbox/record-tui)** — terminal
  recording; this repo already holds the stricter form (Q13: VHS is a capture
  instrument only, text into the renderer).
- **[Claude-Code-Video-Toolkit](https://github.com/wilwaldon/Claude-Code-Video-Toolkit)**
  (~73 stars, curated reference) — a map of the space: Remotion, Manim,
  Playwright screen recording, YouTube clipping, ffmpeg post-processing. No
  documentation-to-video pipeline in it.

## Not relevant

The highest-install "video" skills (prime-skills/runcomfy ComfyUI family,
HeyGen avatar/AI-generation) produce synthetic footage — the opposite of
descriptive, deterministic, nothing-invented explainers.

## Reading the empty niche

Four hypotheses were weighed for why no skill-to-video exists. Verdict:
mostly **timing** (distributable skills exploded ~Jan 2026; the population of
skills needing explainers barely exists yet — adjacent adapters like
pr-to-video show demand arriving artifact-by-artifact), plus a real kernel of
**hard-to-get-right**: the difficult part is taste and truthfulness, not
rendering — the pilot needed five watch-verdict drafts, and Soul-System's
SOUL-176 recorded every machine gate green while the artifact failed. That
difficulty argues FOR the gated-pipeline shape, and it means this pipeline
should never compete on the zero-human "autogenerate" axis. "Synthetic is
better" is true only for marketing goals this repo doesn't have: a generated
demo showing behavior a tool doesn't have is worse than no video.

**Standing conclusion:** build for the seven Soul videos; keep the
engine/theme seam clean (it is one file wide — theme.py); revisit
generalization when a second user exists.
