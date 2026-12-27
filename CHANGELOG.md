# Changelog

All notable changes to this project are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added

- **`linkml-scaffold.sh --check` says how a finished project differs from what the skill lays down now, and writes nothing.**
- **`--update` moves a finished project's template to the skill's pin with `copier update`: it reads the answers as copier does, fetches the template once, checks both versions copier renders in that copy, and has copier read it.**
- **The preflight takes `--json` and prints each line as a JSON object.**
- **The preflight warns when a sidecar's copy of it is not the one the installed skill writes, and `--repair scripts/linkml-preflight.sh` replaces a copy an earlier release wrote.**
- **CI runs the preflight under bash 3.2 with BusyBox tools, in a container.**

### Changed

- **The scaffold's step list moved from linkml-sidecar's SKILL.md to layouts.md, and repeated rules were cut.**
- **linkml-author's rules agree with its references: a public term may be an element's identity, a `slot_uri` sits on an attribute, `.linkmllint.yaml` opens with `extends: recommended`, OWL, Java, TypeScript and Pydantic settings go on the `LINKML_GENERATORS_*_ARGS` lines, `just testdoc` is a person's command, and the never-edit list names every generated path.**
- **metamodel.md says what `gen-owl` writes: `skos:exactMatch` for `exact_mappings`, the `meaning` as a value's own IRI, a value without one as a class under the enum's IRI, and a declared `Any` class.**
- **The cookiecutter layout is described with its Makefile targets, its example folder and its authored docs folder, and the skills' links name lmodel/schema-sidecar.**
- **publishing.md's importmap example keeps the vendored schema outside the schema's folder, and says that `linkml-lint` does not take an importmap.**
- **The sidecar copies and the skills pin are at Knowledge Trust Ladder [v0.73.0](https://github.com/noelmcloughlin/knowledge-trust-ladder/compare/v0.71.0...v0.73.0), which mends the failing daily sync and brings the new website style.**
- **The sidecar copies and the skills pin are at Knowledge Trust Ladder [v0.75.0](https://github.com/noelmcloughlin/knowledge-trust-ladder/compare/v0.73.0...v0.75.0).** The release changed `.lokf/scripts/knowledge-conventions.sh`, `.lokf/scripts/knowledge-conventions.py`, `.lokf/scripts/knowledge-preflight.sh`, `.lokf/scripts/knowledge-apply.py`, `.lokf/scripts/knowledge-report.sh`, `.lokf/scripts/knowledge-sync.sh`, `.lokf/justfile`, `website/assets/css/site.css`, `website/assets/js/site.js`, `website/content/browse/_content.gotmpl`, `website/hugo.toml`, `website/layouts/_partials/icon.html`, `website/layouts/_partials/nav-key.html`, `website/layouts/_partials/pager.html`, `website/layouts/_partials/sidebar.html`, `website/layouts/_partials/vendor.html`, `website/layouts/baseof.html`, `website/layouts/browse/section.html`, `website/layouts/home.html`, `website/layouts/home.llms.txt`, `website/pyproject.toml`, `website/scripts/prepare.sh`, `website/scripts/vendor.sh`, `website/uv.lock`, `website/assets/js/browse-worker.js`, `website/assets/js/browse.js`, `website/layouts/_partials/browse-classes.html`, `website/layouts/_partials/browse-named.html`, `website/layouts/_partials/quick-start.html`, `website/layouts/browse/page.html` and `website/scripts/data-db.py` here. The sync also wrote the template over a local edit of `.github/workflows/knowledge-registrar.yaml`, `.github/workflows/knowledge-librarian.yaml`, `.github/workflows/knowledge-release.yaml`, `.github/workflows/knowledge-sync.yaml` and `.github/workflows/knowledge-website.yaml`.
- **The sidecar copies and the skills pin are at Knowledge Trust Ladder [v0.78.0](https://github.com/noelmcloughlin/knowledge-trust-ladder/compare/v0.75.0...v0.78.0).** The release changed `.github/workflows/knowledge-librarian.yaml`, `.github/PULL_REQUEST_TEMPLATE/knowledge-sync.md`, `.lokf/scripts/knowledge-librarian.sh`, `.lokf/scripts/knowledge-preflight.sh`, `.lokf/scripts/knowledge-sync.sh`, `website/assets/css/site.css`, `website/assets/js/site.js`, `website/content/_content.gotmpl`, `website/.gitignore`, `website/hugo.toml`, `website/layouts/_markup/render-codeblock-mermaid.html`, `website/layouts/_partials/icon.html`, `website/layouts/_partials/nav-key.html`, `website/layouts/_partials/sidebar.html`, `website/layouts/_partials/vendor.html`, `website/layouts/baseof.html`, `website/layouts/home.html`, `website/pyproject.toml`, `website/scripts/build.sh`, `website/scripts/check-links.py`, `website/scripts/prepare.sh`, `website/scripts/site-values.py`, `website/scripts/vendor.sh`, `website/uv.lock`, `.github/workflows/knowledge-website.yaml`, `website/layouts/exhibit.html` and `website/scripts/exhibit.py` here.

### Fixed

- **`--repair` restores a missing file, and refuses to write over one that differs.**
- **An adopted sidecar's `just lint` reads the schema file and the modules it imports, where it read every YAML file in the host's folder, so a schema at the host's root can be adopted; `--repair justfile` changes a sidecar already laid.**
- **`--adopt` refuses a folder the recipes cannot take unquoted.**
- **A staging directory a killed run left is skipped and reported, a stopped run removes its own and stops copier, and `vendor/` is skipped when schemas are searched.**
- **A missing copier, an unwritable host file or one that is not UTF-8 ends the run with its exit code, not a traceback.**
- **Git and copier run with every credential prompt off, and copier is stopped after ten minutes.**
- **An adopted sidecar's README no longer describes the doorway, the aside and the `llms.txt` section it does not have.**
- **The scaffold keeps a host file's CRLF line endings, repairs a dummy data file on Windows, compares a license by its bytes, and knows a code host by its host name, pages included.**
- **Step 1 passes `--host`, and a host inside the skill's own folder is refused.**
- **The preflight's `tools` line no longer takes `linkml-runtime` for `linkml`, and its `git` line says when the remote is a path on disk.**

### Security

- **The preflight prints a remote's host, not its URL, and prints repository text without control characters and in quotes, so a token or a forged line cannot reach the hand-off.**
- **The scaffold refuses a quote, a backslash or a control character in a fact the template writes as it is, and an address that lacks its scheme, is malformed, or carries a user name or a password.**
- **The template pin is verified whatever form the template's address takes, copier is given the pinned commit and not the tag, and a host folder named like the template's address is refused.**
- **Nothing is written through a link that leads out of the repository or into `.git/`, and a `LICENSE` that is a link is copied only from a file git tracks.**
- **`--repair` and `--pointers-only` refuse a sidecar whose recorded slug is not one the template takes, and an address that carries a user name or a password.**
- **`just update` is named for what it is: an unchecked move to the template's newest tag, run only when a person asks.**

## [0.7.1] - 2026-12-01

### Changed

- **Dependabot opens one weekly pull request for every action bump, and `scripts/copy-template-pins.py` copies the new pins into both workflow templates.** The CodeQL actions now move together.

### Fixed

- **The shell lint runs the runner image's shellcheck instead of downloading one.**

### Security

- **The sidecar copies and the skills pin are at Knowledge Trust Ladder [v0.69.0](https://github.com/noelmcloughlin/knowledge-trust-ladder/compare/v0.66.0...v0.69.0).** The release changed `.github/workflows/knowledge-registrar.yaml`, `.github/workflows/knowledge-librarian.yaml`, `.github/workflows/knowledge-release.yaml`, `.github/workflows/knowledge-sync.yaml`, `.github/PULL_REQUEST_TEMPLATE/knowledge-sync.md`, `.lokf/scripts/knowledge-conventions.sh`, `.lokf/scripts/knowledge-conventions.py`, `.lokf/scripts/knowledge-preflight.sh`, `.lokf/scripts/knowledge-provenance.sh`, `.lokf/scripts/knowledge-feedback.sh`, `.lokf/scripts/knowledge-apply.py`, `.lokf/scripts/knowledge-report.sh`, `.lokf/m365/ktl-docent-m365.md`, `.lokf/justfile`, `website/assets/css/site.css`, `website/assets/js/graph.js`, `website/assets/js/site.js`, `website/content/_content.gotmpl`, `website/content/knowledge/_content.gotmpl`, `website/.gitignore`, `website/hugo.toml`, `website/layouts/_markup/render-blockquote.html`, `website/layouts/_markup/render-codeblock-mermaid.html`, `website/layouts/_markup/render-heading.html`, `website/layouts/_markup/render-link.html`, `website/layouts/_partials/gendoc.html`, `website/layouts/_partials/heroes.html`, `website/layouts/_partials/icon.html`, `website/layouts/_partials/markdown-file.html`, `website/layouts/_partials/nav-key.html`, `website/layouts/_partials/route.html`, `website/layouts/_partials/schema-file.html`, `website/layouts/_partials/sidebar.html`, `website/layouts/_partials/tools.html`, `website/layouts/_partials/vendor.html`, `website/layouts/baseof.html`, `website/layouts/health.html`, `website/layouts/home.badge.json`, `website/layouts/home.llms.txt`, `website/layouts/page.atom.xml`, `website/layouts/page.html`, `website/layouts/schema/section.html`, `website/pyproject.toml`, `website/scripts/build.sh`, `website/scripts/clean-html.py`, `website/scripts/prepare.sh`, `website/uv.lock`, `.github/workflows/knowledge-website.yaml`, `website/layouts/_partials/own.html`, `website/layouts/_partials/spec.html`, `website/scripts/check-svg.py`, `website/scripts/lokf-export.py`, `website/scripts/site-values.py`, `website/scripts/uv-env.sh` and `website/scripts/vendor.sh` here.
- **`just lokf-check-refs` now checks LOKF's SHACL shapes: `.lokf/pyproject.toml` asks for `lokf[build,shacl]>=0.10.0`.**
- **The sidecar copies and the skills pin are at Knowledge Trust Ladder [v0.69.2](https://github.com/noelmcloughlin/knowledge-trust-ladder/compare/v0.69.0...v0.69.2).** The release changed `.github/workflows/knowledge-sync.yaml`, `.lokf/scripts/knowledge-apply.py` and `.lokf/scripts/knowledge-sync.sh` here.
- **The sidecar copies and the skills pin are at Knowledge Trust Ladder [v0.70.1](https://github.com/noelmcloughlin/knowledge-trust-ladder/compare/v0.69.2...v0.70.1).** The release changed `.github/workflows/knowledge-release.yaml`, `.github/workflows/knowledge-sync.yaml`, `.lokf/scripts/knowledge-report.sh`, `.lokf/scripts/knowledge-sync.sh` and `.lokf/m365/ktl-docent-m365.md` here.
- **The sidecar copies and the skills pin are at Knowledge Trust Ladder [v0.70.3](https://github.com/noelmcloughlin/knowledge-trust-ladder/compare/v0.70.1...v0.70.3).** The release changed `.github/workflows/knowledge-sync.yaml`, `.github/PULL_REQUEST_TEMPLATE/knowledge-sync.md` and `.lokf/scripts/knowledge-sync.sh` here.
- **The sidecar copies and the skills pin are at Knowledge Trust Ladder [v0.71.0](https://github.com/noelmcloughlin/knowledge-trust-ladder/compare/v0.70.3...v0.71.0).** The release changed `.github/workflows/knowledge-registrar.yaml`, `.github/workflows/knowledge-librarian.yaml`, `.github/workflows/knowledge-release.yaml`, `.lokf/scripts/knowledge-conventions.sh`, `.lokf/scripts/knowledge-sync.sh`, `website/pyproject.toml`, `website/uv.lock` and `.github/workflows/knowledge-website.yaml` here.

## [0.7.0] - 2026-11-16

### Added

- **The README shows the KTL scorecard badge.**
- **`codeql.yml` scans the Python, the JavaScript and the workflows with CodeQL.**
- **`SECURITY.md` says how to report a vulnerability and what holds each surface that executes here.**

### Changed

- **The knowledge website is built with Hugo from the ktl-website templates**, set by `website/site.toml`, in place of the Astro site.
- **The release job installs semantic-release with `npm ci` from `.github/release/package-lock.json`**, which pins every package it pulls in by hash.
- **The bundle's sidecar and the website's tools require Python 3.11 or later**, as KTL's templates do.
- **The release tools are in `.release/` and the PyPI build backend in `.pypi/`**, outside `.github/`, where Dependabot's pull requests for them were refused.

### Fixed

- **`pypi.yml`'s build check passes again.** `carry-template.py` loads the scaffold module without writing a `__pycache__` into `skills/`, which the check compares with what the wheel installs.

### Security

- **The sidecar copies are at Knowledge Trust Ladder [v0.66.0](https://github.com/noelmcloughlin/knowledge-trust-ladder/blob/v0.66.0/CHANGELOG.md), and `.lokf/pyproject.toml` pins `ktl==0.66.0`**, which the librarian installs its skill from.

## [0.6.0] - 2026-11-15

### Added

- **An empty repository gets the project at its root.** The scaffold picks the root, with the schema in `src/<slug>/schema/`, when the folder holds nothing but git's files, a README, a license and an agent's folders, and `.linkml/` otherwise; `--layout` overrides. An empty folder below a repository's root is refused until `--layout` says which, since `just setup` there would nest a repository. The preflight's `layout` line says which, and `GH_ACTION_PYPI` and `GH_ACTION_DOCS_PREVIEW` turn on the template's two optional workflows there.
- **A `merged` recipe in every sidecar's `project.justfile`.** It writes the schema with its imports merged in and its own shape kept, as `project/linkml/<slug>.yaml`: the file a release attaches and a KTL bundle adapts. `--repair project.justfile` no longer gives an adopted schema's sidecar the doorway recipe.
- **The `schema-sidecar` package on PyPI carries both skills, the Claude Code plugin manifest and the template linkml-sidecar lays down.** `uvx schema-sidecar skills install` copies the skills into the folder an agent reads, and `skills list`, `path` and `status` name, locate and check them. `publish.yml` dispatches `pypi.yml` on each release tag.
- **The scaffold lays down a project from the template the skill carries, with no network.** It checks the copy's files against the git tree its record names, and the record against the pin, then writes the answers file as a clone's would, so `just update` works as before. `LINKML_TEMPLATE_SRC` still wins, and a skill with no copy fetches the template.
- **`scorecard.yml` publishes this repository's OpenSSF Scorecard, and the README shows it beside the validation and licence badges.**

### Changed

- **The project's schema is the *domain schema*, and the bundle's copy is its *domain vocabulary*.** Both skills, their KTL pages and the host templates use the two names, and say that only a file in `.lokf/schema/` imports `lokf`. linkml-author's page for a bundle is now `ktl-domain-vocabulary.md`.
- **Neither skill writes in a KTL bundle's `.lokf/` any more.** KTL maintains it, and ktl-librarian builds its domain vocabulary from published schemas. linkml-author edits a file there only when a person names it, and never adds LOKF to a schema outside it. `layouts.md` says how an older sidecar beside a bundle moves.
- **The repository, the Claude Code plugin and the site's path are `schema-sidecar`.** A package name that starts with `linkml-` reads as the LinkML organisation's own. The skills keep their names, and `w3id.org/ktl/linkml-sidecar/` stays the documentation's address.
- **The repository is `lmodel/schema-sidecar`, and its site is at `lmodel.github.io/schema-sidecar/`.** The install commands, the host templates and the links checked against this repository name the new owner. GitHub redirects the old repository names, but not the old site.
- **The persistent identifier is `https://w3id.org/lmodel/schema-sidecar/`, beside the other lmodel repositories'.** The bundle's namespace, and so every concept's id, moves to `https://w3id.org/lmodel/schema-sidecar/knowledge/`, and `w3id.org/ktl/linkml-sidecar/` is retired. lychee no longer remaps the old address.
- **The workflows and the workflow template pin harden-runner v2.22.4 together.**

### Removed

- **KTL mode: the scaffold's `--mode` flag, the `lokf.yaml` pin, the `lokf-adapt` recipes, the `.lokf/justfile` and `[tool.lokf]` edits, the workflow's copy check, `references/ktl.md` and `ktl-domain-vocabulary.md`.** A sidecar's existing `lokf-adapt` recipes stay as the host's own.

### Security

- **The sidecar copies and the skills pin are at Knowledge Trust Ladder [v0.63.0](https://github.com/noelmcloughlin/knowledge-trust-ladder/compare/v0.62.0...v0.63.0).** The release changed `.github/workflows/knowledge-registrar.yaml`, `.github/workflows/knowledge-librarian.yaml`, `.github/workflows/knowledge-release.yaml`, `.github/workflows/knowledge-sync.yaml`, `.lokf/scripts/knowledge-preflight.sh`, `.lokf/scripts/knowledge-sync.sh`, `.lokf/justfile`, `website/astro.config.mjs`, `website/package-lock.json`, `website/package.json`, `website/scripts/markdown-ktl.mjs` and `.github/workflows/knowledge-website.yaml` here.

## [0.5.1] - 2026-11-08

### Security

- **The sidecar copies and the skills pin are at Knowledge Trust Ladder [v0.62.0](https://github.com/noelmcloughlin/knowledge-trust-ladder/compare/v0.59.0...v0.62.0).** The release changed `.github/workflows/knowledge-registrar.yaml`, `.github/workflows/knowledge-librarian.yaml`, `.github/workflows/knowledge-release.yaml`, `.github/workflows/knowledge-sync.yaml`, `.lokf/scripts/knowledge-librarian.sh`, `.lokf/scripts/knowledge-conventions.sh`, `.lokf/scripts/knowledge-conventions.py`, `.lokf/scripts/knowledge-preflight.sh`, `.lokf/scripts/knowledge-provenance.sh`, `.lokf/scripts/knowledge-apply.py`, `.lokf/scripts/knowledge-report.sh`, `.lokf/scripts/knowledge-sync.sh`, `.lokf/.gitignore`, `.lokf/justfile`, `website/package-lock.json`, `website/package.json`, `website/scripts/config.mjs`, `website/scripts/sync.mjs` and `.github/workflows/knowledge-website.yaml` here.

## [0.5.0] - 2026-11-08

### Added

- **The preflight warns when a sidecar's schema still imports `.lokf/lokf.yaml`, and points to the move.** `--repair .linkmllint.yaml` refuses until the copy is in `.lokf/schema/`.
- **The preflight warns when a KTL bundle validates against the project's own schema.** It names a schema that imports LOKF core from `.lokf/`, a `config.public.mk` that reads the schema from `.lokf/`, and a `.lokf/justfile` line that names a file outside `.lokf/`. `--adopt` refuses a file inside `.lokf/`.

### Changed

- **KTL mode writes the domain schema as `.lokf/schema/<slug>.yaml`, beside LOKF core's copy, where Knowledge Trust Ladder 0.62.0 keeps every schema file.** `config.public.mk` points the recipes there, the workflow runs on changes to the folder, and `.lokf/justfile` names `schema/<slug>.yaml`. A root `.lokf/lokf.yaml` stays in place, and the hand-off names it.
- **The KTL lint config also excuses LOKF's enum values and turns `canonical_prefixes` off.** `just lint` lints every file in the folder, `lokf.yaml` among them.
- **KTL mode keeps the project's schema in `.linkml/` and gives the bundle a copy.** The schema imports nothing from `.lokf/`. `lokf-adapt` and `lokf-adapt-check` recipes run `lokf adapt` (lokf 0.9.0 or later) to write and check `.lokf/schema/<slug>.yaml`, and `.lokf/justfile` names that copy. The scaffold writes the copy once, and the workflow runs the check. This replaces 0.5.0's move of the schema itself into `.lokf/schema/`.

### Removed

- **KTL mode's LOKF-importing dummy, its lint config, `--render-imports` and `tests/data/problem/valid/`.** A sidecar beside a bundle is the plain project, and `BASE_IRI` is no longer a fact the scaffold needs.

## [0.4.0] - 2026-10-29

### Added

- **In KTL mode the scaffold writes the schema's path as `[tool.lokf] schema` in `.lokf/pyproject.toml` too.** A `lokf` command given no `--schema` then reads the schema the recipes check against, and the preflight reports the table and warns when it names another path.

### Changed

- **linkml-author's generator pitfalls are re-checked on linkml 1.12.1 against the SPDX schema.** The keyword-slot row says the dataclasses now compile but the example runner still rejects a `from` key, which linkml PR 4083 fixes. Two rows are new: the SQL generator does not follow a type's `typeof` to its base (linkml issue 3491), and the TypeScript generator warns on any base outside five, built-in types included (linkml issue 2539).

## [0.3.4] - 2026-10-29

### Added

- **linkml-author's generator pitfalls cover seven more behaviours seen on linkml 1.12.1.** `gen-owl` types a property from its range, so a union slot needs a `range` and an annotation property `implements`; it writes no `deprecated`, and keeps a label in `aliases` as `skos:altLabel`. The SQL generator writes a table for each multivalued slot of each class, and `gen-project` ignores a generator name it does not know, such as the template's `markdown` and `sqlddl`. `gen-owl`'s `type_objects` defaults differ between `gen-project` and the command line, and the `gen-project` row now says that it runs `gen-java` since 1.12.

### Changed

- **The `.lokf` toolkit floor is lokf 0.9.0.** Knowledge Trust Ladder v0.60.0's `lokf-check-refs` passes `--check-excerpts`, which lokf 0.8.0 lacks.

### Security

- **The sidecar copies and the skills pin are at Knowledge Trust Ladder [v0.59.0](https://github.com/noelmcloughlin/knowledge-trust-ladder/compare/v0.56.2...v0.59.0).** The release changed `.github/workflows/knowledge-registrar.yaml`, `.github/workflows/knowledge-librarian.yaml`, `.github/workflows/knowledge-release.yaml`, `.github/workflows/knowledge-sync.yaml`, `.lokf/scripts/knowledge-conventions.sh`, `.lokf/scripts/knowledge-conventions.py`, `.lokf/scripts/knowledge-preflight.sh`, `.lokf/scripts/knowledge-apply.sh`, `.lokf/scripts/knowledge-apply.py`, `.lokf/scripts/knowledge-report.sh`, `.lokf/m365/ktl-docent-m365.md`, `website/package-lock.json`, `website/package.json`, `website/scripts/config.mjs` and `.github/workflows/knowledge-website.yaml` here.

## [0.3.3] - 2026-10-27

### Security

- **The sidecar copies and the skills pin are at Knowledge Trust Ladder [v0.56.2](https://github.com/noelmcloughlin/knowledge-trust-ladder/compare/v0.56.1...v0.56.2).** The release changed `.lokf/.gitignore` here.

## [0.3.2] - 2026-10-26

### Changed

- **The project's persistent identifier is `https://w3id.org/ktl/linkml-sidecar/`.** The README, the plugin's homepage and the website's README link through it. No skill change.

### Fixed

- **The assumptions catalogue concept links linkml-project-copier#187 from its body, not its `references`.** A typed relation names a concept, so the KTL federation gate failed on that outside URL.

### Security

- **The sidecar copies and the skills pin are at Knowledge Trust Ladder [v0.56.1](https://github.com/noelmcloughlin/knowledge-trust-ladder/compare/v0.55.2...v0.56.1).** The release changed `.github/workflows/knowledge-registrar.yaml`, `.github/workflows/knowledge-librarian.yaml`, `.github/workflows/knowledge-release.yaml`, `.lokf/scripts/knowledge-preflight.sh`, `.lokf/scripts/knowledge-sync.sh`, `website/astro.config.mjs`, `website/scripts/check-links.mjs`, `website/scripts/config.mjs`, `website/scripts/markdown-ktl.mjs`, `website/scripts/raw-html.mjs`, `website/scripts/routes.mjs`, `website/scripts/sync.mjs`, `website/src/components/ConceptCard.astro`, `website/src/components/ConceptPreviews.astro`, `website/src/components/KnowledgeGraph.astro`, `website/src/components/Mermaid.astro`, `website/src/components/Neighbourhood.astro`, `website/src/components/TrustChart.astro`, `website/src/content.config.ts`, `website/src/pages/og/[...route].ts`, `website/src/styles/catalogue.css` and `.github/workflows/knowledge-website.yaml` here.

## [0.3.1] - 2026-10-23

### Security

- **The sidecar copies and the skills pin are at Knowledge Trust Ladder [v0.55.2](https://github.com/noelmcloughlin/knowledge-trust-ladder/releases/tag/v0.55.2).** The release changed `.lokf/scripts/knowledge-preflight.sh` and `.lokf/scripts/knowledge-sync.sh` here.

## [0.3.0] - 2026-10-23

### Added

- **The website's home page offers an Install button**, which opens the install page, beside the four default buttons.
- **linkml-author names the adapt route beside a KTL bundle.** A schema published on its own stays as it is, and the copy `lokf adapt` writes is the domain schema; the preflight's `lokf` line says when the justfile names such a copy.

## [0.2.0] - 2026-10-22

### Added

- **A Step 5 workflow for Forgejo, as Codeberg runs it.** It runs the same gate on Codeberg's runners and publishes the site under `linkml/` on Codeberg Pages once `LINKML_DOCS_ENABLED` is `true`. The preflight names the one workflow folder Forgejo reads.
- **An install page and an architecture page under `docs/`.** The install page puts the GitHub CLI first, for work machines, and ends with installing from a company copy of this repository. The portability page now covers RHEL, WSL2, a company proxy or package mirror, and a template copy for hosts without github.com.
- **The preflight asks the template's source and the package index that git and uv actually use**, a company copy or mirror included, and prints only their host names. It warns when `uv.lock` was made against another index than uv reads, and says why uvx cannot run copier, such as a certificate uv does not trust.

### Removed

- **The upstream layout proposal leaves linkml-sidecar's references.** It is filed as [linkml-project-copier#187](https://github.com/linkml/linkml-project-copier/issues/187), which the assumptions catalogue links instead.

### Fixed

- **The scaffold runs its Python half through `uv run` first**, then through a `python3` or `python` of 3.8 or later, as KTL's scripts do. An older `python3`, such as RHEL 8's 3.6, no longer stops it at its first line.

## [0.1.1] - 2026-10-22

### Fixed

- **Both skills' pages lose their dead phrases.** Adoption reads as "neither moved nor changed", and the schema is found by its files, which layouts.md lists, never by its folder. The reference pages were read through for the same faults.
- **The workflow template pins setup-uv v10.3.0**, as the repository's own workflows do.

## [0.1.0] - 2026-10-22

### Added

- **linkml-sidecar installs a `.linkml/` LinkML schema sidecar from linkml-project-copier v0.5.0, pinned and verified, with every root-install assumption of the template neutralised.** One scaffold script pre-seeds the files the skill owns, runs copier for the rest, patches what assumes a repository root, adds the root pointers and the `linkml_schema` doorway, and prints the hand-off. A preflight says what the host can do first; the catalogue of assumptions is a reference page that shrinks as upstream adopts a sidecar layout.
- **KTL mode: beside a `.lokf/` bundle the sidecar's schema is the bundle's domain schema.** The scaffold pins `.lokf/lokf.yaml`, adds a dummy that imports it, writes a lint config that excuses LOKF's camelCase slots, and edits `.lokf/justfile` so `lokf validate --schema` runs from the schema's directory, which works on linkml 1.11.x and 1.12.0 alike.
- **linkml-author keeps the schema.** This sidecar-aware authoring skill finds the project through the preflight, runs every tool through the project's own environment, and states its rules (snake_case enum values, `dcterms`, slots versus attributes, string annotations, `just test` does not lint). Its references keep the metamodel, generator pitfalls by version, source mapping, the lmodel profile and the KTL rules.
- **A hoisted workflow template** runs `just lint` and `just test` in `.linkml/` from the host's root, builds the docs site as an artifact, and publishes it under the `linkml/` subpath of `gh-pages` only once `LINKML_DOCS_ENABLED` is `true`.
- **Tests and a repository contract.** The scaffold, the preflight and the workflow run on throwaway hosts against an offline stand-in for copier; the slow tests run the real template and both gates.
- **`--adopt` builds the sidecar around a schema the repository already holds.** `config.public.mk` points at the schema's folder, the file is never moved, linked or edited, and no dummy is written. A schema found outside any project is refused until `--adopt` names it or `--dummy` asks for the example beside it.
- **The preflight finds the schema by what files say, wherever it sits.** Copier answers naming the template or a `config.public.mk` make a project at the root, one directory down or where the preflight was started. A schema file on its own is found by content. A `tools` line names how lint and the generators run there. linkml-author works in every one of those layouts.
- **linkml-author designs for reuse.** A reference page and the rules table set the design rules. They ask for attributes before slots, a mixin for shared fields, a type-designated hierarchy instead of a kind enum, typed references instead of described keys, no enum inheritance, prefixed class names, and releases that only add. Descriptions stay one or two plain sentences, since the generators copy them into JSON Schema, Pydantic, OpenAPI and UI hints. A caveat goes in `comments`, and a decision in `notes`.
- **linkml-author says how a schema is published, imported and refactored.** A new publishing page covers the two addresses, the release asset, vendoring, persistent identifiers and `importmap`; the design page gains the collision gradient, a core plus modules, and the refactoring moves that touch no record.
- **The preflight's `authors` line counts the people in the schema folder's history.** linkml-author offers a refactor only when that history is one or two people, and never carries one out unasked.

### Changed

- **The generators' settings are `.linkml/generators.yaml`.** A new sidecar renames the template's `config.yaml` and changes the one line of `config.public.mk` that names it. `--repair generators.yaml` moves an existing sidecar's or root project's file, and the preflight offers it.
- **The scaffold renders into a staging directory and never removes `.linkml/`.** A `.linkml/` that holds only configuration files is installed around; a name both hold is refused, never overwritten; a failed run removes the staging directory alone.
- **A bundle beside a schema does not make it the domain schema.** linkml-author treats a schema as a bundle's domain schema only when `.lokf/justfile` names it or it imports `lokf.yaml`.

- **The README says what the sidecar is in plain words.** The two-patterns section and the sidecar note lose their figures of speech.
- **The link check handles github.com as knowledge-trust-ladder's does.** File links are checked on raw.githubusercontent.com, other github.com pages are paced, and issue and pull request links are checked through GitHub's API, so a burst of 503s no longer fails the job.
- **The workflows and the workflow template pin harden-runner v2.22.1 together.**
