---
type: Explanation
id: https://w3id.org/lmodel/schema-sidecar/knowledge/explanation/two-patterns
title: Four cases, one skill
description: "The four cases of giving a repository a LinkML schema and what decides between them: an empty repository gets the project at its root, a codebase gets the hidden .linkml/ sidecar around a dummy schema, a repository holding a schema but no project gets the sidecar around that schema (--adopt), and a repository that already is a schema project needs no installer."
genre: explanation
resource: docs/architecture.md
tags:
  - sidecar
  - root layout
  - copier at the root
  - adopt
about:
  - https://w3id.org/lmodel/schema-sidecar/knowledge/glossary/sidecar
references:
  - https://w3id.org/lmodel/schema-sidecar/knowledge/playbooks/linkml-sidecar-skill
  - https://w3id.org/lmodel/schema-sidecar/knowledge/references/template-assumptions
  - https://w3id.org/lmodel/schema-sidecar/knowledge/references/schema-layouts
sources:
  - resource: docs/architecture.md
  - resource: skills/linkml-sidecar/SKILL.md
  - resource: skills/linkml-sidecar/references/layouts.md
    id: layouts-empty-folder
    excerpt: nothing but git's files, a README, a license, and an agent's folders (`.claude/`, `.agents/`, `.github/` without workflows)
  - resource: skills/linkml-sidecar/references/template-assumptions.md
generated:
  by: process:ktl-librarian
  at: "2026-12-29T23:38:15Z"
  revision: "5870c8b632f34b38c874468d27cd2cd0261cb905"
status: draft
verified:
  - by: process:ktl-librarian
    at: "2026-10-22T09:04:50Z"
---

# Overview

What a repository already holds decides where its LinkML project goes. There are four cases:

- An empty repository, or an empty folder with no git yet, gets the project at its root, with the schema in `src/<slug>/schema/` and the template's own README, docs, license and workflows. The repository is the schema project.
- A codebase whose maintainers do not want a schema project in their root folder gets the sidecar, around a small dummy schema that linkml-author replaces. The sidecar is one hidden folder, one visible doorway (`linkml_schema`), one workflow, and a README inside that says how to remove it. Nothing in the host's build depends on it.
- A repository that holds a LinkML schema but no project gets the sidecar around that schema (`--adopt`), and the schema is neither moved nor changed. Lint, the generators, the docs and the tests read the schema where it is.
- A repository that already is a schema project, such as [lmodel/gist](https://github.com/lmodel/gist), needs no installer. linkml-author works there as it is.

## How the scaffold chooses

With no project or schema yet, the scaffold puts the project at the root when the folder holds nothing but git's files, a README, a license and an agent's folders.[^layouts-empty-folder] Beside anything else it lays the sidecar. `--layout` overrides the choice, and a person decides before a project goes at the root of a folder that holds anything else.

An empty folder below a repository's root is refused until `--layout` says which, because `just setup` there would nest a repository.

Both skills find a schema by its files, never by its folder's name: copier answers that name linkml-project-copier, a `config.public.mk`, or a YAML file that imports `linkml:types` or names the `linkml:` prefix and has a top-level schema key. `skills/linkml-sidecar/references/layouts.md` sets out the rule.

## Why the sidecar needs a skill

linkml-project-copier assumes it owns a repository root, so it renders workflows, governance files, a `setup` recipe and a `deploy` recipe that are inert or harmful in a subfolder. The scaffold switches each of them off, and `skills/linkml-sidecar/references/template-assumptions.md` says how, row by row. At the root of an empty repository most of those assumptions hold, because that is what the template was built for.

[^layouts-empty-folder]: skills/linkml-sidecar/references/layouts.md, Where a new project goes
