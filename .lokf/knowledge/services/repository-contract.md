---
type: Service
id: https://w3id.org/lmodel/schema-sidecar/knowledge/services/repository-contract
title: Repository contract
description: "scripts/validate-repository.sh and the validate.yml workflow: the checks every pull request runs on this repository, covering skill shape, links, word budgets, the one template pin, shared action pins, prerequisites rows, the changelog, invisible characters, plus pytest, ShellCheck, actionlint, markdownlint, lychee, codespell and the install smoke test."
resource: scripts/validate-repository.sh
tags:
  - ci
  - validate
  - contract
references:
  - https://w3id.org/lmodel/schema-sidecar/knowledge/glossary/template-pin
  - https://w3id.org/lmodel/schema-sidecar/knowledge/services/linkml-sidecar-workflow
sources:
  - resource: scripts/validate-repository.sh
  - resource: .github/workflows/validate.yml
    id: validate-schedule
    excerpt: '- cron: "0 6 * * 1" # Mondays at 06:00 UTC'
  - resource: .github/dependabot.yml
  - resource: scripts/copy-template-pins.py
generated:
  by: process:ktl-librarian
  at: "2026-12-29T23:38:15Z"
  revision: "a4b94d91792f3adbbaf9c0e62ff62b164903ddd7"
status: draft
verified:
  - by: process:ktl-librarian
    at: "2026-10-22T15:14:26Z"
---

# Overview

`scripts/validate-repository.sh` is the repository contract. Its numbered checks are:

1. exactly the intended skill directories exist;
2. each `SKILL.md` exists with that exact filename;
3. each declared name matches its directory, each skill states `compatibility`, each description ends in a `Keywords:` list, and the plugin manifest and its marketplace entry carry the same keywords;
4. no duplicate `SKILL.md` under `skills/`, and none under `templates/`;
5. relative references resolve from each linking file's own directory, and a link to this repository's `main` names a file the change holds;
6. shell scripts pass ShellCheck, and Python scripts parse;
7. word budgets, for each `SKILL.md` and for `CONTRIBUTING.md`;
8. the one template pin, held in the scaffold driver, and every other mention of it under `skills/` and `docs/` and in `README.md` and `CONTRIBUTING.md`;
9. every action in the workflow templates and this repository's own workflows is pinned to a commit, and an action a template shares with this repository's workflows carries the same commit in both;
10. every line the preflight can print as missing or a warning has a row in `prerequisites.md`;
11. `CHANGELOG.md` never carries two headings for one released version;
12. no tracked file holds a character a reader cannot see.

Check 9 leaves the `knowledge-*.yaml` workflows out of the shared-pin comparison, because they are ktl-sidecar's copies and carry the pinned KTL release's pins. The Forgejo template names each action by its full address, so check 9 drops the host part before it compares. Dependabot opens one weekly pull request for every action bump, and it fails check 9 until `scripts/copy-template-pins.py` has copied the new commits into both templates on its branch.

## The workflow

`.github/workflows/validate.yml` runs on every pull request, every push to `main`, weekly on Mondays at 06:00 UTC, and on demand.[^validate-schedule] Each concern is its own job:

- the contract, and the Agent Skills spec check (`gh skill publish --dry-run`);
- the fast and slow tests, against a clone of the pinned template whose tag must still name the pinned commit. One slow test runs the preflight under bash 3.2 in a container;
- ShellCheck;
- actionlint, on this repository's workflows and the GitHub template;
- the install smoke test;
- markdownlint, lychee, a check of GitHub issue and pull request links through the API, and codespell.

A link that fails lychee is checked again a minute later, and only the second pass can fail the job. A link to `raw.githubusercontent.com` that still answers 503 is a warning.

[^validate-schedule]: .github/workflows/validate.yml, the `schedule` trigger
