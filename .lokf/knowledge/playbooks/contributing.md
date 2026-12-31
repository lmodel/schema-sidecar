---
type: Playbook
id: https://w3id.org/lmodel/schema-sidecar/knowledge/playbooks/contributing
title: Contributing
description: "The contributor checklist: development setup, the fast tests, the slow tests and the clone of the pinned template they need, building the PyPI package, the install smoke test, what to run before a pull request, and how to move the template pin, change the preflight and copy action pins into the workflow templates."
genre: how-to
resource: CONTRIBUTING.md
tags:
  - contributing
  - tests
  - template pin
  - pypi
  - forgejo
dependsOn:
  - https://w3id.org/lmodel/schema-sidecar/knowledge/services/repository-contract
references:
  - https://w3id.org/lmodel/schema-sidecar/knowledge/glossary/template-pin
  - https://w3id.org/lmodel/schema-sidecar/knowledge/references/template-assumptions
  - https://w3id.org/lmodel/schema-sidecar/knowledge/services/schema-sidecar-package
  - https://w3id.org/lmodel/schema-sidecar/knowledge/policies/releasing
  - https://w3id.org/lmodel/schema-sidecar/knowledge/policies/ai-covenant
  - https://w3id.org/lmodel/schema-sidecar/knowledge/policies/code-of-conduct
sources:
  - resource: CONTRIBUTING.md
    id: contributing-known-tags
    excerpt: add the pin it replaces to `KNOWN_TAGS` in `linkml-scaffold.py` so `--update` can check it
  - resource: .github/pull_request_template.md
  - resource: tests/conftest.py
  - resource: scripts/smoke-test-install.sh
  - resource: scripts/carry-template.py
  - resource: scripts/copy-template-pins.py
generated:
  by: process:ktl-librarian
  at: "2026-12-31T13:30:23Z"
status: draft
verified:
  - by: process:ktl-librarian
    at: "2026-12-30T00:07:15Z"
---

# Overview

The skills need no build step: they are Markdown, YAML, shell and Python. Only the PyPI package is built. Clone the repository, then run the contract and the fast tests:

```bash
bash scripts/validate-repository.sh
uv run --no-project --with-requirements tests/requirements.txt pytest
```

The fast tests run the scaffold against `tests/fake_copier.py`, an offline stand-in for copier, and make no network call. The slow tests run the real template. Clone the pinned tag, then run pytest with `LINKML_SIDECAR_SLOW=1`. They need uv, just and the network:

```bash
git clone --branch v0.5.0 https://github.com/linkml/linkml-project-copier .template-cache/linkml-project-copier
LINKML_SIDECAR_SLOW=1 uv run --no-project --with-requirements tests/requirements.txt pytest -m slow
```

To build the package, carry the template from that clone first. The build fails without it:

```bash
python3 scripts/carry-template.py --clone .template-cache/linkml-project-copier
uv build --build-constraints .pypi/requirements.txt --require-hashes
```

To try a change end to end, run `bash scripts/smoke-test-install.sh "$PWD"`. It installs the skills from your clone into a throwaway repository with `npx skills`, then runs the installed preflight and the scaffold's dry run from there.

## Before a pull request

- Run `bash scripts/validate-repository.sh` and `pytest`. CI runs both, plus ShellCheck, `actionlint`, markdownlint, lychee, codespell, the install smoke test and the slow tests.
- Run `gh skill publish --dry-run` if you have the GitHub CLI. It is the Agent Skills spec check that `validate.yml` runs.
- Add a line or two under `## [Unreleased]` in `CHANGELOG.md` when a change alters what a skill does.

The pull request template's checklist is the short form of this list.

## Moving the template pin

1. Change `LINKML_TEMPLATE_REF` and `LINKML_TEMPLATE_SHA` in the scaffold driver.
2. Add the pin it replaces to `KNOWN_TAGS` in `linkml-scaffold.py`, so `--update` can check it.[^contributing-known-tags]
3. Re-walk `template-assumptions.md` against the new version and bump its heading.
4. Re-run the slow tests, and update the version in the Sources note of linkml-sidecar's `SKILL.md`.
5. Push the new tag to `lmodel/linkml-project-copier`, where `pypi.yml` fetches the template.

The contract holds every mention to the one pin.

## Changing the preflight or the merged recipe

Add the hash of the copy the change replaces to `EARLIER_PREFLIGHTS`, or the text of a changed `merged` recipe to `EARLIER_MERGED`, in `linkml-scaffold.py`, so `--repair` replaces that copy in a host. `tests/test_history.py` names a missing entry.

## Changing a workflow template

- A file under `templates/github/` or `templates/forgejo/` names every action by commit SHA, with its version in a comment.
- Dependabot does not reach either folder. Run `python3 scripts/copy-template-pins.py` on its weekly pull request and commit the result. The contract fails until the pins agree.
- `actionlint` cannot read a Forgejo template, which names Codeberg's runner label and each action by its full address, so `tests/test_forgejo_workflow.py` and `tests/test_release_workflow.py` hold their shape. Run a change to one once with `forgejo-runner exec --image ghcr.io/catthehacker/ubuntu:act-latest`, Codeberg's default image; `linkml-release.yaml` needs a Forgejo server to upload to.

## Editing scope

A change to what an agent should do needs its reason in the pull request, and keeps the boundary: linkml-sidecar installs and repairs, linkml-author authors, and neither edits a generated file or a template-owned one.

[^contributing-known-tags]: CONTRIBUTING.md, Before opening a pull request
