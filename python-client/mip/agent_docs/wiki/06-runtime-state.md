# Runtime State and Resume

**Read when:** Resuming after context compaction, reading a handoff, or handling a pivot, fork, or reset.

Skip this page for one-shot answers or small edits with no active runtime state.

## Minimal resume order

Only after compaction or resume (not on cold start):

1. Open `.llm/project.md` if present.
2. Open `.llm/chats/<chat_id>/state.md` and `handoff.md` for the known chat.
3. Open the active objective file named in `state.md` if present.
4. Read `journal.md`, `decisions.md`, `artifacts.md`, or `archive/` only on demand.

Classify the request (continuation, simple edit, pivot with carry-over, fork, or explicit hard reset) per `.llm/README.md`.

## Artifact recovery

When resuming from existing artifacts, use bounded reads:

- Run `scratch-list` to find existing `scratch/*.py` and `scratch/*.md` scripts.
- Use bounded `scratch-read`, `notebook-outline`, and `read-cell` calls instead of regenerating large scripts.
- Delegate script/notebook mechanics to `04-jupyter-mcp`.

## Safe state & notebook tracking

- Track notebooks by **path**, **stable cell marker** (heading, first line, or explicit marker), index if known, execution status, and summarized output/error—never rely on cell index alone.
- Record verification status explicitly: `not verified | partially verified | verified | failed`.
- In `analysis-long` mode, record data model, dataset/variable labels, cohort filter, pipeline, analysis ID, polling status, and aggregate summary.
- Never store secrets, tokens, private connection strings, raw private data, or large sensitive outputs in `.llm/` or state notes.
