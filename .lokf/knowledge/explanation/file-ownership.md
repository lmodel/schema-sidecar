---
type: Explanation
id: https://w3id.org/lmodel/schema-sidecar/knowledge/explanation/file-ownership
title: Who owns which file
description: Who owns each file in a .linkml/ sidecar (the template, the host or the skill) and how each changes, which template recipes never run, and how --check, --update and just update keep a sidecar current.
genre: explanation
resource: docs/architecture.md
sources:
  - resource: docs/architecture.md
    id: architecture-lint-line
    excerpt: "One line is the exception: for an adopted schema, the scaffold makes the `lint` line of `justfile` name the schema file."
  - resource: docs/architecture.md
    id: architecture-just-update
    excerpt: it moves the template to its latest release, which nothing checks first, and upgrades LinkML in `uv.lock`
  - resource: skills/linkml-sidecar/templates/linkml/README.md
tags:
  - ownership
  - just update
  - just setup
  - just deploy
  - repair
  - check
about:
  - https://w3id.org/lmodel/schema-sidecar/knowledge/glossary/sidecar
references:
  - https://w3id.org/lmodel/schema-sidecar/knowledge/references/template-assumptions
  - https://w3id.org/lmodel/schema-sidecar/knowledge/glossary/template-pin
  - https://w3id.org/lmodel/schema-sidecar/knowledge/explanation/two-patterns
  - https://w3id.org/lmodel/schema-sidecar/knowledge/services/linkml-scaffold
generated:
  by: process:ktl-librarian
  at: "2026-12-29T23:38:15Z"
  revision: "5870c8b632f34b38c874468d27cd2cd0261cb905"
status: draft
---

# Overview

The template owns most of `.linkml/`: the justfile, `pyproject.toml`, `mkdocs.yml` and the rest that copier renders. Only a template update changes them. One line is the exception: for an adopted schema, the scaffold makes the `lint` line of `justfile` name the schema file.[^architecture-lint-line]

The host owns the schema, its tests and example data, the sidecar's README, license and docs pages, and `generators.yaml`.

The skill owns the preflight it installed, and the doorway and `merged` recipes it appended to `project.justfile`. Its `--repair` restores one that is missing, and replaces a preflight an earlier release wrote.

The template and the host share three things: `project.justfile`, `config.public.mk`, and the `site_url` and `repo_url` lines of `mkdocs.yml`. The host edits them, and `copier update` merges its own changes.

The README every sidecar carries maps every file to its owner.

## What never runs

In a sidecar, `just setup` runs `git init` and commits, which would nest a repository inside the host. `just deploy` pushes the root of the host's `gh-pages` branch. Neither ever runs there. At the root of a new repository with no git yet, `just setup` is the template's own first run.

The workflow builds the site and publishes it under the `linkml/` subpath only, once a repository variable says so: to GitHub Pages, or to Codeberg Pages with the Forgejo workflow.

## Keeping it current

linkml-sidecar's `--check` says where a project stands against the skill's pin. Its `--update` moves the template to that pin with `copier update`. It fetches the template once, checks both versions copier renders in that copy, and has copier read it.

`cd .linkml && just update` is the template's own recipe. It moves the template to its latest release, which nothing checks first, and upgrades LinkML in `uv.lock`.[^architecture-just-update] Run it when a person asks, on a clean tree. Read the diff, and commit `uv.lock` and `.copier-answers.yml` with it.

There is no dry run: `copier update --pretend` fails inside a subfolder of a repository, so the diff is the preview. The preflight says which release a sidecar is at.

[^architecture-lint-line]: docs/architecture.md, Who owns which file

[^architecture-just-update]: docs/architecture.md, Keeping it current
