---
type: Policy
id: https://w3id.org/lmodel/schema-sidecar/knowledge/policies/security
title: Security policy
description: How to report a vulnerability in schema-sidecar, which release gets fixes, what holds each workflow and script that executes in this repository (read-only tokens, environments, pinned actions, harden-runner), and what is not covered.
resource: SECURITY.md
tags:
  - security
  - vulnerability
  - github actions
  - permissions
references:
  - https://w3id.org/lmodel/schema-sidecar/knowledge/policies/releasing
  - https://w3id.org/lmodel/schema-sidecar/knowledge/services/repository-contract
  - https://w3id.org/lmodel/schema-sidecar/knowledge/services/schema-sidecar-package
sources:
  - resource: SECURITY.md
    id: security-supported-versions
    excerpt: "**Only the latest release receives fixes.**"
  - resource: SECURITY.md
    id: security-workflow-permissions
    excerpt: "Every workflow declares `permissions: {}` at the top, pins its actions to commit hashes, and runs harden-runner in audit mode."
  - resource: .github/workflows/codeql.yml
  - resource: .github/workflows/scorecard.yml
generated:
  by: process:ktl-librarian
  at: "2026-12-30T00:07:15Z"
  revision: "sha256:f2c4abbd580b177d6bf9646c5337e2bf092dc688d6c668b05860791f9db2d578"
status: draft
verified:
  - by: process:ktl-librarian
    at: "2026-12-31T13:30:23Z"
---

# Overview

`SECURITY.md` says how to report a vulnerability, what this repository releases, and what holds each surface that executes here. The reasoning lives in each workflow's header and in the Knowledge Trust Ladder's shared [threat model](https://github.com/noelmcloughlin/knowledge-trust-ladder/blob/main/docs/threat-model.md).

## Reporting

Use GitHub's [private vulnerability reporting](https://github.com/lmodel/schema-sidecar/security/advisories/new), not a public issue or a pull request. Say which file is affected, how it is exploitable, and whether it reaches an installed skill, the PyPI package or only this repository's automation. One person maintains the repository, so expect a first reply in days, not hours, and no bounty.

Only the latest release receives fixes.[^security-supported-versions] A security fix is released as a patch and noted in `CHANGELOG.md`.

## What holds each surface

- `validate.yml` and `knowledge-registrar.yaml` run on pull requests in read-only jobs, and the tests install the versions `tests/requirements.txt` pins.
- `publish.yml` and `pypi.yml` are dispatched by hand. Tagging and releasing run in the `release` environment, limited to `main`, which does not require a reviewer's approval. The upload runs in the `pypi` environment, limited to `v*` tags. The job that attaches the package's checksums holds `contents: write` outside any environment.
- `semantic-release.yml` runs semantic-release with `--dry-run` only, and commits the promoted changelog section itself.
- `knowledge-website.yaml` builds under a read-only token, and only its deploy job can write to Pages.
- `scorecard.yml` and `codeql.yml` publish the OpenSSF Scorecard and scan the code from a read-only checkout.
- The knowledge librarian's agent job does not hold a write token, the knowledge sync does not run an agent, and a person merges each pull request.
- The scaffold, which an agent runs in another repository, checks the carried template against its record and the pin before it uses the copy.

Every workflow declares `permissions: {}` at the top, pins its actions to commit hashes, and runs harden-runner in audit mode.[^security-workflow-permissions] The repository's settings require that pinning, block deletion of and force-pushes to `main`, block moving or deleting a `v*` tag, and turn on secret scanning with push protection.

## Not covered

Report a fault in LinkML, its generators or its runtime to LinkML, and one in linkml-project-copier to its maintainers. A compromised runner, upstream action or agent harness is out of scope, but report a finding in one anyway, with its scope and a reproduction.

[^security-supported-versions]: SECURITY.md, Supported versions

[^security-workflow-permissions]: SECURITY.md, What executes here
