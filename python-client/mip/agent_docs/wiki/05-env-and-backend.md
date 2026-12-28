# Environment and Backend Configuration

**Read when:** How connection configuration, environment variables, token refresh, or remote login work.

```text
Jupyter notebook -> mip client -> platform-backend (/services) -> Exaflow
```

## Client.from_env()

Environment variables read by `Client.from_env()`:

| Variable | Purpose |
|----------|---------|
| `PLATFORM_BACKEND_URL` / `MIP_BASE_URL` | Backend URL ending in `/services` |
| `PLATFORM_TOKEN` / `MIP_TOKEN` | Hosted bearer token (ignored on remote path) |
| `MIP_URL` | Remote portal `https://<host>`; derives `{MIP_URL}/services` |
| `MIP_API_TOKEN` | Remote last-resort token; requires a remote portal |
| `PLATFORM_BACKEND_TIMEOUT` | Timeout in seconds (default `30`) |
| `PLATFORM_BACKEND_ALLOW_REDIRECTS` | `1`/`true`/`True` to follow redirects |

Precedence & safety rules in `Client.from_env()`:

- Remembered portal: `default` in `~/.config/mip/credentials.json` (`mip login`) is used only when `MIP_URL`, `PLATFORM_BACKEND_URL`, and `MIP_BASE_URL` are all unset.
- Same-origin HTTPS: `MIP_URL` and backend URL must share scheme, host, and port. HTTPS required except loopback (`localhost`, `127.0.0.1`, `::1`); embedded credentials forbidden.
- `MIP_API_TOKEN` requires a remote portal; imports into saved sign-in (SHA-256 tagged) so rotation works (read-only homes renew in memory only). An existing `mip login` sign-in always wins and is never replaced.
- Remote isolation: on the remote path, `MIP_TOKEN`, `PLATFORM_TOKEN`, and `mip_token`/`.mip_token` are ignored.
- **Hosted (JupyterHub):** when non-remote, token precedence is `PLATFORM_TOKEN` → `MIP_TOKEN` → `mip_token`/`.mip_token` file (cwd). Under default `kubespawner`, `pre_spawn_hook` (`inject_platform_token`) injects `MIP_TOKEN` at spawn (dummy-auth fallback: Hub's `MIP_TOKEN`/`PLATFORM_TOKEN`). Under `operator`/`operator-api`, `MIP_TOKEN` is **not** in pod env; `mip` fetches the first token on demand from `GET {JUPYTERHUB_API_URL}/platform-token`.
- **Hub refresh:** using `JUPYTERHUB_API_URL` + `JUPYTERHUB_API_TOKEN`, client calls `GET {JUPYTERHUB_API_URL}/platform-token` (`allow_redirects=False`; rejects redirects, non-200, invalid/expired tokens). `platform_token_service.py` permits only the user's own server token: **403** unauthenticated/service/wrong token (never suggest `/hub/token`); **401** missing or expired/unrefreshable (re-login to Hub).

## Own computer & defaults

- Local runner (`uv run mip-notebook`): `http://127.0.0.1:8080/services`. Image default: `http://platform-backend:8080/services`.
- Remote login: `mip login https://<host>` (device flow) or `mip login --token https://<host>`; `mip logout` revokes and removes saved credentials. Guide: `docs/user/remote-access.md`.

## Security

Never commit or log tokens/cookies. Codex shell excludes `*PASSWORD*`, `*TOKEN*`, `*SECRET*`, `*COOKIE*`, `*SESSION*`.

Source: `python-client/mip/client.py`, `keycloak.py`, `transport.py`.
