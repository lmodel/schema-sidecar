---
type: Playbook
id: https://w3id.org/lmodel/schema-sidecar/knowledge/playbooks/knowledge-sources
title: Knowledge sources
description: Map of the repository locations this bundle was derived from, the classes each yields, the files left out on purpose, and how to re-check each on a future refresh.
genre: how-to
resource: .
sources:
  - resource: README.md
  - resource: docs
  - resource: CONTRIBUTING.md
  - resource: AI_COVENANT.md
  - resource: CODE_OF_CONDUCT.md
  - resource: SECURITY.md
  - resource: CHANGELOG.md
  - resource: .claude-plugin
  - resource: skills/linkml-sidecar
  - resource: skills/linkml-author
  - resource: scripts
  - resource: tests/conftest.py
  - resource: pyproject.toml
  - resource: src/schema_sidecar
  - resource: .pypi
  - resource: .release
  - resource: .releaserc.json
  - resource: .github
  - resource: website
generated:
  by: process:ktl-librarian
  at: "2026-12-31T13:30:23Z"
status: draft
verified:
  - by: process:ktl-librarian
    at: "2026-12-30T00:26:12Z"
exclusions:
  - resource: LICENSE
    reason: It is the Apache-2.0 text, which the License section of docs/architecture.md names.
  - resource: llms.txt
    reason: It points agents at the skills and this bundle, and states nothing the skills and docs/install.md do not.
  - resource: tests
    reason: Beyond conftest.py, which says how to run them, the tests exercise the scripts and describe no behaviour of their own.
  - resource: pytest.ini
    reason: It configures pytest for this repository's own tests.
  - resource: .gitignore
    reason: It names local and build files, and says nothing about the skills.
  - resource: .markdownlint-cli2.jsonc
    reason: It configures the Markdown lint of this repository's own files.
  - resource: lychee.toml
    reason: It configures the link check of this repository's own files.
  - resource: .codespellrc
    reason: It configures the codespell check of this repository's own files.
  - resource: .github/PULL_REQUEST_TEMPLATE/knowledge-sync.md
    reason: It is a copy of a ktl-sidecar template, which keeps this bundle and not the skills.
---

# Overview

This bundle is derived from the repository's own files. Each row names a source, the classes it yields, and how to re-check it.

| Source | Yields | Re-check |
| --- | --- | --- |
| `skills/linkml-sidecar/SKILL.md`, `skills/linkml-author/SKILL.md` | one `Playbook` per skill, and the glossary | the frontmatter `description` and `compatibility`, the Scope section and the guardrails |
| `skills/linkml-sidecar/scripts/`, `templates/scripts/`, `templates/github/`, `templates/forgejo/` | `Service` for the scaffold, the preflight and the workflow | each script's header comment and options, and the workflow's jobs |
| `skills/linkml-sidecar/references/`, `skills/linkml-author/references/` | a `Document` for the layouts, assumptions, portability, schema design and publishing pages | the headings, and the template version in `template-assumptions.md` |
| `skills/linkml-sidecar/templates/linkml/` | the dummy schema term, and part of file ownership | the `schema/plain/` files, and the ownership table of the sidecar's README |
| `README.md`, `docs/architecture.md` | the four cases, the sidecar term, file ownership, and the KTL and linkml-project-copier references | the section headings |
| `docs/install.md`, `.claude-plugin/` | the install playbook | the section headings and the commands |
| `CONTRIBUTING.md`, `.github/pull_request_template.md`, `tests/conftest.py`, `scripts/smoke-test-install.sh`, `scripts/copy-template-pins.py` | the contributing playbook | the checklist |
| `CONTRIBUTING.md`, `CHANGELOG.md`, `.releaserc.json`, `.release/`, and the `semantic-release.yml` and `publish.yml` workflows | the release policy | the Releasing section and each workflow's header |
| `pyproject.toml`, `src/schema_sidecar/`, `scripts/carry-template.py`, `.pypi/`, `.github/workflows/pypi.yml` | the schema-sidecar package | the command's options and the workflow's jobs |
| `scripts/validate-repository.sh`, `.github/workflows/validate.yml`, `.github/dependabot.yml` | the repository contract | the numbered check comments and the job names |
| `AI_COVENANT.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md` | `Policy` | the section headings |
| `website/`, `.github/workflows/knowledge-website.yaml` | the knowledge website playbook | `website/README.md`, the comments in `website/site.toml`, and the header of `website/scripts/build.sh` |

## Left out on purpose

The `exclusions` list of this concept names each file left out, with its reason. Two groups inside a listed folder yield no concept either:

- The other `.github/workflows/knowledge-*.yaml` workflows are ktl-sidecar's copies, which keep this bundle, not the skills.
- The metamodel, generator, source-mapping and lmodel pages in `skills/linkml-author/references/` are working detail for an author at the schema, and the skill's own page says when to open each.
