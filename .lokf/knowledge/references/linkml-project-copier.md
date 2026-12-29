---
type: Reference
id: https://w3id.org/lmodel/schema-sidecar/knowledge/references/linkml-project-copier
title: linkml-project-copier
description: The upstream copier template (MIT) that every project linkml-sidecar lays down is made from, pinned at tag v0.5.0, checked against the commit the scaffold driver records before copier runs it with --trust, and carried inside the schema-sidecar package.
genre: reference
resource: https://github.com/linkml/linkml-project-copier
tags:
  - copier
  - template
  - upstream
references:
  - https://w3id.org/lmodel/schema-sidecar/knowledge/glossary/template-pin
  - https://w3id.org/lmodel/schema-sidecar/knowledge/references/template-assumptions
sources:
  - resource: skills/linkml-sidecar/SKILL.md
  - resource: skills/linkml-sidecar/scripts/linkml-scaffold.sh
    id: scaffold-template-ref
    excerpt: LINKML_TEMPLATE_REF:=v0.5.0
  - resource: skills/linkml-sidecar/references/template-assumptions.md
  - resource: skills/linkml-sidecar/references/portability.md
  - resource: docs/architecture.md
generated:
  by: process:ktl-librarian
  at: "2026-12-29T23:38:15Z"
status: draft
verified:
  - by: process:ktl-librarian
    at: "2026-10-22T15:14:26Z"
---

# Overview

[linkml-project-copier](https://github.com/linkml/linkml-project-copier) is the LinkML project template, run by copier as `gh:linkml/linkml-project-copier`. Its licence is MIT. Every project linkml-sidecar lays down takes its shape from the template at tag **v0.5.0**.[^scaffold-template-ref] That is the one pin, held in `skills/linkml-sidecar/scripts/linkml-scaffold.sh`.

Copier needs `--trust` for this template, because it runs a Jinja extension and migrations. So the scaffold checks the tag against the commit it names first, and gives copier the commit.

The template is built for a repository that is itself a schema project. That is what an empty repository becomes. In a sidecar, the scaffold neutralises what the template assumes of a root.

## Without github.com

The schema-sidecar package carries the template inside linkml-sidecar, with a record of its tag, its commit and the git tree of its files. Skills installed from the package lay down the project from that copy with no network.

A company copy of the template works too, through a git `insteadOf` rule or `LINKML_TEMPLATE_SRC`. Its tag must name the same commit.

[^scaffold-template-ref]: skills/linkml-sidecar/scripts/linkml-scaffold.sh, the `LINKML_TEMPLATE_REF` line
