---
type: Playbook
id: https://w3id.org/lmodel/schema-sidecar/knowledge/playbooks/installing-the-skills
title: Installing the skills
description: How to install linkml-sidecar and linkml-author with gh skill, npx skills, the Claude Code plugin, PyPI or a copy of the repository, for your user or a team, pinned to one tag, and how to turn on the workflows and run the preflight and scaffold without an agent.
genre: how-to
resource: docs/install.md
tags:
  - install
  - gh skill
  - npx skills
  - claude plugin
  - pypi
  - uvx
  - pin
references:
  - https://w3id.org/lmodel/schema-sidecar/knowledge/playbooks/linkml-sidecar-skill
  - https://w3id.org/lmodel/schema-sidecar/knowledge/playbooks/linkml-author-skill
  - https://w3id.org/lmodel/schema-sidecar/knowledge/services/schema-sidecar-package
  - https://w3id.org/lmodel/schema-sidecar/knowledge/services/linkml-scaffold
  - https://w3id.org/lmodel/schema-sidecar/knowledge/services/linkml-preflight
sources:
  - resource: docs/install.md
    id: install-gh-skill-version
    excerpt: version 2.90.0 or later. It defaults to GitHub Copilot
  - resource: docs/install.md
    id: install-older-python
    excerpt: With an older default Python, `uvx schema-sidecar` and `pipx run` take an earlier release and do not say so.
  - resource: .claude-plugin/plugin.json
  - resource: .claude-plugin/marketplace.json
generated:
  by: process:ktl-librarian
  at: "2026-12-31T13:30:23Z"
status: draft
verified:
  - by: process:ktl-librarian
    at: "2026-10-22T15:14:26Z"
---

# Overview

Install both skills for your user, then ask your agent to set up a LinkML project: at the root of an empty repository, or as a sidecar beside the code of any other. **linkml-sidecar** runs once and hands off to **linkml-author**, which you keep using. A repository that already holds a LinkML project needs only **linkml-author**.

## GitHub CLI

This route needs `gh skill` version 2.90.0 or later.[^install-gh-skill-version] It defaults to GitHub Copilot, so pass `--agent` to name yours (`claude-code`, `github-copilot`, `cursor`, `codex`, `gemini-cli`, or another from `gh skill install --help`).

```bash
gh skill install lmodel/schema-sidecar --all --scope user
```

This is the route for a work machine: it needs github.com but no npm registry.

## Open Skills CLI

The Open Skills CLI, `npx skills`, installs both skills. This route could fail behind a company proxy or an internal npm registry. Take the GitHub CLI route there instead.

```bash
npx skills add lmodel/schema-sidecar --global --yes \
  --skill linkml-sidecar --skill linkml-author
```

In PowerShell or cmd, type the command on one line without the `\` continuation.

## Claude Code plugin

```text
/plugin marketplace add lmodel/schema-sidecar
/plugin install schema-sidecar@schema-sidecar
```

## PyPI

Each release is also the `schema-sidecar` package on PyPI, which carries both skills, the template linkml-sidecar lays down, and a command that installs them. It installs for GitHub Copilot unless you add `--agent claude-code` or `--agent codex`, or name your agent's folder with `--dest`:

```bash
uvx schema-sidecar skills install --scope user
```

Without uv, `pipx run schema-sidecar skills install --scope user` does the same. To update, run `uvx schema-sidecar@latest skills install --scope user`.

The package needs Python 3.11 or later. With an older default Python, `uvx schema-sidecar` and `pipx run` take an earlier release and do not say so.[^install-older-python] `uvx schema-sidecar@latest` fetches a newer Python and takes the newest release.

`schema-sidecar skills status` says whether the skills in each folder an agent reads are the package's.

## From a copy of the repository

Where github.com is out of reach, install from a company copy of this repository, or from a release archive. `npx skills add` and `/plugin marketplace add` take a git URL on any host, or a local path. The GitHub CLI takes a local folder, and needs no network for it:

```bash
git clone https://git.example.com/mirrors/schema-sidecar.git
gh skill install ./schema-sidecar/skills --from-local --all --scope user --agent claude-code
```

Point it at the copy's `skills/` folder, not its root.

## For your user, not the repository

The commands above install for your user, which keeps the instructions an agent follows under your control. Install into the repository only when a team wants every member on one version: leave out `--global`, or pass `--scope project`, and commit what the installer writes.

## Pin to one tag

Both skills are released together under one tag, so pin them to the same one. Append it to the skill name (`linkml-author@v0.1.1`) or pass `--pin v0.1.1`. From PyPI, the package version is the tag without its `v`: `uvx schema-sidecar@X.Y.Z skills install ...` for `vX.Y.Z`. The changelog says what each release changed.

## Turn on the workflows

linkml-sidecar can install two workflows. A repository variable turns on the part of each that publishes by itself (on GitHub: Settings, Secrets and variables, Actions, Variables).

| Workflow | What it does | What the variable adds |
| --- | --- | --- |
| `linkml-sidecar.yaml` | checks a sidecar's schema on every pull request that touches `.linkml/` | `LINKML_DOCS_ENABLED`, set to `true`: the documentation site is published |
| `linkml-release.yaml` | attaches the schema to a release you name, as one file with every import folded in | `LINKML_RELEASE_ENABLED`, set to `true`: it runs on every release you publish |

Both have a version for Forgejo and Codeberg. `skills/linkml-sidecar/references/automation.md` says how to set each one up.


## Run the scripts without an agent

The two scripts of **linkml-sidecar** work without an agent. From the host's root, with this repository cloned beside it:

```bash
bash ../schema-sidecar/skills/linkml-sidecar/templates/scripts/linkml-preflight.sh .
export PROJ_NAME="Acme Platform" PROJ_DESC="One sentence." GITHUB_ORG=acme \
  REPO_URL=https://github.com/acme/platform FULL_NAME="A Person" EMAIL=a.person@acme.example \
  LICENSE_ID=Apache-2.0 SCHEMA_ID=https://w3id.org/acme/platform DOCS_URL=https://acme.github.io/platform/linkml/
bash ../schema-sidecar/skills/linkml-sidecar/scripts/linkml-scaffold.sh --dry-run
bash ../schema-sidecar/skills/linkml-sidecar/scripts/linkml-scaffold.sh
```

Step 0 of linkml-sidecar's `SKILL.md` says where each fact comes from. Step 1 lists the exit codes and the options for a finished project: `--check`, `--repair`, `--update` and `--pointers-only`.

## What each skill needs

Both skills run from a POSIX shell: on Windows, the bash of Git for Windows. **linkml-sidecar** starts with a preflight that prints what this machine can do, and which steps are switched off by what it lacks.

- `linkml-sidecar` needs `git`, `uv`, which runs the scaffold, copier, just and the project, and Python 3.11 or later, which uv downloads when the machine has none. It needs network access once: the template from github.com and packages from PyPI, or a company copy and mirror of each.
- `linkml-author` needs the project's own recipes (`just` or `make`), or `uv`, or the host's own environment where it already installs `linkml`.

Behind a company proxy or package mirror, on RHEL, or under WSL2, `skills/linkml-sidecar/references/portability.md` says what to set. If you cannot act on a line the preflight prints, `skills/linkml-sidecar/references/prerequisites.md` gives a request note for whoever can.

[^install-gh-skill-version]: docs/install.md, GitHub CLI

[^install-older-python]: docs/install.md, PyPI
