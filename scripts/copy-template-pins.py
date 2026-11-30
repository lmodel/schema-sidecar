#!/usr/bin/env python3
"""Copy this repository's action pins into the two workflow templates.

Dependabot bumps .github/workflows/ and never reaches the templates under
skills/linkml-sidecar/templates/, so after its pull request the contract's
check 9 finds an action pinned to two commits. Run this on that branch:

    python3 scripts/copy-template-pins.py

For each action a template shares with .github/workflows/, it writes the
workflows' commit and version comment into the template. It compares as
check 9 does: by owner/name, with the host part of a Forgejo address
dropped, and leaving out the knowledge-*.yaml copies, which carry the pinned
KTL release's pins. An action pinned to two commits in .github/workflows/
stops it, since there is then no one pin to copy.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = [
    ROOT / "skills/linkml-sidecar/templates/github/linkml-sidecar.yaml",
    ROOT / "skills/linkml-sidecar/templates/forgejo/linkml-sidecar.yaml",
]
# uses: [https://host/]owner/name[/path]@<sha> [# version]
USES = re.compile(
    r"(?P<lead>uses:\s*(?P<host>https://[^/\s]+/)?)"
    r"(?P<action>[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)(?P<path>/[^@\s]*)?"
    r"@(?P<sha>[0-9a-f]{40})(?P<comment>[ \t]*#[^\n]*)?"
)


def own_pins() -> dict[str, tuple[str, str]]:
    """owner/name -> (sha, comment), from the repository's own workflows."""
    pins: dict[str, set[tuple[str, str]]] = {}
    for path in sorted((ROOT / ".github/workflows").glob("*.y*ml")):
        if path.name.startswith("knowledge-"):
            continue
        for m in USES.finditer(path.read_text(encoding="utf-8")):
            if m["path"]:
                continue  # check 9 compares owner/name@ only
            pins.setdefault(m["action"], set()).add((m["sha"], (m["comment"] or "").strip()))
    clash = {a: p for a, p in pins.items() if len({sha for sha, _ in p}) > 1}
    if clash:
        for action, found in sorted(clash.items()):
            print(f"{action} is pinned to {len(found)} commits in .github/workflows/: "
                  + ", ".join(sorted(sha[:12] for sha, _ in found)), file=sys.stderr)
        sys.exit("copy-template-pins: pin each action to one commit in .github/workflows/ first")
    return {a: sorted(p)[0] for a, p in pins.items()}


def main() -> int:
    own = own_pins()
    changed = 0
    for template in TEMPLATES:
        text = template.read_text(encoding="utf-8")

        def swap(m: re.Match[str]) -> str:
            nonlocal changed
            pin = own.get(m["action"])
            if m["path"] or pin is None or pin[0] == m["sha"]:
                return m[0]
            sha, comment = pin
            changed += 1
            print(f"{template.relative_to(ROOT)}: {m['action']} {m['sha'][:12]} -> {sha[:12]} {comment}".rstrip())
            return f"{m['lead']}{m['action']}@{sha}{' ' + comment if comment else ''}"

        new = USES.sub(swap, text)
        if new != text:
            template.write_text(new, encoding="utf-8")
    if not changed:
        print("copy-template-pins: the templates already carry the workflows' pins")
    return 0


if __name__ == "__main__":
    sys.exit(main())
