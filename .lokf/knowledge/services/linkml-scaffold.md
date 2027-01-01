---
type: Service
id: https://w3id.org/lmodel/schema-sidecar/knowledge/services/linkml-scaffold
title: linkml-scaffold.sh
description: "The scaffold script that does Steps 1 to 3 of linkml-sidecar in one deterministic run: it checks the facts and the template pin, stages the skill's files and copier's output, and moves them into .linkml/ or an empty repository's root, around the dummy or a schema the host holds (--adopt). On a finished project it takes --check, --repair, --update and --pointers-only. It exits 0, 2, 3, 4 or 5."
resource: skills/linkml-sidecar/scripts/linkml-scaffold.sh
tags:
  - scaffold
  - copier
  - root layout
  - check
  - update
  - repair
  - exit codes
isPartOf:
  - https://w3id.org/lmodel/schema-sidecar/knowledge/playbooks/linkml-sidecar-skill
dependsOn:
  - https://w3id.org/lmodel/schema-sidecar/knowledge/references/linkml-project-copier
references:
  - https://w3id.org/lmodel/schema-sidecar/knowledge/glossary/template-pin
  - https://w3id.org/lmodel/schema-sidecar/knowledge/references/template-assumptions
  - https://w3id.org/lmodel/schema-sidecar/knowledge/references/schema-layouts
sources:
  - resource: skills/linkml-sidecar/scripts/linkml-scaffold.sh
  - resource: skills/linkml-sidecar/scripts/linkml-scaffold.py
  - resource: skills/linkml-sidecar/references/layouts.md
  - resource: skills/linkml-sidecar/SKILL.md
    id: skill-exit-codes
    excerpt: It exits 0 when done, 2 on a bad fact or a missing tool, 3 when refused (a project, a schema, a link or a file already there stands in the way), 4 when copier failed or ran past ten minutes, 5 when an overlay failed.
generated:
  by: process:ktl-librarian
  at: "2026-12-31T13:30:23Z"
status: draft
verified:
  - by: process:ktl-librarian
    at: "2026-10-22T15:14:26Z"
---

# Overview

`scripts/linkml-scaffold.sh` is the driver and `scripts/linkml-scaffold.py` its Python half. Nothing in it is a judgement: the facts come in as environment variables that the skill's Step 0 resolved from real sources.

The driver runs the Python half through `uv run` first, which reads the half's own `# /// script` header and so passes over a python3 older than 3.11, such as RHEL 9's. Without uv, it uses python3, and python as the last resort, each only when it is 3.11 or later. The half needs only the standard library, so its header names no package for a mirror to refuse. With none of these, the driver exits 2.

```text
linkml-scaffold.sh [--dry-run] [--host DIR] [--layout root|sidecar]
                   [--gitignored] [--adopt SCHEMA | --dummy]
                   [--pointers-only] [--repair PATH]
                   [--check] [--update]
```

The facts are `PROJ_NAME`, `PROJ_SLUG`, `PROJ_DESC`, `GITHUB_ORG`, `REPO_URL`, `FULL_NAME`, `EMAIL`, `LICENSE_ID`, `SCHEMA_ID` and `DOCS_URL`. At the root, `GH_ACTION_PYPI` and `GH_ACTION_DOCS_PREVIEW` join them. With `--adopt`, `PROJ_SLUG` and `SCHEMA_ID` come from the schema file itself. No address among them may hold a user name or a password.

## What it does for a sidecar, in order

1. It refuses a sidecar in `.linkml/`, a schema project at the root or one directory down, and a `.linkml/` that is a link or that holds project files without answers. It refuses a schema the host already holds unless `--adopt` or `--dummy` says what to do. It installs around configuration files alone in `.linkml/`.
2. It checks the facts against the template's own rules. An adopted schema's `id` is exempt, since it was chosen before. A quote, a backslash or a control character in a fact the template writes as it is is refused.
3. It verifies the pin: the tag must name the commit the driver records before the template runs with `--trust`, and copier is given that commit.
4. It pre-seeds the files the skill owns into a staging directory beside `.linkml/`, substituting facts as literal text through Python's `str.replace`, never sed.
5. It runs copier for everything else, into the same staging directory, with every credential prompt off and for ten minutes at most.
6. It neutralises the root assumptions that remain, adds the doorway and `merged` recipes to `project.justfile`, and renames `config.yaml` to `generators.yaml`. With `--adopt`, it points `LINKML_SCHEMA_SOURCE_DIR` at the schema's folder, relative to `.linkml/`, makes the `lint` line name the schema file, and adds only the `merged` recipe.
7. It moves the staged files into `.linkml/`, around whatever is already there. A name both hold is a clash: nothing moves, and the run ends with exit 3.
8. It adds the root pointers, then prints the hand-off facts.

At the root it does the same work with the template's own README, docs, license and workflows left standing, and adds no pointers. `skills/linkml-sidecar/references/layouts.md` gives each difference.

Every line it prints starts with `scaffold:`, `handoff:` or `next:`. It never removes anything but its own staging directory, so a failed run leaves `.linkml/` as it was. It never writes in a KTL bundle's `.lokf/`, or through a link that leads out of the repository.

## On a finished project

- `--check` says how the project differs from what the skill lays down now, and writes nothing.
- `--repair PATH` restores one missing file the skill owns, and refuses to write over one that was changed. `--repair scripts/linkml-preflight.sh` and `--repair project.justfile` also replace a preflight or a `merged` recipe an earlier release wrote. `--repair generators.yaml` moves a `config.yaml` to `.linkml/generators.yaml`. `--repair justfile` makes an adopted sidecar's lint line name the schema file.
- `--update` moves the template to the pin with `copier update`, on a committed, unchanged tree, and leaves the diff uncommitted for a person to read.
- `--pointers-only` adds the root pointers again.

## Exit codes

- `0`: done.
- `2`: a usage error, a bad fact or a missing tool.
- `3`: refused, because a project, a schema, a link or a file already there stands in the way.
- `4`: copier failed, or ran past ten minutes.
- `5`: an overlay or a pointer failed.
- 128 plus the signal's number, when a signal stopped the run.

linkml-sidecar's `SKILL.md` states the first five.[^skill-exit-codes] The driver holds the one template pin, `LINKML_TEMPLATE_REF` and `LINKML_TEMPLATE_SHA`.

[^skill-exit-codes]: skills/linkml-sidecar/SKILL.md, Step 1
