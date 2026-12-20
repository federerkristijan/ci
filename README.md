# Centralized Shift-Left CI/CD

Reusable GitHub Actions workflows for standardized code quality, application security, dependency analysis and container security across multiple repositories.

Designed for personal software projects using GitHub Free, with centralized security policies and immutable workflow references.

## Architecture

Application repositories consume reusable workflows maintained in this central repository. Project-specific configuration, dependencies, tests and deployment credentials remain within their respective repositories.

## Supported technology stacks

- TypeScript, JavaScript and Next.js using npm
- Python and FastAPI using uv
- Docker-based applications
- Infrastructure and configuration files

## Reusable workflows

| Workflow | Responsibility |
|---|---|
| `typescript.yml` | Dependency installation, linting, formatting, type checking, testing and builds |
| `python.yml` | Locked dependency installation, Ruff, mypy and Pytest |
| `security.yml` | Secret detection, static application security testing and configuration scanning |
| `sca.yml` | SBOM generation, dependency coverage validation and vulnerability scanning |
| `container.yml` | Container builds, image-specific SBOM generation and vulnerability scanning |
| `vulnerability-rescan.yml` | Recurring dependency vulnerability assessments |
| `validate.yml` | Central workflow and security policy validation |

## Repository structure

    ci/
    ├── .github/
    │   └── workflows/
    │       ├── typescript.yml
    │       ├── python.yml
    │       ├── security.yml
    │       ├── sca.yml
    │       ├── container.yml
    │       ├── vulnerability-rescan.yml
    │       └── validate.yml
    ├── .semgrep/
    │   └── security.yml
    ├── scripts/
    │   ├── check-pins.py
    │   └── install-caller.py
    └── README.md

## Security tooling

| Tool | Responsibility |
|---|---|
| Gitleaks | Git history and working-tree secret detection |
| Semgrep CE | Static application security testing |
| Syft | CycloneDX SBOM generation |
| Grype | Dependency and container vulnerability scanning |
| Trivy | Infrastructure and configuration security |
| actionlint | GitHub Actions workflow validation |

## Security gates

CI fails when any mandatory check detects:

- Exposed secrets
- Static analysis findings
- HIGH or CRITICAL dependency vulnerabilities
- HIGH or CRITICAL infrastructure misconfigurations
- Failing tests or builds
- Missing or invalid SBOM evidence
- Scanner execution errors

Security reports and SBOMs are retained for 14 days. Raw secret findings are never uploaded.

Semgrep uses a focused, centrally maintained baseline. Project-specific security rules can extend this baseline.

## Repository integration

The caller generator detects supported npm and uv applications, verifies the selected central workflow commit and creates:

- `.github/workflows/ci.yml`
- `.github/workflows/vulnerability-rescan.yml`

Run `scripts/install-caller.py` from the application repository root, supplying the reviewed central repository commit SHA through `--ref`.

Use `--help` to display the available configuration options.

Existing workflow files are never overwritten. Monorepos and repositories requiring specialized build configuration must be integrated manually.

## Application requirements

### TypeScript

- Committed `package-lock.json`
- Exact Node.js version in `.node-version`
- Configured lint, formatting, type-checking, testing and build scripts
- Reproducible installation using `npm ci`

### Python

- Committed `pyproject.toml` and `uv.lock`
- Exact interpreter version in `.python-version`
- Ruff, mypy and Pytest configured as development dependencies
- Reproducible installation using `uv sync --locked`

### Containers

- An actual application Dockerfile
- Image-specific SBOM generation and vulnerability analysis
- Deployment of the same successfully scanned image

## Security principles

- Least-privilege GitHub Actions permissions
- Immutable commit SHA references
- Version-pinned security tools
- Download checksum and container digest verification
- GitHub-hosted CI runners
- Approval of external contributors' workflow runs
- No production credentials in pull request workflows
- No production secrets stored in the central repository
- Separation of CI and deployment responsibilities

## Vulnerability monitoring

Vulnerability rescans run daily against refreshed vulnerability databases.

Scheduled rescans perform assessments only. They do not update dependencies, create pull requests or deploy applications.

Private production image rescanning requires repository-specific access to the actual deployed image or its retained SBOM.

## Maintenance

Dependencies, GitHub Actions references, scanner versions and security policies are maintained manually.

No automated dependency-update services, update pull requests or automatic merges are configured.

All updates must be reviewed, validated and pinned before being adopted by application repositories.

## Deployment integration

Deployment logic remains independent of the central CI repository.

Application deployment workflows must depend on successful mandatory CI checks and use appropriately scoped credentials from Infisical or GitHub Secrets.

Container image export is optional and disabled by default. When enabled, the exported image must pass vulnerability scanning before being consumed by deployment workflows.

The central repository does not publish images, provision infrastructure or execute deployments.

## Validation status

Central workflow validation and successful execution in actual application repositories are required before the configuration is considered production-ready.

## License

See the repository's license file, if present.
