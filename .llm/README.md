# LLM Runtime State

Lightweight filesystem memory under `.llm/` for resuming work across compaction/handoffs. Augments static instructions; never overrides `AGENTS.md`, `python-client/mip/agent_docs/`, or the active user request.

## Layout

- `.llm/project.md` — compact repo-level runtime summary
- `.llm/templates/` — `state.md`, `handoff.md`, `journal.md`, `decisions.md`, `artifacts.md`, `objective.md`
- `.llm/chats/<chat_id>/` — per-chat state (`objectives/objective-001.md`, `archive/`), ignored in git via `.llm/chats/*` and `!.llm/chats/.gitkeep`

Do not create chat folders for trivial one-shot edits. Never store secrets, tokens, private connection strings, raw private data, or large sensitive outputs.

## Precedence

`system/developer > AGENTS.md > agent_docs > active user request > active objective > state.md > handoff.md > decisions.md > journal.md > archive/`

## Modes & Transitions

Modes: `lightweight`, `standard`, `analysis-long`.

- **Simple edit:** localized change; no new objective; inspect outline/cells, run affected cells only.
- **Continuation:** extends active objective (default for minor changes).
- **Pivot with carry-over:** marks prior objective `paused`, saves carry-over in `state.md`, starts new active objective (default for major goal changes).
- **Fork:** keeps prior objective, creates a named side objective.
- **Hard reset:** explicit clean-slate request only; archive old objective (never auto-delete) and start fresh.

Ambiguous pivot prompt:
> Do you want this as a pivot that keeps useful context, or a hard reset where I archive the previous objective and start clean?

## Updates & Tracking

- Rewrite `state.md` compactly when objective, mode, status, plan, risk, verification, phase, or next actions change.
- Append brief milestones to `journal.md`; read `journal.md`, `decisions.md`, `artifacts.md`, and `archive/` only on demand.
- Track notebooks by path, stable cell marker, index if known, execution status, and summarized output/error.
- In `analysis-long` mode, also track data model, dataset IDs, variable IDs, filters, cohort, pipeline, analysis ID, polling status, and result summary.
