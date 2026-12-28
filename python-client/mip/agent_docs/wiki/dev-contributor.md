# Developer and Contributor Guide

**Read when:** Modifying `python-client/mip/`, `dev/`, tests, docs, Docker images, or preparing releases.

## Checkout map

- `python-client/` — self-contained `mip-analysis-client` (`import mip`); must never import or read outside itself.
- `python-client/mip/agent_docs/` — packaged guide (12 keys, 13 Markdown files) backing `mip guide` and `dev/jupyter_mcp_tools.py`.
- `python-client/expected_library.md` — public API contract; update with `docs/user/api-reference.md` and `03-mip-client-api` when API changes.
- `workspace/` — seeded notebook template (`Welcome.ipynb`).
- `docs/user/` — canonical user docs copied into workspace `docs/`.
- `dev/` — local runner, MCP bridge, Codex bootstrap, and workspace checks.
- `docker/` — `singleuser/` and `hub/` image definitions.

External repos: deployment/ops live in `mip/deployment`; notebook operator (`hbpmip/mip-notebook-operator`) lives in `Medical-Informatics-Platform/mip` (`operator/`, `documentation/notebook-operator.md`); runnable examples (`algorithm_examples.py`, `FERES/feres_analysis.ipynb`) live in `Medical-Informatics-Platform/mip-examples` (clone into git-ignored `workspace/examples/`).

## Prerequisites, packaging & entry points

- Local Codex: `codex-acp` on `PATH` (`npm install -g @zed-industries/codex-acp`; runner wraps it). Optional debugging CLI: `npm install -g @openai/codex`.
- Build backend: Hatchling (`pyproject.toml` and `python-client/pyproject.toml`).
- Python ranges: root `>=3.11.5,<3.13`; `python-client` `>=3.10,<3.13`.
- Extras: `--extra dev` (pytest), `--extra notebook` (plotting/widgets).
- Scripts: `mip` (`mip.cli:main`), `mip-notebook` (`dev.notebook:main`), `mip-jupyter-mcp` (`dev.jupyter_mcp_cli:main`).
- Entry point: `jupyter_ai.personas` → `cohort-scout`.

## Verification

```bash
uv sync --extra dev
uv run pytest dev python-client/tests -q
uv run python python-client/verify_script.py
scripts/eval-cohort-scout-context.sh
```

Client-only check from `python-client/`: `uv sync --extra dev --extra notebook`, then `uv run pytest -q` (mock HTTP with `unittest.mock`; no live calls). Image check: `scripts/smoke-singleuser-image.sh <tag>`. Hub spawner tests (`docker/hub/test_notebook_spawner.py`, `docker/hub/test_notebook_api_spawner.py`) run inside the hub image in CI after build.

`workspace/Welcome.ipynb` outputs must remain empty with `null` execution counts.

## Further docs

- Layout: `docs/repository-layout.md`
- Releases & CI: `docs/release-process.md`
- Operators & images: `docs/operators.md`
- Codex prototype: `docs/jupyter-ai-codex.md`
