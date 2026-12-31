---
type: Service
id: https://w3id.org/lmodel/schema-sidecar/knowledge/services/linkml-release-workflow
title: linkml-release workflow
description: "The second Step 5 workflow, templates/github/linkml-release.yaml and templates/forgejo/linkml-release.yaml: it attaches the schema to a release as one file with every import folded in, beside a checksum and, on a public GitHub repository, signed build provenance, gated by the repository variable LINKML_RELEASE_ENABLED."
resource: skills/linkml-sidecar/templates/github/linkml-release.yaml
tags:
  - github actions
  - forgejo actions
  - release
  - LINKML_RELEASE_ENABLED
  - provenance
isPartOf:
  - https://w3id.org/lmodel/schema-sidecar/knowledge/playbooks/linkml-sidecar-skill
relatedTo:
  - https://w3id.org/lmodel/schema-sidecar/knowledge/services/linkml-sidecar-workflow
references:
  - https://w3id.org/lmodel/schema-sidecar/knowledge/references/publishing
sources:
  - resource: skills/linkml-sidecar/templates/github/linkml-release.yaml
  - resource: skills/linkml-sidecar/templates/forgejo/linkml-release.yaml
  - resource: skills/linkml-sidecar/references/automation.md
    id: automation-release-file
    excerpt: This workflow folds them into one file with `just merged` and attaches it to a release, so an importer takes one file at a tag.
  - resource: skills/linkml-sidecar/references/automation.md
    id: automation-release-jobs
    excerpt: checks the file against its checksum, signs its build provenance on a public repository, and uploads all of it to the release; it installs nothing
  - resource: skills/linkml-sidecar/references/automation.md
    id: automation-forgejo-release
    excerpt: It attaches the schema and its checksum, with no provenance.
  - resource: skills/linkml-sidecar/SKILL.md
    id: skill-step5
    excerpt: It attaches the schema to a release as one file with every import folded in, `<slug>.linkml.yaml`.
  - resource: CONTRIBUTING.md
  - resource: scripts/copy-template-pins.py
generated:
  by: process:ktl-librarian
  at: "2026-12-31T13:30:23Z"
status: draft
---

# Overview

**linkml-release.yaml** is the second workflow Step 5 can install, beside `linkml-sidecar.yaml`. This workflow folds the schema's modules into one file with `just merged` and attaches it to a release, so an importer takes one file at a tag.[^automation-release-file] A person starts it by hand for a tag, or it runs on every published release once the repository variable `LINKML_RELEASE_ENABLED` is `true`.

linkml-sidecar lays down the same bytes on GitHub (`templates/github/linkml-release.yaml`) and on Forgejo or Codeberg (`templates/forgejo/linkml-release.yaml`). It attaches the schema to a release as one file with every import folded in, `<slug>.linkml.yaml`.[^skill-step5] At the root of a repository it is the only Step 5 workflow installed, because the template's own workflows already run the gate there.

## Jobs

- `build` checks out the schema at the release's tag, with a token that cannot write. It runs `uv sync --locked --group dev`, `just test`, then `just merged` to fold every import into one file, and writes that file's SHA-256 checksum.
- `attach` runs after `build`. It checks the file against its checksum, signs its build provenance on a public repository, and uploads all of it to the release; it installs nothing.[^automation-release-jobs]

The release gains `<slug>.linkml.yaml`, its `.sha256` checksum and, on a public GitHub repository, `<slug>.linkml.yaml.intoto.jsonl`, the signed provenance record. A second run for the same tag replaces all three. The names carry no version, so `releases/latest/download/<slug>.linkml.yaml` always serves the newest release.

## Starting it

Commit the workflow to the default branch, where GitHub looks for a workflow a person starts by hand. A project the skill did not scaffold needs the `merged` recipe too, which `--repair project.justfile` adds. Start it once for a release that already exists with `gh workflow run linkml-release.yaml -f tag=<tag>`, and set the repository variable `LINKML_RELEASE_ENABLED` to `true` to run it on every later release.

On Forgejo or Codeberg it starts the same way, by hand or with `LINKML_RELEASE_ENABLED`. It attaches the schema and its checksum, with no provenance.[^automation-forgejo-release]

Dependabot bumps only this repository's own workflows, so `scripts/validate-repository.sh`'s pin check fails until `scripts/copy-template-pins.py` copies a bump into every workflow template, this one included.

[^automation-release-file]: skills/linkml-sidecar/references/automation.md, The release file: linkml-release.yaml

[^skill-step5]: skills/linkml-sidecar/SKILL.md, Step 5 - Install the automation (optional)

[^automation-release-jobs]: skills/linkml-sidecar/references/automation.md, The release file: linkml-release.yaml

[^automation-forgejo-release]: skills/linkml-sidecar/references/automation.md, Forgejo and Codeberg
