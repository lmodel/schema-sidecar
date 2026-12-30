"""Three lists in the scaffold that git history must agree with.

EARLIER_PREFLIGHTS and EARLIER_MERGED name every copy of the preflight and
of the merged recipe the skill wrote before the current one, so that --repair
replaces a copy an earlier release laid and no edit. KNOWN_TAGS names the
template pins earlier releases used, so that --update can check the version a
project records. All three are read here from the repository's own history: a
change to the preflight or the recipe, or a new pin, fails these tests until
the list has the entry it replaced.

They need the whole history. A shallow clone skips them, and fails them where
CI is set, since a workflow that fetched too little would otherwise pass.
"""

from __future__ import annotations

import hashlib
import os
import re
import subprocess

import pytest

from conftest import MERGED_RECIPE, PREFLIGHT, REPO, SCAFFOLD, bash, load_scaffold_module, make_host, read, run, scaffold

PREFLIGHT_PATH = PREFLIGHT.relative_to(REPO).as_posix()
DRIVER_PATH = SCAFFOLD.relative_to(REPO).as_posix()


def history(path):
    """Every version of a file git history holds, oldest first, as bytes."""
    inside = run(["git", "-C", REPO, "rev-parse", "--is-inside-work-tree"])
    shallow = run(["git", "-C", REPO, "rev-parse", "--is-shallow-repository"])
    if not inside or inside.out.strip() != "true" or shallow.out.strip() != "false":
        reason = "the repository's whole git history is needed (fetch-depth: 0 in a workflow)"
        if os.environ.get("CI"):
            pytest.fail(reason)
        pytest.skip(reason)
    commits = run(["git", "-C", REPO, "log", "--format=%H", "--", path]).out.split()
    assert commits, f"git log names no commit for {path}"
    return [subprocess.run(["git", "-C", str(REPO), "show", f"{commit}:{path}"], capture_output=True, check=True).stdout for commit in reversed(commits)]


def test_every_earlier_copy_of_the_preflight_is_listed():
    mod = load_scaffold_module()
    current = mod.text_hash(PREFLIGHT.read_bytes())
    earlier = {mod.text_hash(blob) for blob in history(PREFLIGHT_PATH)} - {current}
    missing = sorted(earlier - mod.EARLIER_PREFLIGHTS)
    assert not missing, "add to EARLIER_PREFLIGHTS in linkml-scaffold.py, for the copy this change replaces: " + ", ".join(missing)
    assert current not in mod.EARLIER_PREFLIGHTS, "the current preflight is listed as an earlier copy"
    assert all(re.fullmatch(r"[0-9a-f]{64}", entry) for entry in mod.EARLIER_PREFLIGHTS)
    assert mod.text_hash(b"a\r\nb\r\n") == hashlib.sha256(b"a\nb\n").hexdigest()


def test_every_earlier_merged_recipe_is_listed():
    mod = load_scaffold_module()
    current = read(MERGED_RECIPE)
    missing = {blob.decode("utf-8") for blob in history(MERGED_RECIPE.relative_to(REPO).as_posix())} - {current, *mod.EARLIER_MERGED}
    assert not missing, "add to EARLIER_MERGED in linkml-scaffold.py the recipe this change replaces:\n" + "\n".join(sorted(missing))
    assert current not in mod.EARLIER_MERGED, "the current recipe is listed as an earlier one"


def test_every_earlier_pin_is_a_known_tag():
    mod = load_scaffold_module()
    pins = []
    for blob in history(DRIVER_PATH):
        text = blob.decode("utf-8", "replace")
        ref = re.search(r"LINKML_TEMPLATE_REF:=(v[0-9]+\.[0-9]+\.[0-9]+)", text)
        sha = re.search(r"LINKML_TEMPLATE_SHA:=([0-9a-f]{40})", text)
        if ref and sha and (ref.group(1), sha.group(1)) not in pins:
            pins.append((ref.group(1), sha.group(1)))
    assert pins, "git history holds no pin"
    for ref, sha in pins[:-1]:
        assert mod.KNOWN_TAGS.get(ref) == sha, f"add the earlier pin to KNOWN_TAGS in linkml-scaffold.py: {ref!r}: {sha!r}"
    assert pins[-1][0] not in mod.KNOWN_TAGS, "the current pin is listed as an earlier version"
    assert all(re.fullmatch(r"[0-9a-f]{40}", sha) for sha in mod.KNOWN_TAGS.values())


def test_a_copy_an_earlier_release_laid_is_replaced_by_repair(tmp_path):
    """The first copy git history holds, laid in a new sidecar as that release would have left it."""
    first = history(PREFLIGHT_PATH)[0]
    if first == PREFLIGHT.read_bytes():
        pytest.skip("the preflight has one version")
    host = make_host(tmp_path)
    assert scaffold(host)
    copy = host / ".linkml" / "scripts" / "linkml-preflight.sh"
    copy.write_bytes(first)
    env = {"LINKML_TEMPLATE_SKIP_PIN_CHECK": "1"}
    checked = bash(SCAFFOLD, "--host", str(host), "--check", env=env)
    assert "is a copy an earlier release of this skill wrote" in checked.out and "next: linkml-scaffold.sh --repair scripts/linkml-preflight.sh" in checked.out, checked.out
    repaired = bash(SCAFFOLD, "--host", str(host), "--repair", "scripts/linkml-preflight.sh", env=env)
    assert repaired and copy.read_bytes() == PREFLIGHT.read_bytes(), repaired.out
