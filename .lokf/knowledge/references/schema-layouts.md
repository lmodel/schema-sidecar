---
type: Document
id: https://w3id.org/lmodel/schema-sidecar/knowledge/references/schema-layouts
title: Where a LinkML schema lives
description: The rule both skills apply to find a LinkML schema in any repository (copier answers naming linkml-project-copier, a config.public.mk, or a schema file found by content), where the preflight looks, whether a new project goes at the root or in a sidecar, how --adopt gives a found schema the toolchain in place, and what --check and --update do to a finished project.
genre: reference
resource: skills/linkml-sidecar/references/layouts.md
tags:
  - layouts
  - schema discovery
  - root layout
  - adopt
  - check
  - update
  - config.public.mk
references:
  - https://w3id.org/lmodel/schema-sidecar/knowledge/services/linkml-preflight
  - https://w3id.org/lmodel/schema-sidecar/knowledge/services/linkml-scaffold
  - https://w3id.org/lmodel/schema-sidecar/knowledge/playbooks/linkml-author-skill
  - https://w3id.org/lmodel/schema-sidecar/knowledge/playbooks/linkml-sidecar-skill
  - https://w3id.org/lmodel/schema-sidecar/knowledge/explanation/two-patterns
  - https://w3id.org/lmodel/schema-sidecar/knowledge/explanation/beside-a-ktl-bundle
sources:
  - resource: skills/linkml-sidecar/references/layouts.md
    id: layouts-update-git
    excerpt: That takes git 2.31 or later.
generated:
  by: process:ktl-librarian
  at: "2026-12-29T23:38:15Z"
  revision: "5870c8b632f34b38c874468d27cd2cd0261cb905"
status: draft
verified:
  - by: process:ktl-librarian
    at: "2026-12-31T13:30:23Z"
---

# Overview

`skills/linkml-sidecar/references/layouts.md` states where a LinkML schema may live and how both skills find it. A schema need not come from linkml-project-copier or its predecessor, linkml-project-cookiecutter, and a project's folder has no fixed name. So both skills find the schema by its files, never by its folder. The preflight applies the rule in shell, and the scaffold applies it in Python.

## The signals

- A `.copier-answers.yml` whose `_src_path` names `linkml-project-copier` marks a copier project, for as long as copier is used.
- A `config.public.mk` marks a project from copier or from the older cookiecutter, and names the schema. Upstream may retire the file, and the answers' `project_slug` then names the schema.
- A `*.yaml` or `*.yml` file that imports `linkml:types` or names the `linkml:` prefix, and has a top-level `classes:`, `slots:`, `enums:`, `types:`, `subsets:` or `imports:` key, is a schema on its own.

A `.linkml/` folder shows that LinkML is in use, but not what it holds: upstream LinkML may name it for configuration files, and the sidecar names it for a whole project. Only `.linkml/.copier-answers.yml` means the sidecar, and anything else there is left alone. Both uses keep the generators' settings at `.linkml/generators.yaml`.

## Where the preflight looks

It looks in `.linkml/`, at the repository root, in the directory it was started in, and then in every directory one level down, and the first match wins. A second project is reported as `also`, and a person says which one is meant. With no project anywhere, it finds schema files by content among the files git tracks or would track. It skips the folders that by convention hold copies, fixtures or rendered output, such as `docs`, `tests`, `project`, `vendor` and `.lokf`.

## Where a new project goes

The preflight's `layout` line says which layout the scaffold picks, and `--layout` overrides it. An empty folder gets the project at its root, any other folder gets the sidecar, and a schema outside any project gets the sidecar with `--adopt`. An empty folder below a repository's root is refused until `--layout` says which, because `just setup` there would nest a repository. At the root the template's own README, docs, license and workflows stand, and the scaffold adds no doorway, README aside or `llms.txt` section.

## Adoption

`--adopt <file>` gives a schema found outside any project the sidecar's toolchain without moving it. It points `config.public.mk`'s `LINKML_SCHEMA_SOURCE_DIR` at the file's folder, so every recipe reads the schema where it is. The file is never moved, copied, linked or edited.

The schema may sit anywhere outside `.linkml/` and `.lokf/`, the host's root included, and must be named `<slug>.yaml`. The scaffold makes the `lint` line of `.linkml/justfile` name the schema file, so `just lint` reads that file and the modules it imports, not every YAML file in the folder. `--repair justfile` makes the same change in a sidecar an earlier release laid. A folder whose name holds a space or a shell character is refused, because the recipes take it unquoted.

## Check and update

`--check` reads a finished sidecar, or a project the scaffold laid at the root, and writes nothing. It reports the template's version against the pin, the preflight's copy, missing files and recipes, the license, the generators' settings and an adopted schema's lint line. Each thing the skill can put right gets a `next:` line with its option.

`--update` moves the template to the pin with `copier update`, only where the project is committed and unchanged. Copier renders two versions for an update, the recorded one and the pinned one. The scaffold fetches the template once, checks that both tags in that copy name the commits it lists, and has copier read the copy with its git kept off the network. That takes git 2.31 or later.[^layouts-update-git] It refuses a recorded version it lists no commit for. It commits nothing, and leaves LinkML's own version in `uv.lock` as it is.

The page also says how a sidecar that an older linkml-sidecar tied to a KTL bundle moves to the plain layout.

[^layouts-update-git]: skills/linkml-sidecar/references/layouts.md, Check and update
