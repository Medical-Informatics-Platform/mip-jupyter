# Release process

## Versioning

- The `mip-analysis-client` distribution in `python-client/` uses the mip-jupyter release version. Set `version` in `python-client/pyproject.toml` to the release tag, run `uv lock` from the repository root, and commit both files before publishing. The workflow checks the tag against the package version before building. Pre-releases ship images only.
- Container images are tagged separately (for example `hbpmip/mip-jupyter:dev`).

## Build checklist

1. Run client tests: `python3 -m pytest python-client/tests -q`
2. Build single-user image: `docker build -f docker/singleuser/Dockerfile -t mip-jupyter:<tag> .`
3. Build Hub image: `docker build -f docker/hub/Dockerfile -t mip-jupyterhub:<tag> .`
4. Smoke-test the single-user container:
   - Jupyter opens at `/home/jovyan/work`
   - `Welcome.ipynb`, `docs/`, and `scratch/` are visible; `examples/` is visible
     when the cluster mounts the shared examples (`scripts/smoke-singleuser-image.sh`
     mounts a fixture)
   - `docs/` contains user guides from `docs/user/` (quickstart, api-reference, troubleshooting)
   - `python-client/mip/agent_docs/` is **not** in the file browser
   - `import mip` succeeds in a notebook
   - `python-client/` and Dockerfiles are not in the file browser
5. Verify agent docs in image (operator):
   - `ls /opt/mip-agent-docs/llm/wiki/` includes `00-agent-workspace.md`
   - `agent_read_guide` MCP tool returns content
6. Hub integration smoke (in `mip/deployment`):
   - User login → `Welcome.ipynb` → `Client.from_env()` succeeds
   - Platform token refresh works when configured

## CI

GitHub Actions workflows in `.github/workflows/`:

- `ci.yml`: unit tests and Docker builds on push and pull requests.
- `sast.yml`, `sca.yml`, `container-scan.yml`, `secrets-scan.yml`: security gates on pull requests (see [ci/README.md](../ci/README.md)).
- `ebrains.yml`: mirrors `master` and tags to EBRAINS GitLab.

## Publishing

Publishing a GitHub release runs `release-client.yml`, which publishes the `mip-analysis-client` wheel and sdist to [PyPI](https://pypi.org/project/mip-analysis-client/) (releases are immutable, so assets cannot be attached after publishing), and `publish_images.yml`, which builds and pushes both images, tagged with the release tag, to Docker Hub and EBRAINS Harbor:

- `hbpmip/mip-jupyter` (single-user)
- `hbpmip/mip-jupyterhub` (Hub)

Harbor copies live under `docker-registry.ebrains.eu/medical-informatics-platform/`. The image workflow uses the `DOCKER_USERNAME`, `DOCKER_PASSWORD`, `HARBOR_USERNAME`, and `HARBOR_PASSWORD` repository secrets. Register the `mip-analysis-client` Trusted Publisher on PyPI for this repository, workflow `release-client.yml`, and environment `pypi`. Update `docker/hub/jupyterhub_config.py` image references when rolling out a new single-user tag.
