"""Verify immutable GitHub Actions references."""

from pathlib import Path
import re
import sys

repo = Path(__file__).resolve().parents[1]
errors = []

for path in sorted((repo / ".github/workflows").glob("*.yml")):
    for number, line in enumerate(path.read_text().splitlines(), 1):
        match = re.match(r"^\s*(?:-\s*)?uses:\s*([^\s#]+)", line)

        if not match:
            continue

        reference = match.group(1).strip("\"'")

        if reference.startswith("./.github/workflows/"):
            if not (repo / reference).is_file():
                errors.append(
                    f"{path.name}:{number}: missing reusable workflow"
                )

        elif not re.fullmatch(r"[\w.-]+/[\w./-]+@[0-9a-f]{40}", reference):
            errors.append(
                f"{path.name}:{number}: unpinned action or workflow"
            )

if errors:
    sys.exit("\n".join(errors))

print("All external action references use full commit SHAs.")
