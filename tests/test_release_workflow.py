"""The release workflow templates and the merged recipe they run: one file with every import folded in, attached to a release.

The GitHub and the Forgejo template run the same gate over the schema as it
stood at the release's tag, in a sidecar and in a project at the root. The
fast tests hold their shape, and run the step that finds the project. The slow
ones run every step up to the upload on real projects, and check that the
merged file means what the modules mean.
"""

from __future__ import annotations

import hashlib
import os
import re

import pytest
import yaml

from conftest import FORGEJO_RELEASE_WORKFLOW, FORGEJO_WORKFLOW, MERGED_RECIPE, RELEASE_WORKFLOW, WORKFLOW, have, make_host, matches, pin, read, run, scaffold, template_src, write

GITHUB, FORGEJO = (yaml.safe_load(read(path)) for path in (RELEASE_WORKFLOW, FORGEJO_RELEASE_WORKFLOW))
BUILD, ATTACH = GITHUB["jobs"]["build"], GITHUB["jobs"]["attach"]
BOTH = pytest.mark.parametrize("workflow", [GITHUB, FORGEJO], ids=["github", "forgejo"])
# The steps that make the files, by name and in order. The tests that run them leave the install of just out.
STEPS = ["Find the LinkML project", "Install just", "Install the project from its lock", "Generate, test and run the examples", "Merge the schema's imports into one file"]


def runs(job):
    return {step["name"]: step["run"] for step in job["steps"] if "run" in step}


def uses(path):
    """owner/name -> commit, the host part of a Forgejo address dropped."""
    return dict(re.findall(r"uses: (?:https://[^/ ]+/)?([^@ ]+)@(\S+)", read(path)))


# ---- the templates' shape ---------------------------------------------------


def test_every_action_is_pinned_to_a_commit_with_its_version_beside_it():
    for path, address in ((RELEASE_WORKFLOW, ""), (FORGEJO_RELEASE_WORKFLOW, r"https://[^/ ]+/")):
        lines = [line for line in read(path).splitlines() if re.match(r"\s*-?\s*uses:", line)]
        assert lines
        for line in lines:
            assert re.search(rf"uses: {address}[^@ :]+@[0-9a-f]{{40}} # v[0-9]+\.[0-9]+\.[0-9]+$", line), line


def test_an_action_two_templates_use_is_pinned_to_the_same_commit():
    ours = uses(RELEASE_WORKFLOW)
    for other in (FORGEJO_RELEASE_WORKFLOW, WORKFLOW, FORGEJO_WORKFLOW):
        theirs = uses(other)
        shared = ours.keys() & theirs.keys()
        assert shared and {name: ours[name] for name in shared} == {name: theirs[name] for name in shared}, other


@BOTH
def test_a_release_starts_it_only_while_the_variable_is_set_and_a_person_always_can(workflow):
    triggers = workflow[True] if True in workflow else workflow["on"]
    assert triggers["release"] == {"types": ["published"]} and set(triggers) == {"release", "workflow_dispatch"}
    assert triggers["workflow_dispatch"]["inputs"]["tag"]["required"] is True
    first = next(iter(workflow["jobs"].values()))
    assert first["if"] == "github.event_name == 'workflow_dispatch' || vars.LINKML_RELEASE_ENABLED == 'true'"


@BOTH
def test_it_reads_the_tag_from_the_environment_and_checks_that_tag_out(workflow):
    for job in workflow["jobs"].values():
        assert job["env"]["TAG"] == "${{ inputs.tag || github.event.release.tag_name }}"
        for name, script in runs(job).items():
            assert "${{" not in script, name  # a tag's name is text somebody else chose
    checkout = next(step for step in next(iter(workflow["jobs"].values()))["steps"] if "/checkout@" in step.get("uses", ""))
    assert checkout["with"] == {"ref": "refs/tags/${{ env.TAG }}", "persist-credentials": False}


def test_both_templates_run_the_same_steps():
    github, forgejo = runs(BUILD), runs(FORGEJO["jobs"]["attach"])
    assert list(github) == STEPS and list(forgejo) == [*STEPS, "Attach it to the release"]
    assert all(forgejo[name] == github[name] for name in STEPS)


def test_no_installed_package_runs_beside_a_token_that_can_write():
    assert GITHUB["permissions"] == {} and BUILD["permissions"] == {"contents": "read"}
    assert ATTACH["permissions"] == {"contents": "write", "id-token": "write", "attestations": "write"} and ATTACH["needs"] == "build"
    actions = [step["uses"].split("@")[0] for step in ATTACH["steps"] if "uses" in step]
    assert actions == ["step-security/harden-runner", "actions/download-artifact", "actions/attest-build-provenance"]
    assert not any(re.search(r"\b(uvx?|just|pip|npm)\b", script) for script in runs(ATTACH).values())
    # Forgejo has the one job, where only the step that uploads is given the token.
    given = [step["name"] for step in FORGEJO["jobs"]["attach"]["steps"] if "github.token" in str(step)]
    assert given == ["Attach it to the release"]


def test_the_forgejo_template_leaves_out_what_only_github_has():
    assert "permissions" not in FORGEJO and FORGEJO["jobs"]["attach"]["runs-on"] == "codeberg-small"
    assert not any(re.search("harden-runner|(up|down)load-artifact|attest", name) for name in uses(FORGEJO_RELEASE_WORKFLOW))
    assert "gh release" not in runs(FORGEJO["jobs"]["attach"])["Attach it to the release"]


# ---- the steps, run ---------------------------------------------------------


def step(name, repo, temp, **env):
    """One step of the job that makes the files, as a runner runs it: in the repository, with the files a runner names. PROJECT comes from what the first step wrote."""
    files = {"GITHUB_ENV": temp / "env", "RUNNER_TEMP": temp, "TAG": "v1.0.0"}
    for line in read(files["GITHUB_ENV"]).splitlines() if files["GITHUB_ENV"].is_file() else []:
        env.update([line.split("=", 1)])
    return run(["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", runs(BUILD)[name]], cwd=repo, env={**files, **env}, unset=("VIRTUAL_ENV",))


@pytest.mark.parametrize(("code", "project"), [(True, ".linkml"), (False, ".")], ids=["sidecar", "root"])
def test_it_finds_the_project_in_either_layout(tmp_path, code, project):
    host = make_host(tmp_path / "host", code=code)
    assert scaffold(host)
    found = step(STEPS[0], host, tmp_path)
    assert found and read(tmp_path / "env") == f"PROJECT={project}\n", found.out


def test_a_tag_without_a_project_stops_it_with_a_line_that_says_so(tmp_path):
    host = make_host(tmp_path / "host")
    write(host / "justfile", "test:\n    @echo the application's own\n")
    found = step(STEPS[0], host, tmp_path)
    assert found.rc == 1 and matches(found.out, r"^::error::v1\.0\.0 holds no LinkML project: ") and not (tmp_path / "env").exists(), found.out


@pytest.mark.skipif(not have("just"), reason="just not installed locally")
def test_a_tag_with_an_earlier_recipe_stops_it_with_the_option_that_repairs_it(tmp_path):
    host = make_host(tmp_path / "host")
    assert scaffold(host)
    recipes = host / ".linkml" / "project.justfile"
    write(recipes, read(recipes).replace(read(MERGED_RECIPE), "merged:\n    @echo an earlier recipe, which names its file itself\n"))
    merged = step(STEPS[-1], host, tmp_path, PROJECT=".linkml")
    assert merged.rc == 1 and "does not contain recipe" in merged.out and "--repair project.justfile" in merged.out, merged.out
    assert not (tmp_path / "release").exists()


@pytest.mark.parametrize(("failures", "code", "tries"), [(0, 0, 1), (2, 0, 3), (3, 1, 3)])
def test_the_files_are_checked_and_an_upload_that_fails_is_tried_again(tmp_path, failures, code, tries):
    """The second job's own steps, with a gh that notes what it was given and fails as often as it is told to."""
    release, tools = tmp_path / "release", tmp_path / "tools"
    schema, bundle = write(release / "demo.linkml.yaml", "name: demo\n"), write(tmp_path / "bundle", "{}\n")
    write(release / "demo.linkml.yaml.sha256", f"{hashlib.sha256(schema.read_bytes()).hexdigest()}  demo.linkml.yaml\n")
    write(tools / "gh", f'#!/usr/bin/env bash\necho "$*" >> "{tmp_path}/calls"\n[ "$(wc -l < "{tmp_path}/calls")" -gt {failures} ]\n').chmod(0o755)
    write(tools / "sleep", "#!/usr/bin/env bash\n").chmod(0o755)
    env = {"PATH": f"{tools}{os.pathsep}{os.environ['PATH']}", "TAG": "v1.0.0", "BUNDLE": bundle}
    done = [run(["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", script], cwd=release, env=env) for script in runs(ATTACH).values()]
    assert [result.rc for result in done] == [0, 0, code], done
    upload = "release upload v1.0.0 ./demo.linkml.yaml ./demo.linkml.yaml.intoto.jsonl ./demo.linkml.yaml.sha256 --clobber\n"
    assert read(tmp_path / "calls") == upload * tries
    write(schema, "name: changed\n")
    assert not run(["bash", "-e", "-c", runs(ATTACH)["Check it against its checksum"]], cwd=release)


# ---- the slow tests ---------------------------------------------------------


def real_project(root, code=True):
    src = template_src()
    if src is None:
        pytest.fail("no template clone: set LINKML_TEMPLATE_SRC or clone the pinned tag into .template-cache/linkml-project-copier")
    for tool in ("uv", "just"):
        if not have(tool):
            pytest.fail(f"{tool} not installed")
    host = make_host(root, code=code)
    result = scaffold(host, env={"LINKML_TEMPLATE_SRC": src}, fake=False)
    assert result, result.out
    project = host / ".linkml" if code else host
    locked = run(["uv", "lock", "--directory", project], unset=("VIRTUAL_ENV",))
    assert locked, locked.out
    return host, project


@pytest.mark.slow
@pytest.mark.parametrize("code", [True, False], ids=["sidecar", "root"])
def test_the_steps_make_the_file_and_its_checksum(tmp_path, code):
    host, project = real_project(tmp_path / "host", code)
    for name in STEPS:
        if name != "Install just":
            done = step(name, host, tmp_path)
            assert done, f"{name}:\n{done.out[-3000:]}"
    release = tmp_path / "release"
    assert sorted(path.name for path in release.iterdir()) == ["demo.linkml.yaml", "demo.linkml.yaml.sha256"]
    assert run(["sha256sum", "-c", "demo.linkml.yaml.sha256"], cwd=release)
    merged = read(release / "demo.linkml.yaml")
    assert merged.startswith("name: demo\n") and "\n  Person:\n" in merged and "\nimports:" not in merged and str(tmp_path) not in merged, merged[:2000]
    # With no file named, the recipe writes the same bytes where the other generators write.
    default = run(["just", "--justfile", project / "justfile", "merged"], unset=("VIRTUAL_ENV",))
    assert default and read(project / "project" / "linkml" / "demo.yaml") == merged, default.out


MODULE = """\
id: https://example.org/core
name: core
prefixes:
  linkml: https://w3id.org/linkml/
  core: https://example.org/core/
default_prefix: core
default_curi_maps:
  - semweb_context
emit_prefixes:
  - core
imports:
  - linkml:types
settings:
  digits: "[0-9]+"
classes:
  Part:
    slots:
      - serial number
    attributes:
      colour:
        range: Colour
  Named:
    class_uri: linkml:Named
slots:
  serial number:
    structured_pattern:
      syntax: "^SN-{digits}$"
      interpolated: true
enums:
  Colour:
    permissible_values:
      red:
"""
SCHEMA = """\
id: https://example.org/shop
name: shop
prefixes:
  linkml: https://w3id.org/linkml/
  shop: https://example.org/shop/
default_prefix: shop
imports:
  - linkml:types
  - core
classes:
  Order:
    tree_root: true
    attributes:
      parts:
        range: Part
        multivalued: true
        inlined_as_list: true
"""
# What two generators say about the source and about the merged file.
COMPARE = """\
import json
import sys

from linkml.generators.jsonschemagen import JsonSchemaGenerator
from linkml.generators.shaclgen import ShaclGenerator
from rdflib import Graph
from rdflib.compare import to_isomorphic

schemas = [JsonSchemaGenerator(path).serialize() for path in sys.argv[1:]]
shapes = [to_isomorphic(Graph().parse(data=ShaclGenerator(path).serialize(), format="turtle")) for path in sys.argv[1:]]
pattern = json.loads(schemas[1])["$defs"]["Part"]["properties"]["serial_number"]["pattern"]
print(json.dumps({"schema": schemas[0] == schemas[1], "shapes": shapes[0] == shapes[1], "pattern": "SN-[0-9]+" in pattern}))
"""


@pytest.mark.slow
def test_the_merged_file_means_what_the_modules_mean(tmp_path):
    """gen-linkml --mergeimports alone gives an imported element the importing schema's IRI, and drops its module's settings and CURIE maps."""
    _, project = real_project(tmp_path / "host")
    write(tmp_path / "core.yaml", MODULE)
    source, target = write(tmp_path / "shop.yaml", SCHEMA), tmp_path / "out dir" / "shop.linkml.yaml"

    def merge():
        return run(["just", "--justfile", project / "justfile", f"source_schema_path={source}", "merged", target], unset=("VIRTUAL_ENV",))

    done = merge()
    assert done, done.out
    merged = yaml.safe_load(read(target))
    part = merged["classes"]["Part"]
    assert "imports" not in merged and part["class_uri"] == "core:Part" and part["attributes"]["colour"]["slot_uri"] == "core:colour"
    assert merged["slots"]["serial number"]["slot_uri"] == "core:serial_number" and merged["enums"]["Colour"]["enum_uri"] == "core:Colour"
    assert merged["classes"]["Named"]["class_uri"] == "linkml:Named" and "class_uri" not in merged["classes"]["Order"]
    assert merged["default_curi_maps"] == ["semweb_context"] and merged["emit_prefixes"] == ["core"]
    compared = run(["uv", "run", "--directory", project, "python", "-W", "ignore", "-c", COMPARE, source, target], unset=("VIRTUAL_ENV",))
    assert compared and yaml.safe_load(compared.out.splitlines()[-1]) == {"schema": True, "shapes": True, "pattern": True}, compared.out

    # Two values for one setting have no place in one file, so it stops and says which.
    target.unlink()
    write(source, SCHEMA + 'settings:\n  digits: "[0-9]{3}"\n')
    done = merge()
    assert not done and "the module core gives the setting 'digits' another value" in done.out and not target.exists(), done.out
