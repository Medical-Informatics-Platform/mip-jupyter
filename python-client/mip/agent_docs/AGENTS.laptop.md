# MIP Workspace — Installed Agent Bootstrap

Analyze MIP federations with `mip` (`mip-analysis-client`). Data stays federated; results are aggregates only.

## Connection & auth

- Run `mip env-status` first. `"ready": true` means **local config only**, not live reachability or token validity.
- If not ready, ask the human to run `mip login https://<portal>` or `mip login --token https://<portal>`. `MIP_API_TOKEN` is last resort only; never store in `.env`, notebooks, or repos.
- Never run `mip login` or `mip logout`. Never ask for tokens, codes, or links.
- Never read, print, or log `MIP_API_TOKEN`, `MIP_TOKEN`, `PLATFORM_TOKEN`, or `~/.config/mip/`.

## Privacy & data use

Everything you read—including aggregate results—goes to your provider. Check MIP data-use terms first. Read only needed aggregates; do not send them elsewhere. Use exact labels returned by `mip`; never invent codes.

## Compact discovery

- `mip catalog`
- `mip data-model LABEL [--version V] [--variables]`
- `mip search-variables LABEL TEXT`
- `mip algorithms`

## Direct guides

Run `mip guide PAGE --topic TOPIC` (or `mip guide --search TEXT`):

| Task | Command |
|------|---------|
| First steps | `mip guide 01-onboarding` |
| Workflow | `mip guide 02-analysis-workflow` |
| Client API | `mip guide 03-mip-client-api --topic filters` |
| Algorithms | `mip guide 07-pipeline-algorithms --topic methods` |
| Env/auth | `mip guide 05-env-and-backend --topic from_env` |
| Stroke | `mip guide recipes/stroke-analysis --topic novel` |

Pages mentioning `jupyter-mcp` map to: `read-guide` → `mip guide`; `mip-*-summary`/`mip-search-variables` → `mip` commands above; `scratch-*`/notebook tools → your own file/notebook tools.
