# MIP Agent Guide — Index

**Read when:** Task intent is unclear and you need to pick one guide page.

Optional router only. Skip this page (and `AGENTS.md` / `00-agent-workspace`) when the task already names a target page. Never read every page or scan the wiki tree.

## Routing

| Task | Page key | `--topic` |
|------|----------|-----------|
| Refusal, product language | `00-agent-workspace` | `scope` |
| First steps, new user | `01-onboarding` | — |
| Analysis workflow, run modes | `02-analysis-workflow` | — |
| Python API, filters | `03-mip-client-api` | `filters` |
| Preprocessing builders | `03-mip-client-api` | `preprocessing` |
| Notebook create/edit/run | `04-jupyter-mcp` | `payload` |
| Connection, auth, backend | `05-env-and-backend` | `from_env` |
| Resume after compaction | `06-runtime-state` | — |
| Algorithm catalog (31) | `07-pipeline-algorithms` | `methods` |
| Multi-step study flow | `agent-exploration` | — |
| Stroke analysis | `recipes/stroke-analysis` | `novel` |
| Repo dev, tests, releases | `dev-contributor` | — |

CLI: `jupyter-mcp read-guide --page PAGE --topic TOPIC` (hosted) or `mip guide PAGE --topic TOPIC` (local).

User docs: workspace `docs/` via `search-docs`. Full API contract (repo checkout only): `python-client/expected_library.md`.

Skip unless requested: `.venv/`, `.ipynb_checkpoints/`, `.playwright-cli/`, `uv.lock`, `build/`, `*.egg-info/`, `__pycache__/`, `python-client/tests/`.
