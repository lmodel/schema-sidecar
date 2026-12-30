# Architecture

This page explains how schema-sidecar gives a repository a LinkML data model, at the root of a new repository or beside the code of an existing one without touching its build, what each of its two skills does, and why. [Install](install.md) says how to get them.

## A sidecar beside the code

A **sidecar** is one hidden folder, `.linkml/`, beside the host's code. It holds a complete [linkml-project-copier](https://github.com/linkml/linkml-project-copier) project: the schema in one file, and a `just` recipe for every generator, from JSON Schema and Pydantic models to OWL, SHACL, TypeScript and a documentation site. One visible doorway, `linkml_schema`, links to the schema's folder for file managers that hide dot-folders. One workflow checks the schema on every pull request that touches it, and another attaches it to a release as one file. Nothing in the host's build depends on any of it, and the README inside says how to remove it.

The schema is the source: everything the generators write is build output.

## Two skills

| Skill | Role | Runs |
| --- | --- | --- |
| [`linkml-sidecar`](../skills/linkml-sidecar/SKILL.md) | **The installer.** It runs the preflight, gathers the project's facts from its manifests, README and git remote, runs one scaffold script, validates the result with the project's own tools, and hands off with a list of what it guessed. On a finished project it says what differs from what it lays down now, restores a missing file it owns, and moves the template to its pin. | once |
| [`linkml-author`](../skills/linkml-author/SKILL.md) | **The author.** It replaces the dummy schema with the host's model and keeps it linted, generated, documented and tested, in a sidecar or in any repository that holds a LinkML schema. | often |

The installer never writes a class, and the author never installs or repairs the sidecar.

## Four cases

- An empty repository, or an empty folder with no git yet, gets the project at its root, with the schema in `src/<slug>/schema/` and the template's own README, docs, license and workflows. The repository *is* the schema project.

- A codebase whose maintainers do not want a schema project in their root folder gets the sidecar, around a small dummy schema that linkml-author replaces.

- A repository that holds a LinkML schema but no project gets the sidecar around that schema (`--adopt`), and the schema is neither moved nor changed.

- A repository that already is a schema project, such as [lmodel/gist](https://github.com/lmodel/gist), needs no installer. linkml-author works there as it is.

Both skills find a schema by its files, never by its folder's name, as [layouts.md](../skills/linkml-sidecar/references/layouts.md) sets out.

## Who owns which file

The template owns most of `.linkml/`: the justfile, `pyproject.toml`, `mkdocs.yml` and the rest that copier renders, and only a template update changes them. One line is the exception: for an adopted schema, the scaffold makes the `lint` line of `justfile` name the schema file. The host owns the schema, its tests and example data, the sidecar's README, license and docs pages, and `generators.yaml`. The skill owns the preflight it installed and the doorway and `merged` recipes it appended to `project.justfile`. Its `--repair` restores one that is missing, and replaces a preflight or a `merged` recipe an earlier release wrote. [The README every sidecar carries](../skills/linkml-sidecar/templates/linkml/README.md) maps every file to its owner.

The template assumes it owns a repository root, so it renders workflows, governance files, a `setup` recipe and a `deploy` recipe that are inert or harmful in a subfolder. The scaffold switches each of them off, and [template-assumptions.md](../skills/linkml-sidecar/references/template-assumptions.md) says how, row by row. Its last column marks the rows that a `layout: sidecar` answer would remove. [linkml-project-copier#187](https://github.com/linkml/linkml-project-copier/issues/187) proposes that answer upstream.

## The scaffold trusts the template only at its pin

Copier runs template code while it renders (`--trust`), so the scaffold first checks that the pinned tag still names the commit it records, and stops if the tag has moved. Copier is then given that commit, not the tag, so it renders the files that were read. A company copy of the template works the same way: its tag must name the same commit.

The host is somebody's repository, and what it holds is data. A name in it cannot forge a line of the scaffold's or the preflight's output, and a folder in it cannot stand in for the template. Nothing is written through a link that leads out of the repository, and a license is copied through a link only from a file git tracks. The scaffold renders into a staging folder beside `.linkml/` and moves the files in only when no name clashes with a file already there. A failure removes the staging folder and nothing else.

## What never runs

In a sidecar, `just setup` runs `git init` and commits, which would nest a repository inside the host, and `just deploy` pushes the root of the host's `gh-pages` branch. Neither ever runs there. At the root of a new repository with no git yet, `just setup` is the template's own first run. The sidecar's workflow builds the site and publishes it under the `linkml/` subpath only, once a repository variable says so: to GitHub Pages, or to Codeberg Pages with the Forgejo workflow. The release workflow waits in the same way: until a person starts it or sets its variable, a release gains nothing.

## With Knowledge Trust Ladder

A [Knowledge Trust Ladder (KTL)](https://w3id.org/ktl/) bundle, `.lokf/`, belongs to KTL, which maintains it. Neither skill writes there, and the schema imports nothing from it. The skills take a schema as far as a published release, with the schema attached to it as one file. A bundle's *domain vocabulary* may draw on several published schemas, from this repository or any other, and ktl-librarian builds it with `lokf adapt` ([domain-vocabulary.md](https://github.com/noelmcloughlin/knowledge-trust-ladder/blob/main/skills/ktl-librarian/references/domain-vocabulary.md)).

## Keeping it current

linkml-sidecar's `--check` says where a project stands against the skill's pin, and its `--update` moves the template there with `copier update`: it fetches the template once, checks both versions copier renders in that copy, and has copier read it. `cd .linkml && just update` is the template's own recipe: it moves the template to its latest release, which nothing checks first, and upgrades LinkML in `uv.lock`. Run it when a person asks, on a clean tree, read the diff, and commit `uv.lock` and `.copier-answers.yml` with it. The preflight says which release a sidecar is at.

## Read on

| | |
| --- | --- |
| How to install the two skills, pin them and turn on the workflows | [install.md](install.md) |
| Another operating system or forge, a company network, or no git | [portability.md](../skills/linkml-sidecar/references/portability.md) |
| What each preflight line means, and who fixes it | [prerequisites.md](../skills/linkml-sidecar/references/prerequisites.md) |
| What the two workflows do, and their Forgejo versions | [automation.md](../skills/linkml-sidecar/references/automation.md) |
| Designing a schema that others can import | [schema-design.md](../skills/linkml-author/references/schema-design.md) |
| Contributing, and what each release changed | [CONTRIBUTING.md](../CONTRIBUTING.md), [CHANGELOG.md](../CHANGELOG.md) |

## Credits

- The [LinkML community](https://linkml.io/), creators of LinkML and of [linkml-project-copier](https://github.com/linkml/linkml-project-copier), the template every sidecar is made from, under the MIT License.
- [copier](https://copier.readthedocs.io/), which renders a sidecar and keeps it current.

## License

[Apache License 2.0](../LICENSE). The generated projects carry the host's own license.
