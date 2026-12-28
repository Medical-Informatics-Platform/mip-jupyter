# Agent Exploration Workflow

**Read when:** Running a multi-step exploration, catalog audit, or open-ended analysis study.

Skip for tiny single-cell edits (`04-jupyter-mcp`). Use `CODEX_REASONING_EFFORT=medium` when available.

## Phased exploration loop

1. **Discover:** check connection status and inspect available data models, datasets, and variables with compact metadata summaries. Confirm coverage before modeling.
2. **Narrow:** compare candidate algorithms (`07-pipeline-algorithms`), then commit to **one** primary hypothesis and dataset slice.
3. **Execute & track:** build the analysis incrementally, verify it runs cleanly end-to-end, and update the plan at each step. Never repeat completed exploration steps.
4. **Deliver:** produce the final verified notebook artifact and report concise aggregate findings plus next action.

## Recovery & stopping

- If a tool call fails, inspect existing artifacts before retrying (`04-jupyter-mcp`).
- After compaction, resume from existing artifacts (`06-runtime-state`).
- If exploration is not converging, stop and ask the user.
- Stop once the deliverable notebook runs end-to-end.

## Delegate mechanics

- Script/notebook tools and limits: `04-jupyter-mcp`
- Client API and preprocessing: `03-mip-client-api`
- Algorithm catalog: `07-pipeline-algorithms`
- Domain recipe (e.g., stroke): `recipes/stroke-analysis`
