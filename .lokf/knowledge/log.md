# Change Log

## 2026-12-31

* **Changed**: a release now carries the schema attached by `linkml-release.yaml`, not only the file `just merged` writes by hand; docs/architecture.md says so since 92f5530.
* **Changed**: `--repair` now also replaces a `merged` recipe an earlier release wrote, not only the preflight; docs/architecture.md says so since 92f5530.
* **Changed**: the sidecar carries two workflows now, the gate and a release-attachment workflow, not one; docs/architecture.md says so since 92f5530.
* **Changed**: a sidecar now carries two workflows, the gate and a release-attachment workflow; docs/architecture.md says so since 92f5530.
* **Changed**: CONTRIBUTING.md now also covers the `merged` recipe's `EARLIER_MERGED` table and `tests/test_release_workflow.py`, added with `linkml-release.yaml` in 92f5530.
* **Changed**: linkml-sidecar now installs two workflows, the gate and a release-attachment workflow gated by `LINKML_RELEASE_ENABLED`; docs/install.md says so since 92f5530.
* **Changed**: added `.codespellrc`, new since 92f5530, to the exclusions list; it configures this repository's own spell check, like the markdownlint and lychee configs already excluded.
* **Changed**: the release asset is now attached by linkml-sidecar's `linkml-release.yaml`, not only produced by hand; skills/linkml-author/SKILL.md says so since 92f5530.
* **Changed**: Step 5 now installs two workflows, not one, and runs at the root too, skipped only when `.linkml/` is gitignored; skills/linkml-sidecar/SKILL.md says so since 92f5530.
* **Changed**: pluralized 'workflow' to 'workflows' in the Hosts table; linkml-sidecar now installs two, the gate and `linkml-release.yaml`, since 92f5530.
* **Changed**: the sidecar's own workflow, `linkml-release.yaml`, now attaches the release asset; it attached nothing when this page last said so. skills/linkml-author/references/publishing.md says so since 92f5530.
* **Changed**: `--repair project.justfile` now also replaces an earlier release's `merged` recipe, the same way `--repair scripts/linkml-preflight.sh` does for the preflight; skills/linkml-sidecar/SKILL.md says so since 92f5530.
* **Changed**: `scripts/copy-template-pins.py` now iterates every workflow template, not a hardcoded pair, since `linkml-release.yaml` joined them in 92f5530.
* **Changed**: check 9 now loops every template under `templates/github/` and `templates/forgejo/`, not two hardcoded paths, since `linkml-release.yaml` joined them in 92f5530.
* **Added**: linkml-release workflow, from skills/linkml-sidecar/templates/github/linkml-release.yaml and skills/linkml-sidecar/references/automation.md, new in 92f5530.

## 2026-12-30

* **Changed**: Security policy says that the `release` environment does not require a reviewer's approval, in place of the 2026-12-29 text that said a job waits for one.
* **Changed**: Releasing says that the changelog promotion does not wait for a reviewer, and names PyPI as the one index.
* **Changed**: Knowledge website drops two closing clauses, as `website/README.md` does.
* **Prose**: reworded 2 concept bodies in plain English. No link, number or frontmatter changed.

## 2026-12-29

* **Changed**: Knowledge website says that databases in `data/` are published with no setting, that LOKF core has a *Bundle schema* line and not a Schema part, and how to build behind a mirror.
* **Changed**: Security policy says that a `release` job waits for a reviewer, and that the job attaching the package's checksums runs in no environment.
* **Changed**: Who owns which file gives the skill the doorway and `merged` recipes in place of `.linkmllint.yaml`, names the lint line as the one exception, and adds `--check` and `--update`.
* **Changed**: Four cases, one skill (was Three cases) adds the project at the root of an empty repository, and how the scaffold chooses.
* **Changed**: Domain schema names the one exception to writing in `.lokf/`, a file a person names, as linkml-author states.
* **Changed**: Domain vocabulary says when linkml-author may edit a file there, and which files the lokf toolkit and ktl-librarian write.
* **Changed**: Doorway says a project at the root gets none, and is now joined to the sidecar it belongs to and the scaffold that makes it.
* **Changed**: Dummy schema drops KTL mode, which the skill no longer has, covers the root layout, and is joined to the skill, script and catalogue that describe it.
* **Changed**: Sidecar says what the scaffold refuses in an existing `.linkml/`, and that an empty repository gets the project at its root.
* **Changed**: Template pin says that copier is given the commit and not the tag, how each source of the template is checked, and what `--update` checks that `just update` does not.
* **Changed**: The gate drops the `lokf-adapt` step, which linkml-author no longer runs, and adds the example-data rule and the cookiecutter folder.
* **Changed**: Contributing adds the package build, `KNOWN_TAGS`, `EARLIER_PREFLIGHTS`, the template tag that `pypi.yml` fetches, and `copy-template-pins.py`.
* **Changed**: Installing the skills names the repository and plugin `schema-sidecar`, adds the PyPI route, and asks for Python 3.11.
* **Changed**: Knowledge sources maps the PyPI package, the release tools and `SECURITY.md`, drops the rows for removed files, and lists what is left out as `exclusions`.
* **Changed**: Knowledge website says the build needs npm for the libraries the pages run, as `website/scripts/build.sh` and `vendor.sh` do.
* **Changed**: linkml-author skill drops the `lokf-adapt` step and the KTL page, which are gone, and says where generator settings go and that its part ends at a published release.
* **Changed**: linkml-sidecar skill adds the project at the root, `--check` and `--update`, and asks for Python 3.11.
* **Changed**: Releasing adds the PyPI upload, the bundle zip that `publish.yml` dispatches, and what each workflow refuses.
* **Added**: Security policy, from `SECURITY.md`, which no concept covered.
* **Changed**: linkml-project-copier says that copier is given the commit, that the PyPI package carries the template, and that a project at the root is what the template was built for.
* **Changed**: Portability asks for Python 3.11 on RHEL, adds the template the PyPI package carries, and says CI runs the preflight under bash 3.2.
* **Changed**: Publishing a schema others can import says `lokf adapt` is released, names `just merged`, and says that `linkml-lint` takes no importmap.
* **Changed**: Where a LinkML schema lives adds the root layout, `--check`, `--update` and the adopted schema's lint line, and drops the KTL copy.
* **Changed**: Template assumptions catalogue adds the lint line for an adopted schema, the unchecked `just update` beside `--update`, and which rows hold at the root.
* **Changed**: linkml-preflight.sh adds `--json`, the `layout`, `preflight` and `doorway` lines and quoted repository text, asks for Python 3.11, and drops KTL mode.
* **Changed**: linkml-scaffold.sh adds the root layout, `--check` and `--update`, asks for Python 3.11, and drops `--mode` and the steps that wrote in `.lokf/`.
* **Changed**: linkml-sidecar workflow drops the `.lokf/schema/` trigger and copy check, which are gone, and says where Step 5 is skipped.
* **Changed**: Repository contract drops check 13, whose KTL fixture is gone, and adds the keyword and own-link checks, `copy-template-pins.py`, the bash 3.2 test and the second link pass.
* **Added**: schema-sidecar package, from `pyproject.toml`, `src/schema_sidecar/`, `scripts/carry-template.py` and `pypi.yml`, which no concept covered.

## 2026-11-15

* **Changed**: Knowledge website describes the Hugo site that replaced the Astro one, and two playbooks no longer name the Astro site's files.

## 2026-11-13

* **Added**: Beside a KTL bundle, from `docs/architecture.md`, the README and both skills, in place of KTL mode, which 0.6.0 removed.
* **Removal**: KTL mode; `skills/linkml-sidecar/references/ktl.md` and `skills/linkml-author/references/ktl-domain-vocabulary.md` were deleted when 0.6.0 removed the mode.
* **Changed**: Domain schema now cites linkml-author and the architecture page, since `references/ktl.md` is gone; the copy the scaffold wrote into `.lokf/schema/` went with KTL mode.
* **Changed**: Domain vocabulary now says ktl-librarian builds it from published schemas and neither skill writes it; its two cited skill pages were deleted with KTL mode.
* **Changed**: Knowledge Trust Ladder follows the README and the architecture page: the scaffold no longer writes a copy into `.lokf/`.
* **Changed**: linkml-sidecar skill points at Beside a KTL bundle, and Step 4 no longer runs `lokf validate`.
* **Changed**: linkml-author skill points at Beside a KTL bundle in place of KTL mode.

## 2026-11-12

* **Changed**: The gate and linkml-scaffold say the KTL bundle's justfile names the schema's copy, its domain vocabulary, as ktl.md and linkml-author say since 0.5.0.
* **Added**: Domain vocabulary, from `skills/linkml-author/references/ktl-domain-vocabulary.md`.
* **Changed**: concepts call the bundle's file in `.lokf/schema/` a domain vocabulary, and keep *domain schema* for a LinkML project's model of a domain.
* **Changed**: `ktl-domain-schema.md` is now `ktl-domain-vocabulary.md`, and ktl-librarian's recipe is `domain-vocabulary.md`; the two concepts that cite them name the new paths.

## 2026-10-29

* **Changed**: KTL mode says the scaffold also writes the schema's path as `[tool.lokf] schema`, that the `cd` workaround is needed only at a lokf 0.8.0 floor, and that removal drops the table's line.

## 2026-10-26

* **Changed**: the assumptions catalogue links linkml-project-copier#187 from its body, not its `references`, because a typed relation names a concept and the federation gate fails on a target no member owns.

## 2026-10-24

* **Changed**: The bundle's namespace is now the persistent identifier `https://w3id.org/ktl/linkml-sidecar/knowledge/`, and every concept's id moves with it. Knowledge website names `https://w3id.org/ktl/linkml-sidecar/` as the site's address.

## 2026-10-22

* **Changed**: Template pin: the contract now holds the pin's mentions under `docs/` and in `CONTRIBUTING.md` too, as check 8 and the scaffold driver's header say.
* **Changed**: linkml-sidecar skill: Step 5 now offers a Forgejo Actions workflow beside the GitHub one.
* **Changed**: Preflight: it now checks the template's source and the package index as git and uv reach them, says why copier failed, warns on a new `lock` line when `uv.lock` names another index, and looks for workflows in the folder the forge reads.
* **Changed**: Scaffold: the driver now runs its Python half through `uv run` on the half's own script header, then a python3 or python of 3.8 or later, and exits 2 when it finds none.
* **Changed**: Sidecar workflow: Step 5 now has a Forgejo Actions template beside the GitHub one, which runs the same gate and publishes to Codeberg Pages. A pin bump is copied into both templates, and the other forges follow `automation.md`.
* **Changed**: Repository contract: check 9 now covers both workflow templates, and check 8 reads `docs/` and `CONTRIBUTING.md` for the template pin as well.
* **Changed**: Contributing now gives the slow-test clone command and the CI job list. Its action-pin rule covers the Forgejo template beside the GitHub one, and a new step says how the Forgejo template is checked.
* **Changed**: KTL mode: PR 3855 is described as its source states it, and the README source moves to `docs/architecture.md`.
* **Changed**: Knowledge Trust Ladder: `docs/architecture.md` joins the sources, since the README no longer names the `.lokf/` folder.
* **Changed**: linkml-project-copier: the README source moves to `docs/architecture.md`, which carries the MIT credit, and the concept adds that a company copy's tag must name the same commit.
* **Changed**: Three cases: re-pointed from the README to `docs/architecture.md` and `layouts.md`, and the adopt clause and the list of root assumptions now follow those pages.
* **Changed**: Sidecar: the resource moves from the README to `docs/architecture.md`, and the body follows that page for the doorway, the workflow and the build output.
* **Changed**: Installing the skills now follows `docs/install.md`: gh skill first, npx with `--global`, the `/plugin` commands, a copy of the repository, user or project scope, the pin, the workflow switch and what each skill needs.
* **Added**: Who owns which file, from the ownership, never-run and keeping-current sections of `docs/architecture.md`, which no concept covered.
* **Added**: Portability, the reference page on which hosts the sidecar works on and what each loses: RHEL, WSL2, Windows, a company proxy or package mirror, other forges, and the template from a company copy.
* **Changed**: Knowledge sources: `docs/` joins the map, its two pages take over what the README stated, and the Forgejo workflow template joins the workflow row.
* **Changed**: the assumptions catalogue cites linkml-project-copier#187, where the layout proposal is filed, in place of the draft that left the skill.
* **Removal**: Upstream layout proposal; the draft left `skills/linkml-sidecar/references/` once it was filed as linkml-project-copier#187.
* **Prose**: reworded 6 concept bodies in plain English. No fact, link, number or frontmatter changed.
* **Changed**: The linkml-sidecar skill playbook drops the claim that most schema repositories have no project, as SKILL.md has.
* **Changed**: Releasing now describes the semantic-release and publish.yml workflows that replaced tagging by hand, as CONTRIBUTING.md states.
* **Changed**: Two patterns no longer claims that most schema repositories have no project, and names the files that mark a schema, as README.md now does.
* **Changed**: Schema layouts follows layouts.md, which no longer says most schemas were made without a template.
* **Changed**: KTL mode says a bundle beside a schema may be about the repository, where ktl.md no longer says often.
* **Changed**: the preflight concept drops the repository count, which the authors line no longer prints.
* **Changed**: the schema design concept says that a name defined twice across imports passes lint but fails the gate's gen-project, as the page now does.
* **Changed**: the publishing concept follows the page's corrected importmap rules: the base directory of a relative value, and gen-project's route through generator_args.
* **Changed**: the preflight concept says the authors line counts bot commits apart and quotes the names it prints.
* **Changed**: the linkml-author playbook says how the skill reads the authors line.
* **Added**: the publishing page, on where a schema is served, how an importer takes it, the importmap and lokf's adapt.
* **Changed**: the schema design page gained the collision gradient, a core plus modules, and the refactoring moves that touch no record.
* **Changed**: the linkml-author playbook names the refactor offer, the preflight's `authors` line and the publishing page.
* **Changed**: the preflight prints an `authors` line with the people in the schema folder's history and the repository's.
* **Changed**: the scaffold renames the template's config.yaml to generators.yaml, and `--repair generators.yaml` moves an existing project's file.
* **Changed**: the preflight's generators line offers to move a project's config.yaml to .linkml/generators.yaml.
* **Changed**: the linkml-sidecar skill keeps the generators' settings in .linkml/generators.yaml, and offers the move to an existing project.
* **Changed**: the linkml-author skill edits generators.yaml as the project's own, and offers the move from config.yaml.
* **Changed**: the gate's gen-project reads generators.yaml, or config.yaml before the move.
* **Changed**: the catalogue has a twentieth row, on the generators' settings and what copier update leaves alone after the move.
* **Changed**: where a LinkML schema lives says both uses of .linkml/ keep the generators' settings at .linkml/generators.yaml.
* **Changed**: the copier reference cites the catalogue for why the template needs --trust.
* **Changed**: schema design for reuse follows its source page, now written in its own words and examples.
* **Prose**: reworded 3 concept bodies in plain English. No fact, link, number or frontmatter changed.
* **Changed**: the linkml-author skill finds a schema by what files say in any repository, runs tools through the host's justfile, Makefile or environment, and follows the new design rules.
* **Changed**: the linkml-sidecar skill now covers three cases, adopts a schema the host already holds, and installs around configuration files in .linkml/.
* **Changed**: the preflight finds a schema project or schema file by what files say, in any layout, and names how the tools run on it.
* **Changed**: the scaffold stages its output, never removes .linkml/, refuses a clash, and adopts a schema in place with --adopt.
* **Changed**: KTL mode says an adopted schema, or any schema beside a bundle, is the domain schema only when .lokf/justfile names it or it imports lokf.yaml.
* **Changed**: two patterns became three cases: a schema the repository already holds gets the sidecar around it.
* **Changed**: a schema beside a bundle is a domain schema only when .lokf/justfile names it or it imports lokf.yaml.
* **Changed**: the sidecar term covers adoption and a .linkml/ folder that also holds LinkML configuration files.
* **Changed**: an adopted schema gets no dummy, and --dummy asks for one beside an existing schema.
* **Changed**: the gate runs through any project's justfile or Makefile, and has a form for a schema with no project.
* **Changed**: an adopted schema gets no doorway.
* **Changed**: the catalogue has a nineteenth row, on config.public.mk and its possible retirement.
* **Changed**: the upstream proposal carries the caveat that .linkml/ is also proposed for LinkML's configuration files.
* **Changed**: the KTL reference says an adopted schema is not made the domain schema.
* **Changed**: the workflow concept says an adopted schema's folder joins both paths lists.
* **Changed**: the source map names the README's Three cases section.
* **Added**: where a LinkML schema lives, from `skills/linkml-sidecar/references/layouts.md`.
* **Added**: schema design for reuse, from `skills/linkml-author/references/schema-design.md`.
* **Prose**: reworded 3 concept bodies in plain English. No fact, link, number or frontmatter changed.

## 2026-10-21

* **Added**: the knowledge website, from `website/README.md`, `site.config.mjs` and `knowledge-website.yaml`.
* **Changed**: the knowledge sources map lists `website/` and its workflow, which the new website playbook covers.
* **Prose**: reworded 7 concept bodies in plain English. No fact, link, number or frontmatter changed.
* **Added**: the linkml-sidecar skill, from `skills/linkml-sidecar/SKILL.md`.
* **Added**: the linkml-author skill, from `skills/linkml-author/SKILL.md`.
* **Added**: installing the skills, from the README's Install and Run it yourself sections.
* **Added**: the contributor checklist, from `CONTRIBUTING.md`.
* **Added**: the scaffold script, from its header and Step 1 of the linkml-sidecar skill.
* **Added**: the preflight script, from its header, Step 0 of the linkml-sidecar skill and the prerequisites page.
* **Added**: the hoisted workflow, from the template and `references/automation.md`.
* **Added**: the repository contract, from `scripts/validate-repository.sh` and `validate.yml`.
* **Added**: the two patterns, from the README and the linkml-sidecar skill.
* **Added**: KTL mode, from `references/ktl.md` and the author's KTL page.
* **Added**: the template assumptions catalogue, from `references/template-assumptions.md`.
* **Added**: the upstream layout proposal, from `references/upstream-proposal.md`.
* **Added**: the upstream template, from the linkml-sidecar skill and the scaffold driver.
* **Added**: LinkML, as both skills cite it.
* **Added**: the Agent Skills specification, as the README and the contract cite it.
* **Added**: the Knowledge Trust Ladder, as the README and `references/ktl.md` cite it.
* **Added**: the AI covenant, from `AI_COVENANT.md`.
* **Added**: the code of conduct, from `CODE_OF_CONDUCT.md`.
* **Added**: the release policy, from `CONTRIBUTING.md`.
* **Added**: the sidecar term, from the README.
* **Added**: the doorway term, from Step 2 of the linkml-sidecar skill.
* **Added**: the dummy schema term, from linkml-author and the assumptions catalogue.
* **Added**: the template pin term, from the scaffold driver and `CONTRIBUTING.md`.
* **Added**: the domain schema term, from `references/ktl.md` and linkml-author.
* **Added**: the gate term, from linkml-author.
* **Added**: the knowledge sources map.
* **Removal**: Example Service A, the sidecar's placeholder.
* **Removal**: Example Service B, the sidecar's placeholder.
* **Initialization**: Scaffolded the LOKF bundle for linkml-sidecar with placeholder
  services. Real concepts to follow.
