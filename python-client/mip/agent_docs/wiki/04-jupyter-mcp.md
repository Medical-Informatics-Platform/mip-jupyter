# Jupyter MCP — Curated Notebook Tools

**Read when:** Creating, editing, running, or inspecting notebooks via `jupyter-mcp`.

Bridge: `jupyter-mcp <cmd>` or `python -m dev.jupyter_mcp_cli <cmd>` (`JUPYTER_MCP_URL` preset; native `mcp__*` disabled in vLLM shell-bridge mode).

## Tool payload safety

Keep arguments small, valid JSON. Enforced limits:
- Shell: **2,048** | Direct cell write (`append-markdown`, `append-code`, `edit-cell`): **4,000**
- `read-cell`, `scratch-to-notebook` cell: **20,000** | Scratch (`read`/`write-file`/`append-lines`): **8,000**
- `scratch-replace-snippet` old/new: **1,024** each

Forbidden: `write_stdin`, heredocs, workspace redirects, `python -c` >500 chars, `--content-file -`, paths outside workspace, raw `.ipynb` reads.

Flow: write **one** `scratch/<name>.py` with `# %%` markers (`scratch-write-file`), run `python scratch/<name>.py`, then `scratch-to-notebook` once. No per-cell fragments.
- Creation: new notebooks under `scratch/` via `create-notebook` or `scratch-to-notebook`.
- Execution: `run-cell` runs **prerequisite code cells** in one kernel; writes outputs only to target cell.
- Changed-script append: `scratch-to-notebook` has **no overwrite option** (`mip_scratch_source`: `path`, `size_bytes`, `mtime`). Re-transferring a changed script appends cells—inspect first, use a fresh path or cell edits.
- Recovery: run `scratch-list`, `notebook-outline`, or `read-cell` before editing or retrying any write (after formatting errors).

## Commands

Prefix each with `jupyter-mcp`:

```bash
read-guide --page 07-pipeline-algorithms --topic methods
search-docs "quickstart"
notebook-outline scratch/my.ipynb
read-cell scratch/my.ipynb 0 --max-chars 3000
scratch-list
scratch-write-file scratch/my.py "import mip"
scratch-copy-template scratch/from_tpl.py --source examples/algorithm_examples.py
scratch-append-lines scratch/my.py "print('ok')"
scratch-replace-snippet scratch/my.py "OLD" "NEW"
scratch-to-notebook scratch/my.py scratch/my.ipynb --title "My analysis"
create-notebook scratch/x.ipynb
append-markdown scratch/x.ipynb "Notes"
append-code scratch/x.ipynb "1 + 1"
edit-cell scratch/x.ipynb 0 "Updated" --cell-type markdown
run-cell scratch/x.ipynb 1 --timeout 30
run-all-cells scratch/x.ipynb --timeout 60
open-file scratch/my.ipynb
mip-env-status
mip-catalog-summary --limit 10
mip-data-model-summary Stroke --version 3.7
mip-search-variables Stroke "NIHSS" --version 3.7 --limit 10
mip-algorithm-summary --limit 20
```

`scratch-write-file` also accepts `--content-file <path>`. Positional `code` on `mip-data-model-summary` and `mip-search-variables` expects **discovered labels** (`--version` separate).
