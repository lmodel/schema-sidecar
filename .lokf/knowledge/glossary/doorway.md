---
type: GlossaryTerm
id: https://w3id.org/lmodel/schema-sidecar/knowledge/glossary/doorway
title: Doorway
description: The linkml_schema link at the host's root that shows the hidden sidecar's schema folder under an ordinary, visible name.
definition: A relative symbolic link, linkml_schema, from the host's root to .linkml/src/<slug>/schema, so a person can open the schema folder where Finder and folder pickers hide dot-directories.
resource: skills/linkml-sidecar/SKILL.md
tags:
  - linkml_schema
  - symlink
sources:
  - resource: skills/linkml-sidecar/SKILL.md
  - resource: skills/linkml-sidecar/references/layouts.md
generated:
  by: process:ktl-librarian
  at: "2026-12-29T23:38:15Z"
  revision: "5870c8b632f34b38c874468d27cd2cd0261cb905"
status: draft
verified:
  - by: process:ktl-librarian
    at: "2026-12-31T13:30:23Z"
isPartOf:
  - https://w3id.org/lmodel/schema-sidecar/knowledge/glossary/sidecar
references:
  - https://w3id.org/lmodel/schema-sidecar/knowledge/services/linkml-scaffold
---

# Overview

The **doorway** is `linkml_schema`, made with `ln -s .linkml/src/<slug>/schema linkml_schema`: the schema folder under an ordinary, visible name beside the hidden `.linkml/`. Finder and most folder pickers hide dot-directories, so the doorway is the one name a person needs to know.

The target is relative, which keeps the link valid after a clone or a move. `just --justfile .linkml/justfile linkml-link` recreates it where a sync service dropped it. On Windows a junction (`mklink /J`) takes its place; on a filesystem without links, it is skipped. It is committed beside a tracked `.linkml/`, or added to the root `.gitignore` with `--gitignored`.

An adopted schema gets no doorway, because it is already visible where it lies. A project at the root of a repository gets none either, because the project is the repository.
