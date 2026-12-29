---
type: GlossaryTerm
id: https://w3id.org/lmodel/schema-sidecar/knowledge/glossary/dummy-schema
title: Dummy schema
description: The small placeholder schema a new LinkML project holds, the Person example, which lints clean and which linkml-author replaces with the host's real model.
definition: The skill-owned placeholder schema, the Person example, that the scaffold lays in a new project and linkml-author replaces with the host's real model.
resource: skills/linkml-sidecar/templates/linkml/schema/plain/schema.yaml
tags:
  - dummy
  - placeholder
sources:
  - resource: skills/linkml-sidecar/templates/linkml/schema/plain/schema.yaml
  - resource: skills/linkml-sidecar/references/template-assumptions.md
    id: assumptions-example-lint
    excerpt: The upstream example fails `just lint` (`ALIVE/DEAD/UNKNOWN` and an undescribed slot under the recommended rules)
  - resource: skills/linkml-sidecar/SKILL.md
  - resource: skills/linkml-author/SKILL.md
generated:
  by: process:ktl-librarian
  at: "2026-12-29T23:38:15Z"
  revision: "b83f90305696688f513095ead9c1a1846c2357be"
status: draft
verified:
  - by: process:ktl-librarian
    at: "2026-10-22T18:19:05Z"
references:
  - https://w3id.org/lmodel/schema-sidecar/knowledge/playbooks/linkml-author-skill
  - https://w3id.org/lmodel/schema-sidecar/knowledge/services/linkml-scaffold
  - https://w3id.org/lmodel/schema-sidecar/knowledge/references/template-assumptions
---

# Overview

A new project holds a **dummy schema**, the `Person` example, in a sidecar or at the root of a repository. It gives lint, the generators and the tests something to run on from the start.

The dummy comes from the skill's `templates/linkml/schema/plain/`, not from linkml-project-copier, because the template's own example fails `just lint`.[^assumptions-example-lint] The scaffold answers `add_example: false`, so copier never generates that example, and lays a dummy that lints clean.

linkml-author's first run replaces the dummy with the host's model. The namespace in the header stays as it is, and the dummy's data files stay only while its classes remain.

An adopted schema gets no dummy. The scaffold refuses to lay the dummy beside a schema the host already holds unless `--dummy` asks for it.

[^assumptions-example-lint]: skills/linkml-sidecar/references/template-assumptions.md, row 10
