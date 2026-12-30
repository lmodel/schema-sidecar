"""scripts/copy-template-pins.py on a throwaway copy of the files it reads."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
OLD = "68559e99cc807c1eb7e9238fd43a15bba460eec2"
NEW = "1db35dd8eee11c5894872e0b383ae6c406cf738d"
GITHUB = "skills/linkml-sidecar/templates/github/linkml-sidecar.yaml"
FORGEJO = "skills/linkml-sidecar/templates/forgejo/linkml-sidecar.yaml"
RELEASE = "skills/linkml-sidecar/templates/github/linkml-release.yaml"


def tree(tmp_path: Path, own: str) -> Path:
    (tmp_path / "scripts").mkdir()
    shutil.copy(REPO / "scripts/copy-template-pins.py", tmp_path / "scripts")
    (tmp_path / ".github/workflows").mkdir(parents=True)
    (tmp_path / ".github/workflows/validate.yml").write_text(own, encoding="utf-8")
    # A KTL copy with its own pin is left out of the comparison.
    (tmp_path / ".github/workflows/knowledge-sync.yaml").write_text(
        f"      - uses: astral-sh/setup-uv@{'0' * 40} # v9.0.0\n", encoding="utf-8")
    for name, text in (
        (GITHUB, f"      - uses: astral-sh/setup-uv@{OLD} # v10.3.3\n"
                 f"      - uses: actions/checkout@{'a' * 40} # v7.0.1\n"),
        (FORGEJO, f"      - uses: https://github.com/astral-sh/setup-uv@{OLD} # v10.3.3\n"),
        (RELEASE, f"        uses: astral-sh/setup-uv@{OLD} # v10.3.3\n"),
    ):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text(text, encoding="utf-8")
    return tmp_path


def run(root: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, "-I", str(root / "scripts/copy-template-pins.py")],
                          capture_output=True, text=True, check=False)


def test_a_bump_is_copied_into_every_template(tmp_path: Path) -> None:
    root = tree(tmp_path, f"      - uses: astral-sh/setup-uv@{NEW} # v10.4.0\n")
    result = run(root)
    assert result.returncode == 0, result.stderr
    assert (root / GITHUB).read_text() == (
        f"      - uses: astral-sh/setup-uv@{NEW} # v10.4.0\n"
        f"      - uses: actions/checkout@{'a' * 40} # v7.0.1\n")
    assert (root / FORGEJO).read_text() == f"      - uses: https://github.com/astral-sh/setup-uv@{NEW} # v10.4.0\n"
    assert (root / RELEASE).read_text() == f"        uses: astral-sh/setup-uv@{NEW} # v10.4.0\n"
    assert run(root).stdout.startswith("copy-template-pins: the templates already carry")


def test_an_action_pinned_to_two_commits_stops_it(tmp_path: Path) -> None:
    root = tree(tmp_path, f"      - uses: astral-sh/setup-uv@{NEW} # v10.4.0\n"
                          f"      - uses: astral-sh/setup-uv@{OLD} # v10.3.3\n")
    result = run(root)
    assert result.returncode != 0
    assert "pinned to 2 commits" in result.stderr
    assert OLD in (root / GITHUB).read_text()
