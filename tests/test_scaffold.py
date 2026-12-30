"""The scaffold, on throwaway hosts: what it lays down, what it refuses, and what it leaves alone.

The fast tests run it against tests/fake_copier.py, which renders the few
template files the scaffold touches, so no network is needed. The slow tests
(LINKML_SIDECAR_SLOW=1) run the real copier against a clone of the pinned
template and then the gate the skill's Step 4 names.
"""

from __future__ import annotations

import os
import re

import pytest

from conftest import FACTS, MERGED_RECIPE, OLDEST_PYTHON, SCAFFOLD, SIDECAR as SKILL, TEMPLATES, Git, add_lokf, bash, have, load_scaffold_module, make_host, matches, pin, read, run, scaffold, template_src, tokens_left, tree, write

MARKER = "linkml-sidecar: the linkml_schema doorway"
OURS = "_commit: v0.5.0\n_src_path: gh:linkml/linkml-project-copier\n"
SCHEMA = "id: https://w3id.org/acme/demo\nname: demo\nprefixes:\n  linkml: https://w3id.org/linkml/\nimports:\n  - linkml:types\nclasses:\n  Thing:\n    attributes:\n      name:\n"


def staging_left(host):
    return sorted(p.name for p in host.glob(".linkml-staging-*"))


def test_a_plain_host_gets_the_whole_layout(tmp_path):
    host = make_host(tmp_path)
    result = scaffold(host)
    assert result, result.out
    ref, _ = pin()
    side = host / ".linkml"
    answers = read(side / ".copier-answers.yml")
    assert f"_commit: {ref}" in answers and "add_example: false" in answers and "gh_action_pypi: false" in answers
    schema = read(side / "src" / "demo" / "schema" / "demo.yaml")
    assert "id: https://w3id.org/acme/demo\n" in schema and "name: demo\n" in schema and "  demo: https://w3id.org/acme/demo/\n" in schema
    assert "PersonStatus" in schema and "      alive:\n" in schema
    assert (side / "tests" / "data" / "valid" / "Person-001.yaml").is_file() and (side / "tests" / "data" / "invalid" / "Person-002.yaml").is_file()
    assert "import demo.datamodel.demo" in read(side / "tests" / "test_data.py")
    assert read(side / "LICENSE") == read(host / "LICENSE")
    readme = read(side / "README.md")
    assert readme.startswith("# `.linkml/`: demo's schema sidecar") and f"template {ref}" in readme
    assert os.access(side / "scripts" / "linkml-preflight.sh", os.X_OK)
    mkdocs = read(side / "mkdocs.yml")
    assert "site_url: https://acme.github.io/demo/linkml/\n" in mkdocs and "repo_url: https://github.com/acme/demo\n" in mkdocs
    assert read(side / "project.justfile").count(MARKER) == 1
    assert not (side / ".git").exists()
    assert not (side / ".linkmllint.yaml").exists()
    assert tokens_left(side) == []
    assert matches(result.out, r"^handoff: ") and matches(result.out, r"^next: just --justfile \.linkml/justfile install")


def test_the_root_pointers_are_added_once_and_left_alone_after(tmp_path):
    host = make_host(tmp_path)
    assert scaffold(host), "scaffold"
    readme = read(host / "README.md")
    assert readme.index("A demo host.") < readme.index("**The data model is a sidecar.**") < readme.index("## Usage")
    assert ".linkml/src/demo/schema/demo.yaml" in readme
    llms = read(host / "llms.txt")
    assert llms.startswith("# demo\n\n> A demo host.\n") and "## Schema" in llms and "lokf validate" not in llms
    assert os.readlink(host / "linkml_schema") == ".linkml/src/demo/schema"
    before = {p: read(p) for p in (host / "README.md", host / "llms.txt")}
    again = scaffold(host, "--pointers-only")
    assert again, again.out
    assert {p: read(p) for p in before} == before
    assert "already names .linkml/" in again.out and "already present" in again.out
    assert tokens_left(host / "llms.txt") == [] and tokens_left(host / "README.md") == []


def test_a_readme_without_a_section_gets_the_aside_at_the_end_and_no_readme_gets_none(tmp_path):
    host = make_host(tmp_path / "a")
    write(host / "README.md", "# Demo\n\nJust an intro.\n")
    assert scaffold(host)
    assert read(host / "README.md").rstrip().endswith("the code it describes.")
    bare = make_host(tmp_path / "b", readme=False)
    result = scaffold(bare)
    assert result and "no README.md at the root" in result.out and not (bare / "README.md").exists()


def test_a_host_without_a_license_gets_the_stub_and_a_handoff_line(tmp_path):
    host = make_host(tmp_path, license_file=False)
    result = scaffold(host, facts={**FACTS, "LICENSE_ID": "LicenseRef-Custom"})
    assert result, result.out
    assert "No license file was found at the root of the demo repository" in read(host / ".linkml" / "LICENSE")
    assert matches(result.out, r"^handoff: no LICENSE at the host root")


def test_gitignored_mode_adds_the_two_lines_once(tmp_path):
    host = make_host(tmp_path)
    write(host / ".gitignore", "node_modules/\n")
    assert scaffold(host, "--gitignored")
    assert scaffold(host, "--pointers-only", "--gitignored")
    ignore = read(host / ".gitignore")
    assert ignore.count(".linkml/\n") == 1 and ignore.count("linkml_schema\n") == 1 and ignore.startswith("node_modules/\n")


def test_dry_run_writes_nothing(tmp_path):
    host = make_host(tmp_path)
    before = sorted(str(p.relative_to(host)) for p in host.rglob("*") if ".git" not in p.parts)
    result = scaffold(host, "--dry-run")
    assert result, result.out
    after = sorted(str(p.relative_to(host)) for p in host.rglob("*") if ".git" not in p.parts)
    assert before == after
    assert "would run in" in result.out and 'answer project_name: "demo"' in result.out


@pytest.mark.parametrize(
    ("path", "content", "needle"),
    [
        (".linkml/.copier-answers.yml", "_commit: v0.5.0\n", ".linkml/ already holds a sidecar"),
        ("linkml/.copier-answers.yml", OURS, "linkml/ is a LinkML schema project already (copier answers)"),
        (".copier-answers.yml", OURS, "this repository is itself a LinkML schema project already (copier answers)"),
        ("config.public.mk", 'LINKML_SCHEMA_NAME="demo"\n', "this repository is itself a LinkML schema project already (config.public.mk)"),
        ("model/config.public.mk", 'LINKML_SCHEMA_NAME="demo"\n', "model/ is a LinkML schema project already (config.public.mk)"),
        (".linkml/justfile", "lint:\n", ".linkml/ holds justfile but no .copier-answers.yml"),
    ],
)
def test_an_existing_project_is_refused_and_nothing_is_written(tmp_path, path, content, needle):
    host = make_host(tmp_path)
    write(host / path, content)
    before = sorted(str(p) for p in host.rglob("*"))
    result = scaffold(host)
    assert result.rc == 3 and needle in result.out, result.out
    assert sorted(str(p) for p in host.rglob("*")) == before


def test_answers_of_another_template_at_the_root_are_no_project(tmp_path):
    host = make_host(tmp_path)
    write(host / ".copier-answers.yml", "_commit: v1.0.0\n_src_path: gh:acme/python-service-template\n")
    result = scaffold(host)
    assert result and (host / ".linkml" / ".copier-answers.yml").is_file(), result.out


def test_configuration_files_in_dot_linkml_are_installed_around(tmp_path):
    host = make_host(tmp_path)
    write(host / ".linkml" / "upstream.toml", "[linkml]\nkept = true\n")
    failed = scaffold(host, env={"FAKE_COPIER_FAIL": "1"})
    assert failed.rc == 4 and "removed the staging directory; .linkml/ was not touched" in failed.out, failed.out
    assert sorted(p.name for p in (host / ".linkml").iterdir()) == ["upstream.toml"] and staging_left(host) == []
    result = scaffold(host)
    assert result, result.out
    assert "holds 1 file(s) and no project (upstream.toml)" in result.out and "moved the sidecar into .linkml/ around the files already there" in result.out
    assert read(host / ".linkml" / "upstream.toml") == "[linkml]\nkept = true\n"
    assert (host / ".linkml" / ".copier-answers.yml").is_file() and (host / ".linkml" / "src" / "demo" / "schema" / "demo.yaml").is_file()
    assert staging_left(host) == [] and tokens_left(host / ".linkml") == []


def test_a_file_both_hold_is_a_clash_and_nothing_is_written(tmp_path):
    host = make_host(tmp_path)
    write(host / ".linkml" / "README.md", "the host's own notes\n")
    result = scaffold(host)
    assert result.rc == 3 and "already holds 1 of the files the sidecar writes (README.md)" in result.out, result.out
    assert sorted(p.name for p in (host / ".linkml").iterdir()) == ["README.md"] and read(host / ".linkml" / "README.md") == "the host's own notes\n"
    assert staging_left(host) == [] and "rm -rf" not in result.out


def test_gitignored_mode_is_refused_when_dot_linkml_holds_tracked_files(tmp_path):
    host = make_host(tmp_path)
    write(host / ".linkml" / "upstream.toml", "[linkml]\n")
    git = Git(host)
    git("add", "-A")
    git("commit", "-q", "-m", "config")
    result = scaffold(host, "--gitignored")
    assert result.rc == 2 and "holds files git tracks (.linkml/upstream.toml)" in result.out, result.out
    assert not (host / ".linkml" / ".copier-answers.yml").exists() and staging_left(host) == []


def test_a_missing_fact_stops_before_anything_is_written(tmp_path):
    host = make_host(tmp_path)
    result = scaffold(host, facts={k: v for k, v in FACTS.items() if k != "SCHEMA_ID"})
    assert result.rc == 2 and "SCHEMA_ID is not set" in result.out
    assert not (host / ".linkml").exists()


def test_a_failed_copier_run_exits_4_and_a_nested_repository_exits_5(tmp_path):
    host = make_host(tmp_path / "a")
    result = scaffold(host, env={"FAKE_COPIER_FAIL": "1"})
    assert result.rc == 4 and "copier failed" in result.out, result.out
    # Everything was staged, so the failure leaves no .linkml/ and no staging directory, and the next run is not refused.
    assert not (host / ".linkml").exists() and staging_left(host) == [] and "removed the staging directory" in result.out
    assert scaffold(host), "a second run after the failure"
    host = make_host(tmp_path / "b")
    result = scaffold(host, env={"FAKE_COPIER_GIT": "1"})
    assert result.rc == 5 and ".linkml/.git appeared" in result.out, result.out
    assert not (host / ".linkml").exists() and staging_left(host) == []


# ---- a schema the host already holds ----------------------------------------


def test_a_schema_the_host_holds_is_refused_until_adopted_or_the_dummy_is_asked_for(tmp_path):
    host = make_host(tmp_path)
    write(host / "schema" / "demo.yaml", SCHEMA)
    result = scaffold(host)
    assert result.rc == 3 and "already holds a LinkML schema: schema/demo.yaml" in result.out and "--adopt <path>" in result.out, result.out
    assert not (host / ".linkml").exists() and staging_left(host) == []
    result = scaffold(host, "--dummy")
    assert result and "Person" in read(host / ".linkml" / "src" / "demo" / "schema" / "demo.yaml"), result.out


def test_an_adopted_schema_stays_where_it_is_and_the_sidecar_points_at_it(tmp_path):
    host = make_host(tmp_path)
    write(host / "schema" / "demo.yaml", SCHEMA)
    write(host / "schema" / "demo_terms.yaml", "id: https://w3id.org/acme/demo/terms\nname: demo_terms\nimports:\n  - linkml:types\n")
    before = {p: read(p) for p in (host / "README.md", host / "schema" / "demo.yaml")}
    facts = {k: v for k, v in FACTS.items() if k not in ("PROJ_SLUG", "SCHEMA_ID")}
    result = scaffold(host, "--adopt", "schema/demo.yaml", facts=facts)
    assert result, result.out
    side = host / ".linkml"
    assert 'LINKML_SCHEMA_SOURCE_DIR="../schema"' in read(side / "config.public.mk") and 'LINKML_SCHEMA_NAME="demo"' in read(side / "config.public.mk")
    assert not (side / "src" / "demo" / "schema" / "demo.yaml").exists()
    assert "schema/demo.yaml" in read(side / "src" / "demo" / "schema" / "README.md")
    assert not (side / "tests" / "data" / "valid" / "Person-001.yaml").exists() and "import demo.datamodel.demo" in read(side / "tests" / "test_data.py")
    readme = read(side / "README.md")
    assert "## Where the schema is" in readme and "`schema/demo.yaml`" in readme and "src/demo/schema/README.md" in readme and "the one file to edit" not in readme
    assert "## The doorway" not in readme and "linkml_schema" not in readme.split("## Remove it")[0], readme
    assert readme.index("## Where the schema is") < readme.index("## Remove it") < readme.index("## Learn more")
    assert "The schema stays where it is" in readme and "drop the sidecar aside" not in readme
    # An adopted schema is linted by its file: its folder is the host's, and may hold other YAML.
    justfile = read(side / "justfile")
    assert "uv run linkml-lint {{source_schema_path}}" in justfile and "linkml-lint {{source_schema_dir}}" not in justfile, justfile
    assert "uv run linkml-lint ../schema/demo.yaml\n" in readme and "the `lint` line of `justfile` names the file" in readme, readme
    assert matches(result.out, r"^handoff: just lint reads schema/demo\.yaml and the modules it imports"), result.out
    assert MARKER not in read(side / "project.justfile") and not (host / "linkml_schema").exists() and not (host / "llms.txt").exists()
    assert {p: read(p) for p in before} == before
    assert matches(result.out, r"^handoff: SCHEMA_ID=https://w3id\.org/acme/demo$") and matches(result.out, r"^handoff: adopted schema/demo\.yaml: config\.public\.mk names its folder \(LINKML_SCHEMA_SOURCE_DIR=\.\./schema\)")
    assert matches(result.out, r"^handoff: no example data was laid down") and matches(result.out, r"^handoff: no README aside, llms\.txt section or linkml_schema doorway")
    assert matches(result.out, r'^handoff: Step 5\'s workflow runs on \.linkml/\*\* only; add "schema/\*\*"')
    assert tokens_left(side) == [] and staging_left(host) == []
    again = scaffold(host, "--pointers-only")
    assert again and not (host / "linkml_schema").exists() and not (host / "llms.txt").exists(), again.out
    repaired = bash(SCAFFOLD, "--host", str(host), "--repair", ".linkml/src/demo/schema/README.md", env={"LINKML_TEMPLATE_SKIP_PIN_CHECK": "1"})
    assert repaired and "schema/demo.yaml" in read(side / "src" / "demo" / "schema" / "README.md"), repaired.out


@pytest.mark.parametrize(
    ("path", "content", "args", "facts", "needle"),
    [
        ("schema/demo.yml", SCHEMA, (), {}, "must be renamed first"),
        ("schema/my-model.yaml", SCHEMA, (), {}, "is not a slug"),
        ("schema/demo.yaml", SCHEMA, (), {"PROJ_SLUG": "other"}, "PROJ_SLUG='other', but the adopted schema file is demo.yaml"),
        ("schema/demo.yaml", "name: demo\nclasses: {}\n", (), {}, "does not read as a LinkML schema"),
        (".linkml/demo.yaml", SCHEMA, (), {}, "is inside .linkml/"),
        ("my schema/demo.yaml", SCHEMA, (), {}, "cannot take unquoted"),
        ("sch$ma/demo.yaml", SCHEMA, (), {}, "cannot take unquoted"),
    ],
)
def test_adoption_checks_the_file_before_anything_is_written(tmp_path, path, content, args, facts, needle):
    host = make_host(tmp_path)
    write(host / path, content)
    before = sorted(str(p) for p in host.rglob("*"))
    result = scaffold(host, "--adopt", path, *args, facts={**{k: v for k, v in FACTS.items() if k != "PROJ_SLUG"}, **facts})
    assert result.rc == 2 and needle in result.out, result.out
    assert sorted(str(p) for p in host.rglob("*")) == before


def test_a_schema_at_the_hosts_root_is_adopted_by_its_file(tmp_path):
    host = make_host(tmp_path)
    write(host / "demo.yaml", SCHEMA)
    write(host / "compose.yaml", "services: {}\n")
    facts = {k: v for k, v in FACTS.items() if k not in ("PROJ_SLUG", "SCHEMA_ID")}
    result = scaffold(host, "--adopt", "demo.yaml", facts=facts)
    assert result, result.out
    side = host / ".linkml"
    assert 'LINKML_SCHEMA_SOURCE_DIR=".."' in read(side / "config.public.mk")
    justfile = read(side / "justfile")
    assert "uv run linkml-lint {{source_schema_path}}" in justfile and "linkml-lint {{source_schema_dir}}" not in justfile, justfile
    readme = read(side / "README.md")
    assert "a schema the repository already had: `demo.yaml`" in readme and "uv run linkml-lint ../demo.yaml\n" in readme, readme
    assert "# says where the schema is: demo.yaml in the host" in readme
    assert "lives at `demo.yaml` in the repository" in read(side / "src" / "demo" / "schema" / "README.md")
    assert matches(result.out, r"^handoff: adopted demo\.yaml: config\.public\.mk names its folder \(LINKML_SCHEMA_SOURCE_DIR=\.\.\)"), result.out
    assert matches(result.out, r'^handoff: Step 5\'s workflow runs on \.linkml/\*\* only; add "demo\.yaml" and each module it imports'), result.out
    assert matches(result.out, r"^handoff: just lint reads demo\.yaml and the modules it imports"), result.out
    assert read(host / "demo.yaml") == SCHEMA and tokens_left(side) == [] and staging_left(host) == []
    if have("just"):
        lint = run(["just", "--justfile", side / "justfile", "lint"], cwd=host)
        assert lint and lint.out.strip().endswith("uv run linkml-lint ../demo.yaml"), lint.out
    # The finished sidecar says the same place when it is read back.
    again = bash(SCAFFOLD, "--host", str(host), "--repair", "README.md", env={"LINKML_TEMPLATE_SKIP_PIN_CHECK": "1"})
    assert again and "is as this skill writes it" in again.out, again.out


def test_repair_gives_an_adopted_sidecar_the_lint_line_an_earlier_release_did_not_write(tmp_path):
    host = make_host(tmp_path)
    write(host / "schema" / "demo.yaml", SCHEMA)
    assert scaffold(host, "--adopt", "schema/demo.yaml", facts={k: v for k, v in FACTS.items() if k not in ("PROJ_SLUG", "SCHEMA_ID")})
    justfile = host / ".linkml" / "justfile"
    write(justfile, read(justfile).replace("{{source_schema_path}}\n", "{{source_schema_dir}}\n"))
    env = {"LINKML_TEMPLATE_SKIP_PIN_CHECK": "1"}
    repaired = bash(SCAFFOLD, "--host", str(host), "--repair", "justfile", env=env)
    assert repaired and "uv run linkml-lint {{source_schema_path}}" in read(justfile), repaired.out
    again = bash(SCAFFOLD, "--host", str(host), "--repair", "justfile", env=env)
    assert again and "already lints the schema file" in again.out, again.out
    # A justfile whose lint recipe is somebody's own is left as it is.
    write(justfile, read(justfile).replace("uv run linkml-lint {{source_schema_path}}", "uv run my-lint"))
    other = bash(SCAFFOLD, "--host", str(host), "--repair", "justfile", env=env)
    assert other.rc == 3 and "its lint recipe is not the one this skill knows" in other.out, other.out


def test_a_host_with_a_bundle_gets_the_plain_sidecar_and_the_bundle_is_left_alone(tmp_path):
    """.lokf/ is KTL's: the scaffold writes nothing there, and lays the sidecar a host without a bundle gets."""
    host = make_host(tmp_path)
    add_lokf(host)
    before = tree(host / ".lokf")
    result = scaffold(host)
    assert result, result.out
    assert tree(host / ".lokf") == before
    for rel in (".linkml/src/demo/schema/demo.yaml", ".linkml/project.justfile", "llms.txt", ".linkml/README.md"):
        assert "lokf adapt" not in read(host / rel) and ".lokf/schema" not in read(host / rel), rel
    assert matches(result.out, r"^handoff: \.lokf/ is a KTL knowledge bundle, which KTL maintains; nothing was written there"), result.out


def test_an_adopted_schema_beside_a_bundle_leaves_both_alone(tmp_path):
    host = make_host(tmp_path)
    add_lokf(host)
    write(host / "schema" / "demo.yaml", SCHEMA)
    before = tree(host / ".lokf")
    result = scaffold(host, "--adopt", "schema/demo.yaml", facts={k: v for k, v in FACTS.items() if k != "PROJ_SLUG"})
    assert result, result.out
    assert tree(host / ".lokf") == before and read(host / "schema" / "demo.yaml") == SCHEMA


def test_adopt_refuses_a_schema_in_the_bundle(tmp_path):
    """A schema inside .lokf/ is KTL's, never a LinkML project's."""
    host = make_host(tmp_path)
    add_lokf(host)
    write(host / ".lokf" / "schema" / "demo.yaml", SCHEMA)
    result = scaffold(host, "--adopt", ".lokf/schema/demo.yaml", facts={k: v for k, v in FACTS.items() if k != "PROJ_SLUG"})
    assert result.rc == 2 and "inside .lokf/, a KTL knowledge bundle's folder" in result.out, result.out
    assert not (host / ".linkml").exists()


def test_the_mode_flag_is_gone(tmp_path):
    host = make_host(tmp_path)
    result = scaffold(host, "--mode", "lokf")
    assert result.rc == 2 and "--mode" in result.out and not (host / ".linkml").exists(), result.out


def test_repair_relays_one_owned_file_from_the_sidecars_own_facts(tmp_path):
    host = make_host(tmp_path)
    assert scaffold(host)
    readme = host / ".linkml" / "README.md"
    original = read(readme)
    same = bash(SCAFFOLD, "--host", str(host), "--repair", ".linkml/README.md", env={"LINKML_TEMPLATE_SKIP_PIN_CHECK": "1"})
    assert same and "nothing to do" in same.out and read(readme) == original, same.out
    readme.unlink()
    result = bash(SCAFFOLD, "--host", str(host), "--repair", ".linkml/README.md", env={"LINKML_TEMPLATE_SKIP_PIN_CHECK": "1"})
    assert result, result.out
    assert read(readme) == original
    # An edited file is the person's: --repair refuses to write over it.
    write(readme, "edited\n")
    kept = bash(SCAFFOLD, "--host", str(host), "--repair", ".linkml/README.md", env={"LINKML_TEMPLATE_SKIP_PIN_CHECK": "1"})
    assert kept.rc == 3 and "move it aside first" in kept.out and read(readme) == "edited\n", kept.out
    data = host / ".linkml" / "tests" / "data" / "valid" / "Person-001.yaml"
    data.unlink()
    again = bash(SCAFFOLD, "--host", str(host), "--repair", "tests/data/valid/Person-001.yaml", env={"LINKML_TEMPLATE_SKIP_PIN_CHECK": "1"})
    assert again and data.is_file(), again.out
    bad = bash(SCAFFOLD, "--host", str(host), "--repair", "justfile", env={"LINKML_TEMPLATE_SKIP_PIN_CHECK": "1"})
    assert bad.rc == 2 and "not a file this skill owns" in bad.out and "git history" in bad.out


def test_a_host_inside_the_skills_own_folder_is_refused(tmp_path):
    result = bash(SCAFFOLD, "--host", str(SKILL / "templates"), env={"LINKML_TEMPLATE_SKIP_PIN_CHECK": "1"})
    assert result.rc == 2 and "inside this skill's own folder" in result.out, result.out
    assert not (SKILL / "templates" / ".linkml").exists() and sorted(SKILL.glob(".linkml-staging-*")) == []


def test_a_leftover_staging_directory_and_a_vendored_schema_are_skipped(tmp_path):
    host = make_host(tmp_path)
    write(host / ".linkml-staging-old" / "src" / "x" / "schema" / "x.yaml", SCHEMA)
    write(host / "vendor" / "other" / "other.yaml", SCHEMA)
    result = scaffold(host)
    assert result, result.out
    assert matches(result.out, r"^handoff: \.linkml-staging-old/ is a staging directory an interrupted run left behind"), result.out
    assert (host / ".linkml-staging-old" / "src" / "x" / "schema" / "x.yaml").is_file() and staging_left(host) == [".linkml-staging-old"]


def test_a_crlf_readme_keeps_its_line_endings(tmp_path):
    host = make_host(tmp_path)
    (host / "README.md").write_bytes(b"# Demo\r\n\r\nIntro.\r\n\r\n## Usage\r\n")
    assert scaffold(host)
    raw = (host / "README.md").read_bytes()
    assert b"The data model is a sidecar." in raw and raw.count(b"\n") == raw.count(b"\r\n"), raw
    assert b"\r" not in (host / ".linkml" / "README.md").read_bytes()


def test_a_copier_that_cannot_run_exits_2_and_leaves_nothing(tmp_path):
    host = make_host(tmp_path)
    result = scaffold(host, env={"LINKML_COPIER": str(tmp_path / "no-such-copier")})
    assert result.rc == 2 and "copier could not be run" in result.out, result.out
    assert not (host / ".linkml").exists() and staging_left(host) == []


def test_the_pin_is_checked_on_a_local_clone_too(tmp_path, capsys):
    mod = load_scaffold_module()
    clone = tmp_path / "template"
    write(clone / "copier.yml", "_min_copier_version: '9'\n")
    git = Git(clone)
    git("init", "-q")
    git("add", "-A")
    git("commit", "-q", "-m", "template")
    git("tag", "v9.9.9")
    sha = run(["git", "-C", clone, "rev-parse", "HEAD"]).out.strip()
    host = tmp_path / "host"
    host.mkdir()
    # Once the tag is seen to name the pinned commit, copier is given the commit.
    assert mod.check_pin(host, str(clone), "v9.9.9", sha, False) == (str(clone.resolve()), sha)
    assert "pin verified: v9.9.9" in capsys.readouterr().out
    with pytest.raises(mod.Refused) as caught:
        mod.check_pin(host, str(clone), "v9.9.9", "0" * 40, False)
    assert caught.value.code == 2 and "not the pinned" in str(caught.value)
    with pytest.raises(mod.Refused):
        mod.check_pin(host, str(clone), "v0.0.1", sha, False)
    plain = tmp_path / "plain"
    write(plain / "copier.yml", "{}\n")
    assert mod.check_pin(host, str(plain), "v9.9.9", sha, False) == (str(plain.resolve()), "v9.9.9")
    assert matches(capsys.readouterr().out, r"^handoff: pin unverified")


@pytest.mark.parametrize(
    ("url", "named"),
    [
        ("https://acme.github.io/demo", True),
        ("https://github.com/acme/demo", True),
        ("https://acme.gitlab.io/demo/", True),
        ("https://acme.codeberg.page/demo", True),
        ("https://github.example.org/demo", False),
        ("https://mygithub.com/demo", False),
        ("https://w3id.org/acme/demo", False),
    ],
)
def test_a_code_host_is_known_by_its_host_name(url, named):
    assert load_scaffold_module().on_code_host(url) is named


REPAIR_ENV = {"LINKML_TEMPLATE_SKIP_PIN_CHECK": "1"}
GENERATORS_SETTINGS = "excludes:\n  - markdown\n"


def test_a_new_sidecar_keeps_the_generators_settings_in_generators_yaml(tmp_path):
    host = make_host(tmp_path)
    result = scaffold(host)
    assert result, result.out
    side = host / ".linkml"
    assert read(side / "generators.yaml") == GENERATORS_SETTINGS and not (side / "config.yaml").exists()
    assert "LINKML_GENERATORS_CONFIG_YAML=generators.yaml\n" in read(side / "config.public.mk")
    assert matches(result.out, r"^handoff: the generators' settings are \.linkml/generators\.yaml, the project's own: just update no longer changes them"), result.out


def test_a_generators_yaml_the_host_keeps_in_dot_linkml_is_left_alone(tmp_path):
    host = make_host(tmp_path)
    write(host / ".linkml" / "generators.yaml", "the host's own\n")
    result = scaffold(host)
    assert result, result.out
    side = host / ".linkml"
    assert read(side / "generators.yaml") == "the host's own\n" and read(side / "config.yaml") == GENERATORS_SETTINGS
    assert "LINKML_GENERATORS_CONFIG_YAML=config.yaml\n" in read(side / "config.public.mk")
    assert "the generators' settings stay in .linkml/config.yaml" in result.out, result.out


def test_repair_moves_an_older_sidecars_config_yaml_once(tmp_path):
    host = make_host(tmp_path)
    assert scaffold(host)
    side = host / ".linkml"
    mk = side / "config.public.mk"
    os.rename(side / "generators.yaml", side / "config.yaml")
    write(mk, read(mk).replace("_CONFIG_YAML=generators.yaml", "_CONFIG_YAML=config.yaml"))
    dry = bash(SCAFFOLD, "--host", str(host), "--repair", "generators.yaml", "--dry-run", env=REPAIR_ENV)
    assert dry and "would move .linkml/config.yaml to .linkml/generators.yaml" in dry.out, dry.out
    assert (side / "config.yaml").is_file() and not (side / "generators.yaml").exists()
    result = bash(SCAFFOLD, "--host", str(host), "--repair", ".linkml/generators.yaml", env=REPAIR_ENV)
    assert result, result.out
    assert read(side / "generators.yaml") == GENERATORS_SETTINGS and not (side / "config.yaml").exists()
    assert "LINKML_GENERATORS_CONFIG_YAML=generators.yaml\n" in read(mk)
    again = bash(SCAFFOLD, "--host", str(host), "--repair", "generators.yaml", env=REPAIR_ENV)
    assert again and "nothing to do" in again.out, again.out


def root_project(host, var="config.yaml"):
    write(host / ".copier-answers.yml", OURS + "project_slug: demo\n")
    write(host / "config.public.mk", f'LINKML_SCHEMA_NAME="demo"\nLINKML_GENERATORS_CONFIG_YAML={var}\nLINKML_GENERATORS_DOC_ARGS=\n')
    write(host / "config.yaml", GENERATORS_SETTINGS)
    return host


def test_repair_moves_a_root_projects_config_yaml_into_dot_linkml(tmp_path):
    host = root_project(make_host(tmp_path))
    write(host / ".linkml" / "upstream.toml", "[linkml]\n")
    result = bash(SCAFFOLD, "--host", str(host), "--repair", "generators.yaml", env=REPAIR_ENV)
    assert result, result.out
    assert read(host / ".linkml" / "generators.yaml") == GENERATORS_SETTINGS and not (host / "config.yaml").exists()
    assert read(host / "config.public.mk") == 'LINKML_SCHEMA_NAME="demo"\nLINKML_GENERATORS_CONFIG_YAML=.linkml/generators.yaml\nLINKML_GENERATORS_DOC_ARGS=\n'
    assert read(host / ".linkml" / "upstream.toml") == "[linkml]\n"


@pytest.mark.parametrize(
    ("setup", "needle"),
    [
        (lambda h: h, "no sidecar and no LinkML schema project"),
        (lambda h: root_project(h, var="settings/gen.yaml"), "does not set LINKML_GENERATORS_CONFIG_YAML=config.yaml"),
        (lambda h: write(root_project(h) / ".linkml" / "generators.yaml", "kept\n"), ".linkml/generators.yaml already exists"),
    ],
)
def test_repair_of_the_generators_settings_moves_nothing_it_cannot_finish(tmp_path, setup, needle):
    host = make_host(tmp_path)
    setup(host)
    before = {p: read(p) for p in host.rglob("*") if p.is_file() and ".git" not in p.parts}
    result = bash(SCAFFOLD, "--host", str(host), "--repair", "generators.yaml", env=REPAIR_ENV)
    assert result.rc == 3 and needle in result.out, result.out
    assert {p: read(p) for p in host.rglob("*") if p.is_file() and ".git" not in p.parts} == before


@pytest.mark.skipif(not have("just"), reason="just not installed locally")
def test_the_doorway_recipe_creates_refuses_and_is_a_no_op(tmp_path):
    host = make_host(tmp_path)
    assert scaffold(host)
    link = host / "linkml_schema"
    link.unlink()
    just = ["just", "--justfile", host / ".linkml" / "justfile", "linkml-link"]
    result = run(just, cwd=host)
    assert result and os.readlink(link) == ".linkml/src/demo/schema", result.out
    result = run(just, cwd=host)
    assert result and "already present" in result.out, result.out
    link.unlink()
    link.mkdir()
    result = run(just, cwd=host)
    assert result.rc == 1 and "not a link" in result.out, result.out


MERGED = "linkml-sidecar: the merged schema"


@pytest.mark.parametrize("adopt", [False, True], ids=["dummy", "adopted"])
def test_every_sidecar_gets_the_merged_recipe_once(tmp_path, adopt):
    """The merged file is what a release attaches, so an adopted schema's sidecar gets the recipe too, and no doorway."""
    host = make_host(tmp_path)
    args = ()
    facts = FACTS
    if adopt:
        write(host / "schema" / "demo.yaml", SCHEMA)
        args, facts = ("--adopt", "schema/demo.yaml"), {k: v for k, v in FACTS.items() if k != "PROJ_SLUG"}
    assert scaffold(host, *args, facts=facts)
    justfile = host / ".linkml" / "project.justfile"
    block = read(justfile)
    assert block.count(MERGED) == 1 and block.endswith("\n\n" + read(MERGED_RECIPE))
    assert (MARKER in block) is not adopt
    write(justfile, block[: block.index("# ---- linkml-sidecar")])
    env = dict(FACTS, LINKML_TEMPLATE_SKIP_PIN_CHECK="1") if not adopt else {"LINKML_TEMPLATE_SKIP_PIN_CHECK": "1"}
    result = bash(SCAFFOLD, "--host", str(host), "--repair", "project.justfile", env=env)
    assert result and read(justfile) == block, result.out


@pytest.mark.skipif(not have("just"), reason="just not installed locally")
def test_the_merged_recipe_is_listed(tmp_path):
    host = make_host(tmp_path)
    assert scaffold(host)
    result = run(["just", "--justfile", host / ".linkml" / "justfile", "--summary"], cwd=host)
    assert result and "merged" in result.out.split(), result.out
    for args, target in (((), "project/linkml/demo.yaml"), (("out dir/demo.linkml.yaml",), "out dir/demo.linkml.yaml")):
        dry = run(["just", "--justfile", host / ".linkml" / "justfile", "--dry-run", "merged", *args], cwd=host)
        assert dry and dry.out.endswith(f" src/demo/schema/demo.yaml '{target}'"), dry.out


def test_every_template_token_is_one_the_scaffold_knows():
    """A template may carry only tokens the scaffold substitutes, so none can survive a run."""
    script = (TEMPLATES.parent / "scripts" / "linkml-scaffold.py").read_text(encoding="utf-8")
    known = set(re.findall(r'"([A-Z_]+)",', script.split("TOKENS = (")[1].split(")")[0]))
    known |= set(re.findall(r'"([A-Z_]+)"', script.split("PLACES = (")[1].split(")")[0]))
    known |= set(re.findall(r'"([A-Z_]+)"', script.split("ROOT_SWITCHES = (")[1].split(")")[0])) | {"LICENSE_FILE"}
    found = set()
    for path in TEMPLATES.rglob("*"):
        if path.is_file():
            found |= set(re.findall(r"<([A-Z][A-Z_]+)>", read(path)))
    assert found <= known, found - known



@pytest.mark.parametrize(
    ("fact", "value", "needle"),
    [
        ("SCHEMA_ID", "https://w3id.org/acme/demo/", "SCHEMA_ID must not end with /"),
        ("PROJ_SLUG", "d", "PROJ_SLUG 'd' must be"),
        ("SCHEMA_ID", "https://acme.github.io/demo/linkml/", "names a code host"),
    ],
)
def test_a_fact_the_template_would_reject_stops_before_anything_is_written(tmp_path, fact, value, needle):
    host = make_host(tmp_path)
    result = scaffold(host, facts={**FACTS, fact: value})
    assert result.rc == 2 and needle in result.out, result.out
    assert not (host / ".linkml").exists()


def test_no_license_file_requires_the_custom_license_id(tmp_path):
    host = make_host(tmp_path, license_file=False)
    result = scaffold(host)
    assert result.rc == 2 and "LICENSE_ID must be LicenseRef-Custom" in result.out, result.out
    assert not (host / ".linkml").exists()


def test_a_backslash_in_a_url_is_written_as_text(tmp_path):
    host = make_host(tmp_path)
    result = scaffold(host, facts={**FACTS, "DOCS_URL": "https://acme.example/docs\\1/"})
    assert result, result.out
    assert "site_url: https://acme.example/docs\\1/\n" in read(host / ".linkml" / "mkdocs.yml")


def test_the_aside_skips_fenced_code_and_leads_a_readme_that_opens_with_a_section(tmp_path):
    host = make_host(tmp_path / "a")
    write(host / "README.md", "# Demo\n\nIntro.\n\n```md\n## not a heading\n```\n\n## Usage\n")
    assert scaffold(host)
    readme = read(host / "README.md")
    assert readme.index("## not a heading") < readme.index("**The data model is a sidecar.**") < readme.index("## Usage")
    host = make_host(tmp_path / "b")
    write(host / "README.md", "## Usage\n\nRun it.\n")
    assert scaffold(host)
    readme = read(host / "README.md")
    assert readme.startswith("> ") or readme.startswith("**"), readme[:80]
    assert readme.index("**The data model is a sidecar.**") < readme.index("## Usage")


def test_an_anchored_gitignore_line_is_not_added_twice(tmp_path):
    host = make_host(tmp_path)
    write(host / ".gitignore", "/.linkml/\n/linkml_schema\n")
    result = scaffold(host, "--gitignored")
    assert result and "already names the sidecar and the doorway" in result.out, result.out
    assert read(host / ".gitignore") == "/.linkml/\n/linkml_schema\n"


def test_the_doorway_recipe_names_the_slug(tmp_path):
    host = make_host(tmp_path)
    assert scaffold(host)
    block = read(host / ".linkml" / "project.justfile")
    assert "mklink /J linkml_schema .linkml\\src\\demo\\schema" in block and "<PROJ_SLUG>" not in block


def test_dry_run_prints_the_same_handoff_lines(tmp_path):
    host = make_host(tmp_path)
    result = scaffold(host, "--dry-run")
    assert result and matches(result.out, r"^handoff: the inert file") and matches(result.out, r"^handoff: CODE_OF_CONDUCT\.md"), result.out


def test_repair_relays_the_doorway_recipe_and_keeps_the_host_s_own_recipes(tmp_path):
    """A recipe the host keeps in project.justfile, such as an older sidecar's lokf-adapt, stays as it is."""
    host = make_host(tmp_path)
    assert scaffold(host)
    env = {"LINKML_TEMPLATE_SKIP_PIN_CHECK": "1"}
    justfile = host / ".linkml" / "project.justfile"
    with_block = read(justfile)
    own = "\n# The host's own.\nlokf-adapt:\n    @echo adapt\n"
    write(justfile, with_block[: with_block.index("# ---- linkml-sidecar")] + own)
    result = bash(SCAFFOLD, "--host", str(host), "--repair", str(justfile), env=env)
    assert result and read(justfile).count(MARKER) == 1 and own in read(justfile), result.out
    again = bash(SCAFFOLD, "--host", str(host), "--repair", "project.justfile", env=env)
    assert again and read(justfile).count(MARKER) == 1 and "already carries the doorway recipe" in again.out, again.out


def test_repair_owns_no_file_in_the_bundle_and_no_lint_config(tmp_path):
    host = make_host(tmp_path)
    add_lokf(host)
    assert scaffold(host)
    before = tree(host / ".lokf")
    for rel in (".lokf/schema/lokf.yaml", ".lokf/justfile", ".linkmllint.yaml"):
        result = bash(SCAFFOLD, "--host", str(host), "--repair", rel, env={"LINKML_TEMPLATE_SKIP_PIN_CHECK": "1"})
        assert result.rc == 2 and "not a file this skill owns" in result.out, (rel, result.out)
    assert tree(host / ".lokf") == before and not (host / ".linkml" / ".linkmllint.yaml").exists()


def test_a_sidecar_with_its_schema_in_the_bundle_is_refused_at_repair(tmp_path):
    """linkml-sidecar 0.5.0 kept a KTL-mode schema in .lokf/schema/; repair and pointers refuse it until it moves back."""
    host = make_host(tmp_path)
    add_lokf(host)
    assert scaffold(host)
    side = host / ".linkml"
    write(side / "config.public.mk", re.sub(r"(?m)^LINKML_SCHEMA_SOURCE_DIR=.*$", 'LINKML_SCHEMA_SOURCE_DIR="../.lokf/schema"', read(side / "config.public.mk")))
    env = {"LINKML_TEMPLATE_SKIP_PIN_CHECK": "1"}
    for args in (("--repair", "README.md"), ("--pointers-only",)):
        result = bash(SCAFFOLD, "--host", str(host), *args, env=env)
        assert result.rc == 2 and "as linkml-sidecar 0.5.0 laid it out" in result.out, (args, result.out)


def test_pointers_only_refuses_a_sidecar_that_records_no_slug(tmp_path):
    host = make_host(tmp_path)
    assert scaffold(host)
    side = host / ".linkml"
    answers = read(side / ".copier-answers.yml")
    write(side / ".copier-answers.yml", re.sub(r"(?m)^project_slug:.*$", "project_slug: ''", answers))
    write(side / "config.public.mk", re.sub(r'(?m)^LINKML_SCHEMA_NAME=.*$', 'LINKML_SCHEMA_NAME=""', read(side / "config.public.mk")))
    (host / "linkml_schema").unlink()
    result = bash(SCAFFOLD, "--host", str(host), "--pointers-only", env={"LINKML_TEMPLATE_SKIP_PIN_CHECK": "1"})
    assert result.rc == 2 and "records no project_slug" in result.out, result.out
    assert not (host / "linkml_schema").is_symlink()


@pytest.mark.skipif(not have("uv"), reason="uv is not installed")
def test_the_scaffold_runs_on_the_oldest_python_it_claims(tmp_path):
    """The driver runs the Python half through uv, on the Python UV_PYTHON names."""
    host = make_host(tmp_path)
    result = scaffold(host, env={"UV_PYTHON": OLDEST_PYTHON})
    assert result and (host / ".linkml" / "generators.yaml").is_file(), result.out


# ---- the slow tests: the real copier, then the gate -------------------------


def slow_host(tmp_path, adopt=None):
    # LINKML_SIDECAR_SLOW=1 asks for these tests, so a missing clone or tool
    # fails them: a skip would let a broken clone step in CI pass green.
    src = template_src()
    if src is None:
        pytest.fail("no template clone: set LINKML_TEMPLATE_SRC or clone the pinned tag into .template-cache/linkml-project-copier")
    for tool in ("uv", "just"):
        if not have(tool):
            pytest.fail(f"{tool} not installed")
    host = make_host(tmp_path)
    facts = dict(FACTS)
    args = ("--adopt", adopt) if adopt else ()
    # The pin check runs here, so the real copier is given the commit and not the tag.
    result = scaffold(host, *args, facts=facts, env={"LINKML_TEMPLATE_SRC": src, "LINKML_TEMPLATE_SKIP_PIN_CHECK": "0"}, fake=False)
    assert result, result.out
    if os.path.exists(os.path.join(src, ".git")):
        assert f"--vcs-ref {pin()[1]}" in result.out, result.out
    return host


def gate(host, recipe):
    return run(["just", "--justfile", host / ".linkml" / "justfile", recipe], cwd=host)


@pytest.mark.slow
def test_the_real_template_passes_the_gate_on_a_plain_host(tmp_path):
    host = slow_host(tmp_path)
    ref, _ = pin()
    assert f"_commit: {ref}" in read(host / ".linkml" / ".copier-answers.yml")
    # The generators' settings are renamed; gen-project reads them through config.public.mk.
    assert (host / ".linkml" / "generators.yaml").is_file() and not (host / ".linkml" / "config.yaml").exists()
    assert "LINKML_GENERATORS_CONFIG_YAML=generators.yaml\n" in read(host / ".linkml" / "config.public.mk")
    for recipe in ("install", "lint", "test", "site", "merged"):
        result = gate(host, recipe)
        assert result, f"just {recipe} failed:\n{result.out[-3000:]}"
    assert (host / ".linkml" / "uv.lock").is_file()
    merged = read(host / ".linkml" / "project" / "linkml" / "demo.yaml")
    assert merged.startswith("name: demo\n") and "\n  Person:\n" in merged and "\nimports:" not in merged, merged[:2000]
    source = read(host / ".linkml" / "src" / "demo" / "schema" / "demo.yaml")
    assert merged.count("attributes:") == source.count("attributes:"), "the slots were copied into the classes"
    # copier refuses a dirty destination, so the sidecar is committed first, as Step 4 says.
    git = Git(host)
    git("add", "-A")
    git("commit", "-q", "-m", "scaffolded")
    update = run(["uvx", "--from", "copier>=9.4.0,<10", "--with", "jinja2-time", "copier", "update", "--trust", "--skip-answered", "--quiet"], cwd=host / ".linkml")
    assert update, update.out[-2000:]
    assert git("status", "--porcelain") == "", "copier update at the same pin changed something"
    assert not (host / ".linkml" / "config.yaml").exists(), "copier update brought config.yaml back"


@pytest.mark.slow
@pytest.mark.parametrize(("schema", "source_dir"), [("schema/demo.yaml", "../schema"), ("demo.yaml", "..")])
def test_the_real_template_passes_the_gate_on_an_adopted_schema(tmp_path, schema, source_dir):
    """The dummy schema, placed in the host before the sidecar exists, adopted where it lies: every recipe reads it through config.public.mk.

    Its folder holds YAML that is no schema, and at the root it is the whole
    repository, so the lint recipe must read the schema file and not the folder.
    """
    rendered = read(TEMPLATES / "linkml" / "schema" / "plain" / "schema.yaml")
    for token, value in {**FACTS, "TEMPLATE_REF": pin()[0]}.items():
        rendered = rendered.replace(f"<{token}>", value)
    write(tmp_path / schema, rendered)
    write((tmp_path / schema).parent / "compose.yaml", "services:\n  web:\n    image: example\n")
    host = slow_host(tmp_path, adopt=schema)
    assert f'LINKML_SCHEMA_SOURCE_DIR="{source_dir}"' in read(host / ".linkml" / "config.public.mk")
    assert "uv run linkml-lint {{source_schema_path}}" in read(host / ".linkml" / "justfile")
    for recipe in ("install", "lint", "test", "site"):
        result = gate(host, recipe)
        assert result, f"just {recipe} failed:\n{result.out[-3000:]}"
    assert (host / ".linkml" / "src" / "demo" / "datamodel" / "demo.py").is_file(), "gen-project read the adopted schema"
    assert read(host / schema) == rendered, "the adopted schema was changed"
    git = Git(host)
    git("add", "-A")
    git("commit", "-q", "-m", "scaffolded")
    update = run(["uvx", "--from", "copier>=9.4.0,<10", "--with", "jinja2-time", "copier", "update", "--trust", "--skip-answered", "--quiet"], cwd=host / ".linkml")
    assert update, update.out[-2000:]
    assert git("status", "--porcelain") == "", "copier update at the same pin changed something"
