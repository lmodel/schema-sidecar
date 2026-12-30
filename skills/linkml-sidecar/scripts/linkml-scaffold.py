#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""The Python half of linkml-scaffold.sh: lay down a LinkML schema project.

An empty folder gets the project at its root, with the schema in
src/<slug>/schema/ (the root layout); any other gets a `.linkml/` sidecar
beside its code. `--layout` chooses either way. Empty means nothing but
git's files, a README, a license and an agent's folders (EMPTY_OK).

The driver sets the template pin and picks an interpreter; this file does
the work, in this order:

1. refuse when a LinkML schema project already exists (a sidecar in
   `.linkml/`, or linkml-project-copier's answers or a `config.public.mk`
   at the root or one directory down), unless asked to repair one file or
   to re-add the root pointers. A `.linkml/` that holds only configuration
   files is installed around, never emptied. A schema the host already
   holds outside any project is refused too, until `--adopt` names it or
   `--dummy` asks for the example schema beside it;
2. check the facts the environment carries against the template's own
   rules;
3. verify that the pinned tag still names the pinned commit, so `--trust`
   is given to a template that was read, not to whatever the tag points
   at today. A copy of the template carried inside this skill, as the
   schema-sidecar package installs it, is checked instead against the
   record beside it: the pinned tag and commit, and the git tree of its
   files, so it needs no network;
4. pre-seed every file the skill owns into a staging directory beside
   `.linkml/`, with the placeholders substituted by `str.replace` (never
   sed: a value holding sed's delimiter would change the command rather
   than the text);
5. run copier for everything else, into the same staging directory; the
   template's `_skip_if_exists` keeps it off the pre-seeded files, and
   `copier update` keeps it that way;
6. move the staged files into `.linkml/`: a name both hold is a clash and
   nothing moves. A failure before this point removes the staging
   directory and nothing else, so `.linkml/` is never deleted here;
7. neutralise what the template assumes of a repository root (the
   catalogue is references/template-assumptions.md), and rename the
   generators' settings from config.yaml to generators.yaml. Add the root
   pointers, and print the hand-off.

At the root the template's own README, docs, license and workflows stand,
since the project is the repository: the skill pre-seeds only the dummy
schema, its test and its data, keeps a README or license the folder already
holds, and adds the template's ignore lines to a .gitignore already there.
Any other name both hold stops the run before anything moves.

With `--adopt <schema>`, no dummy is written. `config.public.mk` points
`LINKML_SCHEMA_SOURCE_DIR` at the folder that already holds the host's
schema, which is never moved, linked or edited, and the folder the
template expects gets a README that says where the schema is.

A KTL knowledge bundle in .lokf/ belongs to KTL, which maintains it. Nothing
here writes there, and a schema inside it is never adopted.

On a finished project, `--check` says how it differs from what this skill
lays down now and writes nothing, and `--update` has copier move it to the
pinned template. Copier renders two versions for that, the one the project
records and the pinned one. So the template is fetched once, into a copy of
this run's own. Both tags are seen there to name the commits listed here and
in the driver, and copier reads that copy, with its git kept off the network.

The host is somebody's repository, and its names, links and files are data.
A value read from it cannot start a line, and nothing is written through a
link that leads out of it. Copier is given the pinned commit, so a folder or
a tag of the host's choosing cannot stand in for the template.

Every line it prints starts with `scaffold:`, `handoff:` or `next:`, so a
skill can read it back. `--dry-run` prints the same lines and writes
nothing. Python 3.11 or later, standard library only.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import posixpath
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import urllib.parse
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
TEMPLATES = SKILL_DIR / "templates"
SIDECAR = ".linkml"
DOORWAY = "linkml_schema"
MARKER = "# ---- linkml-sidecar: the linkml_schema doorway"
MERGED_MARKER = "# ---- linkml-sidecar: the merged schema"
STAGING_PREFIX = ".linkml-staging-"
# The template as copier reads it from GitHub, and as every answers file
# names it, however the copy was made.
TEMPLATE_SOURCE = "gh:linkml/linkml-project-copier"
# The template at the pin, carried inside this skill by the schema-sidecar
# package, and the record of where it came from: the tag, the commit and the
# git tree of its files. scripts/carry-template.py in the skills repository
# writes both when the package is built; a clone of the repository holds
# neither, and fetches the template instead.
CARRIED = SKILL_DIR / "assets" / "linkml-project-copier"
CARRIED_RECORD = SKILL_DIR / "assets" / "linkml-project-copier.json"
# What tells a LinkML schema project apart from any other folder, by its
# files and never by its name: linkml-project-copier's answers naming that
# template, or the config.public.mk that it and the older
# linkml-project-cookiecutter render. The second is a signal upstream may
# retire; the first stays as long as copier does.
PROJECT_TEMPLATE = "linkml-project-copier"
PROJECT_CONFIG = "config.public.mk"
# What a schema project holds besides those two, so that a .linkml/ made by
# hand, or left by an older scaffold's failed run, is told from one that
# holds only configuration files.
PROJECT_SHAPE = ("pyproject.toml", "justfile", "Makefile", "src")
# How a LinkML schema file is recognised by its content (one of the signs,
# and a top-level key only a schema has), and the folders that by convention
# hold copies, fixtures or rendered output rather than the host's own model.
# The preflight applies the same rule and the same list.
SCHEMA_SIGNS = ("linkml:types", "https://w3id.org/linkml/")
SCHEMA_KEYS = re.compile(r"^(classes|slots|enums|types|subsets|imports):", re.M)
PRUNED = (".git", ".github", ".venv", "node_modules", "tmp", "site", "project", "docs", "tests", "test", "fixtures", "templates", "vendor", ".lokf", SIDECAR)
TOKENS = (
    "PROJ_NAME",
    "PROJ_SLUG",
    "PROJ_DESC",
    "GITHUB_ORG",
    "REPO_URL",
    "FULL_NAME",
    "EMAIL",
    "LICENSE_ID",
    "SCHEMA_ID",
    "SCHEMA_DIR",
    "DOCS_URL",
    "COPYRIGHT_YEAR",
    "TODAY",
    "TEMPLATE_REF",
)
# The two tokens the scaffold works out itself and never reads from the
# environment: SCHEMA_DIR set there would turn any run into an adoption, and
# the template's ref is the driver's pin.
WORKED_OUT = ("SCHEMA_DIR", "TEMPLATE_REF")
# The facts that are addresses. Each is written into files git keeps.
URL_FACTS = ("REPO_URL", "DOCS_URL", "SCHEMA_ID")
LICENSES = ("Apache-2.0", "MIT", "BSD-3-Clause", "MPL-2.0", "LGPL-3.0-only", "GPL-3.0-only", "LicenseRef-Custom")
LICENSE_FILES = ("LICENSE", "LICENSE.md", "LICENSE.txt", "LICENCE", "LICENCE.md", "LICENCE.txt", "COPYING")
# What a folder may hold and still count as empty, which picks the root
# layout: git's files, a README, a license, and the folders and files an
# agent keeps its skills and instructions in. A .github/ counts only without
# workflows or Dependabot, which the template writes. The preflight applies
# the same list.
EMPTY_OK = frozenset(
    (".git", ".gitignore", ".gitattributes", "README", "README.md", "README.rst", "README.txt", "README.adoc")
    + LICENSE_FILES
    + (".claude", ".agents", ".cursor", ".codex", ".gemini", ".vscode", ".idea", ".DS_Store", "CLAUDE.md", "AGENTS.md", "GEMINI.md")
)
# The template's own `_skip_if_exists`: a file the folder already holds under
# one of these names is kept at the root, as copier itself would keep it.
TEMPLATE_KEEPS = ("LICENSE", "README.md", "docs/index.md", "docs/about.md", "examples/README.md", "tests/test_data.py")
TEMPLATE_KEEPS_UNDER = ("project/", "src/{slug}/datamodel/", "src/{slug}/schema/", "tests/data/")
# Two answers a root project gives and a sidecar never does: the template's
# PyPI and docs-preview workflows, off unless asked for.
ROOT_SWITCHES = ("GH_ACTION_PYPI", "GH_ACTION_DOCS_PREVIEW")
# The facts only templates/answers.yml names: the scaffold works them out
# rather than reading them from a person.
ANSWER_FACTS = ("LICENSE_FILE",) + ROOT_SWITCHES
NAME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9 _\-]*[A-Za-z0-9]$")
SLUG_RE = re.compile(r"^[a-z][a-z0-9_]+$")
# The template's own rule for a slug, which takes a hyphen too. A project that is already laid is held to this one.
TEMPLATE_SLUG_RE = re.compile(r"^[a-z][a-z0-9_-]+$")
CODE_HOSTS = ("github.com", "githubusercontent.com", "gitlab.com", "bitbucket.org", "codeberg.org", "sourceforge.net", "github.io", "gitlab.io", "bitbucket.io", "codeberg.page")
# The generators' settings. The template renders them as config.yaml at the
# project's root and names that file in config.public.mk, which every recipe
# reads; nothing else names it. The sidecar keeps them as generators.yaml, so
# from the host's root they sit at .linkml/generators.yaml, in the folder
# upstream LinkML may name for its configuration files. A new sidecar is
# renamed without asking, and `--repair generators.yaml` moves an existing
# project's file when a person agrees. copier update leaves the moved file
# alone: a test from v0.4.0 to v0.4.2, where upstream changed config.yaml,
# kept the old settings. So the template's later changes no longer arrive.
TEMPLATE_GENERATORS = "config.yaml"
GENERATORS = "generators.yaml"
GENERATORS_VAR = "LINKML_GENERATORS_CONFIG_YAML"
# place_schema works these out from SCHEMA_DIR and never reads them from the
# environment. SCHEMA_FOLDER is the schema's folder from the host root,
# SCHEMA_FOLDER_WIN the same path for mklink, SCHEMA_SRC the folder from
# .linkml/, as LINKML_SCHEMA_SOURCE_DIR names it, and SCHEMA_FILE the schema
# file from the host root.
PLACES = ("SCHEMA_FOLDER", "SCHEMA_FOLDER_WIN", "SCHEMA_SRC", "SCHEMA_FILE")
# The template's lint recipe names the schema's folder, and linkml-lint then
# reads every YAML file below it. That suits the folder the template makes.
# An adopted schema's folder is the host's: it may hold data or a vendored
# schema, and at the root it is the whole repository. So an adopted schema's
# recipe names the file, and linkml-lint reads it and the modules it imports.
# It is the one line of the template's justfile this skill changes.
LINT_FOLDER = "uv run linkml-lint {{source_schema_dir}}"
LINT_FILE = "uv run linkml-lint {{source_schema_path}}"
# The files the skill owns, as (template path, destination inside .linkml/).
# Each is in the template's `_skip_if_exists`, or outside the template. The
# dummy schema, its test and its data come from templates/linkml/schema/plain/.
OWNED = (
    ("linkml/README.md", "README.md"),
    ("linkml/docs/index.md", "docs/index.md"),
    ("linkml/docs/about.md", "docs/about.md"),
    ("scripts/linkml-preflight.sh", "scripts/linkml-preflight.sh"),
)
# The preflight's place inside .linkml/, in a sidecar and in a root project.
PREFLIGHT = "scripts/linkml-preflight.sh"
# Every copy of the preflight this skill wrote before the current one, as the
# sha256 of its text with LF line endings. --repair replaces a copy named
# here. Any other copy that differs is somebody's edit, or a later release's,
# and stays. A change to the preflight adds the hash of the copy it replaces:
# tests/test_history.py reads them from git history and names a missing one.
EARLIER_PREFLIGHTS = frozenset(
    (
        "8a97a0132b4e12b7465928e0c635b7d63b55f720b8d8d17867a8fc71c508ba09",
        "495b7dfb1e23e1ebc57369849eaf1d2598b8268d4b6991b47a93342a910abf90",
        "79209116a67932a9749bc6a965ce633c777c24522c96721acf60dd717af32c68",
        "66621d0c82eb3a6d87bdcbb6a037b7254aed4c8ce144e9809d71c1677d784ab0",
        "8f79dd8f62e3333ea3f8e28e2d77c20bf9f68d2b258dcd17db8e719748acc025",
        "a1767d8665fd604e985e6b39c9c604c426b633e57c6e33a404458a1def77d50f",
        "0845ff32050d7661b01f7cf99570d0e231a269c6661cc16d09bfb620ca797139",
        "5bede47ee76e55206306d01da798b8a077916a6d8f3eb3501402c9d43ade3661",
        "dd5688c32514ff383f2137fa21082f1b8ec92e5ba2f8991eb06225e9e8da7d2f",
        "2d8c878fb6bb629a449f1ae039657334514f3f9d939e6cf394bf71ee8c1b09cd",
        "17edfa125acb6af698b46b4109efa7390f8cf49114ce1b37c6001b6a0e651824",
        "116af76aa4328df388c72698764c0799800b6aefa78f036643a7394482685c43",
        "5fe1fde7671387176ea7f7d1f005910f7167d7620faf162d701fe4f60bb68ceb",
        "66f45700ca24de6b8682e6ec94626a72609daa757d879ac77a1268fd760e6a53",
    )
)
# The file copier merges, where the doorway and merged recipes are added.
RECIPES = "project.justfile"
MERGED_RECIPE = "project.justfile.merged"
# Every merged recipe this skill wrote before the current one, as its template
# stood then. --repair project.justfile replaces one that still reads so, and
# leaves an edited one alone. tests/test_history.py reads them from git
# history too, and names a missing one.
EARLIER_MERGED = (
    """\
# ---- linkml-sidecar: the merged schema (kept across `just update`) ----
# One YAML file with every import folded in and the schema's own shape kept:
# the file a release attaches and an importer vendors, a KTL bundle among
# them (linkml-author's references/publishing.md). gen-linkml writes JSON
# unless told otherwise, and copies each class's slots into it as attributes
# unless --no-materialize-attributes is given.

# Write project/linkml/<PROJ_SLUG>.yaml, the schema with its imports merged in
[group('model development')]
merged:
    mkdir -p {{dest}}/linkml
    uv run gen-linkml --mergeimports --no-materialize-attributes --format yaml -o {{dest}}/linkml/{{schema_name}}.yaml {{source_schema_path}}
""",
)
# The template's released tags a project may record, and the commit each one
# named when this list was written. --update has copier render the recorded
# version once more, to tell the project's own changes from the template's,
# so that tag is checked against this list first. A new pin moves the old one
# here, and tests/test_history.py says when it has not.
KNOWN_TAGS = {
    "v0.4.0": "64d2cc373dcb56f5dd99b1e17a35bf9146d15d53",
    "v0.4.1": "5570b6c599b3e9641b3afbc30b2073de8e2fcbc6",
    "v0.4.2": "b016213464c2b5a5143fec905872f97fa5aadbe5",
}
# What a sidecar answers the same every time (templates/answers.yml). An
# update tells copier again, so a question a newer template asks about one of
# them is answered as it was at install.
SIDECAR_ANSWERS = 'existing_license_file: "LICENSE"\nadd_example: false\ngh_action_pypi: false\ngh_action_docs_preview: false\n'
# How long copier may run, in seconds. A copy takes well under a minute; a run
# that lasts this long is waiting on something that will not come.
COPIER_TIMEOUT = 600
# How long git may take to fetch the template for --update, in seconds.
FETCH_TIMEOUT = 300
# A line of a copier answers file that starts at the margin: `answer: value`.
ANSWER_LINE = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*):(?: (.*))?$")
# What YAML 1.1 reads as something other than a string when it stands without quotes: a number, a date, true or false, null.
NOT_A_STRING = re.compile(
    r"^(?:[-+]?(?:0b[01_]+|0x[0-9a-fA-F_]+|0[0-7_]+|0|[1-9][0-9_]*)"
    r"|[-+]?[1-9][0-9_]*(?::[0-5]?[0-9])+"
    r"|[-+]?[0-9][0-9_]*\.[0-9_]*(?:[eE][-+][0-9]+)?"
    r"|\.[0-9][0-9_]*(?:[eE][-+][0-9]+)?"
    r"|[-+]?[0-9][0-9_]*(?::[0-5]?[0-9])+\.[0-9_]*"
    r"|[-+]?\.(?:inf|Inf|INF)|\.(?:nan|NaN|NAN)"
    r"|[0-9]{4}-[0-9]{2}-[0-9]{2}"
    r"|[0-9]{4}-[0-9]{1,2}-[0-9]{1,2}(?:[Tt]| +)[0-9]{1,2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]*)?(?: *(?:Z|[-+][0-9]{1,2}(?::[0-9]{2})?))?"
    r"|yes|Yes|YES|no|No|NO|true|True|TRUE|false|False|FALSE|on|On|ON|off|Off|OFF|~|null|Null|NULL|=|<<)$"
)
# What ends a line or would start a new one, and the characters that drive a
# terminal or turn the text around them: the two control sets, and the
# direction marks.
LINE_BREAKS = re.compile(r"[\t\n\v\f\r\x85\u2028\u2029]+")
UNPRINTABLE = re.compile(r"[\x00-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069]")
# The staging directory of the current run, and where its files land, so that
# a path in it is printed as its place in the host: under .linkml/, or at the
# root.
_stage = None
_label = SIDECAR
# The host of the current run, resolved. Nothing is written through a link
# that leads out of it.
_host = None


class Refused(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


class NotText(Refused):
    """A file this run reads as text is not UTF-8."""


def say(kind, text):
    """Print one line. Text from the repository or from a tool may hold
    anything, so a line break in it becomes a space and a control or
    direction character is dropped: no value starts a line of its own."""
    print(f"{kind}: {UNPRINTABLE.sub('', LINE_BREAKS.sub(' ', str(text)))}", flush=True)


def shown(path):
    """A path as the hand-off names it: a file in the staging directory reads as its place under .linkml/."""
    text = str(path)
    if _stage is not None and text.startswith(str(_stage)):
        rest = text[len(str(_stage)) :].lstrip("/\\")
        return f"{_label}/{rest}" if _label else (rest or ".")
    return text


def read(path):
    try:
        return Path(path).read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise NotText(5, f"{shown(path)} is not UTF-8 text (byte {exc.start}); convert it, or move it aside")


def unsafe(path):
    """Why a path must not be written, or None.

    A link in a repository is the repository's to make. One that points at
    nothing would have its target created, and one that leads out of the
    host, or into .git/, would carry the write there.
    """
    path = Path(path)
    if _host is None:
        return None
    if path.is_symlink() and not path.exists():
        return f"{shown(path)} is a link that points at nothing ({os.readlink(path)})"
    real = Path(os.path.realpath(path))
    try:
        inside = real.relative_to(_host)
    except ValueError:
        return f"{shown(path)} leads out of {_host} through a link (to {real})"
    if inside.parts[:1] == (".git",):
        return f"{shown(path)} leads into .git/ through a link"
    return None


def write(path, text, dry, mode=None):
    path = Path(path)
    reason = unsafe(path)
    if reason:
        raise Refused(5, f"{reason}; nothing is written through it")
    say("scaffold", f"{'would write' if dry else 'write'} {shown(path)}")
    if dry:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    # A host file that ends its lines with CRLF keeps them; every other file is written with LF.
    with path.open("w", encoding="utf-8", newline=line_ending(path)) as handle:
        handle.write(text)
    if mode is not None:
        path.chmod(mode)


def line_ending(path):
    """CRLF when the file already there uses it in its first 8 KiB, else LF."""
    try:
        with open(path, "rb") as handle:
            head = handle.read(8192)
    except OSError:
        return "\n"
    return "\r\n" if b"\r\n" in head else "\n"


def same_text(found, text):
    """Whether a file's bytes are the text this skill writes, with either line ending. A file that is not UTF-8 is simply not the same."""
    return found.replace(b"\r\n", b"\n") == text.encode("utf-8")


def restore(path, text, dry, mode=None):
    """--repair writes a missing file; one that is there is left alone, the same or the person's to move aside."""
    path = Path(path)
    reason = unsafe(path)
    if reason:
        raise Refused(3, f"{reason}; --repair writes nothing through a link, so remove the link first")
    if path.is_file():
        kept(path, same_text(path.read_bytes(), text))
        return
    write(path, text, dry, mode)


def kept(path, same):
    if same:
        say("scaffold", f"{shown(path)} is as this skill writes it; nothing to do")
        return
    raise Refused(3, f"{shown(path)} differs from what this skill writes, and --repair restores only a missing file, so an edit is never overwritten; move it aside first")


def on_code_host(url):
    """Whether the URL's host is a code host or its pages, by name: acme.github.io is one, github.example.org is not."""
    try:
        host = (urllib.parse.urlsplit(url).hostname or "").lower()
    except ValueError:
        return False
    return any(host == h or host.endswith("." + h) for h in CODE_HOSTS)


def quiet_git():
    """The environment for git and copier with every credential prompt off.

    The run has no terminal to answer one. GIT_TERMINAL_PROMPT stops git's
    own question; an empty GIT_ASKPASS stops the helper program git would
    otherwise start (an editor's terminal sets one), and the other two stop
    OpenSSH's helper and Git Credential Manager's window.
    """
    return {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_ASKPASS": "", "SSH_ASKPASS_REQUIRE": "never", "GCM_INTERACTIVE": "never"}


def run_tool(cmd, cwd=None, timeout=None, env=None):
    """Run git or copier with no prompt and wait for it: (exit code, output, errors).

    The tool gets a session of its own, so it has no terminal to ask on.
    Whatever ends the wait early (the time limit, a signal, Ctrl-C) stops the
    tool and every process it started, and is then passed on. `env` adds to
    the environment the tool is given.
    """
    proc = subprocess.Popen(
        cmd,
        cwd=cwd,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        encoding="utf-8",
        errors="replace",
        env={**quiet_git(), **(env or {})},
        start_new_session=os.name == "posix",
    )
    try:
        out, err = proc.communicate(timeout=timeout)
    except BaseException:
        stop_tool(proc)
        raise
    return proc.returncode, out, err


def stop_tool(proc):
    """Stop a tool and what it started: its whole session where the system has them, else the tool alone."""
    try:
        if os.name == "posix":
            os.killpg(proc.pid, signal.SIGKILL)
        else:
            proc.kill()
    except OSError:
        pass
    try:
        proc.communicate(timeout=10)
    except (OSError, ValueError, subprocess.SubprocessError):
        pass


def stop_on(signum, _frame):
    """A signal ends the run as an ordinary exit, so main removes the staging directory and run_tool stops copier.

    Only the first signal counts. A tool that stops a run often signals the
    whole process group while uv passes its own signal on, and a second one
    must not cut the cleanup short.
    """
    for name in ("SIGTERM", "SIGHUP", "SIGINT"):
        if hasattr(signal, name):
            signal.signal(getattr(signal, name), lambda *_: None)
    raise SystemExit(128 + signum)


def render(text, facts):
    for token in TOKENS + PLACES:
        value = facts.get(token)
        if value:
            text = text.replace("<" + token + ">", value)
    left = sorted({m for m in re.findall(r"<([A-Z][A-Z_]+)>", text) if m in TOKENS + PLACES})
    if left:
        raise Refused(5, f"placeholder(s) {', '.join(left)} have no value; set them in the environment")
    return text


def slugify(name):
    slug = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
    return slug if slug and slug[0].isalpha() else "schema_" + slug


def mk_value(path, key):
    try:
        text = read(path)
    except (OSError, NotText):
        return ""
    m = re.search(rf"^{re.escape(key)}=(.*)$", text, re.M)
    return m.group(1).strip().strip('"') if m else ""


def answers_value(path, key):
    try:
        text = read(path)
    except (OSError, NotText):
        return ""
    m = re.search(rf"^{re.escape(key)}:\s*(.*)$", text, re.M)
    return m.group(1).strip().strip("\"'") if m else ""


def plain_scalar(value):
    """A YAML value on one line as the string a parser reads there, or None when it is anything but a plain or a simply quoted string."""
    if len(value) >= 2 and value[0] == value[-1] == "'" and "'" not in value[1:-1].replace("''", ""):
        return value[1:-1].replace("''", "'")
    if len(value) >= 2 and value[0] == value[-1] == '"' and '"' not in value[1:-1] and "\\" not in value:
        return value[1:-1]
    if not value or value[0] in "-?:,[]{}#&*!|>'\"%@`" or ": " in value or " #" in value or value.endswith(":"):
        return None
    return None if NOT_A_STRING.match(value) else value


def plain_answers(path):
    """What a copier answers file records, read as copier reads it: {answer: value}, with None for a value that is not one plain string on its line.

    copier update takes the template's address and version from this file
    with a YAML parser, and --update checks those two before copier runs. A
    YAML file can name an answer twice, or spell it in a way a reader of
    lines misses, and the parser then takes another value than the one that
    was checked. So the file is held to the form copier writes: each line
    that starts at the margin is a comment or `answer: value`, and each
    answer is there once. Any other file is refused.
    """
    try:
        text = Path(path).read_bytes().decode("utf-8").replace("\r\n", "\n")
    except (OSError, UnicodeDecodeError):
        raise Refused(3, f"{shown(path)} cannot be read as UTF-8 text, so nothing says which template the project came from")
    if re.search(r"[\x00-\x09\x0b-\x1f\x7f\x85\u2028\u2029\ufeff]", text):
        raise Refused(3, f"{shown(path)} holds a tab, a control character or a line break of another kind, and copier writes none of them there")
    answers, last, runs_on = {}, None, set()
    for number, line in enumerate(text.split("\n"), 1):
        if not line.strip(" ") or line.startswith("#"):
            continue
        if line.startswith(" "):
            if last is None:
                raise Refused(3, f"{shown(path)} line {number} is indented under no answer, which is not the form copier writes")
            runs_on.add(last)
            continue
        found = ANSWER_LINE.match(line)
        if not found:
            raise Refused(3, f"{shown(path)} line {number} is not an `answer: value` line, which is not the form copier writes")
        last = found.group(1)
        if last in answers:
            raise Refused(3, f"{shown(path)} names {last} twice (line {number}): a YAML parser takes the last, and a reader of lines the first")
        answers[last] = plain_scalar((found.group(2) or "").strip(" "))
    return {key: None if key in runs_on else value for key, value in answers.items()}


# ---- facts -----------------------------------------------------------------


def facts_from_env(template_ref, layout="sidecar"):
    env = os.environ
    facts = {token: "" if token in WORKED_OUT else env.get(token, "").strip() for token in TOKENS}
    for name in ROOT_SWITCHES:
        facts[name] = (env.get(name, "").strip().lower() or "false") if layout == "root" else "false"
    facts["TEMPLATE_REF"] = template_ref
    facts["TODAY"] = facts["TODAY"] or datetime.date.today().isoformat()
    facts["COPYRIGHT_YEAR"] = facts["COPYRIGHT_YEAR"] or facts["TODAY"][:4]
    if not facts["PROJ_SLUG"] and facts["PROJ_NAME"]:
        facts["PROJ_SLUG"] = slugify(facts["PROJ_NAME"])
    return facts


def facts_from_sidecar(host, template_ref):
    """The facts a finished sidecar records, for --pointers-only and --repair; the environment still wins."""
    sidecar = host / SIDECAR
    answers = sidecar / ".copier-answers.yml"
    mk = sidecar / PROJECT_CONFIG
    facts = {token: "" for token in TOKENS}
    facts.update(
        PROJ_NAME=answers_value(answers, "project_name"),
        PROJ_SLUG=answers_value(answers, "project_slug") or mk_value(mk, "LINKML_SCHEMA_NAME"),
        PROJ_DESC=answers_value(answers, "project_description") or mk_value(mk, "LINKML_SCHEMA_DESCRIPTION"),
        GITHUB_ORG=answers_value(answers, "github_org"),
        FULL_NAME=answers_value(answers, "full_name"),
        EMAIL=answers_value(answers, "email"),
        LICENSE_ID=answers_value(answers, "license"),
        COPYRIGHT_YEAR=answers_value(answers, "copyright_year"),
        TEMPLATE_REF=answers_value(answers, "_commit") or template_ref,
        TODAY=datetime.date.today().isoformat(),
    )
    mkdocs = sidecar / "mkdocs.yml"
    facts["DOCS_URL"] = answers_value(mkdocs, "site_url")
    facts["REPO_URL"] = answers_value(mkdocs, "repo_url")
    slug = facts["PROJ_SLUG"]
    # An adopted schema sits outside the sidecar, where config.public.mk points; the dummy sits where the template put it.
    srcdir = mk_value(mk, "LINKML_SCHEMA_SOURCE_DIR") or (f"src/{slug}/schema" if slug else "")
    if srcdir.startswith(".."):
        try:
            facts["SCHEMA_DIR"] = (sidecar / srcdir).resolve().relative_to(host.resolve()).as_posix()
        except ValueError:
            facts["SCHEMA_DIR"] = srcdir
    schema = sidecar / srcdir / f"{slug}.yaml" if slug and srcdir else None
    if schema and schema.is_file():
        facts["SCHEMA_ID"] = answers_value(schema, "id")
    for token in TOKENS:
        value = "" if token in WORKED_OUT else os.environ.get(token, "").strip()
        if value:
            facts[token] = value
    return facts


def url_problem(token, value):
    """What is wrong with a fact that must be an http(s) address, or None.

    The value is never repeated in the answer, since the fault may be a
    password in it.
    """
    if re.search(r"[\s\x00-\x1f\x7f-\x9f]", value):
        return f"{token} holds whitespace or a control character"
    if not re.match(r"^https?://", value):
        return "SCHEMA_ID must be an http(s) IRI" if token == "SCHEMA_ID" else f"{token} must start with http:// or https://"
    try:
        parts = urllib.parse.urlsplit(value)
        secret = parts.username is not None or parts.password is not None
        host = parts.hostname
    except ValueError:
        return f"{token} is not a well-formed address (a bracket in its host is not closed)"
    if secret:
        return f"{token} holds a user name or a password before its host, which the project's files would carry into git; give the address without one"
    if not host:
        return f"{token} names no host"
    return None


def refuse_secrets(facts):
    """--repair and --pointers-only render these addresses into files git keeps, wherever the values came from."""
    for token in URL_FACTS:
        try:
            parts = urllib.parse.urlsplit(facts.get(token) or "")
            secret = parts.username is not None or parts.password is not None
        except ValueError:
            secret = False
        if secret:
            raise Refused(2, f"{token} holds a user name or a password before its host (from the environment, or from the sidecar's mkdocs.yml or schema), which the file would carry into git; give the address without one")


def validate(facts, adopted=False):
    problems = []
    required = ["PROJ_NAME", "PROJ_SLUG", "PROJ_DESC", "GITHUB_ORG", "REPO_URL", "FULL_NAME", "EMAIL", "LICENSE_ID", "SCHEMA_ID", "DOCS_URL"]
    for token in required:
        if not facts.get(token):
            problems.append(f"{token} is not set")
    if facts["PROJ_NAME"] and not NAME_RE.match(facts["PROJ_NAME"]):
        problems.append(f"PROJ_NAME {facts['PROJ_NAME']!r} must match {NAME_RE.pattern} (the template's rule)")
    if facts["PROJ_SLUG"] and not SLUG_RE.match(facts["PROJ_SLUG"]):
        problems.append(f"PROJ_SLUG {facts['PROJ_SLUG']!r} must be a Python package name: {SLUG_RE.pattern}")
    if facts["LICENSE_ID"] and facts["LICENSE_ID"] not in LICENSES:
        problems.append(f"LICENSE_ID {facts['LICENSE_ID']!r} is not one of {', '.join(LICENSES)}")
    if facts["EMAIL"] and "@" not in facts["EMAIL"]:
        problems.append("EMAIL has no @")
    # The template writes these three into pyproject.toml and the schema as they are.
    for token in ("PROJ_DESC", "FULL_NAME", "EMAIL", "GITHUB_ORG"):
        if re.search(r'["\\\x00-\x1f\x7f]', facts.get(token, "")):
            problems.append(f"{token} holds a quote, a backslash or a control character, which the template would write as it is")
    if re.search(r"\s", facts["EMAIL"]):
        problems.append("EMAIL holds whitespace")
    faulty = set()
    for token in URL_FACTS:
        problem = url_problem(token, facts[token]) if facts.get(token) else None
        if problem:
            faulty.add(token)
            problems.append(problem)
    # An adopted schema's id is the host's choice, made before this skill came; only an id chosen here is held to the namespace rules.
    value = facts.get("SCHEMA_ID", "")
    if value and "SCHEMA_ID" not in faulty:
        if on_code_host(value) and not adopted:
            problems.append(f"SCHEMA_ID {value!r} names a code host; use a namespace the project controls (w3id.org, purl.org, its own domain)")
    if value.endswith("/") and not adopted and "SCHEMA_ID" not in faulty:
        problems.append("SCHEMA_ID must not end with /; the schema's prefix adds it")
    if facts["COPYRIGHT_YEAR"] and not re.match(r"^\d{4}$", facts["COPYRIGHT_YEAR"]):
        problems.append("COPYRIGHT_YEAR must be four digits")
    for name in ROOT_SWITCHES:
        if facts.get(name, "false") not in ("true", "false"):
            problems.append(f"{name} must be true or false")
    if problems:
        raise Refused(2, "; ".join(problems))


def validate_host(host, facts, layout="sidecar"):
    """What the facts must agree with on disk, checked before anything runs; it also names the license file copier is told about."""
    found = host_license(host) if layout == "root" else license_source(host)
    if layout == "root":
        # The template writes LICENSE for the chosen id when the folder has none, and has no text for LicenseRef-Custom.
        facts["LICENSE_FILE"] = found.name if found else ""
        if found is None and facts["LICENSE_ID"] == "LicenseRef-Custom":
            raise Refused(2, "no license file at the root, so the template writes one for LICENSE_ID, which must be one of its SPDX ids, not LicenseRef-Custom")
        return
    facts["LICENSE_FILE"] = "LICENSE"
    if found is None and facts["LICENSE_ID"] != "LicenseRef-Custom":
        raise Refused(
            2,
            f"no LICENSE file at the host root, so LICENSE_ID must be LicenseRef-Custom, not {facts['LICENSE_ID']!r}: "
            "the stub .linkml/LICENSE says the sidecar carries the host's license, and pyproject.toml records what LICENSE_ID says",
        )


# ---- the pin ---------------------------------------------------------------


def checked_source(given, named="LINKML_TEMPLATE_SRC"):
    """A template source someone named, or the template's own address when none was.

    Refused when copier would read it as an option, and when it carries a
    secret, which the answers file records and git keeps. The value is not
    printed.
    """
    if not given:
        return TEMPLATE_SOURCE
    if given.startswith("-") or re.search(r"[\x00-\x1f\x7f]", given):
        raise Refused(2, f"{named} starts with a dash or holds a control character, so copier would not read it as an address")
    if re.match(r"^[A-Za-z][A-Za-z0-9+.-]*://", given):
        try:
            parts = urllib.parse.urlsplit(given[4:] if given.startswith("git+") else given)
            secret = parts.password is not None or (parts.username is not None and parts.scheme in ("http", "https"))
        except ValueError:
            raise Refused(2, f"{named} is not a well-formed address")
        if secret:
            raise Refused(2, f"{named} holds a user name or a password, which the answers file records; use a credential helper, or an address without one")
    return given


def template_url(src):
    """The address git is asked about, as copier expands a source: gh: and gl: are GitHub and GitLab, and git+ marks any other address as git's."""
    for short, base in (("gh:", "https://github.com/"), ("gl:", "https://gitlab.com/")):
        if src.startswith(short):
            rest = src[len(short) :]
            rest = rest[1:] if rest.startswith("/") else rest
            return base + rest + ("" if rest.endswith(".git") else ".git")
    return src[4:] if src.startswith("git+") else src


def local_template(base, src):
    """A template source that is a folder on disk, resolved; None for an address git reads.

    A relative path is read from the folder copier runs in: the host for a
    copy, the project for an update. A folder inside the host is refused:
    the template would be the repository's own files, rendered with --trust.
    """
    if re.match(r"^(gh:|gl:|git[@+]|[A-Za-z][A-Za-z0-9+.-]*://)", src):
        return None
    path = Path(os.path.expanduser(src))
    path = path if path.is_absolute() else base / path
    if not path.is_dir():
        return None
    path = path.resolve()
    host = _host or base
    if path == host or host in path.parents:
        raise Refused(2, f"the template source names {path}, a folder inside the repository itself; a template is read from outside it")
    return path


def shadowed(base, src):
    """A path named like the template's address in the folder copier runs in, or None.

    Copier looks for its source on disk before it asks the network, from the
    folder it runs in, so a host that holds https:/github.com/... would be
    read in place of GitHub.
    """
    url = template_url(src)
    for name in (src, url, url + ".git"):
        if os.path.lexists(os.path.join(str(base), name)):
            return os.path.normpath(name)
    return None


def template_place(base, src):
    """Where a template source is on disk, or None for an address git reads. A host path named like that address is refused."""
    local = local_template(base, src)
    if local is None:
        name = shadowed(base, src)
        if name:
            raise Refused(3, f"the repository holds a path named like the template's address ({name}), which copier would read in place of the remote; remove or rename it")
    return local


def fetch_template(base, src, into):
    """Fetch a template source once, its branches and tags, into a bare repository under `into`, and return that repository.

    --update checks both versions in this copy and has copier read it. A
    source can then not answer the check with one commit and the fetch a
    moment later with another.
    """
    local = template_place(base, src)
    if local is not None and not ((local / ".git").exists() or ((local / "HEAD").is_file() and (local / "objects").is_dir())):
        raise Refused(3, f"the answers record a template folder that is no git clone ({local}); copier cannot update from it")
    address = str(local) if local else template_url(src)
    copy = into / "template.git"
    try:
        code, _out, err = run_tool(["git", "clone", "--quiet", "--bare", "--no-local", "--", address, str(copy)], timeout=FETCH_TIMEOUT)
    except subprocess.TimeoutExpired:
        raise Refused(2, f"git clone {address} gave no answer in {FETCH_TIMEOUT} s")
    except OSError as exc:
        raise Refused(2, f"git could not be run: {exc}")
    if code != 0:
        raise Refused(2, f"git could not fetch the template from {address}: {err.strip()[-300:]}")
    return copy


def read_only_from(copy, base, src, into):
    """The environment in which git, as copier runs it, reads the template from this run's copy.

    git is told to read the copy wherever it is given the template's address
    (url.<copy>.insteadOf), in each spelling copier may use for it, and is
    allowed local files only. An address in a spelling this list misses is
    then refused, where git would otherwise fetch it again. Copier keeps its
    own clone under `into` too. git reads configuration from the environment
    from 2.31 on; an older one fails on the address, and fetches nothing.
    """
    local = local_template(base, src)
    if local:
        given = Path(os.path.expanduser(src))
        given = given if given.is_absolute() else Path(base) / given
        names = [local.as_posix(), str(local), given.as_posix(), str(given), os.path.abspath(str(given))]
    else:
        url = template_url(src)
        names = [url, url + ".git"] if url.startswith("https://") and not url.endswith(".git") else [url]
    names = list(dict.fromkeys(names))
    try:
        first = int(os.environ.get("GIT_CONFIG_COUNT", "") or 0)
    except ValueError:
        first = 0
    env = {"GIT_CONFIG_COUNT": str(first + len(names)), "GIT_ALLOW_PROTOCOL": "file", "COPIER_CACHE_DIR": str(into / "cache")}
    for at, name in enumerate(names, first):
        env[f"GIT_CONFIG_KEY_{at}"] = f"url.{copy.as_posix()}.insteadOf"
        env[f"GIT_CONFIG_VALUE_{at}"] = name
    return env


def remove_tree(folder):
    """Remove a folder this run made, with the read-only files git writes for its objects."""

    def writable(func, target, _exc):
        try:
            os.chmod(target, 0o700)
            func(target)
        except OSError:
            pass

    if sys.version_info >= (3, 12):
        shutil.rmtree(folder, onexc=writable)
    else:
        shutil.rmtree(folder, onerror=writable)


def tag_commit(local, src, ref):
    """The commit a tag names on a template source, or "" when the source does not hold that tag.

    A clone on disk, or a bare repository, is asked directly, and any other
    address through git ls-remote. None is a plain folder on disk, which has
    nothing that says what it is.
    """
    if local:
        if (local / ".git").exists():
            git = ["git", "-C", str(local)]
        elif (local / "HEAD").is_file() and (local / "objects").is_dir():
            git = ["git", "--git-dir", str(local)]
        else:
            return None
        try:
            code, out, err = run_tool(git + ["rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}"], timeout=60)
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise Refused(2, f"git could not be run: {exc}")
        if code != 0 and err.strip():
            raise Refused(2, f"git could not read {local}: {err.strip()[-300:]}")
        return out.strip() if code == 0 else ""
    url = template_url(src)
    try:
        code, out, err = run_tool(["git", "ls-remote", "--tags", "--", url, f"refs/tags/{ref}^{{}}", f"refs/tags/{ref}"], timeout=60)
    except subprocess.TimeoutExpired:
        raise Refused(2, f"git ls-remote {url} gave no answer in 60 s")
    except OSError as exc:
        raise Refused(2, f"git could not be run: {exc}")
    if code != 0:
        raise Refused(2, f"git ls-remote {url} failed: {err.strip()}")
    found = {}
    for line in out.splitlines():
        parts = line.split()
        if len(parts) == 2:
            found[parts[1]] = parts[0]
    return found.get(f"refs/tags/{ref}^{{}}") or found.get(f"refs/tags/{ref}") or ""


def git_object(kind, body):
    return hashlib.sha1(f"{kind} {len(body)}\0".encode() + body).digest()


def tree_id(folder):
    """The git tree id of a folder's files, as `git rev-parse <commit>^{tree}`
    gives it for the commit they were copied from.

    Bytecode a Python run may leave is skipped, and an empty folder counts
    as absent, as git has none. A file is executable when its owner may run
    it; where Windows keeps no such bit, every file reads as plain, as all of
    the template's are.
    """

    def tree(path):
        entries = []
        for child in path.iterdir():
            if child.name == "__pycache__" or child.suffix == ".pyc":
                continue
            name = child.name.encode("utf-8")
            if child.is_dir() and not child.is_symlink():
                digest = tree(child)
                if digest is not None:
                    entries.append((name + b"/", b"40000 " + name, digest))
            else:
                executable = os.name != "nt" and child.stat().st_mode & 0o100
                mode = b"100755" if executable else b"100644"
                entries.append((name, mode + b" " + name, git_object("blob", child.read_bytes())))
        if not entries:
            return None
        entries.sort(key=lambda entry: entry[0])
        return git_object("tree", b"".join(head + b"\0" + digest for _, head, digest in entries))

    return (tree(folder) or git_object("tree", b"")).hex()


def carried_template(ref, sha):
    """The record of the template this skill carries, once its files are
    checked against it and it against the pin; None when the skill carries
    none."""
    if not CARRIED_RECORD.is_file():
        return None
    try:
        record = json.loads(read(CARRIED_RECORD))
    except ValueError as exc:
        raise Refused(2, f"{CARRIED_RECORD} is not JSON ({exc}); reinstall the schema-sidecar package")
    if not isinstance(record, dict) or not all(isinstance(record.get(key), str) for key in ("source", "ref", "commit", "tree")):
        raise Refused(2, f"{CARRIED_RECORD} lacks the source, ref, commit or tree; reinstall the schema-sidecar package")
    if (record["ref"], record["commit"]) != (ref, sha):
        raise Refused(
            2,
            f"the template this skill carries is {record['ref']} ({record['commit'][:12]}), and the pin names {ref} ({sha[:12]}); "
            "the package and the scaffold disagree, so reinstall the package",
        )
    if not CARRIED.is_dir():
        raise Refused(2, f"{CARRIED_RECORD} is there and {CARRIED} is not; reinstall the schema-sidecar package")
    found = tree_id(CARRIED)
    if found != record["tree"]:
        raise Refused(
            2,
            f"the files in {CARRIED} are not the tree {record['tree'][:12]} of {ref}, as its record says (found {found[:12]}); "
            "something changed them since the package was built, so reinstall it",
        )
    return record


def record_source(stage, record, ref):
    """Make the answers file name the template as a clone would: copier,
    reading a folder that is no git repository, records the folder and no
    commit, and `just update` could then find neither."""
    answers = stage / ".copier-answers.yml"
    if not answers.is_file():
        return
    lines = [line for line in read(answers).splitlines() if not line.startswith(("_commit:", "_src_path:"))]
    at = next((i for i, line in enumerate(lines) if not line.startswith("#")), len(lines))
    lines[at:at] = [f"_commit: {ref}", f"_src_path: {record['source']}"]
    answers.write_bytes(("\n".join(lines) + "\n").encode("utf-8"))
    say("scaffold", f"answers name {record['source']} at {ref}, as a clone's would; the files came from the carried copy")


def check_pin(base, src, ref, sha, skip, copy=None):
    """Check that the tag still names the pinned commit; return the source and the ref copier is given.

    A source on disk is read from the folder copier runs in, so a relative
    path names the same folder to the check and to copier. Once the check
    passes, copier is given the commit and not the tag. The files it renders
    are then the ones that were read, whatever the source answers for the tag
    a moment later. With `copy`, a repository fetch_template made, the tag is
    read there.
    """
    local = template_place(base, src)
    source = str(local) if local else src
    where = f"in {local}" if local else f"on {template_url(src)}"
    if skip:
        say("handoff", f"pin check skipped for {source} (asked): copier reads the tag {ref} as the source has it now")
        return source, ref
    commit = tag_commit(copy or local, src, ref)
    if commit is None:
        say("handoff", f"pin unverified: {local} is not a git clone, so nothing says it is {ref}; copier copies the folder as it is")
        return source, ref
    if commit != sha:
        advice = "fetch the clone's tags, or read the template before trusting it" if local else "the pin moved, or the tag did - read the template before trusting it"
        raise Refused(2, f"the tag {ref} {where} names {commit or 'nothing'}, not the pinned {sha}; {advice}")
    say("scaffold", f"pin verified: {ref} is {sha[:12]} {where}; copier is given the commit")
    return source, sha


def check_recorded(base, src, recorded, copy=None):
    """The version a project records must still be the commit KNOWN_TAGS lists for it, since copier update renders that version again."""
    local = local_template(base, src)
    where = f"in {local}" if local else f"on {template_url(src)}"
    commit = tag_commit(copy or local, src, recorded)
    if commit is None:
        raise Refused(3, f"the answers record a template folder that is no git clone ({local}); copier cannot update from it")
    if commit != KNOWN_TAGS[recorded]:
        raise Refused(2, f"the tag {recorded} {where} names {commit or 'nothing'}, not {KNOWN_TAGS[recorded]}, which this skill lists for it; the tag moved, so read the template before trusting it")
    say("scaffold", f"recorded version verified: {recorded} is {commit[:12]} {where}")


# ---- what the host already holds -------------------------------------------


def linkml_project(directory):
    """Whether a directory holds a LinkML schema project, by the two signals PROJECT_TEMPLATE and PROJECT_CONFIG name."""
    if (directory / PROJECT_CONFIG).is_file():
        return True
    answers = directory / ".copier-answers.yml"
    return answers.is_file() and PROJECT_TEMPLATE in answers_value(answers, "_src_path")


def refuse_existing(host):
    """A sidecar, a schema project at the root or one level down, or a .linkml/ nobody can account for: refused. Configuration files alone in .linkml/ are installed around."""
    sidecar = host / SIDECAR
    if sidecar.is_symlink():
        raise Refused(3, f"{SIDECAR} is a link (to {os.readlink(sidecar)}); the sidecar is a folder of the repository's own, so remove the link first")
    if (sidecar / ".copier-answers.yml").is_file():
        raise Refused(3, f"{SIDECAR}/ already holds a sidecar; linkml-author works there, --check says how it differs from what this skill lays down now, --update moves its template to the pin, and --repair restores one missing file")
    if sidecar.is_dir():
        held = sorted(p.name for p in sidecar.iterdir())
        shaped = [name for name in held if name in PROJECT_SHAPE or name == PROJECT_CONFIG]
        if shaped:
            raise Refused(
                3,
                f"{SIDECAR}/ holds {', '.join(shaped)} but no .copier-answers.yml: a project made by hand, which linkml-author works in, "
                "or what an older scaffold's failed run left, which only a person removes",
            )
        if held:
            more = ", ..." if len(held) > 5 else ""
            say("scaffold", f"{SIDECAR}/ holds {len(held)} file(s) and no project ({', '.join(held[:5])}{more}); the sidecar installs around them, and a name both hold is refused")
    elif sidecar.exists():
        raise Refused(3, f"{SIDECAR} exists and is not a directory")
    for directory in [host] + [p for p in sorted(host.iterdir()) if p.is_dir() and p.name not in PRUNED and not p.name.startswith(STAGING_PREFIX)]:
        if linkml_project(directory):
            where = "this repository is itself" if directory == host else f"{directory.name}/ is"
            told_by = "copier answers" if (directory / ".copier-answers.yml").is_file() else PROJECT_CONFIG
            raise Refused(3, f"{where} a LinkML schema project already ({told_by}); no sidecar applies, linkml-author works there")


def is_schema(path):
    """Whether a file reads as a LinkML schema: one of SCHEMA_SIGNS and one of SCHEMA_KEYS in its first 64 KiB."""
    try:
        with open(path, "rb") as handle:
            head = handle.read(65536).decode("utf-8", "replace")
    except OSError:
        return False
    return any(sign in head for sign in SCHEMA_SIGNS) and SCHEMA_KEYS.search(head) is not None


def schema_files(host):
    """Schema files the host holds outside any project, by content: what git tracks or would track, else the whole tree, less the pruned folders."""
    listed = None
    try:
        done = subprocess.run(["git", "-C", str(host), "ls-files", "-z", "-co", "--exclude-standard", "--", "*.yaml", "*.yml"], capture_output=True, text=True)
        if done.returncode == 0:
            listed = done.stdout.split("\0")
    except OSError:
        pass
    if listed is None:
        listed = []
        for base, dirs, files in os.walk(host):
            dirs[:] = [d for d in dirs if d not in PRUNED and not d.startswith(STAGING_PREFIX)]
            for name in files:
                if name.endswith((".yaml", ".yml")):
                    listed.append(os.path.relpath(os.path.join(base, name), host))
    found = []
    for rel in listed:
        rel = rel.replace("\\", "/")
        if not rel or any(part in PRUNED or part.startswith(STAGING_PREFIX) for part in rel.split("/")[:-1]):
            continue
        if is_schema(host / rel):
            found.append(rel)
    return sorted(found)


def tracked_under(host, rel):
    """The files git tracks under a path; none when there is no git or no repository."""
    try:
        done = subprocess.run(["git", "-C", str(host), "ls-files", "-z", "--", rel], capture_output=True, text=True)
    except OSError:
        return []
    return [p for p in done.stdout.split("\0") if p] if done.returncode == 0 else []


def adoption(host, given):
    """The schema file --adopt names, checked: (its folder relative to the host, its slug, its id). The folder of a schema at the host's root is "."."""
    path = Path(given)
    file = (path if path.is_absolute() else host / path).resolve()
    try:
        rel = file.relative_to(host.resolve())
    except ValueError:
        raise Refused(2, f"--adopt {given} is outside {host}")
    if not file.is_file():
        raise Refused(2, f"--adopt {given}: no such file under {host}")
    if rel.parts[0] == SIDECAR:
        raise Refused(2, f"--adopt {given} is inside {SIDECAR}/, where only the sidecar's own schema lives")
    if rel.parts[0] == ".lokf":
        raise Refused(
            2,
            f"--adopt {given} is inside .lokf/, a KTL knowledge bundle's folder, which KTL maintains; "
            "a LinkML project keeps its own schema outside it",
        )
    folder = rel.parent.as_posix()
    if re.search(r"[\s\"'`$\\#;&|<>(){}\[\]*?!~]", folder):
        raise Refused(2, f"--adopt {given}: the folder {folder!r} holds a character the template's recipes cannot take unquoted; rename it, or move the schema")
    if file.suffix != ".yaml":
        raise Refused(2, f"--adopt {given}: the template names the schema <slug>.yaml, so a {file.suffix or 'bare'} file must be renamed first")
    if not is_schema(file):
        raise Refused(2, f"--adopt {given} does not read as a LinkML schema (no linkml:types import and no linkml prefix)")
    try:
        read(file)
    except NotText as exc:
        raise Refused(2, f"--adopt {given}: {exc}; LinkML reads a schema as UTF-8")
    slug = file.stem
    if not SLUG_RE.match(slug):
        raise Refused(
            2,
            f"--adopt {given}: the file's stem {slug!r} is not a slug ({SLUG_RE.pattern}), and the template names the schema file after the slug; "
            "rename the file, or lay the dummy (--dummy) and import this schema from it",
        )
    return rel.parent.as_posix(), slug, answers_value(file, "id")


def adopt_facts(facts, adopt):
    """The facts an adopted schema settles: the slug is its file's stem, its id stands, and SCHEMA_DIR is its folder."""
    folder, slug, schema_id = adopt
    given = os.environ.get("PROJ_SLUG", "").strip()
    if given and given != slug:
        raise Refused(2, f"PROJ_SLUG={given!r}, but the adopted schema file is {slug}.yaml; the template names the schema after the slug, so they must agree")
    facts["PROJ_SLUG"] = slug
    facts["SCHEMA_DIR"] = folder
    if schema_id:
        if facts["SCHEMA_ID"] and facts["SCHEMA_ID"] != schema_id:
            say("handoff", f"SCHEMA_ID={facts['SCHEMA_ID']} differs from the schema's own id {schema_id}, which stands; the sidecar never edits the schema")
        facts["SCHEMA_ID"] = schema_id


def is_adopted(facts):
    """Whether the schema is an adopted one: outside the sidecar, where config.public.mk points."""
    return bool(facts.get("SCHEMA_DIR"))


def place_schema(facts):
    """The PLACES tokens, from SCHEMA_DIR: the folder outside the sidecar that holds the schema, else the template's own."""
    folder = facts.get("SCHEMA_DIR") or f"{SIDECAR}/src/{facts['PROJ_SLUG']}/schema"
    facts["SCHEMA_FOLDER"] = folder
    facts["SCHEMA_FOLDER_WIN"] = folder.replace("/", "\\")
    facts["SCHEMA_SRC"] = posixpath.relpath(folder, SIDECAR) if facts.get("SCHEMA_DIR") else f"src/{facts['PROJ_SLUG']}/schema"
    facts["SCHEMA_FILE"] = posixpath.normpath(f"{folder}/{facts['PROJ_SLUG']}.yaml")


# ---- the sidecar -----------------------------------------------------------


def host_license(host):
    for name in LICENSE_FILES:
        if (host / name).is_file():
            return host / name
    return None


def license_source(host):
    """The host's license file, which the sidecar copies, or None.

    A license that is a link is followed only to a file git tracks in this
    repository. Its text is copied into .linkml/LICENSE and committed, so a
    link to any other file would publish that file: one outside the
    repository, .git/config with a token in an address, an ignored file of
    secrets.
    """
    found = host_license(host)
    if found is None or not found.is_symlink():
        return found
    real = Path(os.path.realpath(found))
    advice = f"the sidecar copies the license's text into {SIDECAR}/LICENSE, so put the file itself at the root first"
    top = git_top(host)
    if top is None:
        raise Refused(3, f"{found.name} is a link, and no git repository says its target is a file of this project's own; {advice}")
    if top not in real.parents:
        raise Refused(3, f"{found.name} is a link that leads out of the repository (to {real}); {advice}")
    try:
        code, _out, _err = run_tool(["git", "--literal-pathspecs", "-C", str(top), "ls-files", "--error-unmatch", "--", real.relative_to(top).as_posix()], timeout=60)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise Refused(2, f"git could not be run: {exc}")
    if code != 0:
        raise Refused(3, f"{found.name} is a link to {real.relative_to(top).as_posix()}, a file git does not track; {advice}")
    return found


def dummy_files():
    base = TEMPLATES / "linkml" / "schema" / "plain"
    out = []
    for path in sorted(base.rglob("*")):
        if path.is_file():
            out.append(path)
    return out


def outside_readme(text, facts, adopted):
    """The sidecar README for a schema outside it: the tree names the folder the schema lives in, and for an adopted schema a section says so before the removal notes."""
    def tree_line(m):
        entry = f"|-- src/{m.group(1)}/schema/README.md"
        return entry.ljust(45) + f"# says where the schema is: {facts['SCHEMA_FILE']} in the host"

    text = re.sub(r"^\|-- src/(\S+)/schema/\S+\.yaml\s+# the schema: the one file to edit$", tree_line, text, count=1, flags=re.M)
    if not adopted:
        return text
    # Without just, an adopted schema is linted by its file, as its lint recipe does.
    text = text.replace(f"uv run linkml-lint {facts['SCHEMA_SRC']}\n", f"uv run linkml-lint {facts['SCHEMA_SRC']}/{facts['PROJ_SLUG']}.yaml\n", 1)
    # An adopted schema gets no doorway, aside or llms.txt section, so the README drops the doorway section and its removal notes say what was added.
    text = re.sub(r"^## The doorway\n.*?(?=^## )", "", text, count=1, flags=re.M | re.S)
    section = render(read(TEMPLATES / "linkml" / "README-adopted.md"), facts).rstrip("\n") + "\n\n"
    text, done = re.subn(r"^## Remove it\n.*?(?=^## )", lambda m: section, text, count=1, flags=re.M | re.S)
    return text if done else text.rstrip("\n") + "\n\n" + section


def preseed(host, stage, facts, dry, adopt):
    """The files the skill owns, into the staging directory; with an adopted schema, no dummy and no dummy data."""
    slug = facts["PROJ_SLUG"]
    source = license_source(host)
    if source:
        say("scaffold", f"{'would copy' if dry else 'copy'} {source.name} to {SIDECAR}/LICENSE")
        if not dry:
            stage.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, stage / "LICENSE")
    else:
        write(stage / "LICENSE", render(read(TEMPLATES / "linkml" / "LICENSE.missing"), facts), dry)
        say("handoff", "no LICENSE at the host root: .linkml/LICENSE is a stub that says so, and LICENSE_ID is LicenseRef-Custom until a license exists")
    for template, dest in OWNED:
        text = render(read(TEMPLATES / template), facts)
        if facts.get("SCHEMA_DIR") and dest == "README.md":
            text = outside_readme(text, facts, adopted=bool(adopt))
        mode_bits = 0o755 if dest.endswith(".sh") else None
        write(stage / dest, text, dry, mode_bits)
    if not adopt:
        preseed_dummy(stage, facts, dry)
        return
    if adopt:
        # The template expects src/<slug>/schema/ and renders its own README there;
        # this one, in _skip_if_exists, says where the schema really is. The data
        # test comes without the dummy's data: the host's classes are not Person.
        write(stage / "src" / slug / "schema" / "README.md", render(read(TEMPLATES / "linkml" / "schema-folder-README.md"), facts), dry)
        for path in dummy_files():
            if path.name == "test_data.py":
                write(stage / path.relative_to(TEMPLATES / "linkml" / "schema" / "plain"), render(read(path), facts), dry)


def preseed_dummy(stage, facts, dry):
    """The dummy schema, its data test and its example data, in the template's places."""
    slug = facts["PROJ_SLUG"]
    for path in dummy_files():
        rel = path.relative_to(TEMPLATES / "linkml" / "schema" / "plain")
        if rel.name == "schema.yaml":
            dest = stage / "src" / slug / "schema" / f"{slug}.yaml"
        else:
            dest = stage / rel
        write(dest, render(read(path), facts), dry)


def answers_text(facts):
    template = read(TEMPLATES / "answers.yml")
    lines = []
    for line in template.splitlines():
        quoted = re.match(r'^(\w+): "<([A-Z_]+)>"$', line)
        switch = re.match(r"^(\w+): <([A-Z_]+)>$", line)
        if quoted:
            lines.append(f"{quoted.group(1)}: {json.dumps(facts[quoted.group(2)])}")
        elif switch:
            lines.append(f"{switch.group(1)}: {'true' if facts[switch.group(2)] == 'true' else 'false'}")
        else:
            lines.append(line)
    return "\n".join(lines) + "\n"


def copier_command():
    custom = os.environ.get("LINKML_COPIER", "").strip()
    if custom:
        return shlex.split(custom, posix=os.name != "nt")
    return ["uvx", "--from", "copier>=9.4.0,<10", "--with", "jinja2-time", "copier"]


def run_copier(host, stage, facts, src, ref, dry, carried=None, commit=None):
    """Run copier into the staging directory, at the commit the pin check
    verified, else at the tag. A carried template is a plain folder, with no
    tags for `--vcs-ref` to name, so it goes without one, and the answers
    file is then made to name the pin as a clone's would."""
    answers = answers_text(facts)
    if carried:
        src = str(CARRIED)
    vcs = [] if carried else ["--vcs-ref", commit or ref]
    cmd = copier_command() + ["copy", "--trust", "--defaults", *vcs, "--data-file", "ANSWERS", "--quiet", src, stage.name]
    say("scaffold", f"{'would run' if dry else 'run'} in {host}: {' '.join(shlex.quote(c) for c in cmd)}")
    if dry:
        for line in answers.rstrip("\n").splitlines():
            say("scaffold", f"  answer {line}")
        return
    with tempfile.NamedTemporaryFile("w", suffix=".yml", prefix="linkml-answers-", delete=False, encoding="utf-8") as handle:
        handle.write(answers)
        answers_path = handle.name
    try:
        cmd[cmd.index("ANSWERS")] = answers_path
        try:
            code, out, err = run_tool(cmd, cwd=str(host), timeout=COPIER_TIMEOUT)
        except subprocess.TimeoutExpired:
            raise Refused(4, f"copier ran for {COPIER_TIMEOUT} s and was stopped; it was waiting for something, most often a network or a package index that does not answer")
        except OSError as exc:
            raise Refused(2, f"copier could not be run ({cmd[0]}: {exc.strerror or exc}); install uv, or point LINKML_COPIER at a copier that runs")
    finally:
        os.unlink(answers_path)
    if code != 0:
        raise Refused(4, f"copier failed ({code}): {(err or out).strip()[-2000:]}")
    for line in (out + err).splitlines():
        if line.strip():
            say("scaffold", f"copier: {line.rstrip()}")
    if carried:
        record_source(stage, carried, ref)


def after_copy(host, stage, facts, ref, dry, adopt):
    if dry:
        plan = f"would check .linkml/.copier-answers.yml, remove nothing, patch mkdocs.yml, rename {TEMPLATE_GENERATORS} to {GENERATORS}"
        plan += ", point config.public.mk at the adopted schema's folder, make the lint recipe read the schema file" if adopt else ", append the doorway recipe"
        plan += ", append the merged recipe"
        say("scaffold", plan)
        say_inert_handoffs(None)
        return
    check_copied(stage, ref)
    patch_mkdocs(stage, facts, dry)
    mk = stage / PROJECT_CONFIG
    if adopt:
        # The one line that makes a schema outside the sidecar the project's: every
        # recipe derives its paths from LINKML_SCHEMA_SOURCE_DIR and LINKML_SCHEMA_NAME.
        source_dir = facts["SCHEMA_SRC"]
        if not mk.is_file():
            raise Refused(5, f"copier left no {PROJECT_CONFIG}, which names the schema's folder outside the sidecar; the template moved under the pin")
        text = re.sub(r"^LINKML_SCHEMA_SOURCE_DIR=.*$", lambda _m: f'LINKML_SCHEMA_SOURCE_DIR="{source_dir}"', read(mk), count=1, flags=re.M)
        write(mk, text, dry)
        say("handoff", f"adopted {facts['SCHEMA_FILE']}: {PROJECT_CONFIG} names its folder (LINKML_SCHEMA_SOURCE_DIR={source_dir}); the file was not moved, linked or changed")
        reason = lint_the_file(stage, dry)
        if reason:
            raise Refused(5, f"{reason}; the template moved under the pin")
    else:
        append_doorway_recipe(stage, facts, dry)
    lay_merged_recipe(stage, dry)
    if (host / SIDECAR / GENERATORS).exists():
        say("handoff", f"{SIDECAR}/{GENERATORS} was already there and is the host's, so the generators' settings stay in {SIDECAR}/{TEMPLATE_GENERATORS}")
    else:
        reason = move_generators(host, stage, stage / GENERATORS, GENERATORS, dry)
        if reason:
            say("handoff", f"the generators' settings stay in {SIDECAR}/{TEMPLATE_GENERATORS}: {reason}")
        else:
            say_generators_update()
    say_inert_handoffs(stage)


def check_copied(stage, ref):
    """What copier must have left: no nested repository, and answers that record the pin."""
    if (stage / ".git").exists():
        raise Refused(5, f"{shown(stage / '.git')} appeared: a nested repository; remove it and never run just setup in a sidecar")
    answers = stage / ".copier-answers.yml"
    if not answers.is_file():
        raise Refused(5, f"copier left no {shown(answers)}")
    commit = answers_value(answers, "_commit")
    if commit != ref:
        say("handoff", f"copier recorded _commit: {commit}, not {ref}; a local template clone without the tag does that; the pin still names {ref}")
    say("scaffold", f"copier recorded _src_path: {answers_value(answers, '_src_path')} _commit: {commit}")


def patch_mkdocs(stage, facts, dry):
    """The site's and the repository's addresses, which the template builds from the project's name."""
    mkdocs = stage / "mkdocs.yml"
    if mkdocs.is_file():
        text = read(mkdocs)
        text = re.sub(r"^site_url:.*$", lambda _m: f"site_url: {facts['DOCS_URL']}", text, count=1, flags=re.M)
        text = re.sub(r"^repo_url:.*$", lambda _m: f"repo_url: {facts['REPO_URL']}", text, count=1, flags=re.M)
        write(mkdocs, text, dry)


def lint_the_file(project, dry):
    """Make the project's lint recipe read the schema file (LINT_FILE) where the template's reads its folder (LINT_FOLDER).

    Returns why it could not, or None once the recipe names the file.
    """
    justfile = project / "justfile"
    if not justfile.is_file():
        return f"there is no {shown(justfile)}"
    text = read(justfile)
    if LINT_FILE in text:
        say("scaffold", f"{shown(justfile)} already lints the schema file")
        return None
    if text.count(LINT_FOLDER) != 1:
        return f"{shown(justfile)} does not hold the line `{LINT_FOLDER}` once, so its lint recipe is not the one this skill knows"
    write(justfile, text.replace(LINT_FOLDER, LINT_FILE), dry)
    return None


def move_generators(host, project, dest, value, dry):
    """Move project/config.yaml to dest and name value in project/config.public.mk.

    Returns why it could not, or None once it is done (or, in a dry run,
    planned). It checks everything before it moves anything, so a refusal
    leaves both files as they were.
    """
    source = project / TEMPLATE_GENERATORS
    mk = project / PROJECT_CONFIG

    def rel(path):
        return shown(path) if _stage is not None and str(path).startswith(str(_stage)) else os.path.relpath(path, host).replace(os.sep, "/")

    if not source.is_file():
        return f"there is no {rel(source)}"
    if dest.exists() or dest.is_symlink():
        return f"{rel(dest)} already exists"
    if not mk.is_file():
        return f"there is no {rel(mk)}, whose {GENERATORS_VAR} names the file for every recipe"
    line = re.compile(rf'^{GENERATORS_VAR}="?{re.escape(TEMPLATE_GENERATORS)}"?[ \t]*$', re.M)
    text = read(mk)
    if not line.search(text):
        return f"{rel(mk)} does not set {GENERATORS_VAR}={TEMPLATE_GENERATORS}, so the recipes may not read that file"
    if dry:
        say("scaffold", f"would move {rel(source)} to {rel(dest)} and set {GENERATORS_VAR}={value} in {rel(mk)}")
        return None
    dest.parent.mkdir(parents=True, exist_ok=True)
    os.rename(source, dest)
    write(mk, line.sub(f"{GENERATORS_VAR}={value}", text, count=1), dry)
    say("scaffold", f"moved {rel(source)} to {rel(dest)}; {rel(mk)} sets {GENERATORS_VAR}={value}, which every recipe reads")
    return None


def say_generators_update():
    say("handoff", f"the generators' settings are {SIDECAR}/{GENERATORS}, the project's own: just update no longer changes them, so read the template's changelog for changes to its {TEMPLATE_GENERATORS} when the pin moves")


def repair_generators(host, dry):
    """--repair generators.yaml: move a finished project's config.yaml to .linkml/generators.yaml.

    The project is the sidecar, or a schema project at the host's root (made
    with linkml-project-copier or the older cookiecutter); --host names a
    project that sits anywhere else. A root project's file goes into
    .linkml/, beside whatever configuration files are already there.
    """
    if (host / SIDECAR / ".copier-answers.yml").is_file():
        project, value = host / SIDECAR, GENERATORS
    elif linkml_project(host):
        project, value = host, f"{SIDECAR}/{GENERATORS}"
    else:
        raise Refused(3, f"no sidecar and no LinkML schema project at {host}; --host names the project's directory")
    dest = host / SIDECAR / GENERATORS
    if dest.is_file() and not (project / TEMPLATE_GENERATORS).exists() and mk_value(project / PROJECT_CONFIG, GENERATORS_VAR) == value:
        say("scaffold", f"nothing to do: {GENERATORS_VAR}={value} already, and there is no {TEMPLATE_GENERATORS} beside it")
        return
    reason = move_generators(host, project, dest, value, dry)
    if reason:
        raise Refused(3, f"{reason}; nothing was moved")
    if not dry:
        say_generators_update()


def clashes(host, stage):
    """The staged paths .linkml/ already holds, relative to both; a name is enough, contents are never compared."""
    sidecar = host / SIDECAR
    if not sidecar.is_dir():
        return []
    found = []
    for path in sorted(stage.rglob("*")):
        rel = path.relative_to(stage)
        target = sidecar / rel
        if path.is_dir():
            # A folder that is a link would carry the files below it to wherever it leads.
            if target.is_symlink() or (target.exists() and not target.is_dir()):
                found.append(rel.as_posix())
        elif target.exists() or target.is_symlink():
            found.append(rel.as_posix())
    return found


def refuse_clashes(host, stage):
    found = clashes(host, stage)
    if found:
        more = ", ..." if len(found) > 8 else ""
        raise Refused(
            3,
            f"{SIDECAR}/ already holds {len(found)} of the files the sidecar writes ({', '.join(found[:8])}{more}); nothing was written to it. "
            "Move or rename them first; the scaffold never overwrites",
        )


def land(host, stage, dry):
    """Move the staged sidecar into .linkml/, around whatever is already there; a name both hold stops the move before it starts."""
    sidecar = host / SIDECAR
    if dry:
        say("scaffold", f"would move the staged files into {SIDECAR}/" + (" around the files already there" if sidecar.is_dir() else ""))
        return
    if not sidecar.exists():
        os.rename(stage, sidecar)
        return
    refuse_clashes(host, stage)
    for path in sorted(stage.rglob("*")):
        target = sidecar / path.relative_to(stage)
        if path.is_dir():
            target.mkdir(parents=True, exist_ok=True)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            os.replace(path, target)
    shutil.rmtree(stage)
    say("scaffold", f"moved the sidecar into {SIDECAR}/ around the files already there")


def say_inert_handoffs(sidecar):
    """The two hand-off lines about what the template left that the host ignores; a dry run counts nothing."""
    if sidecar is None:
        count = "the"
    else:
        inert = [p for p in (sidecar / ".github").rglob("*") if p.is_file()] if (sidecar / ".github").is_dir() else []
        if (sidecar / ".pre-commit-config.yaml").is_file():
            inert.append(sidecar / ".pre-commit-config.yaml")
        count = str(len(inert))
    say("handoff", f"{count} inert file(s) under .linkml/.github/ and .pre-commit-config.yaml (GitHub and pre-commit read the root only); the hoisted workflow is Step 5")
    say("handoff", "CODE_OF_CONDUCT.md and CONTRIBUTING.md under .linkml/ are the template's copies; the host's own govern")


def recipes(project):
    """The text of project.justfile, or nothing when the project has none."""
    path = project / RECIPES
    return read(path) if path.is_file() else ""


def append_block(project, block, dry):
    """A block of recipes at the end of project.justfile."""
    write(project / RECIPES, recipes(project).rstrip("\n") + "\n\n" + block, dry)


def append_doorway_recipe(sidecar, facts, dry):
    if MARKER in recipes(sidecar):
        say("scaffold", f"{RECIPES} already carries the doorway recipe")
        return
    append_block(sidecar, render(read(TEMPLATES / "project.justfile.append"), facts), dry)


def earlier_merged(text):
    """Where the text holds a merged recipe an earlier release wrote, whatever slug it was written with."""
    for block in EARLIER_MERGED:
        found = re.search(re.escape(block.rstrip("\n")).replace("<PROJ_SLUG>", "[a-z0-9_-]+") + "$", text, re.M)
        if found:
            return found
    return None


def merged_state(project):
    """The project's merged recipe against this skill's: missing, current, earlier (one an earlier release wrote) or other."""
    text = recipes(project)
    if read(TEMPLATES / MERGED_RECIPE) in text.rstrip("\n") + "\n":
        return "current"
    if earlier_merged(text):
        return "earlier"
    justfile = read(project / "justfile") if (project / "justfile").is_file() else ""
    own = re.search(r"^@?merged(?![\w-])(?!\s*:=)[^\n]*:", text + "\n" + justfile, re.M)
    return "other" if own or MERGED_MARKER in text else "missing"


def takes_merged_recipe(project):
    """Whether the project's justfile imports project.justfile and sets each name the merged recipe reads. Without the import the recipe never runs; without a name it reads, just stops at every recipe."""
    justfile = read(project / "justfile") if (project / "justfile").is_file() else ""
    return RECIPES in justfile and all(re.search(rf"^{name}\s*:=", justfile, re.M) for name in ("dest", "schema_name", "source_schema_path"))


def lay_merged_recipe(project, dry):
    """The merged recipe, which writes the import-free file a release attaches: added where there is none, and put in the place of one an earlier release wrote."""
    state = merged_state(project)
    block = read(TEMPLATES / MERGED_RECIPE)
    if state == "current":
        say("scaffold", f"{RECIPES} already carries the merged recipe")
    elif state == "missing":
        append_block(project, block, dry)
    elif state == "earlier":
        text = recipes(project)
        found = earlier_merged(text)
        say("scaffold", f"the merged recipe of {RECIPES} is one an earlier release of this skill wrote; this skill's replaces it")
        write(project / RECIPES, text[: found.start()] + block.rstrip("\n") + text[found.end() :], dry)
    else:
        say("scaffold", "the merged recipe is neither this skill's nor one an earlier release wrote (an edit, the project's own, or a later release's), so it is left alone; take it out first to have this skill's")


# ---- the root layout -------------------------------------------------------


def git_top(host):
    """The top level of the git work tree the host is in, or None outside one."""
    try:
        done = subprocess.run(["git", "-C", str(host), "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    except OSError:
        return None
    top = done.stdout.strip()
    return Path(top).resolve() if done.returncode == 0 and top else None


def not_empty(host):
    """What keeps the folder from counting as empty (EMPTY_OK), as names; none means the root layout."""
    found = []
    for path in sorted(host.iterdir()):
        name = path.name
        if name.startswith(STAGING_PREFIX) or name in EMPTY_OK:
            continue
        if name == ".github" and path.is_dir() and not any((path / n).exists() for n in ("workflows", "dependabot.yml")):
            continue
        found.append(name + ("/" if path.is_dir() else ""))
    return found


def preseed_root(stage, facts, dry):
    """At the root the skill pre-seeds the dummy and its preflight, in .linkml/ beside the generators' settings; the template's README, docs and license stand."""
    preseed_dummy(stage, facts, dry)
    write(stage / SIDECAR / "scripts" / "linkml-preflight.sh", read(TEMPLATES / "scripts" / "linkml-preflight.sh"), dry, 0o755)


def after_copy_root(host, stage, facts, ref, dry):
    """At the root only the site's addresses, the merged recipe and the generators' settings change; the rest is the template's."""
    if dry:
        say("scaffold", f"would check .copier-answers.yml, patch mkdocs.yml, append the merged recipe, move {TEMPLATE_GENERATORS} to {SIDECAR}/{GENERATORS}")
        return
    check_copied(stage, ref)
    patch_mkdocs(stage, facts, dry)
    lay_merged_recipe(stage, dry)
    if (host / SIDECAR / GENERATORS).exists():
        say("handoff", f"{SIDECAR}/{GENERATORS} was already there and is the host's, so the generators' settings stay in {TEMPLATE_GENERATORS}")
        return
    reason = move_generators(host, stage, stage / SIDECAR / GENERATORS, f"{SIDECAR}/{GENERATORS}", dry)
    if reason:
        say("handoff", f"the generators' settings stay in {TEMPLATE_GENERATORS}: {reason}")
    else:
        say_generators_update()


def template_keeps(rel, slug):
    """Whether copier leaves a file of this name alone when the folder already holds it (`_skip_if_exists`)."""
    return rel in TEMPLATE_KEEPS or rel.startswith(tuple(p.format(slug=slug) for p in TEMPLATE_KEEPS_UNDER))


def merged_gitignore(host_text, template_text):
    """The folder's .gitignore with each line of the template's it lacks appended; None when it lacks none."""
    have = {line.strip() for line in host_text.splitlines()}
    add = [line for line in template_text.splitlines() if line.strip() and not line.lstrip().startswith("#") and line.strip() not in have]
    if not add:
        return None
    return host_text.rstrip("\n") + "\n\n# From linkml-project-copier's .gitignore, added by linkml-sidecar.\n" + "\n".join(add) + "\n"


def land_root(host, stage, facts, dry):
    """Move the staged project into the root: the folder's README and license stay, its .gitignore gains the template's lines, and any other name both hold stops the move before it starts."""
    if dry:
        say("scaffold", "would move the staged project into the root, keeping a README or license already there and adding the template's lines to a .gitignore already there")
        return
    keep, clash, gitignore = [], [], None
    for path in sorted(stage.rglob("*")):
        rel = path.relative_to(stage).as_posix()
        target = host / rel
        if path.is_dir():
            if target.is_symlink() or (target.exists() and not target.is_dir()):
                clash.append(rel)
            continue
        if not (target.exists() or target.is_symlink()):
            continue
        if rel == ".gitignore" and target.is_file() and not target.is_symlink():
            gitignore = merged_gitignore(read(target), read(path))
        elif template_keeps(rel, facts["PROJ_SLUG"]):
            keep.append(rel)
        else:
            clash.append(rel)
    if clash:
        more = ", ..." if len(clash) > 8 else ""
        raise Refused(3, f"the folder already holds {len(clash)} of the files the project writes ({', '.join(clash[:8])}{more}); nothing was written. Move or rename them first; the scaffold never overwrites")
    for rel in keep:
        (stage / rel).unlink()
        say("handoff", f"kept the folder's own {rel}; copier keeps it too, so the template's was not written")
    other = next((n for n in ("README", "README.rst", "README.txt", "README.adoc") if (host / n).is_file()), None)
    if other and not (host / "README.md").exists() and (stage / "README.md").is_file():
        (stage / "README.md").unlink()
        say("handoff", f"kept the folder's own {other}; the template's README.md was not written beside it")
    if (host / ".gitignore").is_file() and (stage / ".gitignore").is_file():
        (stage / ".gitignore").unlink()
        if gitignore is not None:
            write(host / ".gitignore", gitignore, dry)
    for path in sorted(stage.rglob("*")):
        target = host / path.relative_to(stage)
        if path.is_dir():
            target.mkdir(parents=True, exist_ok=True)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            os.replace(path, target)
    shutil.rmtree(stage)
    say("scaffold", "moved the project into the root")


def root_handoff(host, facts, had_git, below, dry):
    """What a person needs to know about a project laid at the root, and the next step, which depends on whether git is there yet."""
    slug = facts["PROJ_SLUG"]
    say("handoff", f"root project {'would be ' if dry else ''}laid down: the schema is src/{slug}/schema/{slug}.yaml, a dummy that linkml-author replaces")
    if facts["LICENSE_FILE"]:
        say("handoff", f"the folder's {facts['LICENSE_FILE']} is the project's license; pyproject.toml records LICENSE_ID={facts['LICENSE_ID']}")
    else:
        say("handoff", f"the template wrote LICENSE for {facts['LICENSE_ID']}")
    on = [name for name in ROOT_SWITCHES if facts[name] == "true"]
    say("handoff", f"PyPI publishing {'on' if 'GH_ACTION_PYPI' in on else 'off'}, the docs preview {'on' if 'GH_ACTION_DOCS_PREVIEW' in on else 'off'} (GH_ACTION_PYPI, GH_ACTION_DOCS_PREVIEW)")
    if below:
        say("handoff", "this folder is below its repository's root, so the template's workflows in .github/workflows/ are inert here")
    else:
        say("handoff", "the template's workflows in .github/workflows/ run the gate on pushes to main and on pull requests, and deploy the docs from main; they pin actions by tag, not by commit")
    if (host / ".lokf").is_dir():
        say("handoff", ".lokf/ is a KTL knowledge bundle, which KTL maintains; nothing was written there. ktl-librarian builds its domain vocabulary from published schemas")
    if had_git:
        say("next", "just install && just lint && just test, then commit the project")
    else:
        say("next", "no git yet: add any agent folder here (.claude/, .agents/) to .gitignore, since just setup commits everything with git add .")
        say("handoff", "the template's workflows run on main: if git names the first branch otherwise, git branch -m main after just setup")
        say("next", "just setup   # git init, install, the first commit, gen-project and gen-doc; then just lint && just test")


# ---- root pointers ---------------------------------------------------------


def host_text(path, lacks):
    """A host file a pointer goes into, as text. None, with a hand-off line, when it is a link this run does not write through or is not UTF-8."""
    reason = unsafe(path)
    if reason is None:
        try:
            return read(path)
        except NotText:
            reason = f"{shown(path)} is not UTF-8 text"
    say("handoff", f"{reason}; it was left alone, so {lacks}")
    return None


def refuse_unwritable(path, why):
    """Stop before anything is written when a host file the run must edit is a link it does not write through, or is not UTF-8."""
    reason = unsafe(path)
    if reason is None and path.is_file():
        try:
            read(path)
        except NotText:
            reason = f"{shown(path)} is not UTF-8 text"
    if reason:
        raise Refused(3, f"{reason}, and {why}")


def readme_aside(host, facts, dry):
    readme = host / "README.md"
    if not readme.is_file():
        say("scaffold", "no README.md at the root; no aside added (never invent one)")
        return
    text = host_text(readme, "the README has no aside that names the sidecar")
    if text is None:
        return
    if SIDECAR + "/" in text:
        say("scaffold", "README.md already names .linkml/; left alone")
        return
    aside = render(read(TEMPLATES / "readme-for-schema.md"), facts).rstrip("\n") + "\n"
    lines = text.split("\n")
    at = first_section(lines)
    if at is None:
        new = text.rstrip("\n") + "\n\n" + aside
    elif at == 0:
        new = aside + "\n" + text
    else:
        new = "\n".join(lines[:at]).rstrip("\n") + "\n\n" + aside + "\n" + "\n".join(lines[at:])
    write(readme, new, dry)


def first_section(lines):
    """The index of the first `## ` heading outside a fenced code block, or None."""
    fence = None
    for i, line in enumerate(lines):
        stripped = line.lstrip()
        if fence is None and (stripped.startswith("```") or stripped.startswith("~~~")):
            fence = stripped[:3]
            continue
        if fence is not None:
            if stripped.startswith(fence):
                fence = None
            continue
        if line.startswith("## "):
            return i
    return None


def llms_pointer(host, facts, dry):
    llms = host / "llms.txt"
    section = "llms-section.md"
    if not llms.is_file():
        if llms.is_symlink() or llms.exists():
            say("handoff", f"{shown(llms)} is not a file ({'a link that points at nothing' if llms.is_symlink() else 'a folder'}); it was left alone, so llms.txt has no section that names the sidecar")
            return
        text = render(read(TEMPLATES / "llms.txt"), facts).rstrip("\n") + "\n\n" + render(read(TEMPLATES / section), facts)
        write(llms, text, dry)
        return
    text = host_text(llms, "llms.txt has no section that names the sidecar")
    if text is None:
        return
    if SIDECAR + "/" in text:
        say("scaffold", "llms.txt already names .linkml/; left alone")
        return
    write(llms, text.rstrip("\n") + "\n\n" + render(read(TEMPLATES / section), facts), dry)


def doorway(host, facts, dry):
    link = host / DOORWAY
    target = facts["SCHEMA_FOLDER"]
    if link.is_symlink():
        current = os.readlink(link)
        if current == target:
            say("scaffold", f"{DOORWAY} -> {target} already present")
        else:
            say("handoff", f"{DOORWAY} links elsewhere ({current}); left alone")
        return
    if link.exists():
        say("handoff", f"{DOORWAY} exists and is not a link; left alone")
        return
    say("scaffold", f"{'would link' if dry else 'link'} {DOORWAY} -> {target}")
    if dry:
        return
    try:
        os.symlink(target, link, target_is_directory=True)
    except OSError as exc:
        say("handoff", f"could not create the {DOORWAY} link ({exc}); on Windows: mklink /J {DOORWAY} {facts['SCHEMA_FOLDER_WIN']}")


def gitignore_lines(host, dry, with_doorway=True):
    path = host / ".gitignore"
    text = read(path) if path.is_file() else ""
    have = {line.strip().lstrip("/").rstrip("/") for line in text.split("\n")}
    wanted = (f"{SIDECAR}/", DOORWAY) if with_doorway else (f"{SIDECAR}/",)
    add = [line for line in wanted if line.rstrip("/") not in have]
    if not add:
        say("scaffold", ".gitignore already names the sidecar and the doorway" if with_doorway else ".gitignore already names the sidecar")
        return
    block = "\n# The LinkML schema sidecar is kept out of git on this host (linkml-sidecar Step 0).\n" + "\n".join(add) + "\n"
    write(path, (text.rstrip("\n") + "\n" if text else "") + block.lstrip("\n"), dry)


def pointers(host, facts, gitignored, dry, adopted=False):
    """The root pointers; an adopted schema is already visible where it is, so it gets none of the three."""
    if adopted:
        say("handoff", f"no README aside, llms.txt section or {DOORWAY} doorway: the schema is already visible at {facts['SCHEMA_FILE']}; mention {SIDECAR}/'s recipes where the host documents the schema")
    else:
        readme_aside(host, facts, dry)
        llms_pointer(host, facts, dry)
        doorway(host, facts, dry)
    if gitignored:
        gitignore_lines(host, dry, with_doorway=not adopted)
    say("handoff", f"exclude {SIDECAR}/ and {DOORWAY}/ from any repo-wide Markdown, spelling or link check the host runs; the same files would be processed twice")


def adoption_handoff(host, facts):
    """What an adopted schema's sidecar still needs from a person."""
    say("handoff", f"no example data was laid down: add one valid example per class under {SIDECAR}/tests/data/valid/ (and counter-examples under invalid/)")
    # At the root the schema's folder is the repository, so the workflow is told the files, not a folder.
    paths = f"\"{facts['SCHEMA_FILE']}\" and each module it imports" if facts["SCHEMA_DIR"] == "." else f"\"{facts['SCHEMA_DIR']}/**\""
    say("handoff", f"Step 5's workflow runs on {SIDECAR}/** only; add {paths} to both paths lists of .github/workflows/linkml-sidecar.yaml so a schema edit runs the gate")
    say("handoff", f"just lint reads {facts['SCHEMA_FILE']} and the modules it imports: the lint line of {SIDECAR}/justfile names the file, where the template's names the folder, so a schema file that nothing imports is not linted")


# ---- repair ----------------------------------------------------------------


def owned_path(host, target):
    """A --repair argument as a path inside .linkml/, whether it was given from there, from the host's root, or in full."""
    rel = target.replace("\\", "/")
    if os.path.isabs(rel):
        rel = os.path.relpath(rel, host).replace("\\", "/")
    rel = os.path.normpath(rel).replace("\\", "/")
    return rel[len(SIDECAR) + 1 :] if rel.startswith(SIDECAR + "/") else rel


def text_hash(data):
    """The sha256 of a text file's bytes with LF line endings."""
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def preflight_state(host):
    """The host's copy of the preflight against this skill's: missing, current, earlier (a copy an earlier release wrote) or other."""
    path = host / SIDECAR / PREFLIGHT
    if not path.is_file():
        return "missing"
    found = text_hash(path.read_bytes())
    if found == text_hash((TEMPLATES / PREFLIGHT).read_bytes()):
        return "current"
    return "earlier" if found in EARLIER_PREFLIGHTS else "other"


def repair_preflight(host, dry):
    """--repair scripts/linkml-preflight.sh, in a sidecar or a root project: write a missing copy, and replace one an earlier release of this skill wrote.

    Any other copy that differs is somebody's edit, or a later release's, and
    is refused as every edited file is.
    """
    if not (host / SIDECAR / ".copier-answers.yml").is_file() and not linkml_project(host):
        raise Refused(3, f"no sidecar and no LinkML schema project at {host}; --host names the project's directory")
    path = host / SIDECAR / PREFLIGHT
    reason = unsafe(path)
    if reason:
        raise Refused(3, f"{reason}; --repair writes nothing through a link, so remove the link first")
    state = preflight_state(host)
    if state == "current":
        say("scaffold", f"{shown(path)} is as this skill writes it; nothing to do")
        return
    if state == "other":
        raise Refused(3, f"{shown(path)} is neither this skill's copy nor one an earlier release wrote: an edit, or a later release's copy; move it aside first, or run the newer skill")
    if state == "earlier":
        say("scaffold", f"{shown(path)} is a copy an earlier release of this skill wrote; this skill's replaces it")
    write(path, read(TEMPLATES / PREFLIGHT), dry, 0o755)


def repair(host, facts, target, dry):
    rel = owned_path(host, target)
    slug = facts["PROJ_SLUG"]
    adopted = is_adopted(facts)
    if rel == RECIPES:
        if not adopted:
            append_doorway_recipe(host / SIDECAR, facts, dry)
        lay_merged_recipe(host / SIDECAR, dry)
        return
    if rel == "justfile" and adopted:
        # The one line of the template's justfile this skill changes, for a sidecar an earlier release laid, or after an update brought the template's line back.
        reason = lint_the_file(host / SIDECAR, dry)
        if reason:
            raise Refused(3, f"{reason}; nothing was changed")
        return
    for template, dest in OWNED:
        if dest == rel:
            text = render(read(TEMPLATES / template), facts)
            if adopted and dest == "README.md":
                text = outside_readme(text, facts, adopted)
            restore(host / SIDECAR / dest, text, dry, 0o755 if dest.endswith(".sh") else None)
            return
    if adopted and rel == f"src/{slug}/schema/README.md":
        restore(host / SIDECAR / rel, render(read(TEMPLATES / "linkml" / "schema-folder-README.md"), facts), dry)
        return
    for path in dummy_files():
        rel_t = path.relative_to(TEMPLATES / "linkml" / "schema" / "plain")
        dest = f"src/{slug}/schema/{slug}.yaml" if rel_t.name == "schema.yaml" else rel_t.as_posix()
        if dest == rel and not (adopted and dest != "tests/test_data.py"):
            restore(host / SIDECAR / dest, render(read(path), facts), dry)
            return
    if rel == "LICENSE":
        target_path = host / SIDECAR / "LICENSE"
        reason = unsafe(target_path)
        if reason:
            raise Refused(3, f"{reason}; --repair writes nothing through a link, so remove the link first")
        source = license_source(host)
        if target_path.is_file():
            # A license is compared by its bytes, since a host's may be in any encoding; a line ending alone does not count as a difference.
            wanted = source.read_bytes() if source else render(read(TEMPLATES / "linkml" / "LICENSE.missing"), facts).encode("utf-8")
            kept(target_path, target_path.read_bytes().replace(b"\r\n", b"\n") == wanted.replace(b"\r\n", b"\n"))
        else:
            preseed_license_only(host, facts, dry)
        return
    raise Refused(2, f"{target} is not a file this skill owns (the preflight, README.md, docs/index.md, docs/about.md, LICENSE, the dummy schema and its tests, project.justfile's doorway and merged recipes, an adopted schema's lint line in justfile, or {GENERATORS}, which moves {TEMPLATE_GENERATORS}); a template-owned file comes back from git history (git restore)")


def preseed_license_only(host, facts, dry):
    source = license_source(host)
    if source:
        say("scaffold", f"{'would copy' if dry else 'copy'} {source.name} to {SIDECAR}/LICENSE")
        if not dry:
            shutil.copyfile(source, host / SIDECAR / "LICENSE")
    else:
        write(host / SIDECAR / "LICENSE", render(read(TEMPLATES / "linkml" / "LICENSE.missing"), facts), dry)


# ---- check and update ------------------------------------------------------


def finished(host):
    """The finished project a run works on: (its folder, "sidecar" or "root")."""
    if (host / SIDECAR / ".copier-answers.yml").is_file():
        return host / SIDECAR, "sidecar"
    answers = host / ".copier-answers.yml"
    if answers.is_file() and (PROJECT_TEMPLATE in answers_value(answers, "_src_path") or (host / PROJECT_CONFIG).is_file()):
        return host, "root"
    if linkml_project(host):
        raise Refused(3, f"{host} holds a LinkML project that copier did not make (no .copier-answers.yml), so it records no template version to check or update")
    raise Refused(3, f"no sidecar and no schema project at the root of {host}; --host names the repository")


def sidecar_facts(host, ref):
    """What a finished sidecar records, with its places worked out. The layout linkml-sidecar 0.5.0 left, with the schema in .lokf/, is refused."""
    facts = facts_from_sidecar(host, ref)
    validate_light(facts)
    if facts.get("SCHEMA_DIR", "").startswith(".lokf/"):
        raise Refused(
            2,
            f"the sidecar's schema is in {facts['SCHEMA_DIR']}/, as linkml-sidecar 0.5.0 laid it out; a LinkML project keeps its schema in "
            f"{SIDECAR}/src/{facts['PROJ_SLUG']}/schema/, outside the KTL bundle, so move it back first (references/layouts.md)",
        )
    place_schema(facts)
    return facts


def version_of(tag):
    m = re.match(r"^v?(\d+)\.(\d+)\.(\d+)$", tag or "")
    return tuple(int(n) for n in m.groups()) if m else None


def template_state(recorded, ref):
    """Where the template version a project records stands against the pin: at, behind, ahead, or unknown when either is not a released version."""
    if recorded == ref:
        return "at"
    have, want = version_of(recorded), version_of(ref)
    if have is None or want is None:
        return "unknown"
    return "behind" if have < want else "ahead" if have > want else "at"


def check(host, ref):
    """--check: say how a finished project differs from what this skill lays down now. Nothing is written.

    Each fact is a hand-off line, and each thing this skill can put right is
    a next line with the option that does it.
    """
    project, kind = finished(host)
    facts = sidecar_facts(host, ref) if kind == "sidecar" else None
    where = f"the sidecar in {SIDECAR}/" if kind == "sidecar" else "the project at the root"
    say("scaffold", f"checking {where} against this skill, which pins the template at {ref}; nothing is written")
    todo = []
    try:
        recorded = plain_answers(project / ".copier-answers.yml").get("_commit") or ""
        state = template_state(recorded, ref)
    except Refused as exc:
        recorded, state = "", "unread"
        say("handoff", f"template: {exc}; --update refuses the project as it is")
    if state == "unread":
        pass
    elif state == "at":
        say("handoff", f"template: at the pin ({ref})")
    elif state == "behind" and recorded in KNOWN_TAGS:
        say("handoff", f"template: {recorded}, behind the pin ({ref})")
        todo.append("--update")
    elif state == "behind":
        say("handoff", f"template: {recorded}, behind the pin ({ref}); this skill lists no commit for that version, so --update refuses it. just update is the template's own way, and nothing checks the tag it moves to")
    elif state == "ahead":
        say("handoff", f"template: {recorded}, ahead of the pin ({ref}); this skill has not read that version, and a newer release of it may pin it")
    else:
        say("handoff", f"template: the answers record {recorded or 'no version'}, which is no released tag, so nothing says where it stands against {ref}")
    pre = preflight_state(host)
    if pre == "current":
        say("handoff", f"preflight: {SIDECAR}/{PREFLIGHT} is this skill's copy")
    elif pre == "other":
        say("handoff", f"preflight: {SIDECAR}/{PREFLIGHT} is neither this skill's copy nor one an earlier release wrote (an edit, or a later release's); --repair leaves it alone")
    else:
        say("handoff", f"preflight: {SIDECAR}/{PREFLIGHT} is {'missing' if pre == 'missing' else 'a copy an earlier release of this skill wrote'}")
        todo.append(f"--repair {PREFLIGHT}")
    if (project / TEMPLATE_GENERATORS).is_file() and mk_value(project / PROJECT_CONFIG, GENERATORS_VAR) == TEMPLATE_GENERATORS:
        say("handoff", f"generators: the settings are still in {TEMPLATE_GENERATORS}; --repair {GENERATORS} moves them to {SIDECAR}/{GENERATORS}, once a person agrees")
    elif (project / TEMPLATE_GENERATORS).is_file():
        say("handoff", f"generators: a {TEMPLATE_GENERATORS} sits beside the {GENERATORS} the recipes read; compare the two, then delete it")
    lacking = []
    if kind == "sidecar":
        lacking, more = check_sidecar(host, project, facts)
        todo += more
    merged = merged_state(project)
    if merged == "missing" and takes_merged_recipe(project):
        lacking.append("merged")
    if lacking:
        say("handoff", f"recipes: {RECIPES} lacks the {' and the '.join(lacking)} recipe")
    if merged == "earlier":
        say("handoff", f"recipes: the merged recipe of {RECIPES} is one an earlier release of this skill wrote")
    elif merged == "other":
        say("handoff", "recipes: the merged recipe is neither this skill's nor one an earlier release wrote (an edit, the project's own, or a later release's); --repair leaves it alone")
    if lacking or merged == "earlier":
        todo.append(f"--repair {RECIPES}")
    for option in todo:
        say("next", f"linkml-scaffold.sh {option}")
    if not todo:
        say("scaffold", "nothing to do: this skill would write nothing here")


def check_sidecar(host, project, facts):
    """The part of --check only a sidecar has: the files this skill lays down there. Returns the recipe project.justfile lacks, and the options that put the rest right."""
    slug = facts["PROJ_SLUG"]
    adopted = is_adopted(facts)
    todo = []
    wanted = [dest for _, dest in OWNED if dest != PREFLIGHT] + ["LICENSE", "tests/test_data.py"]
    wanted.append(f"src/{slug}/schema/README.md" if adopted else f"src/{slug}/schema/{slug}.yaml")
    missing = [rel for rel in wanted if not (project / rel).is_file()]
    if missing:
        say("handoff", f"missing: {', '.join(missing)}")
        todo += [f"--repair {shlex.quote(rel)}" for rel in missing]
    source = host_license(host)
    ours = project / "LICENSE"
    if source and ours.is_file() and ours.read_bytes().replace(b"\r\n", b"\n") != source.read_bytes().replace(b"\r\n", b"\n"):
        say("handoff", f"license: {SIDECAR}/LICENSE differs from the host's {source.name}; delete it and --repair LICENSE copies the host's again")
    justfile = read(project / "justfile") if (project / "justfile").is_file() else ""
    if adopted and LINT_FOLDER in justfile:
        say("handoff", f"lint: the lint line of {SIDECAR}/justfile names the schema's folder, so just lint reads every YAML file below {facts['SCHEMA_FOLDER']}/")
        todo.append("--repair justfile")
    return ["doorway"] if not adopted and MARKER not in recipes(project) else [], todo


def changed_paths(host, rel):
    """The paths under rel, from the host, that differ from what is committed, or that git does not track and does not ignore."""
    paths = set()
    for cmd in (["diff", "--name-only", "--relative", "-z", "HEAD", "--", rel], ["ls-files", "-z", "--others", "--exclude-standard", "--", rel]):
        code, out, _err = run_tool(["git", "-C", str(host)] + cmd, timeout=60)
        if code == 0:
            paths.update(path for path in out.split("\0") if path)
    return sorted(paths)


def update(host, given, ref, sha, dry, skip):
    """--update: move a finished project's template to the pin with copier update.

    Copier renders the recorded version and the pinned one, and carries the
    project's own changes from the first to the second. It takes the
    template's address and the recorded version from the answers file, so
    that file is read here as copier reads it (plain_answers). The template
    is then fetched once, into a repository of this run's own. Both versions
    are checked there, the pinned tag against the pinned commit and the
    recorded tag against the commit this skill lists for it, and copier is
    made to read that copy, with its git kept off the network. Copier wants
    the project committed and unchanged, and so does a person who is to read
    the diff.
    """
    project, kind = finished(host)
    where = f"{SIDECAR}/" if kind == "sidecar" else "the root"
    rel = SIDECAR if kind == "sidecar" else "."
    answers = project / ".copier-answers.yml"
    told = plain_answers(answers)
    recorded = told.get("_commit") or ""
    state = template_state(recorded, ref)
    if state == "at":
        say("scaffold", f"nothing to do: the template in {where} is at the pin ({ref}); --check says what else this skill would put right")
        return
    if state == "ahead":
        raise Refused(3, f"the answers record {recorded}, ahead of this skill's pin ({ref}); copier does not move a project back, and a newer release of this skill may pin that version")
    if state == "unknown" or recorded not in KNOWN_TAGS:
        raise Refused(
            3,
            f"the answers record {recorded or 'no version'}, and this skill lists no commit for it, so it cannot check what copier would render again; "
            "just update is the template's own way, and nothing checks the tag it moves to",
        )
    facts = sidecar_facts(host, ref) if kind == "sidecar" else None
    if git_top(host) is None:
        raise Refused(3, f"{host} is in no git repository, and copier update tells the project's changes from the template's by what is committed")
    code, out, _err = run_tool(["git", "-C", str(host), "ls-tree", "--name-only", "HEAD", "--", posixpath.normpath(f"{rel}/.copier-answers.yml")], timeout=60)
    if code != 0 or not out.strip():
        raise Refused(3, f"the project in {where} is not in git (ignored, or not yet committed), so copier has nothing to tell its changes from the template's by; commit it first")
    dirty = changed_paths(host, rel)
    if dirty:
        more = ", ..." if len(dirty) > 5 else ""
        raise Refused(3, f"{len(dirty)} path(s) under {where} differ from what is committed ({', '.join(dirty[:5])}{more}); commit or stash them first, so the update's diff holds nothing else")
    src = told.get("_src_path")
    if not src:
        raise Refused(3, f"{where}.copier-answers.yml records no _src_path as one plain string on its line, so nothing says which template copier would read")
    src = checked_source(src, named="the _src_path the answers record")
    if given and given != src:
        say("handoff", f"LINKML_TEMPLATE_SRC is not used by --update: copier reads the template from the address the answers record ({src})")
    say("scaffold", f"update {where} from {recorded} to {ref}; template {src}")
    data = ["--data-file", "ANSWERS"] if kind == "sidecar" else []
    work, answers_path, reading = None, None, {}
    try:
        if skip:
            _source, commit = check_pin(project, src, ref, sha, True)
        else:
            work = Path(tempfile.mkdtemp(prefix="linkml-template-"))
            copy = fetch_template(project, src, work)
            _source, commit = check_pin(project, src, ref, sha, False, copy)
            check_recorded(project, src, recorded, copy)
            reading = read_only_from(copy, project, src, work)
            say("scaffold", "the template was fetched once, into a copy of this run's own: copier reads both versions there, and its git is kept off the network")
        cmd = copier_command() + ["update", "--trust", "--defaults", "--vcs-ref", commit, *data, "--quiet"]
        say("scaffold", f"{'would run' if dry else 'run'} in {project}: {' '.join(shlex.quote(c) for c in cmd)}")
        if dry:
            return
        if data:
            with tempfile.NamedTemporaryFile("w", suffix=".yml", prefix="linkml-answers-", delete=False, encoding="utf-8") as handle:
                handle.write(SIDECAR_ANSWERS)
                answers_path = handle.name
            cmd[cmd.index("ANSWERS")] = answers_path
        try:
            code, out, err = run_tool(cmd, cwd=str(project), timeout=COPIER_TIMEOUT, env=reading)
        except subprocess.TimeoutExpired:
            raise Refused(4, f"copier ran for {COPIER_TIMEOUT} s and was stopped; what it had written stays, and git restore brings the project back")
        except OSError as exc:
            raise Refused(2, f"copier could not be run ({cmd[0]}: {exc.strerror or exc}); install uv, or point LINKML_COPIER at a copier that runs")
    finally:
        if answers_path:
            os.unlink(answers_path)
        if work is not None:
            remove_tree(work)
    if code != 0:
        raise Refused(4, f"copier failed ({code}): {(err or out).strip()[-2000:]}; git restore brings back what it changed")
    for line in (out + err).splitlines():
        if line.strip():
            say("scaffold", f"copier: {line.rstrip()}")
    after_update(host, project, kind, facts, recorded, ref, src)


def after_update(host, project, kind, facts, recorded, ref, src):
    """Put right what an update takes from this skill's own files, and say what is left for a person."""
    where = f"{SIDECAR}/" if kind == "sidecar" else "the root"
    rel = SIDECAR if kind == "sidecar" else "."
    try:
        told = plain_answers(project / ".copier-answers.yml")
    except Refused:
        told = {"_commit": answers_value(project / ".copier-answers.yml", "_commit"), "_src_path": src}
    now = told.get("_commit") or ""
    if now != ref:
        say("handoff", f"copier recorded _commit: {now or 'nothing'}, not {ref}; read {where}.copier-answers.yml before going on")
    if told.get("_src_path") != src:
        say("handoff", f"copier recorded another _src_path than the one this run checked; read {where}.copier-answers.yml before going on")
    if kind == "sidecar":
        if not (project / "LICENSE").exists():
            # The template does not write a LICENSE once the answers name an existing license file, so copier removes the one it wrote before.
            say("scaffold", f"copier removed {SIDECAR}/LICENSE: the pinned template writes none beside a license file the answers name; the host's is copied again")
            preseed_license_only(host, facts, False)
        justfile = project / "justfile"
        if is_adopted(facts) and justfile.is_file() and LINT_FOLDER in read(justfile):
            reason = lint_the_file(project, False)
            if reason:
                say("handoff", f"the lint recipe reads the schema's folder again: {reason}")
    if preflight_state(host) in ("missing", "earlier"):
        repair_preflight(host, False)
    if merged_state(project) in ("missing", "earlier"):
        lay_merged_recipe(project, False)
    if (project / TEMPLATE_GENERATORS).is_file() and (host / SIDECAR / GENERATORS).is_file():
        say("handoff", f"copier brought {TEMPLATE_GENERATORS} back beside the {GENERATORS} the recipes read: carry over what the template changed, then delete it")
    changed = changed_paths(host, rel)
    unresolved = []
    for path in changed:
        file = host / path
        if path.endswith(".rej"):
            unresolved.append(path)
        elif file.is_file() and not file.is_symlink():
            with open(file, "rb") as handle:
                if b"\n<<<<<<< " in b"\n" + handle.read(1048576):
                    unresolved.append(path)
    say("handoff", f"the template in {where} moved from {recorded} to {ref}: {len(changed)} path(s) changed, and nothing is committed")
    if unresolved:
        more = ", ..." if len(unresolved) > 8 else ""
        say("handoff", f"{len(unresolved)} path(s) hold a conflict between the project's change and the template's ({', '.join(unresolved[:8])}{more}); resolve each before the gate")
    say("handoff", "--update moves the template only; uv lock --upgrade-package linkml-runtime --upgrade-package linkml, run in the project, moves linkml itself, as the template's own update recipe does")
    just = f"just --justfile {SIDECAR}/justfile" if kind == "sidecar" else "just"
    say("next", f"{just} install && {just} lint && {just} test")
    say("next", f"git diff -- {rel}   # read it, then commit it with uv.lock and .copier-answers.yml")


# ---- main ------------------------------------------------------------------


def main(argv=None):
    global _stage, _label, _host
    parser = argparse.ArgumentParser(description="lay down a LinkML schema project: at the root of an empty folder, else a .linkml/ sidecar")
    parser.add_argument("--host", default=".", help="the repository root (default: the current directory)")
    parser.add_argument(
        "--layout",
        choices=["auto", "root", "sidecar"],
        default="auto",
        help="root: the project is the repository, schema in src/; sidecar: .linkml/ beside the code (default: root when the folder is empty)",
    )
    parser.add_argument("--dry-run", action="store_true", help="print every action; write nothing")
    parser.add_argument("--gitignored", action="store_true", help="the host keeps .linkml/ out of git: add it and the doorway to .gitignore")
    parser.add_argument("--pointers-only", action="store_true", help="re-add the root pointers to a finished sidecar")
    parser.add_argument("--repair", metavar="PATH", help="restore one missing skill-owned file of a finished sidecar; scripts/linkml-preflight.sh and project.justfile also replace what an earlier release wrote, and generators.yaml moves a finished project's config.yaml there")
    parser.add_argument("--check", action="store_true", help="say how a finished project differs from what this skill lays down now; write nothing")
    parser.add_argument("--update", action="store_true", help="move a finished project's template to this skill's pin with copier update, on a committed, unchanged tree")
    schema = parser.add_mutually_exclusive_group()
    schema.add_argument("--adopt", metavar="SCHEMA", help="give the schema file the host already holds the toolchain, instead of laying the dummy")
    schema.add_argument("--dummy", action="store_true", help="lay the dummy schema although the host holds a schema")
    args = parser.parse_args(argv)

    host = Path(args.host).resolve()
    if not host.is_dir():
        say("scaffold", f"no such directory: {args.host}")
        return 2
    if host == SKILL_DIR or SKILL_DIR in host.parents:
        say("scaffold", f"failed (2): {host} is inside this skill's own folder; name the repository with --host")
        return 2
    _host = host
    # A source named in the environment wins; otherwise the template this
    # skill carries, and failing that GitHub.
    given = os.environ.get("LINKML_TEMPLATE_SRC", "").strip()
    ref = os.environ.get("LINKML_TEMPLATE_REF", "")
    sha = os.environ.get("LINKML_TEMPLATE_SHA", "")
    if not ref or not sha:
        say("scaffold", "LINKML_TEMPLATE_REF and LINKML_TEMPLATE_SHA are unset; run linkml-scaffold.sh, which holds the pin")
        return 2
    # Both reach git and copier as arguments, so neither may read as an option.
    if not re.match(r"^[A-Za-z0-9][A-Za-z0-9._/+-]*$", ref) or not re.match(r"^[0-9a-f]{40}([0-9a-f]{24})?$", sha):
        say("scaffold", "failed (2): LINKML_TEMPLATE_REF must be a tag's name and LINKML_TEMPLATE_SHA a full commit id, in lower-case hexadecimal")
        return 2
    dry = args.dry_run
    skip = os.environ.get("LINKML_TEMPLATE_SKIP_PIN_CHECK") == "1"
    if (args.check or args.update) and (args.check and args.update or args.repair or args.pointers_only or args.adopt or args.dummy or args.gitignored or args.layout != "auto"):
        say("scaffold", "failed (2): --check and --update each run alone, with --host and --dry-run at most")
        return 2
    stage = None
    try:
        if args.check:
            check(host, ref)
            return 0
        if args.update:
            update(host, given, ref, sha, dry, skip)
            return 0
        if args.repair and owned_path(host, args.repair) == GENERATORS:
            repair_generators(host, dry)
            return 0
        if args.repair and owned_path(host, args.repair) == PREFLIGHT:
            repair_preflight(host, dry)
            return 0
        if args.pointers_only or args.repair:
            if not (host / SIDECAR / ".copier-answers.yml").is_file():
                if args.repair and owned_path(host, args.repair) == RECIPES and linkml_project(host):
                    if not takes_merged_recipe(host):
                        raise Refused(3, f"the justfile of {host} is not the template's: it does not import {RECIPES}, or does not set dest, schema_name and source_schema_path, which the merged recipe reads")
                    lay_merged_recipe(host, dry)
                    return 0
                if linkml_project(host):
                    raise Refused(3, f"{host} is a schema project at its root, not a sidecar; its files come back from its history, but for {PREFLIGHT}, {GENERATORS} and the merged recipe of {RECIPES}, which --repair handles there too")
                raise Refused(3, f"no finished sidecar under {host} to work on")
            facts = sidecar_facts(host, ref)
            refuse_secrets(facts)
            if args.repair:
                repair(host, facts, args.repair, dry)
            else:
                if args.gitignored:
                    refuse_unwritable(host / ".gitignore", "--gitignored adds the sidecar's lines to it")
                pointers(host, facts, args.gitignored, dry, adopted=is_adopted(facts))
            return 0
        refuse_existing(host)
        for leftover in sorted(host.glob(STAGING_PREFIX + "*")):
            say("handoff", f"{leftover.name}/ is a staging directory an interrupted run left behind; it is skipped here, and removing it is yours")
        blockers = not_empty(host)
        top = git_top(host)
        below = top is not None and top != host.resolve()
        layout = args.layout
        if layout == "auto":
            if below and not (blockers or args.adopt or args.gitignored):
                raise Refused(
                    3,
                    f"{host} is an empty folder inside the repository at {top}: run at the repository's root, or pass --layout root for a project in this folder, "
                    "or --layout sidecar for .linkml/ here",
                )
            layout = "sidecar" if blockers or args.adopt or args.gitignored else "root"
        if layout == "root" and (args.adopt or args.gitignored):
            raise Refused(2, "--adopt and --gitignored are for a sidecar: a project at the root is the repository itself")
        had_git = top is not None
        adopt = adoption(host, args.adopt) if args.adopt else None
        if not adopt and not args.dummy:
            schemas = schema_files(host)
            if schemas:
                more = ", ..." if len(schemas) > 5 else ""
                raise Refused(3, f"the host already holds a LinkML schema: {', '.join(schemas[:5])}{more}; --adopt <path> gives it the toolchain, --dummy lays the example schema beside it")
        if args.gitignored:
            tracked = tracked_under(host, SIDECAR)
            if tracked:
                raise Refused(2, f"{SIDECAR}/ holds files git tracks ({', '.join(tracked[:5])}); ignoring the directory would hide them, so the sidecar is committed beside them or not installed")
            refuse_unwritable(host / ".gitignore", "--gitignored adds the sidecar's lines to it")
        if layout == "root":
            refuse_unwritable(host / ".gitignore", "the root layout adds the template's ignore lines to it")
        src = checked_source(given)
        facts = facts_from_env(ref, layout)
        if adopt:
            adopt_facts(facts, adopt)
        validate(facts, adopted=bool(adopt))
        validate_host(host, facts, layout)
        place_schema(facts)
        carried = None if given else carried_template(ref, sha)
        shown_src = f"carried in this skill (copied from {carried.get('copied_from') or carried['source']})" if carried else src
        say("scaffold", f"layout {layout}; host {host}; template {shown_src} at {ref}")
        if layout == "root" and blockers:
            more = ", ..." if len(blockers) > 5 else ""
            say("handoff", f"--layout root in a folder that holds {', '.join(blockers[:5])}{more}: the project is laid beside them, and a name both hold stops the run")
        for token in ("PROJ_NAME", "PROJ_SLUG", "LICENSE_ID", "SCHEMA_ID", "SCHEMA_DIR", "DOCS_URL"):
            if facts.get(token):
                say("handoff", f"{token}={facts[token]}")
        commit = None
        if carried:
            say("scaffold", f"pin verified offline: the carried template is {ref} ({sha[:12]}), tree {carried['tree'][:12]}")
        else:
            src, commit = check_pin(host, src, ref, sha, skip)
        _label = SIDECAR if layout == "sidecar" else ""
        if dry:
            stage = host / SIDECAR if layout == "sidecar" else host
        else:
            stage = Path(tempfile.mkdtemp(prefix=STAGING_PREFIX, dir=str(host)))
            os.chmod(stage, 0o755)
            _stage = stage
        if layout == "root":
            preseed_root(stage, facts, dry)
            run_copier(host, stage, facts, src, ref, dry, carried, commit)
            after_copy_root(host, stage, facts, ref, dry)
            land_root(host, stage, facts, dry)
            stage = None
            root_handoff(host, facts, had_git, below, dry)
            return 0
        preseed(host, stage, facts, dry, adopt)
        if not dry:
            refuse_clashes(host, stage)
        run_copier(host, stage, facts, src, ref, dry, carried, commit)
        after_copy(host, stage, facts, ref, dry, adopt)
        land(host, stage, dry)
        stage = None
        pointers(host, facts, args.gitignored, dry, adopted=bool(adopt))
        if adopt:
            adoption_handoff(host, facts)
        say("handoff", f"sidecar {'would be ' if dry else ''}laid down in {SIDECAR}/ ({'gitignored' if args.gitignored else 'to be committed'}); validation not yet run")
        say("next", f"just --justfile {SIDECAR}/justfile install && just --justfile {SIDECAR}/justfile lint && just --justfile {SIDECAR}/justfile test")
        if (host / ".lokf").is_dir():
            say("handoff", ".lokf/ is a KTL knowledge bundle, which KTL maintains; nothing was written there. ktl-librarian builds its domain vocabulary from published schemas")
        return 0
    except Refused as exc:
        say("scaffold", f"{'refused' if exc.code == 3 else 'failed'} ({exc.code}): {exc}")
        return exc.code
    except (OSError, UnicodeError) as exc:
        say("scaffold", f"failed (5): {exc}; what was already written stays")
        return 5
    finally:
        # Whatever stopped the run, only the staging directory goes; .linkml/ is
        # never removed here, whoever made it.
        if stage is not None and stage.name.startswith(STAGING_PREFIX) and stage.is_dir():
            shutil.rmtree(stage, ignore_errors=True)
            say("scaffold", f"removed the staging directory; {_label + '/ was' if _label else 'nothing else was'} not touched")


def validate_light(facts):
    """What a finished sidecar's record must hold before a path or a command is built from it."""
    slug = facts.get("PROJ_SLUG")
    if not slug:
        raise Refused(2, "the sidecar records no project_slug; set PROJ_SLUG")
    if not TEMPLATE_SLUG_RE.match(slug):
        raise Refused(2, f"the project_slug the sidecar records, or PROJ_SLUG in the environment, is not a slug the template takes ({TEMPLATE_SLUG_RE.pattern}); paths and commands are built from it")


def plain_streams():
    """A name the terminal's encoding cannot show is printed as an escape, where it would otherwise end the run in a traceback."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="backslashreplace")
        except (AttributeError, ValueError, OSError):
            pass


if __name__ == "__main__":
    plain_streams()
    for _name in ("SIGTERM", "SIGHUP", "SIGINT"):
        if hasattr(signal, _name):
            signal.signal(getattr(signal, _name), stop_on)
    sys.exit(main())
