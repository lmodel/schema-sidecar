---
name: linkml-sidecar
description: 'Install a LinkML schema project (a pinned linkml-project-copier project with its generators, docs and tests, and a dummy schema) in the repository this skill sits in: at the root of an empty repository, or as a `.linkml/` sidecar with a `linkml_schema` doorway link beside the code of any other, without touching the host''s build; or give a schema the repository already holds that toolchain in place (`--adopt`). Use when: a repo has no LinkML schema project yet and someone asks to add, scaffold, bootstrap or set up a LinkML project, sidecar, data model or domain schema, in a new repository or an existing one, with or without a KTL `.lokf/` bundle, which it never writes; or to check, repair or update a project it installed. Not for authoring classes, slots or enums; that is the linkml-author skill, which this one hands off to when done. Keywords: LinkML, schema, data model, copier, linkml-project-copier, sidecar, JSON Schema, Pydantic, OWL, SHACL, LOKF, KTL, domain schema.'
license: Apache-2.0
compatibility: 'Requires bash (Git for Windows on Windows), Python 3.11+, and uv, which runs copier, just and the project''s own Python; one network run to github.com and pypi.org for the scaffold. Any forge or none; Step 5''s workflow is GitHub Actions or Forgejo Actions. Works with or without a `.lokf/` KTL bundle, and never writes in one.'
---

# linkml-sidecar

Create a [LinkML](https://linkml.io) schema project in the repository this skill is invoked from: at the **root** of an empty repository, or as a **`.linkml/` sidecar** beside the code of any other. Either is a complete project made by [linkml-project-copier](https://github.com/linkml/linkml-project-copier): the schema in one file, every generator (JSON Schema, Pydantic, OWL, SHACL, TypeScript, a docs site) one recipe away, and a small **dummy** schema. A sidecar changes nothing in the host's build. A schema the repository already holds gets the same toolchain around it, where it is (`--adopt`). Then hand off to **linkml-author** to replace the dummy with the real model. One script, `scripts/linkml-scaffold.sh`, does Steps 1 to 3 (paths below are relative to this skill's directory). The files this skill owns come from `templates/`, never retyped, and everything else comes from the template at its pin.

> Sources: linkml.io is the canonical site for what LinkML *means*. The project shape comes from `gh:linkml/linkml-project-copier` at tag **v0.5.0** (MIT), the one pin, held in `scripts/linkml-scaffold.sh` and verified against the commit it names before the template is trusted. What the template assumes of a repository root, and what this skill does about each assumption, is [references/template-assumptions.md](references/template-assumptions.md). Where a schema may live and how the skills find it is [references/layouts.md](references/layouts.md).

> Model: a small/mid-tier model is enough here: Step 0 is structured file lookup, Step 1 is one script run. **linkml-author** is the opposite case: keep it on the calling agent's normal model.

## Scope

- **This skill** runs **once**, to create the project (at the root, or `.linkml/` around the dummy or a schema the host already holds). On a finished project it says what differs from what it lays down now (`--check`), restores one missing file it owns (`--repair`), moves the template to the pin (`--update`), or re-adds the root pointers (`--pointers-only`). It never authors classes.
- **linkml-author** runs **often**, to turn the dummy into the host's model and keep it generated, documented and tested.

> Guardrails: `.linkml/.copier-answers.yml` means a sidecar exists; use linkml-author instead. A `.linkml/` holding only configuration files is installed around, never emptied; a name both hold is refused. A schema project anywhere else (copier answers naming the template, or `config.public.mk`; [references/layouts.md](references/layouts.md)) is reported and never migrated unasked; linkml-author works there. Never lay the dummy beside a schema the host already holds unless asked (`--dummy`). In a sidecar, never run `just setup` (it runs `git init` and commits, nesting a repository inside the host) or `just deploy` (it pushes the host's `gh-pages` branch root); at the root, `just setup` runs only in a folder with no git yet (Step 4). Never edit a template-owned file by hand; `just update` is how those change. Non-git, non-GitHub or non-POSIX host: see [references/portability.md](references/portability.md).

**Four cases, one skill.**

- An empty repository, or an empty folder with no git yet, gets the project at its root, the schema in `src/<slug>/schema/`.
- A codebase gets the sidecar: one hidden folder, one visible doorway, one workflow, and a README that says so.
- A repository that holds a schema but no project gets the sidecar around that schema, unmoved and unchanged (`--adopt`).
- A repository that already is a schema project (lmodel/gist, say) needs nothing here; linkml-author works there.

## Step 0 - Gather the host project's facts

**First, the preflight.** Run `bash templates/scripts/linkml-preflight.sh <host-root>` from this skill's directory (the copy under `.linkml/scripts/` does not exist yet), naming the host's root. Without it the script reports on the tree it sits in, which is wrong when the skill is installed outside the host. Read its output before anything else. It shows:

- the host and shell;
- whether the tree is under git, and on which forge;
- whether `uv`, `copier` and `just` run here, and whether github.com and pypi.org answer;
- what the host already holds: a project, configuration files in `.linkml/`, or schema files outside any project;
- whether the folder is empty, which puts the project at the root rather than in `.linkml/` (the `layout` line);
- whether a `.lokf/` Knowledge Trust Ladder (KTL) bundle is present, which the skill leaves alone;
- whether the host already publishes Pages (a docs collision);
- whether the root declares a uv workspace.

Its last line names what is missing and which steps that disables; repeat that line in the Step 6 hand-off. When the person cannot act on a `missing` or `warn` line, write them a request note from [references/prerequisites.md](references/prerequisites.md), which gives each line's meaning, who fixes it, and what to send.

**Root or sidecar: decide now.** The preflight's `layout` line says which the scaffold picks; `--layout` overrides it, and a person decides before a project goes at the root of a folder that holds anything else. At the root, `--adopt` and `--gitignored` do not apply, and two facts join: `GH_ACTION_PYPI` and `GH_ACTION_DOCS_PREVIEW`, `true` or `false`, for the template's PyPI-publishing and docs-preview workflows. Ask; unattended, leave them `false`.

**Dummy or adoption: decide now.** A `schema` line means the host already holds one. One file: run Step 1 with `--adopt <file>`. Several: ask the person which, or, unattended, list them and stop. The file must be `<slug>.yaml` (the template names the schema after the slug); one that is not, or that a new schema should import instead, takes the dummy and linkml-author's import.

Resolve every fact from real project sources before running anything; the scaffold refuses a missing or malformed one, and never leaves a `<...>` token behind.

| Fact | Meaning | Where to find it |
| --- | --- | --- |
| `PROJ_NAME` | Human-readable project name; the template's `project_name` | repo name, manifest `name` (`package.json`, `pyproject.toml`, `Cargo.toml`, `go.mod`, ...), root `README.md` title. Letters, digits, space, `-`, `_`; starts with a letter, ends alphanumeric |
| `PROJ_SLUG` | Python package and schema name, snake_case | derived from `PROJ_NAME` (`Acme Platform` becomes `acme_platform`); at least two characters; the scaffold derives it when unset. With `--adopt`, the schema file's stem, and nothing else |
| `PROJ_DESC` | One-sentence description | manifest `description`, README intro |
| `GITHUB_ORG`, `REPO_URL` | Owner and the repository's URL | `git remote get-url origin`, as `https://<host>/<owner>/<repo>`: leave out any user name or token the remote carries, since the sidecar's files take the URL into git and the scaffold refuses one. Any forge |
| `FULL_NAME`, `EMAIL` | The schema's author | `git config user.name` / `user.email`, manifest authors, `CODEOWNERS` |
| `LICENSE_ID` | SPDX id of the host's license | the root `LICENSE` text or the manifest's `license`; one of `Apache-2.0`, `MIT`, `BSD-3-Clause`, `MPL-2.0`, `LGPL-3.0-only`, `GPL-3.0-only`, else `LicenseRef-Custom`. No license file: in a sidecar, `LicenseRef-Custom`, which the scaffold insists on, and it writes a stub that says so; at the root, one of the six, for which the template writes `LICENSE`. Flag it |
| `SCHEMA_ID` | The schema's `id` IRI, with no trailing `/`; the scaffold adds the `/` for its prefix's namespace | With `--adopt`, the schema's own `id`, which stands whatever it is. Otherwise, in order: (1) A persistent-identifier namespace the project already publishes under (w3id.org, purl.org, an owned domain), a KTL bundle's `base_iri` authority among them, plus `/schema/<slug>`. (2) The docs `site_url`, unless it is on a code host's pages (`github.io`), which the scaffold refuses like the repo URL. (3) Else `https://<slug>.example/schema/<slug>`, flagged for review. **Never** the code-host repo URL: that path space is not the project's, so the IRIs could never resolve |
| `DOCS_URL` | Where the project's docs site will live | the host's Pages URL plus `/linkml/` (at the root, the Pages URL itself), else `https://<org>.github.io/<repo>/linkml/`, flagged |

`SCHEMA_ID` matters most: every class and slot IRI starts with it. It need not resolve today, but must be stable and in a namespace the project controls, and a w3id redirect to `DOCS_URL` later makes every generated page's IRI a link that works.

**Tracked or gitignored: decide now (a sidecar).** Check whether the root `.gitignore` already excludes `.linkml/` (ask if unclear). Committing `.linkml/` is the default both skills assume. Gitignoring it is equally valid, for a personal sidecar or under a policy against committing agent-authored content. It changes four things:

- still create every file;
- skip the Step 4 commit and Step 5 entirely;
- run the scaffold with `--gitignored`, which adds `.linkml/` and `linkml_schema` to the root `.gitignore`;
- say so in Step 6.

The scaffold refuses `--gitignored` when `.linkml/` already holds tracked files: the line would hide them.

**Beside a KTL bundle.** `.lokf/` is KTL's, and KTL maintains it. The skill writes nothing there, and the project is the same with or without a bundle: its schema imports nothing from `.lokf/`. A bundle takes the schema once it is published, and ktl-librarian adapts it into the bundle's domain vocabulary.

## Step 1 - Scaffold

Export the facts, read the plan, then run it from this skill's folder, naming the host:

```bash
export PROJ_NAME PROJ_SLUG PROJ_DESC GITHUB_ORG REPO_URL FULL_NAME EMAIL LICENSE_ID SCHEMA_ID DOCS_URL
bash scripts/linkml-scaffold.sh --host <host-root> --dry-run    # every action it would take, and the answers copier would get
bash scripts/linkml-scaffold.sh --host <host-root>              # add --gitignored when Step 0 decided so; --adopt <file> to build around the host's schema
```

`--layout root` or `--layout sidecar` overrides the preflight's `layout` line, and at the root `GH_ACTION_PYPI` and `GH_ACTION_DOCS_PREVIEW` join the exported facts. Without `--host` the host is the current directory, and a host inside this skill's own folder is refused.

Every line it prints starts with `scaffold:`, `handoff:` or `next:`; keep the `handoff:` lines for Step 6. It exits 0 when done, 2 on a bad fact or a missing tool, 3 when refused (a project, a schema, a link or a file already there stands in the way), 4 when copier failed or ran past ten minutes, 5 when an overlay failed. It never removes anything but its own staging directory. A `.linkml-staging-*` folder a killed run left is named in a `handoff:` line and skipped. A run that is stopped (Ctrl-C, a tool's timeout) removes its own, stops copier, and exits with 128 plus the signal's number.

In order, it refuses what stands in the way, checks the facts against the template's rules and verifies the pin, so that copier is given the pinned commit and not the tag. Then it pre-seeds the files this skill owns into a staging directory beside `.linkml/`, runs copier into the same directory and neutralises the template's root assumptions. Last, it moves the staged files into `.linkml/`, around whatever is already there, and adds the Step 2 pointers. [references/layouts.md](references/layouts.md#the-sidecar-run) gives each step, the pre-seed table, and what differs at the root.

`--repair PATH` restores one missing owned file of a finished sidecar (the preflight, the README, the docs pages, `LICENSE`, a dummy file, `project.justfile`'s doorway and `merged` recipes, or an adopted sidecar's `src/<slug>/schema/README.md`), from the facts the sidecar's answers and config hold. A file that is there is left alone: unchanged, there is nothing to do; changed, the run is refused (exit 3) until the file is moved aside, so an edit is never overwritten. A template-owned file comes back from git history, not from `just update`.

`--repair scripts/linkml-preflight.sh` and `--repair project.justfile`, in a sidecar or a root project, also replace a preflight or a `merged` recipe an earlier release of this skill wrote. `--repair justfile` gives an adopted sidecar the lint line that reads the schema file. `--repair generators.yaml` moves a finished project's `config.yaml` to `.linkml/generators.yaml`, the sidecar's or a root project's (`--host` names one elsewhere). When the preflight's `generators` line offers it, ask the person first; a new sidecar needs no asking. What `just update` then does not overwrite is row 20 of [references/template-assumptions.md](references/template-assumptions.md).

`--check` writes nothing. It says where a finished sidecar's or root project's template stands against the pin, whether its preflight is this skill's copy, and which owned files, recipes or settings are missing. A `next:` line names the option that puts each right. `--update` moves a finished project's template to the pin with `copier update`. It runs only on a committed, unchanged tree, after checking the two versions copier renders in a copy of the template it fetched once, and leaves the diff uncommitted for a person to read. [references/layouts.md](references/layouts.md#check-and-update) gives every line and check.

## Step 2 - Point people and agents at the schema (a sidecar; root-level, add-only)

The scaffold makes three additions at the **repo root**, outside `.linkml/`; `--pointers-only` makes them again on a finished sidecar. Add only, never overwrite, and check for an existing item first. All three stay true **whether or not `.linkml/` exists later**, so nothing needs cleaning up if the sidecar is removed. An adopted schema gets none of the three: it is already visible in place, and the hand-off says to mention `.linkml/`'s recipes where the host documents it.

- **README aside**: if `README.md` exists and does not already name `.linkml/`, `templates/readme-for-schema.md` goes in after the intro, before the first `##`. It is one blockquote that says the model is a sidecar, where the schema is, which skill edits it, and that an agent reads the schema before the code. Do not invent a README on a host that has none.
- **`llms.txt`**: created from `templates/llms.txt` if absent; otherwise the `## Schema` section (`templates/llms-section.md`) is appended, only if the file does not already name `.linkml/`.
- **`linkml_schema` doorway**: `ln -s .linkml/src/<slug>/schema linkml_schema`, the schema folder under an ordinary, visible name beside the hidden `.linkml/`. Finder and other folder pickers hide dot-directories, so the doorway is the one name a person needs to know. The target is relative, which keeps the link valid after a clone or move; `just --justfile .linkml/justfile linkml-link` recreates it on a machine where a sync service dropped it. POSIX only: on Windows a junction works (`mklink /J linkml_schema .linkml\src\<slug>\schema`); on a filesystem without links, skip it. Mirror the Step 0 decision: commit it beside a tracked `.linkml/`, or it joins the root `.gitignore` with `--gitignored`.

If the host lints, spell-checks or link-checks `**/*.md` repo-wide, exclude `.linkml/` and `linkml_schema/` from that config: the generated docs are not the host's prose, and the same schema folder would otherwise be processed twice.

## Step 3 - Verify the skeleton

Check for placeholder tokens only; the files legitimately contain other angle brackets:

```bash
grep -rn -e '<PROJ_' -e '<SCHEMA_' -e '<DOCS_URL>' -e '<LICENSE_ID>' -e '<TODAY>' -e '<REPO_URL>' -e '<TEMPLATE_REF>' .linkml/ linkml_schema/ llms.txt README.md --exclude-dir=.venv 2>/dev/null
test ! -e .linkml/.git && grep -q '^_commit: v0.5.0$' .linkml/.copier-answers.yml && grep -c 'linkml-sidecar: the linkml_schema doorway' .linkml/project.justfile
```

Zero hits from the grep, no nested repository, the pin recorded, the recipe block once. At the root, grep `src/ README.md docs/` instead, and check `.copier-answers.yml` and `project.justfile` there, the merged recipe once. With `--adopt` there is no recipe block; check that `LINKML_SCHEMA_SOURCE_DIR` in `.linkml/config.public.mk` names the schema's folder and that the schema file is as it was. Leave the dummy as a dummy; do not start the real model here.

## Step 4 - Validate the skeleton

```bash
just --justfile .linkml/justfile install   # uv sync --group dev; writes .linkml/uv.lock
just --justfile .linkml/justfile lint      # linkml-lint, the recommended rules
just --justfile .linkml/justfile test      # generate into tmp/, pytest, run the examples (it does not lint)
```

**At the root** drop `--justfile .linkml/justfile`. With no git yet, `just setup` replaces `install`: it runs `git init`, the install, a first commit of everything in the folder, `gen-project` and `gen-doc`, so first put any agent folder (`.claude/`, `.agents/`) in `.gitignore`. With git already there, never `just setup`.

In a sidecar, `just` runs each recipe inside `.linkml/`, so these work from the host's root; `uvx --from rust-just just` stands in for an uninstalled `just`. Fix findings, then commit `.linkml/` **including `uv.lock`** (Step 5's workflows install from it), unless `.linkml/` is gitignored (Step 0). A lint finding in an adopted schema is the host's to decide: report it. With no `git`, no `uv`, no copier or no network there is no sidecar to make and no fallback; say so and stop after Step 0.

## Step 5 - Install the automation (optional)

**Skip this step if `.linkml/` is gitignored.** Copy each workflow from `templates/github/` to `.github/workflows/`, its name and bytes unchanged. On Forgejo or Codeberg, copy it from `templates/forgejo/` to the folder the preflight's `workflows` line names.

| Workflow | What it does |
| --- | --- |
| `linkml-sidecar.yaml`, for a sidecar only | On a pull request or push that touches `.linkml/**`, it runs `just lint` and `just test` there, installed from `uv.lock`. On the default branch it also builds the docs site. It publishes the site under the `linkml/` subpath of the host's Pages, and replaces nothing else there, only once the repository variable `LINKML_DOCS_ENABLED` is `true` |
| `linkml-release.yaml`, for a sidecar or a root project | It attaches the schema to a release as one file with every import folded in, `<slug>.linkml.yaml`. A person starts it for a release's tag. It runs on each published release only once the repository variable `LINKML_RELEASE_ENABLED` is `true` |

At the root, the template's own workflows run the gate and deploy the docs; they pin actions by tag, not by commit. Under `.linkml/.github/` they are inert, and stay.

With `--adopt`, add the schema's folder (`"<dir>/**"`) to both `paths:` lists of `linkml-sidecar.yaml`, so an edit to the schema runs the gate too; for a schema at the root, add the file and each module it imports. [references/automation.md](references/automation.md) says what each job does, how to set each workflow up, and the two one-line suggestions to make to the host.

## Step 6 - Hand off to linkml-author

linkml-author's first run replaces the dummy with the host's model, from the code, data and documents the repository holds, keeping the gate green after each change; for an adopted schema it adds the example data and carries the model on. In the hand-off, tell the user:

- which Step 0 values were **guessed** rather than found (`SCHEMA_ID` above all, then `LICENSE_ID` and `DOCS_URL`; every generated IRI starts with the first, so it needs sign-off);
- whether Step 4's gate ran and passed;
- which optional pieces (README aside, `llms.txt`, Step 5 workflows) were added, appended to, or left alone because they already existed;
- whether `.linkml/` is **git-tracked or gitignored**, and which files it already held that the sidecar was installed around;
- whether the **`linkml_schema` doorway** was created and, if not, the one command that makes it;
- the pin (`_commit: v0.5.0`), and that `just update` (in `.linkml/`, or at the root) moves the project to the template's newest tag with `--trust`, which nothing checks, while this skill's `--update` moves it to a later pin with both versions checked. Either runs on the person's request only, on a clean tree; the diff is read, and `uv.lock` and `.copier-answers.yml` are committed with it;
- at the root: which license file stands or the template wrote, the two switches, that the template's workflows pin actions by tag, and whether `just setup` made the repository;
- what the sidecar still carries from the template and ignores: the inert `.github/` and `.pre-commit-config.yaml`, and `CODE_OF_CONDUCT.md` and `CONTRIBUTING.md`, which the host's own govern;
- on a host that already publishes Pages, that `just deploy` must never run from `.linkml/` and the Step 5 docs job is scoped to `linkml/`;
- with `--adopt`:
  - that the schema was not moved, linked or changed, and `config.public.mk` names its folder;
  - that no example data exists yet;
  - that `linkml-sidecar.yaml`'s `paths:` need the schema's folder;
- beside a `.lokf/` bundle, that nothing was written there, and that ktl-librarian adapts the schema into the bundle's vocabulary once it is published.
