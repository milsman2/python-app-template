
# Python App Template

A modern, modular Python application template with robust CI/CD, best practices, and synthwave terminal UI. This project demonstrates clean architecture, packaging, and workflow automation for professional Python development.

## Features
- **Modular Structure**: src layout, clear separation of core, UI, models, and tests
- **Synthwave Terminal UI**: Rich + pyfiglet for beautiful astronomical data display
- **Robust CI/CD**: GitHub Actions for linting, testing, Docker multi-arch builds, Trivy scanning, and releases
- **Best Practices**: Type hints, logging, config management, reusable workflows, DRY code
- **Packaging**: pyproject.toml, src layout, testable modules, versioned releases

## Architecture

```
python-app-template/
├── src/sample_python_app/
│   ├── app/          # Runner, scheduler, and metrics lifecycle
│   ├── core/         # Configuration, logging, and metrics
│   ├── models/       # Data models (Pydantic)
│   ├── ui/           # Terminal UI (synthwave)
│   ├── services/     # HTTP client and data_loader API logic
│   └── main.py       # Entry point
├── tests/            # Unit tests
├── data/             # Sample data
├── Dockerfile        # Containerization
├── pyproject.toml    # Packaging
├── .github/workflows # CI/CD workflows
```

## Frameworks & Libraries
- **rich**: Terminal formatting and color
- **pyfiglet**: ASCII art for synthwave look
- **pydantic**: Data validation and settings
- **httpx**: HTTP requests
- **uv**: Dependency and environment management
- **Ruff**: Linting, isort-style import sorting, and Black-compatible formatting
- **mypy**: Static type checking
- **pytest**: Testing
- **coverage**: Test coverage reporting

## CI/CD & Workflows

- **cache-uv-build.yaml**: Reusable workflow for warming the uv dependency cache
- **ruff.yaml**: Checks lint, formatting, and types with Ruff and mypy
- **pytest.yaml**: Runs unit tests and reports coverage
- **docker-build-and-scan.yaml**: Reusable multi-architecture Docker build and Trivy vulnerability scan
- **release.yaml**: Creates semantic releases and publishes release tags
- **ci-cd.yaml**: Top-level pipeline for linting, tests, image builds, scans, and releases

The top-level pipeline runs on pushes, pull requests, and manual dispatches.
Pull requests run lint and tests without publishing images or releases. Pushes
can build and push images; release is eligible on `main` and version tags after
the image job succeeds. Manual dispatch currently runs checks but skips the image
and release jobs. Reusable calls use the caller's event context. See
[GitHub agent operations](docs/github-agent-operations.md) for review guidance,
workflow limitations, configuration, and cost forecasting.

Another workflow can invoke the pipeline using `workflow_call`:

```yaml
jobs:
  ci-cd:
    uses: milsman2/python-app-template/.github/workflows/ci-cd.yaml@main
    with:
      UV_VERSION: "0.12.7"
      PYTHON_VERSION: "3.13"
    permissions:
      contents: write
    secrets: inherit
```

For reusable calls, set the `UV_VERSION` and `PYTHON_VERSION` inputs explicitly
to override the pipeline defaults; repository variables alone do not override
those input defaults. Docker image publishing requires `DOCKER_USERNAME` and
`DOCKER_REPOSITORY` variables and the inherited `DOCKERHUB_TOKEN` secret.

Use the write-enabled pipeline only for trusted pushes on refs that are eligible
for a release. GitHub can reject the full reusable pipeline before any job starts
when the caller grants only `contents: read`, because the nested `release.yaml`
workflow requests `contents: write`, even though it is guarded for pull requests.
For read-only PR validation, call `.github/workflows/ruff.yaml` and
`.github/workflows/pytest.yaml` directly instead.

For local workflow composition, use a relative path instead:

```yaml
jobs:
  ci-cd:
    uses: ./.github/workflows/ci-cd.yaml
    secrets: inherit
```

### Docker Build Safety Features
- **Multi-arch builds**: Uses Docker Buildx and QEMU for isolated, reproducible builds across amd64 and arm64
- **Trivy SHA-image scan**: Scans the initial commit-SHA image for critical/high OS and library vulnerabilities after push and before GitHub release creation
- **Trivy release-image scan**: Rebuilds and pushes the version-tagged image after semantic release, then scans it again; a failure fails the pipeline but does not undo the already-published image or GitHub release
- **Buildx isolation**: Ensures builds are run in a clean environment, reducing risk of contamination
- **Secrets management**: DockerHub credentials and other secrets are handled securely via GitHub Actions
- **Minimal base image**: Dockerfile uses slim Python base for reduced attack surface
- **No root user**: The runtime image runs as the `nonroot` user

## Python Best Practices
- **src layout**: Prevents import shadowing, enables clean packaging
- **pyproject.toml**: Modern build system, dependency management
- **Type hints**: Static analysis, clarity
- **Logging**: Traceability for inputs, API calls, UI rendering
- **Modularization**: Dedicated UI, app lifecycle, core configuration, and service modules
- **Testing**: pytest for unit and integration tests
- **CI/CD**: Automated lint, test, build, scan, release
- **Multi-arch Docker**: Builds for amd64 and arm64

## Getting Started
1. Clone the repo
2. Install uv, then synchronize dependencies (including development tools): `uv sync`
3. Run lint, formatting, type checks, and tests with coverage: `uv run checks`
4. Run tests only: `uv run pytest`
5. Run app: `uv run sample-python-app`
   - Starts a persistent scheduler and a metrics server on port 8000.
   - Fetches weather every minute and displays astronomical/forecast data once per day.
6. Build Docker: `docker build -t python-app-template .`

## Closing a change

Use the project `closeout-change` Copilot skill, or follow the local
[closing workflow](docs/github-agent-operations.md#local-closing-workflow).
The command always runs the full uv checks, prepares local CodeGraph context,
and requires explicit code and Markdown review (including `AGENTS.md`) before
committing, pushing, and opening or updating a PR. It never approves or merges.

```sh
git switch -c feature/my-change
uv run closeout setup  # Only when compatible CodeGraph is missing
uv run closeout prepare --files README.md
# Read .closeout/packet.json and complete .closeout/review.json.
uv run closeout submit --message "docs: update guidance" --title "Update guidance"
```

Select every changed file explicitly, including both sides of renames. Separate
unrelated changes first; the command never hides or discards them. Feature-branch
pushes can trigger the existing Docker publishing workflow.

## Contributing
- Use Ruff for linting, isort-style import sorting, and Black-compatible formatting.
- Write Google-style docstrings and keep application source type-checkable with mypy.
- Run `uv run checks` before submitting changes.
- See [AGENTS.md](AGENTS.md) for repository-specific development instructions.
- Follow [agent review and merge guidance](docs/github-agent-operations.md) for
  agent-assisted and other pull requests.
- Write tests for new features
- Use modular, reusable workflows

## License
MIT

---
This template is ideal for modern Python apps with clean architecture, robust automation, and beautiful terminal UI.
