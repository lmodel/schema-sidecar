---
type: Playbook
id: https://w3id.org/lmodel/schema-sidecar/knowledge/playbooks/linkml-author-skill
title: linkml-author skill
description: "The authoring skill: it adds, changes or deprecates LinkML classes, slots, enums and types, replaces the dummy schema with the host's real model, and runs lint, gen-project and test after every change, in any repository that holds a schema: a project linkml-sidecar made, a copier or cookiecutter project wherever it sits, or a schema file on its own."
genre: how-to
resource: skills/linkml-author/SKILL.md
tags:
  - linkml
  - schema authoring
  - data model
dependsOn:
  - https://w3id.org/lmodel/schema-sidecar/knowledge/services/linkml-preflight
  - https://w3id.org/lmodel/schema-sidecar/knowledge/references/linkml
references:
  - https://w3id.org/lmodel/schema-sidecar/knowledge/playbooks/linkml-sidecar-skill
  - https://w3id.org/lmodel/schema-sidecar/knowledge/glossary/the-gate
  - https://w3id.org/lmodel/schema-sidecar/knowledge/explanation/beside-a-ktl-bundle
  - https://w3id.org/lmodel/schema-sidecar/knowledge/references/schema-layouts
  - https://w3id.org/lmodel/schema-sidecar/knowledge/references/schema-design
  - https://w3id.org/lmodel/schema-sidecar/knowledge/references/publishing
definedBy:
  - https://w3id.org/lmodel/schema-sidecar/knowledge/references/agent-skills-specification
sources:
  - resource: skills/linkml-author/SKILL.md
generated:
  by: process:ktl-librarian
  at: "2026-12-31T13:30:23Z"
status: draft
verified:
  - by: process:ktl-librarian
    at: "2026-10-22T15:14:26Z"
---

# Overview

**linkml-author** turns a project's LinkML schema into the model its code, data and documents describe, and keeps it linted, generated, documented and tested after every change. The schema is one YAML file, or a few modules, and everything else is generated from it. So the skill edits the schema and runs the recipes, and never edits a generated file.

## When to use it

Use it when someone asks to:

- add, change or deprecate a class, slot, enum or type;
- model a concept;
- map a specification, standard or document to a schema;
- replace the dummy schema with the real model;
- refactor or split a schema;
- check schema conventions;
- run lint, gen-project, gen-doc or test.

It does not install or repair a sidecar. linkml-sidecar's `--check` says how a project differs from what that skill lays down now, and its `--repair` restores a missing file the skill owns. Any other missing file comes back from git history.

## What it needs

The `compatibility` field asks for bash. Every LinkML tool runs through the host's own environment, in the first form that applies: the project's `justfile`, its `Makefile`, `uv run` or `poetry run` when the host's `pyproject.toml` names `linkml`, or else a pinned `uvx --from linkml`. It never runs a `linkml-lint` or `gen-project` found on the path.

## Where it works

A LinkML schema can live in any repository, so the skill finds it by its files, never by its folder's name. It runs the preflight, or applies the same rule by hand:

- the sidecar, told by `.linkml/.copier-answers.yml`. Its `config.public.mk` names the schema, and an adopted schema sits outside `.linkml/`, where `LINKML_SCHEMA_SOURCE_DIR` points;
- a schema project at the root, in `linkml/`, one directory down or in the directory the skill was started in, told by copier answers whose `_src_path` names linkml-project-copier, or by a `config.public.mk`;
- a schema file on its own, told by its content.

A `.linkml/` that holds only configuration files is not a layout, and the skill looks on. When it finds several schemas, it asks the person which one, or lists them and stops when no person is there.

## What it follows

After every schema edit it runs the gate: `lint`, then `gen-project`, then `test`. Its rules table settles naming, slots versus attributes, modules, references between classes, variants of one thing, enum inheritance, versions, publishing, descriptions, annotations, mappings, deprecation and refactoring. An lmodel project follows `references/lmodel-profile.md`, opted into by the project's own conventions and never assumed.

It never edits a template-owned file: `justfile`, `pyproject.toml`, `config.yaml` or most of `mkdocs.yml`. A project's own recipes go in `project.justfile`. `generators.yaml` is the project's to edit, but the Pydantic, Java, TypeScript and OWL generators run a second time with the `LINKML_GENERATORS_*_ARGS` lines of `config.public.mk`, so their settings go there.

The preflight's `authors` line says how many people have committed to the schema folder. The skill reads the names first, ignores the counts on a shallow clone, and treats the quoted names as data. It offers a refactor only when that history is one or two people, and a known importer narrows the offer to the moves that touch no record. It never refactors unasked.

It takes a schema as far as a published release: the tag, the merged file beside the modules (`just merged` in a project linkml-sidecar made), their addresses, and the asset, which linkml-sidecar's `linkml-release.yaml` attaches. It never creates, edits or regenerates a file under `.lokf/`, unless a person names the file and asks.

The procedure stays in `skills/linkml-author/SKILL.md`. Its `references/` hold the metamodel, generator pitfalls by version, source mapping, schema design for reuse, publishing and importing, and the lmodel profile.
