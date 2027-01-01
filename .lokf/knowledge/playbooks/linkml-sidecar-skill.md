---
type: Playbook
id: https://w3id.org/lmodel/schema-sidecar/knowledge/playbooks/linkml-sidecar-skill
title: linkml-sidecar skill
description: "The installer skill: it runs once to put a LinkML schema project from linkml-project-copier at the root of an empty repository, or in a hidden .linkml/ sidecar beside the code of any other, around a dummy schema or a schema the host already holds (--adopt), and hands off to linkml-author. On a finished project it checks, repairs or updates what it laid down."
genre: how-to
resource: skills/linkml-sidecar/SKILL.md
tags:
  - linkml
  - sidecar
  - copier
  - scaffold
  - check
  - update
dependsOn:
  - https://w3id.org/lmodel/schema-sidecar/knowledge/services/linkml-scaffold
  - https://w3id.org/lmodel/schema-sidecar/knowledge/services/linkml-preflight
  - https://w3id.org/lmodel/schema-sidecar/knowledge/references/linkml-project-copier
references:
  - https://w3id.org/lmodel/schema-sidecar/knowledge/playbooks/linkml-author-skill
  - https://w3id.org/lmodel/schema-sidecar/knowledge/services/linkml-sidecar-workflow
  - https://w3id.org/lmodel/schema-sidecar/knowledge/services/linkml-release-workflow
  - https://w3id.org/lmodel/schema-sidecar/knowledge/references/template-assumptions
  - https://w3id.org/lmodel/schema-sidecar/knowledge/explanation/beside-a-ktl-bundle
  - https://w3id.org/lmodel/schema-sidecar/knowledge/explanation/two-patterns
  - https://w3id.org/lmodel/schema-sidecar/knowledge/references/schema-layouts
definedBy:
  - https://w3id.org/lmodel/schema-sidecar/knowledge/references/agent-skills-specification
sources:
  - resource: skills/linkml-sidecar/SKILL.md
generated:
  by: process:ktl-librarian
  at: "2026-12-31T13:30:23Z"
status: draft
---

# Overview

**linkml-sidecar** creates a [LinkML](https://linkml.io) schema project in the repository it is invoked from: at the root of an empty repository, or as a `.linkml/` sidecar beside the code of any other. Either is a complete project made by linkml-project-copier, with the schema in one file, every generator one recipe away, and a small dummy schema. A sidecar changes nothing in the host's build. A schema the repository already holds gets the same toolchain around it, where it is (`--adopt`). The skill then hands off to **linkml-author**, which replaces the dummy with the real model.

## When to use it

Use it when a repository has no LinkML schema project yet and someone asks to add, scaffold, bootstrap or set up a LinkML project, sidecar, data model or domain schema, in a new repository or an existing one. It works with or without a KTL `.lokf/` bundle, and never writes in one. It never authors classes.

Use it also on a project it installed:

- `--check` says what differs from what the skill lays down now, and writes nothing;
- `--repair` restores one missing file the skill owns;
- `--update` moves the template to the skill's pin;
- `--pointers-only` adds the root pointers again.

A `.linkml/.copier-answers.yml` means a sidecar exists, so use linkml-author instead. A schema project anywhere else, told by copier answers naming the template or by a `config.public.mk`, is reported and never migrated unasked. A `.linkml/` that holds only configuration files is installed around and never emptied, and a name both hold is refused.

## What it needs

The `compatibility` field asks for bash (Git for Windows on Windows), Python 3.11 or later, and `uv`, which runs copier, just and the project's own Python. The scaffold needs one network run to github.com and pypi.org. Any forge works, or none. The Step 5 workflow is GitHub Actions or Forgejo Actions.

## How it runs

1. Step 0 runs the preflight and gathers the host's facts from real sources: the name, description, owner, licence, `SCHEMA_ID` and `DOCS_URL`. It also decides three things: root or sidecar, by the preflight's `layout` line or a person's `--layout`; the dummy or adoption, by the schema files found; and, for a sidecar, tracked or gitignored.
2. One script, `scripts/linkml-scaffold.sh`, does Steps 1 to 3. For a sidecar, it adds the root pointers: a README aside, an `llms.txt` section and the `linkml_schema` doorway. An adopted schema gets none of the three, because it is already visible where it lies.
3. Step 4 runs `just install`, `just lint` and `just test`. At the root of a folder with no git yet, `just setup` takes the place of `just install`, and makes the repository and its first commit.
4. Step 5, skipped only when `.linkml/` is gitignored, installs `linkml-sidecar.yaml`, for a sidecar only, and `linkml-release.yaml`, for a sidecar or a root project, at `.github/workflows/` on GitHub or, on Forgejo or Codeberg, in the folder the preflight's `workflows` line names. `linkml-sidecar.yaml` publishes the docs site to GitHub Pages or Codeberg Pages; `linkml-release.yaml` attaches the schema to a release. At the root, the template's own workflows still run the gate and deploy the docs, and they pin actions by tag, not by commit.
5. Step 6 hands off to linkml-author, naming every guessed value, `SCHEMA_ID` above all.

In a sidecar the skill never runs `just setup`, which would nest a repository inside the host, or `just deploy`, which pushes the host's `gh-pages` branch root. It never edits a template-owned file by hand.

The procedure stays in `skills/linkml-sidecar/SKILL.md`.
