---
type: GlossaryTerm
id: https://w3id.org/lmodel/schema-sidecar/knowledge/glossary/template-pin
title: Template pin
description: "The one place the linkml-project-copier version is fixed: LINKML_TEMPLATE_REF and LINKML_TEMPLATE_SHA in the scaffold driver, a tag checked against its commit before copier runs with --trust on that commit; also how a project moves to the pin and how the pin itself moves."
definition: The tag and commit of linkml-project-copier a project is made from, held as LINKML_TEMPLATE_REF and LINKML_TEMPLATE_SHA in skills/linkml-sidecar/scripts/linkml-scaffold.sh and recorded in .copier-answers.yml as _commit.
resource: skills/linkml-sidecar/scripts/linkml-scaffold.sh
tags:
  - pin
  - v0.5.0
  - LINKML_TEMPLATE_REF
sources:
  - resource: skills/linkml-sidecar/scripts/linkml-scaffold.sh
    id: scaffold-template-ref
    excerpt: LINKML_TEMPLATE_REF:=v0.5.0
  - resource: skills/linkml-sidecar/scripts/linkml-scaffold.py
  - resource: skills/linkml-sidecar/references/layouts.md
  - resource: skills/linkml-sidecar/SKILL.md
  - resource: docs/architecture.md
  - resource: CONTRIBUTING.md
  - resource: scripts/validate-repository.sh
generated:
  by: process:ktl-librarian
  at: "2026-12-29T23:38:15Z"
  revision: "5870c8b632f34b38c874468d27cd2cd0261cb905"
status: draft
verified:
  - by: process:ktl-librarian
    at: "2026-12-30T00:07:15Z"
references:
  - https://w3id.org/lmodel/schema-sidecar/knowledge/services/linkml-scaffold
  - https://w3id.org/lmodel/schema-sidecar/knowledge/playbooks/contributing
---

# Overview

The **template pin** is held in one place, the scaffold driver. `LINKML_TEMPLATE_REF` is the tag, `v0.5.0`,[^scaffold-template-ref] and `LINKML_TEMPLATE_SHA` is the commit that tag must name. A finished project records the pin in `.copier-answers.yml` as `_commit: v0.5.0`.

## How the scaffold checks it

Copier runs template code while it renders (`--trust`), so the scaffold checks the pin before copier starts:

- It asks an address with `git ls-remote`, whatever the address's form, whether the tag still names the commit. A moved tag stops the scaffold.
- It asks a clone on disk, named by `LINKML_TEMPLATE_SRC`, the same through `git rev-parse`. It reports a plain folder as unverified in a `handoff:` line, and refuses a folder inside the host.
- It checks the copy the schema-sidecar package carries against the record beside it, which names the tag, the commit and the git tree of the files. That needs no network.

Copier is then given the pinned commit and not the tag, so it renders the files that were read.

## Moving a project to the pin

linkml-sidecar's `--update` moves a finished project to the pin, after it has checked both versions copier renders. `just update` moves the project to the template's newest tag instead, which nothing checks.

## Moving the pin

The repository contract holds every other mention of the version under `skills/` and `docs/`, and in `README.md` and `CONTRIBUTING.md`, to the pinned tag. Moving the pin is a contributor's task, and the Contributing playbook lists its steps.

[^scaffold-template-ref]: skills/linkml-sidecar/scripts/linkml-scaffold.sh, the `LINKML_TEMPLATE_REF` line
