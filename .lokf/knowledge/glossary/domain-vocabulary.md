---
type: GlossaryTerm
id: https://w3id.org/lmodel/schema-sidecar/knowledge/glossary/domain-vocabulary
title: Domain vocabulary
description: "The schema files a KTL bundle keeps in .lokf/schema/: published, curated vocabulary that ktl-librarian builds with lokf adapt from published schemas of this repository or any other, or from none. linkml-sidecar never writes there, and linkml-author edits a file there only when a person names it."
definition: The schema files a KTL bundle keeps in .lokf/schema/, which ktl-librarian builds with lokf adapt from published schemas, or from none.
resource: skills/linkml-author/SKILL.md
tags:
  - domain vocabulary
  - lokf
relatedTo:
  - https://w3id.org/lmodel/schema-sidecar/knowledge/glossary/domain-schema
  - https://w3id.org/lmodel/schema-sidecar/knowledge/explanation/beside-a-ktl-bundle
sources:
  - resource: skills/linkml-author/SKILL.md
  - resource: docs/architecture.md
  - resource: skills/linkml-sidecar/references/layouts.md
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

A **domain vocabulary** is a KTL bundle's own schema, in `.lokf/schema/`. linkml-author calls the schema files there published, curated vocabulary. It may draw on several published schemas, from this repository or any other, or on none, and ktl-librarian builds it with `lokf adapt`.

It belongs to KTL, and a domain schema imports nothing from it. linkml-sidecar never writes there. linkml-author edits a file there only when a person names the file and asks. Even then, the lokf toolkit and ktl-librarian write `lokf.yaml` and any file whose first line says `lokf adapt` generated it. ktl-librarian's [domain-vocabulary page](https://github.com/noelmcloughlin/knowledge-trust-ladder/blob/main/skills/ktl-librarian/references/domain-vocabulary.md) is the authority on what it holds and what `.lokf/justfile` names.
