# Developer and Contributor Guide

**Read when:** The user is modifying `python-client/mip/`, tests, the notebook runner, or preparing commits.

**Skip if:** The user is doing federated analysis in a notebook — use `01-onboarding.md` or `02-analysis-workflow.md` instead.

## Project structure

- `workspace/Welcome.ipynb` — local getting-started notebook
- `examples/` — not in this repo: the examples (e.g. `feres_analysis.ipynb`) live in
  `Medical-Informatics-Platform/mip-examples`; clone it into `workspace/examples/` (git-ignored) for local runs
- `docs/user/` — canonical user documentation (shipped to workspace `docs/`)
- `python-client/` — the `mip-analysis-client` package (import `mip`); self-contained, released with every mip-jupyter release, at its version
- `python-client/tests/` — client unit tests; workspace checks (docs, notebook, jupyter-mcp) live in `dev/`
- `python-client/expected_library.md` — public API contract exercised by `workspace/Welcome.ipynb`
- `python-client/mip/agent_docs/` — this agent wiki, shipped in the wheel; `mip/agent.py` (guide + compact summaries) backs both the `mip` command and the hosted Jupyter MCP tools in `dev/jupyter_mcp_tools.py`

Do not hand-edit generated artifacts in `build/`, `*.egg-info/`, or `__pycache__/`.

When the public API changes, update these together:

- `python-client/expected_library.md`
- `docs/user/api-reference.md`
- `python-client/mip/agent_docs/wiki/03-mip-client-api.md`

Notebook outputs in `workspace/Welcome.ipynb` should be re-run after API changes. Prefer committed outputs for onboarding notebooks (documented convention).

## Build, test, and development

```bash
uv sync --extra dev
uv run mip-notebook
npm install -g @zed-industries/codex-acp   # dev tests import the Codex persona
uv run pytest dev python-client/tests -q
uv run python python-client/verify_script.py
```

Run the client tests from `python-client/` with both extras installed. The
notebook extra supplies the plotting dependencies used in the test suite.

```bash
uv sync --extra dev --extra notebook
uv run pytest -q
uv run python verify_script.py
```

For notebook widgets and plotting in a standalone installation, use
`python3 -m pip install "mip-analysis-client[notebook]"`.

Discover data models before creating an `AnalysisSet`:

```python
client.catalog().data_model("code", version="x.y")
```

## Coding style

- Python 3, PEP 8, 4-space indentation
- `snake_case` functions/variables, `PascalCase` classes, `UPPER_SNAKE_CASE` env vars
- Docstrings for public APIs
- Explicit error messages; no hidden network side effects in tests

## Testing guidelines

- Files: `test_*.py`; methods: `test_<behavior>`
- Mock HTTP calls with `unittest.mock`, including `requests.Session`. Keep tests free of live HTTP calls.
- Add a regression test with every behavior fix.
- `python-client/` must not import or read anything outside itself

## Commit and PR guidelines

- Concise imperative commit subjects, e.g. `fix(client): handle expired token refresh`
- One logical change per commit
- PRs: what changed, why, test commands, config/env impacts
- Notebook/UX changes: screenshots or output snippets

## Security

Never commit credentials. Use `PLATFORM_BACKEND_URL`, `PLATFORM_TOKEN`, `MIP_TOKEN`, `PLATFORM_BACKEND_TIMEOUT`, and `PLATFORM_BACKEND_ALLOW_REDIRECTS`.

**Next file:** The specific `python-client/mip/` module under change.
