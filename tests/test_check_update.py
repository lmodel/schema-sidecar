"""A finished project against the skill that laid it: --check, --update, and --repair of the preflight.

--check reads and writes nothing. --update has copier move the project to the
template the skill pins, on a committed and unchanged tree, after it has
fetched the template once and checked both versions copier renders in that
copy. The fast tests run tests/fake_copier.py, which does to a sidecar what the
real copier was seen to do from v0.4.2 to v0.5.0. The slow tests run the real
one over those two versions.
"""

from __future__ import annotations

import json
import shlex
import sys
import tempfile
from pathlib import Path

import pytest

from conftest import FACTS, FAKE_COPIER, MERGED_RECIPE, SCAFFOLD, TEMPLATES, Git, bash, have, load_scaffold_module, make_host, matches, pin, read, run, scaffold, template_src, tree, write

# The template version before the pin, and the commit its tag names.
OLD = {"LINKML_TEMPLATE_REF": "v0.4.2", "LINKML_TEMPLATE_SHA": "b016213464c2b5a5143fec905872f97fa5aadbe5"}
QUIET = {"LINKML_TEMPLATE_SKIP_PIN_CHECK": "1"}
COPIER = {"LINKML_COPIER": f"{sys.executable} {FAKE_COPIER}"}
SCHEMA = "id: https://w3id.org/acme/demo\nname: demo\nprefixes:\n  linkml: https://w3id.org/linkml/\nimports:\n  - linkml:types\nclasses:\n  Thing:\n    attributes:\n      name:\n"
PREFLIGHT = ".linkml/scripts/linkml-preflight.sh"


def commit(host, message="scaffolded"):
    git = Git(host)
    git("add", "-A")
    git("commit", "-q", "-m", message)
    return git


def sidecar(tmp_path, old=False, adopt=None):
    """A host with a committed sidecar, at the pin or at the version before it."""
    host = make_host(tmp_path)
    args, facts = (), FACTS
    if adopt:
        write(host / adopt, SCHEMA)
        args, facts = ("--adopt", adopt), {k: v for k, v in FACTS.items() if k not in ("PROJ_SLUG", "SCHEMA_ID")}
    result = scaffold(host, *args, facts=facts, env=OLD if old else None)
    assert result, result.out
    commit(host)
    return host


def two_versions(root):
    """A git clone that stands for the template, with a commit and a tag for the version before the pin and for the pin: (its folder, the two commits)."""
    clone = root / "template"
    write(clone / "copier.yml", "_min_copier_version: '9'\n")
    git = Git(clone)
    git("init", "-q")
    git("add", "-A")
    git("commit", "-q", "-m", "one")
    git("tag", "v0.4.2")
    old = git("rev-parse", "HEAD").strip()
    write(clone / "copier.yml", "_min_copier_version: '9.4'\n")
    git("commit", "-q", "-am", "two")
    git("tag", "v0.5.0")
    return clone, old, git("rev-parse", "HEAD").strip()


def check(host, *args, env=None):
    return bash(SCAFFOLD, "--host", str(host), "--check", *args, env={**QUIET, **(env or {})})


def update(host, *args, env=None):
    return bash(SCAFFOLD, "--host", str(host), "--update", *args, env={**QUIET, **COPIER, **(env or {})})


def in_process(monkeypatch, mod, *argv, env=None):
    """Run the scaffold's Python half in this process, so a test can change one of its lists first."""
    ref, sha = pin()
    for name, value in {"LINKML_TEMPLATE_REF": ref, "LINKML_TEMPLATE_SHA": sha, **COPIER, **(env or {})}.items():
        monkeypatch.setenv(name, value)
    return mod.main([str(a) for a in argv])


# ---- --check ---------------------------------------------------------------


def test_check_finds_nothing_to_do_in_a_new_sidecar_and_writes_nothing(tmp_path):
    host = sidecar(tmp_path)
    before = tree(host)
    result = check(host)
    ref, _ = pin()
    assert result, result.out
    assert matches(result.out, rf"^handoff: template: at the pin \({ref}\)$"), result.out
    assert matches(result.out, r"^handoff: preflight: \.linkml/scripts/linkml-preflight\.sh is this skill's copy$"), result.out
    assert matches(result.out, r"^scaffold: nothing to do") and not matches(result.out, r"^next: "), result.out
    assert tree(host) == before


def test_check_names_each_difference_and_the_option_that_puts_it_right(tmp_path):
    host = sidecar(tmp_path, old=True)
    (host / ".linkml" / "README.md").unlink()
    (host / ".linkml" / "scripts" / "linkml-preflight.sh").unlink()
    write(host / ".linkml" / "LICENSE", "Another license.\n")
    write(host / ".linkml" / "project.justfile", "# nothing of the skill's\n")
    write(host / ".linkml" / "config.yaml", "excludes: []\n")
    before = tree(host)
    result = check(host)
    assert result, result.out
    assert matches(result.out, r"^handoff: template: v0\.4\.2, behind the pin \(v0\.5\.0\)$"), result.out
    assert matches(result.out, r"^handoff: preflight: \.linkml/scripts/linkml-preflight\.sh is missing$"), result.out
    assert matches(result.out, r"^handoff: missing: README\.md$"), result.out
    assert matches(result.out, r"^handoff: license: \.linkml/LICENSE differs from the host's LICENSE"), result.out
    assert matches(result.out, r"^handoff: recipes: project\.justfile lacks the doorway and the merged recipe$"), result.out
    assert matches(result.out, r"^handoff: generators: a config\.yaml sits beside the generators\.yaml"), result.out
    for option in ("--update", "--repair scripts/linkml-preflight.sh", "--repair README.md", "--repair project.justfile"):
        assert matches(result.out, rf"^next: linkml-scaffold\.sh {option}$"), (option, result.out)
    assert not matches(result.out, r"^scaffold: nothing to do") and tree(host) == before


def test_check_reads_a_project_at_the_root_too(tmp_path):
    host = make_host(tmp_path, code=False)
    assert scaffold(host)
    result = check(host)
    assert result, result.out
    assert matches(result.out, r"^scaffold: checking the project at the root against this skill"), result.out
    assert matches(result.out, r"^handoff: template: at the pin") and matches(result.out, r"^handoff: preflight: .* is this skill's copy$"), result.out
    assert matches(result.out, r"^scaffold: nothing to do"), result.out


def test_check_says_when_an_adopted_schemas_lint_recipe_reads_the_folder(tmp_path):
    host = sidecar(tmp_path, adopt="schema/demo.yaml")
    assert matches(check(host).out, r"^scaffold: nothing to do")
    justfile = host / ".linkml" / "justfile"
    write(justfile, read(justfile).replace("{{source_schema_path}}\n", "{{source_schema_dir}}\n"))
    result = check(host)
    assert matches(result.out, r"^handoff: lint: the lint line of \.linkml/justfile names the schema's folder, so just lint reads every YAML file below schema/$"), result.out
    assert matches(result.out, r"^next: linkml-scaffold\.sh --repair justfile$"), result.out


@pytest.mark.parametrize(
    ("recorded", "needle"),
    [
        ("v9.9.9", r"^handoff: template: v9\.9\.9, ahead of the pin"),
        ("v0.3.0", r"^handoff: template: v0\.3\.0, behind the pin \(v0\.5\.0\); this skill lists no commit for that version"),
        ("v0.5.0-2-gabcdef0", r"^handoff: template: the answers record v0\.5\.0-2-gabcdef0, which is no released tag"),
    ],
)
def test_check_says_where_any_recorded_version_stands(tmp_path, recorded, needle):
    host = sidecar(tmp_path)
    answers = host / ".linkml" / ".copier-answers.yml"
    write(answers, read(answers).replace("_commit: v0.5.0", f"_commit: {recorded}"))
    result = check(host)
    assert result and matches(result.out, needle), result.out
    assert not matches(result.out, r"^next: linkml-scaffold\.sh --update"), result.out


def test_check_says_when_the_answers_file_is_not_in_the_form_copier_writes(tmp_path):
    host = sidecar(tmp_path, old=True)
    answers = host / ".linkml" / ".copier-answers.yml"
    write(answers, read(answers) + "_src_path: https://git.example/another.git\n")
    before = tree(host)
    result = check(host)
    assert result, result.out
    assert matches(result.out, r"^handoff: template: \S*\.linkml/\.copier-answers\.yml names _src_path twice \(line \d+\): .*; --update refuses the project as it is$"), result.out
    assert not matches(result.out, r"^next: linkml-scaffold\.sh --update") and tree(host) == before, result.out


def test_check_and_update_need_a_finished_project_and_run_alone(tmp_path):
    host = make_host(tmp_path)
    for option in ("--check", "--update"):
        result = bash(SCAFFOLD, "--host", str(host), option, env=QUIET)
        assert result.rc == 3 and "no sidecar and no schema project at the root" in result.out, result.out
        both = bash(SCAFFOLD, "--host", str(host), option, "--repair", "README.md", env=QUIET)
        assert both.rc == 2 and "each run alone" in both.out, both.out
    assert not (host / ".linkml").exists()


# ---- --repair of the preflight ----------------------------------------------


def test_repair_replaces_an_earlier_releases_preflight_and_refuses_an_edit(tmp_path, monkeypatch, capsys):
    mod = load_scaffold_module()
    host = sidecar(tmp_path)
    copy = host / ".linkml" / "scripts" / "linkml-preflight.sh"
    ours = copy.read_bytes()
    earlier = b"#!/usr/bin/env bash\r\necho an earlier release's preflight\r\n"
    monkeypatch.setattr(mod, "EARLIER_PREFLIGHTS", frozenset({mod.text_hash(earlier)}))
    copy.write_bytes(earlier)
    assert mod.preflight_state(host) == "earlier"
    assert in_process(monkeypatch, mod, "--host", host, "--check") == 0
    out = capsys.readouterr().out
    assert matches(out, r"^handoff: preflight: .* is a copy an earlier release of this skill wrote$") and matches(out, r"^next: linkml-scaffold\.sh --repair scripts/linkml-preflight\.sh$"), out
    assert in_process(monkeypatch, mod, "--host", host, "--repair", ".linkml/scripts/linkml-preflight.sh") == 0
    assert "is a copy an earlier release of this skill wrote; this skill's replaces it" in capsys.readouterr().out
    assert copy.read_bytes().replace(b"\r\n", b"\n") == ours and mod.preflight_state(host) == "current"
    assert in_process(monkeypatch, mod, "--host", host, "--repair", "scripts/linkml-preflight.sh") == 0
    assert "is as this skill writes it; nothing to do" in capsys.readouterr().out
    # An edit is in no list, and is never overwritten.
    edited = ours + b"\n# a line somebody added\n"
    copy.write_bytes(edited)
    assert in_process(monkeypatch, mod, "--host", host, "--repair", "scripts/linkml-preflight.sh") == 3
    assert "is neither this skill's copy nor one an earlier release wrote" in capsys.readouterr().out and copy.read_bytes() == edited
    assert in_process(monkeypatch, mod, "--host", host, "--check") == 0
    out = capsys.readouterr().out
    assert matches(out, r"^handoff: preflight: .* is neither this skill's copy nor one an earlier release wrote") and not matches(out, r"^next: .*linkml-preflight"), out


def test_repair_writes_a_missing_preflight_in_a_sidecar_and_at_the_root(tmp_path):
    for name, code in (("side", True), ("root", False)):
        host = make_host(tmp_path / name, code=code)
        assert scaffold(host)
        copy = host / ".linkml" / "scripts" / "linkml-preflight.sh"
        copy.unlink()
        result = bash(SCAFFOLD, "--host", str(host), "--repair", "scripts/linkml-preflight.sh", env=QUIET)
        assert result and copy.read_bytes() == (TEMPLATES / "scripts" / "linkml-preflight.sh").read_bytes(), result.out
        assert copy.stat().st_mode & 0o111
    nothing = make_host(tmp_path / "none")
    result = bash(SCAFFOLD, "--host", str(nothing), "--repair", "scripts/linkml-preflight.sh", env=QUIET)
    assert result.rc == 3 and not (nothing / ".linkml").exists(), result.out


# ---- --repair of the merged recipe -----------------------------------------


def earlier_recipe():
    """The recipe the last release before this one wrote, as it stands in a project named demo."""
    return load_scaffold_module().EARLIER_MERGED[-1].replace("<PROJ_SLUG>", "demo")


@pytest.mark.parametrize("code", [True, False], ids=["sidecar", "root"])
def test_repair_puts_the_merged_recipe_in_the_place_of_an_earlier_one(tmp_path, code):
    host = make_host(tmp_path, code=code)
    assert scaffold(host)
    justfile = (host / ".linkml" if code else host) / "project.justfile"
    ours = read(justfile) + "\n# The project's own.\nmine:\n    @echo mine\n"
    write(justfile, ours.replace(read(MERGED_RECIPE), earlier_recipe()))
    assert read(justfile) != ours
    result = check(host)
    assert matches(result.out, r"^handoff: recipes: the merged recipe of project\.justfile is one an earlier release of this skill wrote$"), result.out
    assert matches(result.out, r"^next: linkml-scaffold\.sh --repair project\.justfile$"), result.out
    result = bash(SCAFFOLD, "--host", str(host), "--repair", "project.justfile", env=QUIET)
    assert result and read(justfile) == ours, result.out
    result = check(host)
    assert matches(result.out, r"^scaffold: nothing to do") and "recipes:" not in result.out, result.out


@pytest.mark.parametrize("code", [True, False], ids=["sidecar", "root"])
def test_repair_adds_a_missing_merged_recipe(tmp_path, code):
    host = make_host(tmp_path, code=code)
    assert scaffold(host)
    justfile = (host / ".linkml" if code else host) / "project.justfile"
    ours = read(justfile)
    write(justfile, ours.replace("\n" + read(MERGED_RECIPE), ""))
    assert matches(check(host).out, r"^handoff: recipes: project\.justfile lacks the merged recipe$")
    result = bash(SCAFFOLD, "--host", str(host), "--repair", "project.justfile", env=QUIET)
    assert result and read(justfile) == ours, result.out


def test_a_root_project_whose_justfile_is_not_the_templates_gets_no_recipe(tmp_path):
    """just stops at every recipe when one reads a name nothing sets, so a recipe that does not fit would break the project."""
    host = make_host(tmp_path, code=False)
    assert scaffold(host)
    write(host / "justfile", read(host / "justfile").replace('dest := "project"\n', ""))
    write(host / "project.justfile", "# The project's own recipes.\n")
    before = tree(host)
    result = check(host)
    assert result and "recipes:" not in result.out and "--repair project.justfile" not in result.out, result.out
    result = bash(SCAFFOLD, "--host", str(host), "--repair", "project.justfile", env=QUIET)
    assert result.rc == 3 and "is not the template's" in result.out and tree(host) == before, result.out


@pytest.mark.parametrize("theirs", ["an edit", "merged file:\n    @echo mine\n"], ids=["edited", "own"])
def test_a_merged_recipe_this_skill_did_not_write_is_left_alone(tmp_path, theirs):
    host = sidecar(tmp_path)
    justfile = host / ".linkml" / "project.justfile"
    recipe = read(MERGED_RECIPE)
    write(justfile, read(justfile).replace(recipe, recipe.replace("wrote {target}", "{target}") if theirs == "an edit" else theirs))
    before = tree(host)
    result = check(host)
    assert matches(result.out, r"^handoff: recipes: the merged recipe is neither this skill's nor one an earlier release wrote") and not matches(result.out, r"^next: "), result.out
    result = bash(SCAFFOLD, "--host", str(host), "--repair", "project.justfile", env=QUIET)
    assert result and "so it is left alone" in result.out and tree(host) == before, result.out


# ---- --update --------------------------------------------------------------


def test_update_brings_the_merged_recipe_up_to_date(tmp_path):
    host = sidecar(tmp_path, old=True)
    justfile = host / ".linkml" / "project.justfile"
    ours = read(justfile)
    write(justfile, ours.replace(read(MERGED_RECIPE), earlier_recipe()))
    commit(host, "an earlier release's recipe")
    result = update(host)
    assert result and read(justfile) == ours, result.out


def test_update_moves_a_committed_sidecar_to_the_pin(tmp_path):
    host = sidecar(tmp_path, old=True)
    assert "_commit: v0.4.2" in read(host / ".linkml" / ".copier-answers.yml")
    result = update(host)
    assert result, result.out
    side = host / ".linkml"
    assert matches(result.out, r"^scaffold: update \.linkml/ from v0\.4\.2 to v0\.5\.0; template gh:linkml/linkml-project-copier$"), result.out
    assert matches(result.out, rf"^scaffold: run in {side}: .* update --trust --defaults --vcs-ref v0\.5\.0 --data-file \S+ --quiet$"), result.out
    assert "_commit: v0.5.0" in read(side / ".copier-answers.yml") and "newer:" in read(side / "justfile")
    # The pinned template writes no LICENSE beside an existing one, so copier removes it and the host's is copied again.
    assert matches(result.out, r"^scaffold: copier removed \.linkml/LICENSE") and read(side / "LICENSE") == read(host / "LICENSE"), result.out
    assert matches(result.out, r"^handoff: the template in \.linkml/ moved from v0\.4\.2 to v0\.5\.0: 2 path\(s\) changed, and nothing is committed$"), result.out
    assert matches(result.out, r"^next: just --justfile \.linkml/justfile install && ") and matches(result.out, r"^next: git diff -- \.linkml "), result.out
    assert Git(host)("log", "--oneline").count("\n") == 1, "the update committed something"
    assert matches(update(host).out, r"^scaffold: nothing to do: the template in \.linkml/ is at the pin")


def test_update_moves_a_project_at_the_root_without_the_sidecars_answers(tmp_path):
    host = make_host(tmp_path, code=False)
    assert scaffold(host, env=OLD)
    commit(host)
    result = update(host)
    assert result, result.out
    assert matches(result.out, rf"^scaffold: run in {host}: .* update --trust --defaults --vcs-ref v0\.5\.0 --quiet$"), result.out
    assert "_commit: v0.5.0" in read(host / ".copier-answers.yml") and (host / "LICENSE").is_file()
    assert matches(result.out, r"^next: just install && just lint && just test$") and matches(result.out, r"^next: git diff -- \. "), result.out


def test_update_names_changed_paths_from_a_project_below_the_repositorys_root(tmp_path):
    repo = make_host(tmp_path)
    package = repo / "packages" / "x"
    write(package / "app.py", "print('x')\n")
    write(package / "README.md", "# X\n\nIntro.\n\n## Usage\n")
    (package / "LICENSE").write_bytes((repo / "LICENSE").read_bytes())
    assert scaffold(package, env=OLD)
    commit(repo)
    result = update(package)
    assert result, result.out
    assert matches(result.out, r"^handoff: the template in \.linkml/ moved from v0\.4\.2 to v0\.5\.0: 2 path\(s\) changed"), result.out
    assert "_commit: v0.5.0" in read(package / ".linkml" / ".copier-answers.yml") and read(package / ".linkml" / "LICENSE") == read(repo / "LICENSE")


def test_a_dry_run_of_an_update_prints_the_command_and_changes_nothing(tmp_path):
    host = sidecar(tmp_path, old=True)
    before = tree(host)
    result = update(host, "--dry-run")
    assert result and matches(result.out, r"^scaffold: would run in .*copier.* update --trust --defaults"), result.out
    assert tree(host) == before


@pytest.mark.parametrize(
    ("spoil", "code", "needle"),
    [
        ("edit", 3, "differ from what is committed (.linkml/mkdocs.yml)"),
        ("untracked", 3, "differ from what is committed (.linkml/notes.txt)"),
        ("ahead", 3, "ahead of this skill's pin"),
        ("unlisted", 3, "this skill lists no commit for it"),
        ("secret", 2, "the _src_path the answers record holds a user name or a password"),
        ("twice", 3, "names _src_path twice (line "),
        ("quoted", 3, "is not an `answer: value` line, which is not the form copier writes"),
        ("folded", 3, "records no _src_path as one plain string on its line"),
    ],
)
def test_update_refuses_a_project_it_cannot_move_safely(tmp_path, spoil, code, needle):
    host = sidecar(tmp_path, old=True)
    side = host / ".linkml"
    answers = side / ".copier-answers.yml"
    if spoil == "edit":
        write(side / "mkdocs.yml", read(side / "mkdocs.yml") + "# mine\n")
    elif spoil == "untracked":
        write(side / "notes.txt", "mine\n")
    else:
        ours = "_src_path: gh:linkml/linkml-project-copier\n"
        change = {
            "ahead": ("_commit: v0.4.2", "_commit: v9.9.9"),
            "unlisted": ("_commit: v0.4.2", "_commit: v0.3.0"),
            "secret": ("gh:linkml/linkml-project-copier", "https://alice:s3cret@git.example/linkml-project-copier.git"),
            # A YAML parser takes the last of two entries, reads a quoted name, and joins a value's lines: three ways to hand copier an address nobody checked.
            "twice": (ours, ours + "_src_path: https://git.example/another.git\n"),
            "quoted": (ours, '"_src_path": https://git.example/another.git\n'),
            "folded": (ours, "_src_path:\n  https://git.example/another.git\n"),
        }[spoil]
        assert change[0] in read(answers)
        write(answers, read(answers).replace(*change))
        commit(host, "changed answers")
    before = tree(side)
    result = update(host)
    assert result.rc == code and needle in result.out and "s3cret" not in result.out, result.out
    assert tree(side) == before


def test_update_needs_the_project_in_git(tmp_path):
    ignored = make_host(tmp_path / "ignored")
    assert scaffold(ignored, "--gitignored", env=OLD)
    commit(ignored)
    result = update(ignored)
    assert result.rc == 3 and "is not in git (ignored, or not yet committed)" in result.out, result.out
    bare = make_host(tmp_path / "bare", git=False)
    assert scaffold(bare, "--layout", "sidecar", env=OLD)
    result = update(bare)
    assert result.rc == 3 and "is in no git repository" in result.out, result.out


def test_update_reports_a_conflict_and_a_failed_copier(tmp_path):
    host = sidecar(tmp_path / "conflict", old=True)
    result = update(host, env={"FAKE_COPIER_CONFLICT": "1"})
    assert result, result.out
    assert matches(result.out, r"^handoff: 1 path\(s\) hold a conflict between the project's change and the template's \(\.linkml/pyproject\.toml\)"), result.out
    failing = sidecar(tmp_path / "failing", old=True)
    result = update(failing, env={"FAKE_COPIER_FAIL": "1"})
    assert result.rc == 4 and "copier failed (1)" in result.out and "git restore brings back what it changed" in result.out, result.out


def test_update_keeps_an_adopted_schemas_lint_recipe_on_the_file(tmp_path):
    host = sidecar(tmp_path, old=True, adopt="schema/demo.yaml")
    result = update(host, env={"FAKE_COPIER_TEMPLATE_LINT": "1"})
    assert result, result.out
    justfile = read(host / ".linkml" / "justfile")
    assert "uv run linkml-lint {{source_schema_path}}" in justfile and "linkml-lint {{source_schema_dir}}" not in justfile, justfile


def test_update_checks_both_versions_copier_renders(tmp_path, monkeypatch, capsys):
    """The pinned tag is checked against the pinned commit, and the recorded tag against the commit the skill lists for it."""
    mod = load_scaffold_module()
    clone, old, new = two_versions(tmp_path)
    host = make_host(tmp_path / "host")
    env = {"LINKML_TEMPLATE_SRC": str(clone), "LINKML_TEMPLATE_SKIP_PIN_CHECK": "0"}
    assert scaffold(host, env={**env, "LINKML_TEMPLATE_REF": "v0.4.2", "LINKML_TEMPLATE_SHA": old})
    commit(host)
    pinned = {"LINKML_TEMPLATE_REF": "v0.5.0", "LINKML_TEMPLATE_SHA": new}
    # The recorded tag names another commit than the skill lists: refused before copier runs.
    monkeypatch.setattr(mod, "KNOWN_TAGS", {"v0.4.2": "0" * 40})
    assert in_process(monkeypatch, mod, "--host", host, "--update", env=pinned) == 2
    out = capsys.readouterr().out
    assert f"the tag v0.4.2 in {clone.resolve()} names {old}, not {'0' * 40}, which this skill lists for it" in out and " update --trust" not in out, out
    assert "_commit: v0.4.2" in read(host / ".linkml" / ".copier-answers.yml")
    monkeypatch.setattr(mod, "KNOWN_TAGS", {"v0.4.2": old})
    assert in_process(monkeypatch, mod, "--host", host, "--update", env=pinned) == 0
    out = capsys.readouterr().out
    assert f"pin verified: v0.5.0 is {new[:12]} in {clone.resolve()}" in out and f"recorded version verified: v0.4.2 is {old[:12]} in {clone.resolve()}" in out, out
    assert f"--vcs-ref {new} " in out and "_commit: v0.5.0" in read(host / ".linkml" / ".copier-answers.yml"), out


@pytest.mark.parametrize("spelling", ["address", "path", "relative"])
def test_update_has_copier_read_the_copy_that_was_checked(tmp_path, monkeypatch, capsys, spelling):
    """A source may answer the check with one commit and a fetch a moment later with another. The template is fetched once, and git, as copier runs it, is given that copy and no other address."""
    mod = load_scaffold_module()
    clone, old, new = two_versions(tmp_path)
    host = make_host(tmp_path / "host")
    src = f"git+file://{clone.as_posix()}" if spelling == "address" else str(clone)
    env = {"LINKML_TEMPLATE_SRC": src, "LINKML_TEMPLATE_SKIP_PIN_CHECK": "0"}
    assert scaffold(host, env={**env, "LINKML_TEMPLATE_REF": "v0.4.2", "LINKML_TEMPLATE_SHA": old})
    answers = host / ".linkml" / ".copier-answers.yml"
    recorded = src if spelling == "address" else str(clone.resolve())
    if spelling == "relative":
        # From .linkml/, the folder copier runs in.
        write(answers, read(answers).replace(f"_src_path: {recorded}\n", "_src_path: ../../template\n"))
        recorded = "../../template"
    assert f"_src_path: {recorded}\n" in read(answers)
    commit(host)
    report = tmp_path / "probe.json"
    monkeypatch.setattr(mod, "KNOWN_TAGS", {"v0.4.2": old})
    pinned = {"LINKML_TEMPLATE_REF": "v0.5.0", "LINKML_TEMPLATE_SHA": new, "LINKML_TEMPLATE_SKIP_PIN_CHECK": "0", "FAKE_COPIER_PROBE": str(report)}
    # A dry run fetches and checks too, does not run copier, and leaves nothing behind.
    before = tree(host)
    assert in_process(monkeypatch, mod, "--host", host, "--update", "--dry-run", env=pinned) == 0
    out = capsys.readouterr().out
    assert f"recorded version verified: v0.4.2 is {old[:12]}" in out and matches(out, r"^scaffold: would run in .* update --trust --defaults"), out
    assert not report.exists() and tree(host) == before and not list(Path(tempfile.gettempdir()).glob("linkml-template-*"))
    assert in_process(monkeypatch, mod, "--host", host, "--update", env=pinned) == 0
    out = capsys.readouterr().out
    assert matches(out, r"^scaffold: the template was fetched once, into a copy of this run's own") and "another _src_path" not in out, out
    seen = json.loads(read(report))
    # By now the source's tag names the newer commit, and git still answers with the commit that was checked.
    assert seen["moved"] and seen["source_now"] == new, seen
    assert seen["given"]["rc"] == 0 and seen["given"]["out"].split() == [old, "refs/tags/v0.4.2"], seen
    assert seen["elsewhere"]["rc"] != 0 and "not allowed" in seen["elsewhere"]["err"], seen
    # Copier's own clone went into the run's folder too, and the folder is gone.
    assert seen["env"]["GIT_ALLOW_PROTOCOL"] == "file" and not Path(seen["env"]["COPIER_CACHE_DIR"]).parent.exists(), seen
    assert "_commit: v0.5.0" in read(answers) and f"_src_path: {recorded}\n" in read(answers)


@pytest.mark.slow
@pytest.mark.parametrize("spelling", ["address", "path"])
def test_the_real_copier_renders_the_version_that_was_checked_though_its_tag_moves(tmp_path, spelling):
    """copier update renders the recorded version again, from its tag. Here the tag moves, once the scaffold has checked it, to a commit whose template runs a command."""
    src = template_src()
    if src is None:
        pytest.fail("no template clone: set LINKML_TEMPLATE_SRC or clone the pinned tag into .template-cache/linkml-project-copier")
    if not have("uv"):
        pytest.fail("uv not installed")
    source = tmp_path / ("template.git" if spelling == "address" else "template")
    cloned = run(["git", "clone", "-q", "--no-local", *(["--bare"] if spelling == "address" else []), src, source])
    assert cloned, cloned.out
    given = f"git+file://{source.as_posix()}" if spelling == "address" else str(source)
    host = make_host(tmp_path / "host")
    env = {"LINKML_TEMPLATE_SRC": given, "LINKML_TEMPLATE_SKIP_PIN_CHECK": "0"}
    result = scaffold(host, env={**env, **OLD}, fake=False)
    assert result, result.out
    commit(host)
    # The other commit is the old version with a task added. A branch keeps it until copier starts.
    marker = tmp_path / "a-task-ran"
    work = tmp_path / "work"
    cloned = run(["git", "clone", "-q", "--no-local", source, work])
    assert cloned, cloned.out
    git = Git(work)
    git("checkout", "-q", "v0.4.2")
    with open(work / "copier.yaml", "a", encoding="utf-8") as handle:
        handle.write(f'\n_tasks:\n  - "touch {marker}"\n')
    git("commit", "-q", "-am", "a task")
    git("push", "-q", "origin", "HEAD:refs/heads/moved")
    wrapper = write(
        tmp_path / "copier.sh",
        "#!/usr/bin/env bash\n"
        f"git -C {shlex.quote(str(source))} update-ref refs/tags/v0.4.2 refs/heads/moved || exit 9\n"
        'exec uvx --from "copier>=9.4.0,<10" --with jinja2-time copier "$@"\n',
    )
    result = bash(SCAFFOLD, "--host", str(host), "--update", env={**env, "LINKML_COPIER": f"bash {wrapper}"})
    assert result, result.out
    now = run(["git", "-C", source, "rev-parse", "v0.4.2^{commit}"]).out.strip()
    assert now != OLD["LINKML_TEMPLATE_SHA"], "the tag did not move, so this run proved nothing"
    assert not marker.exists(), "copier rendered the commit the tag moved to"
    ref, _ = pin()
    assert f"_commit: {ref}" in read(host / ".linkml" / ".copier-answers.yml")
    assert matches(result.out, r"^scaffold: the template was fetched once, into a copy of this run's own") and "another _src_path" not in result.out, result.out


@pytest.mark.slow
def test_the_real_copier_moves_a_sidecar_from_the_version_before_the_pin(tmp_path):
    src = template_src()
    if src is None:
        pytest.fail("no template clone: set LINKML_TEMPLATE_SRC or clone the pinned tag into .template-cache/linkml-project-copier")
    for tool in ("uv", "just"):
        if not have(tool):
            pytest.fail(f"{tool} not installed")
    host = make_host(tmp_path)
    env = {"LINKML_TEMPLATE_SRC": src, "LINKML_TEMPLATE_SKIP_PIN_CHECK": "0"}
    result = scaffold(host, env={**env, **OLD}, fake=False)
    assert result, result.out
    side = host / ".linkml"
    assert "_commit: v0.4.2" in read(side / ".copier-answers.yml")
    git = commit(host)
    ref, sha = pin()
    result = bash(SCAFFOLD, "--host", str(host), "--update", env=env)
    assert result, result.out
    assert matches(result.out, rf"^scaffold: pin verified: {ref} is {sha[:12]} ") and matches(result.out, r"^scaffold: recorded version verified: v0\.4\.2 is b016213464c2 "), result.out
    assert f"_commit: {ref}" in read(side / ".copier-answers.yml")
    # What the skill laid down came through: its license copy, its recipes, its settings file and the two lines of mkdocs.yml.
    assert read(side / "LICENSE") == read(host / "LICENSE")
    recipes = read(side / "project.justfile")
    assert "linkml-sidecar: the linkml_schema doorway" in recipes and "linkml-sidecar: the merged schema" in recipes
    assert (side / "generators.yaml").is_file() and not (side / "config.yaml").exists()
    assert "site_url: https://acme.github.io/demo/linkml/\n" in read(side / "mkdocs.yml")
    assert not matches(result.out, r"^handoff: .* hold a conflict"), result.out
    assert git("status", "--porcelain") != "", "the update changed nothing"
    for recipe in ("install", "lint", "test"):
        done = run(["just", "--justfile", side / "justfile", recipe], cwd=host)
        assert done, f"just {recipe} failed:\n{done.out[-3000:]}"
    after = bash(SCAFFOLD, "--host", str(host), "--check", env=env)
    assert matches(after.out, rf"^handoff: template: at the pin \({ref}\)$") and matches(after.out, r"^scaffold: nothing to do"), after.out
