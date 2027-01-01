---
type: Service
id: https://w3id.org/lmodel/schema-sidecar/knowledge/services/schema-sidecar-package
title: schema-sidecar package
description: "The schema-sidecar package on PyPI: it carries both skills, the Claude Code plugin manifest and linkml-project-copier at the pin, and its command (skills install, list, path, status) copies the skills into the folder an agent reads; also how carry-template.py and pypi.yml build, check and upload it."
resource: pyproject.toml
tags:
  - pypi
  - uvx
  - package
  - skills install
  - carry-template
hasPart:
  - https://w3id.org/lmodel/schema-sidecar/knowledge/playbooks/linkml-sidecar-skill
  - https://w3id.org/lmodel/schema-sidecar/knowledge/playbooks/linkml-author-skill
  - https://w3id.org/lmodel/schema-sidecar/knowledge/references/linkml-project-copier
references:
  - https://w3id.org/lmodel/schema-sidecar/knowledge/glossary/template-pin
  - https://w3id.org/lmodel/schema-sidecar/knowledge/policies/releasing
sources:
  - resource: pyproject.toml
    id: pyproject-requires-python
    excerpt: requires-python = ">=3.11"
  - resource: src/schema_sidecar
  - resource: scripts/carry-template.py
  - resource: .pypi
  - resource: .github/workflows/pypi.yml
  - resource: docs/install.md
generated:
  by: process:ktl-librarian
  at: "2026-12-29T23:38:15Z"
  revision: "f7ca7e93e3a3bfe024bff0b9603024f5916a9699"
status: draft
verified:
  - by: process:ktl-librarian
    at: "2026-12-31T13:30:23Z"
---

# Overview

The [schema-sidecar](https://pypi.org/project/schema-sidecar/) package carries both skills, the Claude Code plugin manifest, and linkml-project-copier at the scaffold's pin. A machine that reaches a package index and no git host can install the skills from it, and lay down a project from the template it carries. The package has no dependencies and needs Python 3.11 or later.[^pyproject-requires-python]

## The command

- `schema-sidecar skills install` copies the skill folders into the folder an agent reads, replacing an earlier copy of each. `--agent` takes `claude-code`, `codex` or `github-copilot`, which is the default. `--scope` takes `user` or `project`, `--dest` names another folder, and `--skill` picks one skill.
- `schema-sidecar skills list` names each skill.
- `schema-sidecar skills path` prints the folder that holds the skills, which `gh skill install --from-local` and `npx skills add` take.
- `schema-sidecar skills status` says whether the skills in each folder an agent reads are the package's, and exits 1 when an installed copy differs.

## How it is built

The version comes from the release tag. Before a build, `scripts/carry-template.py` clones the template at the pin, by default from the lmodel organisation's copy. It checks the commit and the git tree of the files, and writes both the files and a record of where they came from into `carried-template/`. The build puts them in linkml-sidecar's `assets/`, where the scaffold checks them again before use. `.pypi/requirements.txt` pins the build backend by hash.

`.github/workflows/pypi.yml` builds the package from a release tag under a read-only token. It checks that a second build makes the same bytes, and installs the skills from the wheel to compare them with the repository's. A second job uploads the package by trusted publishing. After an upload to PyPI, a third attaches the checksums and the build provenance to the GitHub release.

[^pyproject-requires-python]: pyproject.toml, the `requires-python` line
