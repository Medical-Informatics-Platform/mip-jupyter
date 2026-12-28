# Project Memory

Runtime state for **mip-jupyter** agent sessions. Augments—never overrides—static docs (`AGENTS.md`, `python-client/mip/agent_docs/`).

- Chat state: `.llm/chats/<chat_id>/` (git-ignored)
- Templates: `.llm/templates/` (6 files)
- Policy: no secrets, tokens, raw data, or large sensitive outputs.
- Notebooks: track path, stable marker, execution status, and summarized outputs.
