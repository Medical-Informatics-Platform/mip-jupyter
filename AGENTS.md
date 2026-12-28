# MIP Jupyter — Agent Bootstrap

Repository-only guide for **mip-jupyter** (JupyterLab workspace + `mip` client). Stay inside this repo unless asked otherwise.

## Guardrails

- Never print, log, or commit secrets/tokens (`MIP_TOKEN`, `PLATFORM_TOKEN`, `MIP_API_TOKEN`, …).
- No git commit, push, reset, stash, or remote changes unless explicitly asked.
- Ignore `.venv/`, `.ipynb_checkpoints/`, `.playwright-cli/`, `uv.lock`, `build/`, `*.egg-info/`.
- Scope, refusal wording, product language: `python-client/mip/agent_docs/wiki/00-agent-workspace.md`.

## Direct task routing

No forced startup chain. Open **one** target page first:

- Task unclear → `python-client/mip/agent_docs/INDEX.md`
- Client/dev/tests/docs → `python-client/mip/agent_docs/wiki/dev-contributor.md`
- API details → `03-mip-client-api.md` (read `python-client/expected_library.md` only if insufficient)
- Compaction/handoff resume only → `06-runtime-state.md` + minimal `.llm/` state
