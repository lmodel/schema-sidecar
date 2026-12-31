---
type: Service
id: https://w3id.org/lmodel/schema-sidecar/knowledge/services/linkml-preflight
title: linkml-preflight.sh
description: "The read-only preflight both skills run first: one screen of ok, warn, missing and info lines, or JSON with --json, about the host's shell, git, forge, uv, Python, copier, just and network, where a LinkML project or schema sits or would go, how to run the tools on it, how many people have committed to it, a .lokf/ bundle and Pages, ending in what is missing and which steps that disables."
resource: skills/linkml-sidecar/templates/scripts/linkml-preflight.sh
tags:
  - preflight
  - prerequisites
  - json
isPartOf:
  - https://w3id.org/lmodel/schema-sidecar/knowledge/playbooks/linkml-sidecar-skill
sources:
  - resource: skills/linkml-sidecar/templates/scripts/linkml-preflight.sh
    id: preflight-exit-code
    excerpt: "Exit 0 always: the skills read the lines; nothing here is a gate."
  - resource: skills/linkml-sidecar/references/prerequisites.md
  - resource: skills/linkml-sidecar/references/layouts.md
  - resource: skills/linkml-sidecar/SKILL.md
generated:
  by: process:ktl-librarian
  at: "2026-12-29T23:38:15Z"
  revision: "5870c8b632f34b38c874468d27cd2cd0261cb905"
status: draft
verified:
  - by: process:ktl-librarian
    at: "2026-12-31T13:30:23Z"
---

# Overview

`templates/scripts/linkml-preflight.sh` says what a host can and cannot do for the two skills, on one read-only screen. linkml-sidecar runs it first, from the skill's directory, naming the host's root. The scaffold installs a copy at `.linkml/scripts/linkml-preflight.sh`. linkml-author runs this one when linkml-sidecar is installed beside it, or else that copy, to find the schema and the way to run the tools on it.

Each line is `ok`, `warn`, `missing` or `info`, then one summary line:

```text
Preflight: <n> missing, <m> warning(s). Missing disables: <steps>.
```

With `--json` as its first argument, every line is one JSON object with a `status`, a `key` and a `text`, and the last carries the two counts. The script always exits 0, because the skills read the lines and nothing here is a gate.[^preflight-exit-code] It uses bash 3.2 and POSIX tools only, so it runs on macOS's stock bash and on Git for Windows.

Text from the repository, such as a name or a link's target, is printed without control characters, and in quotes when it holds anything but letters, digits and path punctuation. No value can start a line of its own. Of a remote's address it prints the host name only, never a user name or a password.

## What it checks

It shows:

- the host and shell, and a folder a sync service carries;
- whether the tree is under git, and on which forge;
- whether `uv`, Python 3.11 or later, `copier` and `just` run, and, when copier does not, why uv says it cannot;
- whether the template's source and the package index answer, as git and uv reach them: the template through `LINKML_TEMPLATE_SRC` or a git `insteadOf` rule, the index through `UV_DEFAULT_INDEX` or a `uv.toml`. Where the skill carries the template, only the index is asked;
- what the host already holds: a sidecar, a schema project elsewhere, configuration files in `.linkml/`, or schema files outside any project;
- with no project or schema yet, whether a new project goes at the root or in a sidecar, on its `layout` line;
- how lint and the generators run there, on its `tools` line;
- where the generators' settings are, with an offer to move a `config.yaml` to `.linkml/generators.yaml`;
- whether the sidecar's `uv.lock` was made against another package index than the one uv reads here, on its `lock` line;
- whether the sidecar's copy of this script is the one the installed skill writes, on its `preflight` line;
- whether the `linkml_schema` doorway leads to the sidecar's schema folder;
- how many people have committed to the schema folder, with bot commits counted apart and up to five names quoted as data, on its `authors` line, which linkml-author reads before offering a refactor;
- whether a `.lokf/` bundle is present, which the skills never write, with a warning where an older linkml-sidecar tied the schema to it;
- whether the host already publishes Pages;
- which workflows the host has in the folder its forge reads, and whether the sidecar's is among them. On Forgejo that folder is the first of `.forgejo/workflows/`, `.gitea/workflows/` and `.github/workflows/` that exists;
- whether the root declares a uv workspace.

`LINKML_PREFLIGHT_OFFLINE=1` skips the two checks that reach the network, for tests and air-gapped machines.

## How it finds the schema

It finds a schema by its files, never by its folder's name. It looks for a project in `.linkml/`, at the repository root, in the directory it was started in, and in every directory one level down. Copier answers whose `_src_path` names linkml-project-copier, or a `config.public.mk`, make a project. When `config.public.mk` is absent, the answers' `project_slug` names the schema. A second project is reported on an `also` line. With no project anywhere, it finds schema files by content and prints up to five of them, each on an `ok schema` line.

Only `.linkml/.copier-answers.yml` means a sidecar. A `.linkml/` holding other files is reported as holding configuration files, or as empty. `skills/linkml-sidecar/references/layouts.md` states the rule.

## When a line needs someone else

`skills/linkml-sidecar/references/prerequisites.md` translates each line: what it means, what it stops, who normally puts it right, and what to send that person. The contract checks that every line the preflight can print as missing or a warning has a row there.

[^preflight-exit-code]: skills/linkml-sidecar/templates/scripts/linkml-preflight.sh, the header comment
