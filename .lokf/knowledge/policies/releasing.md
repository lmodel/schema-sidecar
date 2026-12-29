---
type: Policy
id: https://w3id.org/lmodel/schema-sidecar/knowledge/policies/releasing
title: Releasing
description: "How a release is cut: semantic-release.yml waits for a reviewer of the release environment and then promotes Unreleased in CHANGELOG.md to the next version, a maintainer runs publish.yml by hand with that version, gh skill publish creates the tag and the release for both skills, and publish.yml dispatches the knowledge bundle's zip and pypi.yml, which uploads the package where PYPI_RELEASE_ENABLED says."
resource: CONTRIBUTING.md
tags:
  - release
  - changelog
  - tag
  - pypi
  - PYPI_RELEASE_ENABLED
sources:
  - resource: CONTRIBUTING.md
    id: contributing-releasing-types
    excerpt: carries a `feat:`, `fix:`, `security:` or breaking commit waits in `semantic-release.yml` for a reviewer of the `release` environment
  - resource: CONTRIBUTING.md
    id: contributing-pypi-variable
    excerpt: "uploads it where the `PYPI_RELEASE_ENABLED` variable says: unset, nowhere; `testpypi`, TestPyPI; `true`, PyPI"
  - resource: .github/workflows/semantic-release.yml
  - resource: .github/workflows/publish.yml
  - resource: .github/workflows/pypi.yml
  - resource: .releaserc.json
  - resource: .release
  - resource: CHANGELOG.md
  - resource: .claude-plugin/plugin.json
generated:
  by: process:ktl-librarian
  at: "2026-12-29T23:38:15Z"
  revision: "5870c8b632f34b38c874468d27cd2cd0261cb905"
status: draft
verified:
  - by: process:ktl-librarian
    at: "2026-10-22T18:19:05Z"
references:
  - https://w3id.org/lmodel/schema-sidecar/knowledge/services/schema-sidecar-package
  - https://w3id.org/lmodel/schema-sidecar/knowledge/services/repository-contract
---

# Overview

A merge to `main` that carries a `feat:`, `fix:`, `security:` or breaking commit waits in `semantic-release.yml` for a reviewer of the `release` environment.[^contributing-releasing-types] Once a reviewer approves it, the workflow promotes `## [Unreleased]` in `CHANGELOG.md` to the next version. It runs semantic-release with `--dry-run` only, so it creates no tag and no release.

A maintainer then runs `publish.yml` by hand with that version, as `vMAJOR.MINOR.PATCH`. The workflow refuses a version that is not the changelog's top entry, or a tag that exists. It runs the contract and the tests again, and `gh skill publish` creates the tag and the release. Both skills are released together under that tag.

`publish.yml` then dispatches two workflows on the new tag:

- `knowledge-release.yaml` attaches the knowledge bundle to the release as a zip.
- `pypi.yml` builds the schema-sidecar package and uploads it where the repository variable `PYPI_RELEASE_ENABLED` says: nowhere when it is unset, TestPyPI for `testpypi`, and PyPI for `true`.[^contributing-pypi-variable]

## What a pull request needs

A pull request whose commits would release needs a typed title, because a squash merge takes its subject from the title. It also needs an entry under `## [Unreleased]`. The `plan` job checks both, and previews the next version.

## What an installer reads

Installers read the tag. The plugin marketplace reads `main`, and `plugin.json` carries no `version`, so that it always does.

`CHANGELOG.md` follows Keep a Changelog. A change that alters what a skill does adds a line or two under `## [Unreleased]`, and the contract fails when one released version has two headings.

[^contributing-releasing-types]: CONTRIBUTING.md, Releasing (maintainers)

[^contributing-pypi-variable]: CONTRIBUTING.md, Releasing (maintainers)
