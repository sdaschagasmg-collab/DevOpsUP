#!/usr/bin/env python3
"""Calculate a release version from reachable tags and Conventional Commits."""

import re
import subprocess
import sys


TAG = re.compile(r"v(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)\Z")
HEADER = re.compile(r"^([a-zA-Z][a-zA-Z0-9-]*)(?:\([^\r\n()]+\))?(!)?: .+")
BREAKING = re.compile(r"^BREAKING(?: CHANGE|-CHANGE):\s+\S", re.MULTILINE)


def git(*args):
    return subprocess.run(
        ["git", *args], check=True, text=True, stdout=subprocess.PIPE
    ).stdout


def calculate():
    tags = []
    for tag in git("tag", "--merged", "HEAD").splitlines():
        match = TAG.fullmatch(tag)
        if match:
            tags.append((tuple(map(int, match.groups())), tag))
    if not tags:
        raise ValueError("No reachable stable SemVer tag found; create an initial vX.Y.Z tag.")

    version, latest_tag = max(tags)
    if git("rev-list", "-n", "1", latest_tag).strip() == git("rev-parse", "HEAD").strip():
        return latest_tag, False

    messages = git("log", "--format=%B%x00", f"{latest_tag}..HEAD").split("\0")
    bump = 0
    for message in messages:
        message = message.strip()
        if not message:
            continue
        header = HEADER.match(message.splitlines()[0])
        if not header:
            continue
        if header.group(2) or BREAKING.search(message):
            bump = max(bump, 3)
        elif header.group(1) == "feat":
            bump = max(bump, 2)
        elif header.group(1) == "fix":
            bump = max(bump, 1)

    major, minor, patch = version
    if bump == 3:
        return f"v{major + 1}.0.0", True
    if bump == 2:
        return f"v{major}.{minor + 1}.0", True
    if bump == 1:
        return f"v{major}.{minor}.{patch + 1}", True
    return "", False


def main():
    try:
        version, create_tag = calculate()
    except (ValueError, subprocess.CalledProcessError) as error:
        print(f"Version calculation failed: {error}", file=sys.stderr)
        return 1
    print(f"version={version}")
    print(f"create_tag={str(create_tag).lower()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
