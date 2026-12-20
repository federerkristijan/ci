"""Generate caller workflows for existing npm and uv repositories."""

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

CENTRAL = "federerkristijan/ci"

REQUIRED_SCRIPTS = (
    "lint",
    "format:check",
    "typecheck",
    "test",
    "build",
)


def fail(message):
    sys.exit(message)


def git(*args):
    return subprocess.check_output(
        ["git", *args], text=True
    ).strip()


def detect(root):
    npm = (root / "package.json").is_file()
    python = (root / "pyproject.toml").is_file()
    docker = (root / "Dockerfile").is_file()

    if not (npm or python):
        fail("No supported root application detected.")

    if npm:
        for name in ("package-lock.json", ".node-version"):
            if not (root / name).is_file():
                fail(f"Missing required npm file: {name}")

        if not re.fullmatch(
            r"v?\d+\.\d+\.\d+",
            (root / ".node-version").read_text().strip(),
        ):
            fail(".node-version must contain an exact runtime version.")

        scripts = json.loads(
            (root / "package.json").read_text()
        ).get("scripts", {})

        missing = [
            name for name in REQUIRED_SCRIPTS
            if not scripts.get(name)
        ]

        if missing:
            fail("Missing npm scripts: " + ", ".join(missing))

    if python:
        for name in ("uv.lock", ".python-version"):
            if not (root / name).is_file():
                fail(f"Missing required uv file: {name}")

        if not re.fullmatch(
            r"\d+\.\d+\.\d+",
            (root / ".python-version").read_text().strip(),
        ):
            fail(".python-version must contain an exact runtime version.")

    return npm, python, docker


def reference(name, sha):
    return f"{CENTRAL}/.github/workflows/{name}.yml@{sha}"


def generate(root, sha, release_branches, dockerfile):
    npm, python, docker = detect(root)

    if dockerfile:
        path = (root / dockerfile).resolve()

        if not path.is_file() or not path.is_relative_to(root):
            fail("Dockerfile must exist inside the application repository.")

        dockerfile = str(path.relative_to(root))
        docker = True
    else:
        dockerfile = "Dockerfile"

    jobs = []

    for enabled, name in (
        (npm, "typescript"),
        (python, "python"),
    ):
        if enabled:
            jobs.append(
                f"  {name}:\n"
                f"    uses: {reference(name, sha)}"
            )

    jobs.append(
        f"  security:\n"
        f"    uses: {reference('security', sha)}"
    )

    jobs.append(
        f"  sca:\n"
        f"    uses: {reference('sca', sha)}"
    )

    if docker:
        jobs.append(
            f"  container:\n"
            f"    uses: {reference('container', sha)}\n"
            f"    with:\n"
            f"      dockerfile: {json.dumps(dockerfile)}"
        )

    push_event = "  push:\n"

    if release_branches:
        push_event += "    branches:\n"
        push_event += "".join(
            f"      - {json.dumps(branch)}\n"
            for branch in release_branches
        )

    ci = (
        "name: CI\n\n"
        "on:\n"
        "  pull_request:\n"
        + push_event
        + "  workflow_dispatch:\n\n"
        "permissions:\n"
        "  contents: read\n\n"
        "concurrency:\n"
        "  group: ci-${{ github.ref }}\n"
        "  cancel-in-progress: true\n\n"
        "jobs:\n"
        + "\n".join(jobs)
        + "\n"
    )

    rescan = (
        "name: Daily vulnerability rescan\n\n"
        "on:\n"
        "  schedule:\n"
        "    - cron: '37 3 * * *'\n"
        "  workflow_dispatch:\n\n"
        "permissions:\n"
        "  contents: read\n\n"
        "concurrency:\n"
        "  group: vulnerability-rescan-${{ github.ref }}\n"
        "  cancel-in-progress: true\n\n"
        "jobs:\n"
        "  rescan:\n"
        f"    uses: {reference('vulnerability-rescan', sha)}\n"
    )

    ecosystems = [("github-actions", "/")]

    if npm:
        ecosystems.append(("npm", "/"))

    if python:
        ecosystems.append(("uv", "/"))

    if docker:
        parent = Path(dockerfile).parent
        directory = "/" if parent == Path(".") else f"/{parent}"
        ecosystems.append(("docker", directory))

    dependabot = "version: 2\nupdates:\n" + "".join(
        f"  - package-ecosystem: {ecosystem}\n"
        f"    directory: {json.dumps(directory)}\n"
        "    schedule:\n"
        "      interval: weekly\n"
        "    open-pull-requests-limit: 5\n"
        for ecosystem, directory in ecosystems
    )

    outputs = {
        root / ".github/workflows/ci.yml": ci,
        root / ".github/workflows/vulnerability-rescan.yml": rescan,
        root / ".github/dependabot.yml": dependabot,
    }

    existing = [
        str(path.relative_to(root))
        for path in outputs
        if path.exists()
    ]

    if existing:
        fail(
            "Existing files require manual integration: "
            + ", ".join(existing)
        )

    return outputs


def main():
    parser = argparse.ArgumentParser(description=__doc__)

    parser.add_argument(
        "--ref",
        required=True,
        help="Reviewed full commit SHA of the central CI repository.",
    )

    parser.add_argument(
        "--release-branch",
        action="append",
        default=[],
        help="Explicitly configured push branch; repeat as needed.",
    )

    parser.add_argument(
        "--dockerfile",
        help="Application Dockerfile path when outside the root.",
    )

    args = parser.parse_args()

    if not re.fullmatch(r"[a-f0-9]{40}", args.ref):
        fail("A full lowercase commit SHA is required.")

    root = Path.cwd().resolve()

    if Path(git("rev-parse", "--show-toplevel")).resolve() != root:
        fail("Run from the application repository root.")

    if git("config", "--get", "remote.origin.url").rstrip(
        "/"
    ).removesuffix(".git").endswith(CENTRAL):
        fail("Run in an application repository, not the central CI repository.")

    verified = subprocess.check_output(
        [
            "gh",
            "api",
            f"repos/{CENTRAL}/commits/{args.ref}",
            "--jq",
            ".sha",
        ],
        text=True,
    ).strip()

    if verified != args.ref:
        fail("Central workflow commit verification failed.")

    outputs = generate(
        root,
        args.ref,
        args.release_branch,
        args.dockerfile,
    )

    for path, content in outputs.items():
        path.parent.mkdir(parents=True, exist_ok=True)

        with path.open("x") as stream:
            stream.write(content)

        print(path.relative_to(root))

    print("Review and commit the generated configurations.")


if __name__ == "__main__":
    main()
