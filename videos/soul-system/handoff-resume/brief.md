# Brief — handoff-resume

Sources read in full (2026-08-17): upstream `skills/soul-handoff/SKILL.md` ·
`skills/soul-resume/SKILL.md`. Interview held 2026-08-17: provenance cut is
the Body's call; scope and takeaway were Body-delegated recommendations,
confirmed (or revised) at gate 1.

**Mission** (Q1): help a developer deciding whether to adopt see that a
session's death does not cost the working state — the work continues.

**What the pair is:** `/soul-handoff` flushes anything volatile into the
durable records, then writes a thin cursor (`.soul/handoff.md`) that POINTS —
where we are, the next step, references — never copies. `/soul-resume` reads
the cursor, resolves what it points to, restates where things stand, and
continues from the next step.

**When someone reaches for it:** at the end of any real session — inside the
system it is default hygiene (contract rule 6), not an emergency tool. The
video carries this through the hook's universal claim ("Your session ends
before the work does"), not through an instruction.

**When they would NOT:**
- To summarize a conversation — that is `/compact`'s job; the cursor is thin
  and leans on it. (The one boundary the video makes visible: "pointers, not
  prose.")
- To store content — the durable records are the source of truth; the cursor
  only references them.
- A throwaway sitting with nothing volatile has nothing to hand off.

**The one thing to remember:** the next session continues where this one
stopped — nothing re-derived. (Mechanism line "pointers, not prose" is beat-3
texture; the series close echoes the pilot's sentence shape.)

**Cut by decision** (interview, 2026-08-17): pointer provenance tags
(`[read]`/`[inherited]`, F061) — mechanics beyond orientation depth; they
stay in the SKILL.md where adopters find them.

**Demo/captures:** none — commands appear as mono labels, the cursor card
shows the skill's own template field names; nothing fabricated (Q2/Q13/Q22).

**Beat trace** (every script beat maps here):
1. hook → mission + universal scope
2. the break → the cost: working state dies mid-task
3. the handoff → mechanism: thin cursor, pointers not prose
4. the resume → THE takeaway: continues mid-lane, nothing re-derived
5. the close → series line ("…survives the session.")
6. outro → call to action
