---
lokf_version: "0.2"
okf_version: "0.2"
base_iri: https://w3id.org/lmodel/schema-sidecar/knowledge/
context: https://w3id.org/lokf/context.jsonld
title: schema-sidecar Knowledge Bundle
description: "Two Agent Skills that give a repository a LinkML data model: linkml-sidecar installs a linkml-project-copier project, at the root of an empty repository or as a hidden .linkml/ sidecar beside the code of any other, and linkml-author turns its dummy schema into the real model and keeps it generated, documented and tested."
license: https://creativecommons.org/licenses/by/4.0/
publisher:
  type: Person
  id: https://w3id.org/lmodel/schema-sidecar/knowledge/person/noel-mcloughlin
  name: Noel McLoughlin
---

# schema-sidecar Knowledge Bundle

A [LOKF](https://lokf.nolan-nichols.com) knowledge base for schema-sidecar. Every Markdown file under `knowledge/` is one concept; together they form a queryable knowledge graph, derived from this repository's code and docs.

# Services

* [linkml-scaffold.sh](services/linkml-scaffold.md) - The scaffold script that does Steps 1 to 3 of linkml-sidecar in one deterministic run: it checks the facts and the template pin, stages the skill's files and copier's output, and moves them into .linkml/ or an empty repository's root, around the dummy or a schema the host holds (--adopt). On a finished project it takes --check, --repair, --update and --pointers-only. It exits 0, 2, 3, 4 or 5.
* [linkml-preflight.sh](services/linkml-preflight.md) - The read-only preflight both skills run first: one screen of ok, warn, missing and info lines, or JSON with --json, about the host's shell, git, forge, uv, Python, copier, just and network, where a LinkML project or schema sits or would go, how to run the tools on it, how many people have committed to it, a .lokf/ bundle and Pages, ending in what is missing and which steps that disables.
* [linkml-sidecar workflow](services/linkml-sidecar-workflow.md) - The workflow the sidecar installs in Step 5. On GitHub, templates/github/linkml-sidecar.yaml at .github/workflows/linkml-sidecar.yaml lints and tests in .linkml/ from the locked environment, builds the docs site on the default branch, and publishes it under the linkml/ subpath of gh-pages only while LINKML_DOCS_ENABLED is true. On Forgejo and Codeberg, templates/forgejo/linkml-sidecar.yaml runs the same gate and publishes to Codeberg Pages.
* [Repository contract](services/repository-contract.md) - scripts/validate-repository.sh and the validate.yml workflow: the checks every pull request runs on this repository, covering skill shape, links, word budgets, the one template pin, shared action pins, prerequisites rows, the changelog, invisible characters, plus pytest, ShellCheck, actionlint, markdownlint, lychee, codespell and the install smoke test.
* [schema-sidecar package](services/schema-sidecar-package.md) - The schema-sidecar package on PyPI: it carries both skills, the Claude Code plugin manifest and linkml-project-copier at the pin, and its command (skills install, list, path, status) copies the skills into the folder an agent reads; also how carry-template.py and pypi.yml build, check and upload it.
* [linkml-release workflow](services/linkml-release-workflow.md) - The second Step 5 workflow, templates/github/linkml-release.yaml and templates/forgejo/linkml-release.yaml: it attaches the schema to a release as one file with every import folded in, beside a checksum and, on a public GitHub repository, signed build provenance, gated by the repository variable LINKML_RELEASE_ENABLED.

# Playbooks

* [linkml-sidecar skill](playbooks/linkml-sidecar-skill.md) - The installer skill: it runs once to put a LinkML schema project from linkml-project-copier at the root of an empty repository, or in a hidden .linkml/ sidecar beside the code of any other, around a dummy schema or a schema the host already holds (--adopt), and hands off to linkml-author. On a finished project it checks, repairs or updates what it laid down.
* [linkml-author skill](playbooks/linkml-author-skill.md) - The authoring skill: it adds, changes or deprecates LinkML classes, slots, enums and types, replaces the dummy schema with the host's real model, and runs lint, gen-project and test after every change, in any repository that holds a schema: a project linkml-sidecar made, a copier or cookiecutter project wherever it sits, or a schema file on its own.
* [Installing the skills](playbooks/installing-the-skills.md) - How to install linkml-sidecar and linkml-author with gh skill, npx skills, the Claude Code plugin, PyPI or a copy of the repository, for your user or a team, pinned to one tag, and how to turn on the workflows and run the preflight and scaffold without an agent.
* [Contributing](playbooks/contributing.md) - The contributor checklist: development setup, the fast tests, the slow tests and the clone of the pinned template they need, building the PyPI package, the install smoke test, what to run before a pull request, and how to move the template pin, change the preflight and copy action pins into the workflow templates.
* [Knowledge sources](playbooks/knowledge-sources.md) - Map of the repository locations this bundle was derived from, the classes each yields, the files left out on purpose, and how to re-check each on a future refresh.
* [Knowledge website](playbooks/knowledge-website.md) - How the website in website/ is built, previewed and published: a Hugo site with a page per concept and its trust label, the lokf export files under knowledge/, and the README as its home page, deployed to GitHub Pages by knowledge-website.yaml once KNOWLEDGE_WEBSITE_ENABLED is true.

# Explanation

* [Four cases, one skill](explanation/two-patterns.md) - The four cases of giving a repository a LinkML schema and what decides between them: an empty repository gets the project at its root, a codebase gets the hidden .linkml/ sidecar around a dummy schema, a repository holding a schema but no project gets the sidecar around that schema (--adopt), and a repository that already is a schema project needs no installer.
* [Who owns which file](explanation/file-ownership.md) - Who owns each file in a .linkml/ sidecar (the template, the host or the skill) and how each changes, which template recipes never run, and how --check, --update and just update keep a sidecar current.
* [Beside a KTL bundle](explanation/beside-a-ktl-bundle.md) - How the skills treat a host that carries a .lokf/ Knowledge Trust Ladder bundle: the bundle is KTL's and neither skill writes there, the schema imports nothing from it, the skills take a schema as far as a published release, and ktl-librarian adapts published schemas into the bundle's domain vocabulary; also how an older sidecar tied to a bundle moves to the plain layout.

# References

* [Template assumptions catalogue](references/template-assumptions.md) - The catalogue, at template v0.5.0, of the twenty things linkml-project-copier assumes of a repository root (just setup, just deploy, nested workflows, the governance files, mkdocs URLs, --trust, just update, config.public.mk, the generators' settings and more), what the scaffold does about each, and which an upstream layout answer would remove.
* [linkml-project-copier](references/linkml-project-copier.md) - The upstream copier template (MIT) that every project linkml-sidecar lays down is made from, pinned at tag v0.5.0, checked against the commit the scaffold driver records before copier runs it with --trust, and carried inside the schema-sidecar package.
* [LinkML](references/linkml.md) - LinkML, the modelling language the sidecar's schema is written in; linkml.io is the canonical site for what it means, its schemas and its generators (JSON Schema, Pydantic, OWL, SHACL, TypeScript, docs).
* [Agent Skills specification](references/agent-skills-specification.md) - The Agent Skills format both skills follow: a folder with a SKILL.md whose frontmatter carries name, description, license and compatibility, checked in CI with gh skill publish --dry-run.
* [Knowledge Trust Ladder](references/knowledge-trust-ladder.md) - The Knowledge Trust Ladder (KTL), whose bundle is a .lokf/ folder in the host; it belongs to KTL, neither skill writes there, and a bundle takes a published release of the schema, which ktl-librarian adapts into the bundle's vocabulary.
* [Where a LinkML schema lives](references/schema-layouts.md) - The rule both skills apply to find a LinkML schema in any repository (copier answers naming linkml-project-copier, a config.public.mk, or a schema file found by content), where the preflight looks, whether a new project goes at the root or in a sidecar, how --adopt gives a found schema the toolchain in place, and what --check and --update do to a finished project.
* [Schema design for reuse](references/schema-design.md) - linkml-author's page on designing a LinkML schema that others can import and extend: which names reach the data and how a name defined twice across imports is caught (by the gate's gen-project, not by lint), attributes before slots with fundamental names kept as attributes, mixins, prefixed class names, a core plus modules as the shape importers can take a slice of, type designators instead of kind enums, typed references, no enum inheritance, minor releases that only add, and when a schema that exists can still be refactored.
* [Publishing a schema others can import](references/publishing.md) - linkml-author's page on how a schema reaches an importer: two addresses under its id (every module at schema/module.yaml and one merged file with no imports), a tagged release with a checksummed asset, a vendored copy at a tag or an import by persistent identifier and never by a code-host URL, the importmap and the order an import resolves in, and lokf's adapt for a vocabulary that shares names with yours.
* [Portability](references/portability.md) - Which hosts linkml-sidecar works on and what each one loses: macOS, RHEL, WSL2, Windows with Git for Windows or PowerShell, a company proxy, TLS certificates or package mirror, Codeberg and Forgejo, GitLab, no forge, no git, and the template from the PyPI package or a company copy instead of github.com.

# Policies

* [AI covenant](policies/ai-covenant.md) - Community norms for AI use: contributors own what they submit whatever tools helped, AI review comments are suggestions, AI systems must not post comments or replies in issues, discussions, chat or mail, and AI co-authorship in commit messages is discouraged.
* [Code of conduct](policies/code-of-conduct.md) - The Contributor Covenant code of conduct that covers participation in this repository.
* [Releasing](policies/releasing.md) - How a release is cut: semantic-release.yml promotes Unreleased in CHANGELOG.md to the next version after a merge to main, a maintainer runs publish.yml by hand with that version, gh skill publish creates the tag and the release for both skills, and publish.yml dispatches the knowledge bundle's zip and pypi.yml, which uploads the package to PyPI when PYPI_RELEASE_ENABLED is true.
* [Security policy](policies/security.md) - How to report a vulnerability in schema-sidecar, which release gets fixes, what holds each workflow and script that executes in this repository (read-only tokens, environments, pinned actions, harden-runner), and what is not covered.

# Glossary

* [Sidecar](glossary/sidecar.md) - A hidden folder, .linkml/, that holds a complete schema project beside a host's own code, around a dummy schema or a schema the host already holds, with nothing in the host's build depending on it.
* [Doorway](glossary/doorway.md) - The linkml_schema link at the host's root that shows the hidden sidecar's schema folder under an ordinary, visible name.
* [Dummy schema](glossary/dummy-schema.md) - The small placeholder schema a new LinkML project holds, the Person example, which lints clean and which linkml-author replaces with the host's real model.
* [Template pin](glossary/template-pin.md) - The one place the linkml-project-copier version is fixed: LINKML_TEMPLATE_REF and LINKML_TEMPLATE_SHA in the scaffold driver, a tag checked against its commit before copier runs with --trust on that commit; also how a project moves to the pin and how the pin itself moves.
* [Domain schema](glossary/domain-schema.md) - A LinkML schema that models a domain and that a LinkML project owns, in .linkml/src/<slug>/schema/ or src/<slug>/schema/; it imports nothing from .lokf/, and the skills take it as far as a published release, which a KTL bundle may adapt into its domain vocabulary.
* [The gate](glossary/the-gate.md) - linkml-author's check after every schema edit: lint, then gen-project, then test, through the project's justfile or Makefile, or the three LinkML tools directly for a schema with no project.
* [Domain vocabulary](glossary/domain-vocabulary.md) - The schema files a KTL bundle keeps in .lokf/schema/: published, curated vocabulary that ktl-librarian builds with lokf adapt from published schemas of this repository or any other, or from none. linkml-sidecar never writes there, and linkml-author edits a file there only when a person names it.
