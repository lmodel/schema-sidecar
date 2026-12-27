#!/usr/bin/env python3
"""A stand-in for copier, for the fast tests.

It takes the exact command the scaffold runs (`copy --trust --defaults
[--vcs-ref REF] --data-file FILE --quiet SRC DST`), reads the answers, and
renders the few template files the scaffold and the tests touch, in the
shape linkml-project-copier v0.5.0 gives them. It skips a destination file
that already exists when the template's `_skip_if_exists` would, so the
pre-seeded files are left alone as the real copier leaves them. Nothing here
needs the network.

A destination file that exists and that `_skip_if_exists` does not cover
fails the run, as the real copier does under --defaults with no terminal
("Interactive session required"), so a pre-seeded file the template would
not leave alone is caught here and not first on a real host. Under --quiet
the real copier prints nothing, and neither does this. It does not apply the
template's answer validators or write the files the scaffold never reads.

It also takes `update --trust --defaults --vcs-ref REF [--data-file FILE]
--quiet`, run in the project's folder. It records the new version and does
what the real copier was seen to do to a sidecar from v0.4.2 to v0.5.0: it
adds a recipe to the justfile, and it removes LICENSE once the answers name
an existing license file, since the newer template writes none then.

FAKE_COPIER_FAIL=1 makes it exit 1 after writing nothing, and
FAKE_COPIER_GIT=1 makes it leave a `.git` directory behind, as `just setup`
would, so the scaffold's refusals can be tested. FAKE_COPIER_HANG=<file>
makes it start a child process, write both process ids to the file and then
wait, as a copier does whose network never answers. On an update,
FAKE_COPIER_CONFLICT=1 leaves a conflict in pyproject.toml, and
FAKE_COPIER_TEMPLATE_LINT=1 puts the template's own lint line back.
FAKE_COPIER_PROBE=<file> makes an update first move the recorded tag in the
template's source, as a source does that answers a second question with
another commit. It then writes to the file what git answers in the
environment the update was given.
"""

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

JUSTFILE = """# A stand-in for the template's justfile: the variables the recipes and the
# appended doorway and merged recipes read, and the three recipes the gate names.
set dotenv-load := true
set dotenv-filename := x'${LINKML_ENVIRONMENT_FILENAME:-config.public.mk}'

schema_name := env_var_or_default("LINKML_SCHEMA_NAME", "_no_schema_given_")
source_schema_dir := env_var_or_default("LINKML_SCHEMA_SOURCE_DIR", "")
source_schema_path := source_schema_dir / schema_name + ".yaml"
dest := "project"

_default:
    @just --list

install:
    @echo "fake install"

# The template's own lint line, echoed: the scaffold changes it for an adopted schema.
lint:
    @echo uv run linkml-lint {{source_schema_dir}}

test:
    @echo "fake test {{schema_name}}"

import "project.justfile"
"""

PROJECT_JUSTFILE = """## Add your own just recipes here. This is imported by the main justfile.

# Overriding recipes from the root justfile by adding a recipe with the same
# name in this file is not possible until a known issue in just is fixed,
# https://github.com/casey/just/issues/2540
"""

CONFIG_PUBLIC_MK = """# config.public.mk

# This file is public in git. No sensitive info allowed.

###### schema definition variables, used by justfile

# Note:
# - just works fine with quoted variables of dot-env files like this one
LINKML_SCHEMA_NAME="{slug}"
LINKML_SCHEMA_AUTHOR="{author}"
LINKML_SCHEMA_DESCRIPTION="{description}"
LINKML_SCHEMA_SOURCE_DIR="src/{slug}/schema"

###### linkml generator variables, used by justfile

## gen-project configuration file
LINKML_GENERATORS_CONFIG_YAML=config.yaml

## pass args if gendoc ignores config.yaml (i.e. --no-mergeimports)
LINKML_GENERATORS_DOC_ARGS=

## pass args to workaround genowl rdfs config bug (linkml#1453)
LINKML_GENERATORS_OWL_ARGS=

## pass args to pydantic generator which isn't supported by gen-project
LINKML_GENERATORS_PYDANTIC_ARGS=
"""

MKDOCS = """---
site_name: "{name}"
theme:
  name: material
nav:
  - Home: index.md
  - About: about.md
site_url: https://{org}.github.io/{name}
repo_url: https://github.com/{org}/{name}
"""

SKIP_IF_EXISTS = ("LICENSE", "README.md", "docs/index.md", "docs/about.md", "examples/README.md", "tests/test_data.py")
SKIP_PREFIXES = ("project/", "src/{slug}/datamodel/", "src/{slug}/schema/", "tests/data/")


def parse_answers(path):
    answers = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#") or ":" not in line:
            continue
        key, _, value = line.partition(":")
        value = value.strip()
        if value in ("true", "false"):
            answers[key.strip()] = value == "true"
        else:
            answers[key.strip()] = json.loads(value) if value.startswith('"') else value
    return answers


def recorded(ref):
    """What copier records for a ref: given a commit id, the tag that names the commit."""
    if ref and re.fullmatch(r"[0-9a-f]{40}", ref):
        return os.environ.get("LINKML_TEMPLATE_REF", ref)
    return ref


def address(src):
    """The address copier gives git for a template source: gh: is GitHub, git+ is dropped, and a path on disk is made absolute from the folder copier runs in."""
    if src.startswith("gh:"):
        return "https://github.com/" + src[3:].lstrip("/") + ("" if src.endswith(".git") else ".git")
    if src.startswith("git+"):
        return src[4:]
    path = Path(src).expanduser()
    return path.absolute().as_posix() if path.exists() else src


def probe(report):
    """Move the recorded tag in the template's source to its newest commit, then write down what git answers for that tag, and for another address."""
    answers = parse_answers(".copier-answers.yml")
    where, tag = address(answers["_src_path"]), answers["_commit"]
    source = where[len("file://") :] if where.startswith("file://") else where

    def git(*args):
        done = subprocess.run(["git", *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=60)
        return {"rc": done.returncode, "out": done.stdout.strip(), "err": done.stderr.strip()}

    seen = {
        "moved": git("-C", source, "update-ref", f"refs/tags/{tag}", "HEAD")["rc"] == 0,
        "source_now": git("-C", source, "rev-parse", f"refs/tags/{tag}")["out"],
        "given": git("ls-remote", "--tags", "--", where, f"refs/tags/{tag}"),
        "elsewhere": git("ls-remote", "--", "https://example.invalid/elsewhere.git"),
        "env": {name: os.environ.get(name) for name in ("GIT_ALLOW_PROTOCOL", "COPIER_CACHE_DIR")},
    }
    Path(report).write_text(json.dumps(seen), encoding="utf-8")


def update(args):
    ref = recorded(args[args.index("--vcs-ref") + 1])
    answers = Path(".copier-answers.yml")
    if not answers.is_file():
        print("fake copier: no .copier-answers.yml in this folder", file=sys.stderr)
        return 1
    if os.environ.get("FAKE_COPIER_PROBE"):
        probe(os.environ["FAKE_COPIER_PROBE"])
    lines = [f"_commit: {ref}" if line.startswith("_commit:") else line for line in answers.read_text(encoding="utf-8").splitlines()]
    answers.write_text("\n".join(lines) + "\n", encoding="utf-8")
    data = parse_answers(args[args.index("--data-file") + 1]) if "--data-file" in args else {}
    if data.get("existing_license_file") and Path("LICENSE").is_file():
        Path("LICENSE").unlink()
    justfile = Path("justfile")
    text = justfile.read_text(encoding="utf-8")
    if os.environ.get("FAKE_COPIER_TEMPLATE_LINT") == "1":
        text = text.replace("{{source_schema_path}}\n", "{{source_schema_dir}}\n", 1)
    justfile.write_text(text + "\n# A recipe the newer template added.\nnewer:\n    @echo newer\n", encoding="utf-8")
    if os.environ.get("FAKE_COPIER_CONFLICT") == "1":
        with open("pyproject.toml", "a", encoding="utf-8") as handle:
            handle.write("<<<<<<< before updating\nmine = true\n=======\ntheirs = true\n>>>>>>> after updating\n")
    return 0


def main(argv):
    if os.environ.get("FAKE_COPIER_FAIL") == "1":
        print("fake copier: failing as asked", file=sys.stderr)
        return 1
    if argv and argv[0] == "update":
        return update(argv[1:])
    if os.environ.get("FAKE_COPIER_HANG"):
        child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(600)"])
        Path(os.environ["FAKE_COPIER_HANG"]).write_text(f"{os.getpid()} {child.pid}\n", encoding="utf-8")
        time.sleep(600)
    if not argv or argv[0] != "copy":
        print(f"fake copier: unexpected command {argv!r}", file=sys.stderr)
        return 2
    args = argv[1:]
    # A template folder with no git, as the package carries, comes with no
    # --vcs-ref, and copier then records the folder and no commit. Given a
    # commit id, copier records the tag that names the commit.
    ref = recorded(args[args.index("--vcs-ref") + 1]) if "--vcs-ref" in args else None
    answers_file = args[args.index("--data-file") + 1]
    positional = [a for i, a in enumerate(args) if not a.startswith("--") and args[i - 1] not in ("--vcs-ref", "--data-file")]
    src, dst = positional[-2], Path(positional[-1])
    answers = parse_answers(answers_file)
    slug = answers["project_slug"]
    name = answers["project_name"]
    org = answers["github_org"]
    author = f"{answers['full_name']} <{answers['email']}>"
    files = {
        ".copier-answers.yml": "# Changes here will be overwritten by Copier\n"
        + "".join(f"{k}: {json.dumps(v) if isinstance(v, bool) else v}\n" for k, v in sorted({**({"_commit": ref} if ref else {}), "_src_path": src, **answers}.items())),
        "justfile": JUSTFILE,
        "project.justfile": PROJECT_JUSTFILE,
        "config.public.mk": CONFIG_PUBLIC_MK.format(slug=slug, author=author, description=answers["project_description"]),
        "config.yaml": "excludes:\n  - markdown\n",
        "mkdocs.yml": MKDOCS.format(name=name, org=org),
        "pyproject.toml": f'[project]\nname = "{slug}"\nversion = "0.0.0"\n',
        ".gitignore": "project/\n!project/README.md\ntmp/\n.venv\n/site\n",
        ".editorconfig": "root = true\n",
        ".yamllint.yaml": "extends: default\n",
        ".pre-commit-config.yaml": "repos: []\n",
        ".github/dependabot.yml": "version: 2\nupdates: []\n",
        ".github/workflows/main.yaml": "name: Build and test\non: [push]\njobs: {}\n",
        ".github/workflows/deploy-docs.yaml": "name: Deploy docs\non: [push]\njobs: {}\n",
        "CODE_OF_CONDUCT.md": "# Code of conduct\n",
        "CONTRIBUTING.md": "# Contributing\n",
        "README.md": f"# {name}\n\nThe template's README.\n",
        "docs/index.md": "# The template's index\n",
        "docs/about.md": "# The template's about\n",
        "docs/elements/.gitkeep": "",
        "examples/README.md": "# Examples\n",
        "project/README.md": "# Generated\n",
        f"src/{slug}/__init__.py": "",
        f"src/{slug}/_version.py": '__version__ = "0.0.0"\n',
        f"src/{slug}/datamodel/__init__.py": f"from .{slug} import *  # noqa: F403\n",
        f"src/{slug}/schema/README.md": "# Schema Directory\n",
        "src/README.md": "# The model\n",
        "tests/__init__.py": "",
        "tests/data/README.md": "# Example data\n",
        "tests/data/valid/.gitkeep": "",
        "tests/data/invalid/.gitkeep": "",
    }
    # As the template's file names say: LICENSE only without an existing
    # license file, and each optional workflow only when its answer is yes.
    if not answers.get("existing_license_file"):
        files["LICENSE"] = f"The template's {answers['license']} license.\n"
    if answers.get("gh_action_pypi"):
        files[".github/workflows/pypi-publish.yaml"] = "name: Publish to PyPI\non: [release]\njobs: {}\n"
    if answers.get("gh_action_docs_preview"):
        files[".github/workflows/test_pages_build.yaml"] = "name: Preview docs\non: [pull_request]\njobs: {}\n"
    skip_prefixes = tuple(p.format(slug=slug) for p in SKIP_PREFIXES)
    for rel, text in files.items():
        target = dst / rel
        if target.exists() and (rel in SKIP_IF_EXISTS or rel.startswith(skip_prefixes)):
            continue
        if target.exists():
            print(f"fake copier: {rel} exists and _skip_if_exists does not cover it; the real copier would ask to overwrite it", file=sys.stderr)
            return 1
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    if os.environ.get("FAKE_COPIER_GIT") == "1":
        (dst / ".git").mkdir(exist_ok=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
