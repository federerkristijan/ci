# Centralized shift-left CI

Reusable, SHA-pinned GitHub Actions for personal npm/TypeScript and uv/Python repositories. Security gates cover secrets, static analysis, dependency vulnerabilities, configuration and container images, using free tools and GitHub-hosted Linux runners.

## Workflows

| Workflow | Purpose |
| --- | --- |
| `typescript.yml` | Locked npm install; lint, formatting, types, tests and build |
| `python.yml` | Locked uv install; Ruff lint/format, mypy and Pytest |
| `security.yml` | Gitleaks full history and working tree; Semgrep CE; Trivy configuration scan |
| `sca.yml` | CycloneDX SBOM with Syft; validate lockfile coverage; Grype vulnerability gate |
| `container.yml` | Build an actual Docker image, scan its image SBOM, optionally export the same image |
| `vulnerability-rescan.yml` | Fresh dependency vulnerability assessment; no deployment |
| `validate.yml` | Validate central workflow syntax, action pins and shared Semgrep rules |

## Install

1. Place the contents of this repository package in the root of the local clone of `federerkristijan/ci`, including hidden directories. Review them; preserve existing license and unrelated files.
2. Commit and push. Check the **Validate reusable workflows** Actions run. Fix any errors before connecting application repositories.
3. Obtain the reviewed commit SHA from the central clone after the validation succeeds: `git rev-parse HEAD`. Record this full SHA.
4. Configure every caller repository for read-only Actions permissions, require approval for all external contributors, and require full-length action SHAs. The central repository's settings do not automatically configure caller repositories.
5. In each application repository, use the included `scripts/install-caller.py` from the central clone. It takes the reviewed central SHA as its required `--ref` argument, verifies the SHA with GitHub CLI, and writes the actual CI, nightly rescan and Dependabot configuration. Run its `--help` for options. It never replaces existing files, commits, pushes or deploys. Merge any existing CI configuration manually rather than duplicating it.
6. Review and commit the generated configurations, then inspect a real successful Actions run and a controlled failing check. Do not configure production deployment until the gates and evidence have been verified.

## Application contract

- npm: commit `package.json`, `package-lock.json` (lockfile version 2 or 3), and an exact Node version in `.node-version`. The real scripts `lint`, `format:check`, `typecheck`, `test` and `build` must exist; tests must be non-interactive.
- uv: commit `pyproject.toml`, `uv.lock` and the exact Python runtime in `.python-version`. Configure Ruff, mypy and Pytest with real project targets and declare them in the dev group. Additional project-specific services and groups are not guessed.
- Shared Semgrep baseline is committed in `.semgrep/security.yml` in this central repository. The workflow loads it at its own immutable commit, with optional additional project rules. It is a focused initial rule pack, not exhaustive SAST coverage. Review its findings and expand coverage for actual frameworks and risks.
- The generator handles root npm and/or uv applications and a real root Dockerfile (a non-root Dockerfile can be passed explicitly). Monorepos, additional release branches, services, private registries, specialized builds and deployments require repository-specific caller configuration.
- Project-level configuration, test suites, developer hooks, tooling configuration, ignore rules and any additional framework-specific policies remain in the application repositories. Shared workflows cannot create these correctly without inspecting the actual project.
- A caller can use a non-root `working-directory` with the quality and dependency workflows. If calling one scanner more than once in a single workflow, adjust artifact naming to avoid collisions. The generator runs checks on every push unless explicitly given relevant release branches, on pull requests, and on demand. Nightly rescans run on the default branch at 03:37 UTC and can also be started manually.

## Security and evidence

- Jobs grant only repository read access; checkout does not persist Git credentials. No shared production secret, secret inheritance, publishing, or deployment is configured.
- The scanners and workflow actions are pinned. The tool checksums are embedded, except Syft, whose exact-version archive is verified against the checksum manifest of its immutable upstream release. Semgrep uses its Linux image digest. Vulnerability databases and Trivy configuration checks are refreshed for detection of new findings.
- Findings or scanner failures fail the relevant jobs. Grype fails on high or critical vulnerabilities; Trivy fails on high or critical misconfigurations. Semgrep findings and errors fail; its rule pack must be reviewed against actual applications. No blanket exemptions.
- Evidence is retained for 14 days. Secret scanner output is never uploaded; only the two scanner exit codes are recorded. Semgrep and Trivy artifacts omit source snippets, and Grype reports retain all vulnerability severities without full package metadata. SBOMs contain dependency inventory and may disclose private package names, so keep private callers private.
- Dependabot updates workflow references weekly. Review every proposed action SHA against the official release. To update pinned CLI versions or image digests, update their corresponding verification values and test before using the new central commit. Monthly CI usage for private repositories consumes the caller account's GitHub Actions allowance.
- The scheduled workflow scans the current default-branch source SBOM. To rescan a deployed private image or stored production SBOM, configure the actual immutable artifact and authorized read-only access in the application's repository; no such identity or access has been supplied.

## Deployment

The container job can optionally export the successfully scanned image on a trusted default-branch push. Its artifact includes the local image archive, the archive checksum and the image ID. It is not a registry digest or a deployment.

An actual deployment job must depend on every applicable mandatory CI job, require the exact trusted deployment event and commit, verify the artifact checksum and loaded image ID, push that same image, and deploy its resulting registry digest. Scope Infisical or GitHub credentials exclusively to that trusted deployment job. Existing independent hosting auto-deploy must be explicitly integrated; this package does not change it.

## References

- GitHub Actions: https://docs.github.com/en/actions/how-tos/reuse-automations/reuse-workflows
- GitHub job context (including the reusable workflow's own SHA): https://docs.github.com/en/actions/reference/workflows-and-actions/contexts
- actionlint: https://github.com/rhysd/actionlint/releases/tag/v1.7.12
- checkout: https://github.com/actions/checkout/releases/tag/v7.0.1
- setup-node: https://github.com/actions/setup-node/releases/tag/v7.2.0
- upload-artifact: https://github.com/actions/upload-artifact/releases/tag/v7.0.2
- setup-uv: https://github.com/astral-sh/setup-uv/releases/tag/v10.4.0
- Gitleaks: https://github.com/gitleaks/gitleaks/releases/tag/v8.30.1
- Semgrep: https://github.com/semgrep/semgrep/releases/tag/v1.190.0
- Semgrep pinned image: https://hub.docker.com/layers/semgrep/semgrep/1.190.0/images/sha256-0c0fe9fef107f51e1f5b14be4214f6763da376af817efef17e30a859671dbdf9
- Syft: https://github.com/anchore/syft/releases/tag/v1.58.0
- Grype: https://github.com/anchore/grype/releases/tag/v0.124.0
- Trivy: https://github.com/aquasecurity/trivy/releases/tag/v0.77.0

## Validation status

The package was statically checked for YAML syntax, shell syntax and full action pins. Real GitHub Actions execution, scanner downloads, actionlint, Semgrep rule compilation and live SBOM validation have **not yet run**. Use the central validation workflow first and then validate the workflow on actual application repositories. This is the personal profile; the professional Trivy-based profile is intentionally separate.
