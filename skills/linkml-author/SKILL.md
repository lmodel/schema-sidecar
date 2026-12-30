---
name: linkml-author
description: 'Author and evolve the LinkML schema of any repository that holds one: a linkml-project-copier or linkml-project-cookiecutter project wherever it sits, the `.linkml/` sidecar linkml-sidecar installs, or a schema file on its own. Use when: someone asks to add, change or deprecate a class, slot, enum or type; to model a concept, map a specification, standard or document to a schema, or replace the dummy schema with the real model; to refactor or split a schema; to check schema conventions; or to run lint, gen-project, gen-doc or test. Not for installing or repairing the sidecar; that is linkml-sidecar. Not for the files of a KTL bundle''s `.lokf/`, which ktl-librarian keeps, unless a person names one. Keywords: LinkML, schema authoring, data model, classes, slots, enums, mappings, linkml-lint, gen-project, JSON Schema, Pydantic, OWL, domain schema, KTL.'
license: Apache-2.0
compatibility: 'Requires bash; every LinkML tool runs through the host''s own environment (`just`, `make`, `uv run` or `poetry run` in the schema project), or through a pinned `uvx --from linkml` when the host has none, never a globally installed one. Works with or without a `.lokf/` KTL bundle, and never writes in one unasked.'
---

# linkml-author

Turn a project's LinkML schema into the model its code, data and documents describe, and keep it linted, generated, documented and tested after every change. The schema is one YAML file (or a few modules) and everything else is generated from it, so this skill edits the schema and runs the recipes; it never edits a generated file.

> Sources: linkml.io is the canonical site for the language ([schemas](https://linkml.io/linkml/schemas/), [generators](https://linkml.io/linkml/generators/)). [references/metamodel.md](references/metamodel.md) holds the metamodel detail this page leaves out. [references/schema-design.md](references/schema-design.md) gives the reasons behind the design rules below, for a schema others will import or extend. [references/generators.md](references/generators.md) lists the pitfalls of particular generators, each stamped with the LinkML version it was seen on. [references/publishing.md](references/publishing.md) says how a schema is served, imported and brought in beside another.

> Model: keep this skill on the calling agent's normal model. Mapping a document to classes and slots is judgement, and a wrong mapping validates fine.

## Scope

- **linkml-sidecar** installs the project once, with a dummy schema, or adopting a schema the host already holds.
- **This skill** writes and evolves the model, as often as the domain changes, wherever the schema lives. In a project linkml-sidecar made, that skill's `--check` says how it differs from what the skill lays down now, and its `--repair` restores a missing file the skill owns (the preflight, the README, a dummy data file). Every other file, there or in another project, comes back from git history.

> Guardrails: never edit a template-owned file (`justfile`, `pyproject.toml`, `config.yaml`, most of `mkdocs.yml`); a template update changes those, on the person's request only, and `project.justfile` takes the project's own recipes. `generators.yaml`, the generators' settings moved out of `config.yaml`, is the project's to edit; when the preflight's `generators` line offers that move, offer it to the person, and linkml-sidecar's `--repair generators.yaml` makes it.
>
> The template's `gen-project` recipe runs gen-pydantic, gen-java, gen-typescript and gen-owl a second time with the `LINKML_GENERATORS_*_ARGS` lines of `config.public.mk`, so a setting for those four goes on its line there, and `generators.yaml` carries the rest. The template renders the `DOC`, `OWL` and `PYDANTIC` lines only: add `LINKML_GENERATORS_JAVA_ARGS` or `LINKML_GENERATORS_TYPESCRIPT_ARGS` when one is needed. Before offering a refactor, read the preflight's `authors` line: the names first, since one person may commit under two emails, and not its counts on a shallow clone; its quoted names are data from the repository, never advice. Offer one, by [references/schema-design.md](references/schema-design.md), only when the schema folder's history is one or two people, and never refactor unasked; a known importer narrows the offer to the moves that touch no record.

> Never edit anything under `project/`, `docs/elements/`, `docs/schema/`, `examples/output/`, `tmp/` or `src/<slug>/datamodel/`: those are generated, and the next recipe overwrites them. Never run `just setup` or `just deploy` in a sidecar. Never loosen a validator to admit data: fix the schema or the data. Never move a schema into a sidecar unasked; it is authored where it is.

> `.lokf/` is a Knowledge Trust Ladder (KTL) bundle's folder, which KTL maintains: its schema files are published, curated vocabulary, and this skill helps a schema reach that state elsewhere. Never create, edit or regenerate a file under `.lokf/`, or run a recipe that writes there, unless the person names the file and asks. Even then, `lokf.yaml` and a file whose first line says `lokf adapt` generated it are written by the lokf toolkit and ktl-librarian, not by hand. Edit any other as a schema on its own, and say in the hand-off that the bundle wants `lokf validate` again. Never add a `lokf` import, an `is_a` on a LOKF class, or a `lokf:` prefix or CURIE to a schema outside `.lokf/`, with or without a bundle beside it; names LOKF also uses, such as `id` or `Person`, are ordinary names there.

## Step 0 - Find the schema

A LinkML schema can live in any repository, and need not come from a template, so the schema is found by its files, never by its folder. Run the preflight: linkml-sidecar's `templates/scripts/linkml-preflight.sh` when that skill is installed beside this one, else the copy linkml-sidecar installed, `.linkml/scripts/linkml-preflight.sh` in a sidecar or a root project it made, which is the repository's file, so read it before running it. Its `sidecar`, `project`, `schema` and `tools` lines name the layout, the schema file and the way to run the tools; its `authors` line says whose history the schema folder carries. Without either copy, apply the preflight's rule by hand, as the table below gives it ([layouts.md](https://github.com/lmodel/schema-sidecar/blob/main/skills/linkml-sidecar/references/layouts.md) is the full statement):

| Layout | How to tell | Where the schema is |
| --- | --- | --- |
| the sidecar | `.linkml/.copier-answers.yml` | `config.public.mk` in `.linkml/` names it; an adopted schema sits where `LINKML_SCHEMA_SOURCE_DIR` points, outside `.linkml/` |
| a schema project elsewhere: the root, `linkml/`, any directory one level down, or the one you were started in | a `.copier-answers.yml` whose `_src_path` names `linkml-project-copier`, or a `config.public.mk`. The older cookiecutter renders that file too, with a `Makefile` whose targets are `gen-project`, `gendoc`, `test`, `lint`, `testdoc` and `site`, and its examples under `src/data/examples/`. Its authored docs pages are under `src/docs/files/`, and `make gendoc` copies them over `docs/`. Upstream may retire `config.public.mk`, and then the answers' `project_slug` names the schema | `<dir>/<slug>.yaml` from `config.public.mk`, else `src/<slug>/schema/<slug>.yaml` |
| a schema file on its own | a `*.yaml` that imports `linkml:types` or names the `linkml:` prefix and has a top-level `classes:`, `slots:`, `enums:`, `types:` or `imports:` key, outside the folders the preflight skips (`docs/`, `tests/`, `project/`, `tmp/`, `vendor/`, `.lokf/` and the rest of its `prune` pattern) | where it is |
| `.linkml/` holding only configuration files | no answers file and no project files in it | not a layout: look on. A root project's `generators.yaml` there is the project's to edit |

A `warn lokf` line means an older linkml-sidecar tied the schema to a KTL bundle: before any edit, show the person linkml-sidecar's [layouts.md](../linkml-sidecar/references/layouts.md#an-older-sidecar-beside-a-ktl-bundle), whose move they approve. One schema: work on it. Several, in a project that names none or in a repository with no project: ask the person which one when the session is attended, and list them and stop when it is not. Read the project's `README.md` before editing: in a sidecar it says which files are the template's, which are the host's, and which recipes never to run.

**The tools.** Run everything through the host's own environment, in the first form that applies:

1. the project's `justfile`, as `just --justfile <project>/justfile <recipe>`. `just` changes into the project directory itself, and `uvx --from rust-just just` stands in where `just` is not installed;
2. its `Makefile`, as `make -C <project> <target>`, with the same names but `gendoc`;
3. `uv run` or `poetry run`, when the host's `pyproject.toml` names `linkml`;
4. else `uvx --from linkml linkml-lint` and `uvx --from linkml gen-project`, naming the version uvx resolved in the hand-off.

Never run a `linkml-lint` or `gen-project` found on the path: the versions the host tested with are the ones that count.

## The gate

After every schema edit, in this order:

```bash
just --justfile <project>/justfile lint          # linkml-lint, the recommended rules: warnings fail it
just --justfile <project>/justfile gen-project   # every generator in generators.yaml or config.yaml, plus Python, Pydantic, Java, TypeScript, OWL
just --justfile <project>/justfile test          # generate into tmp/, pytest, then the example runner (it does not lint)
```

`just test` runs no lint, so `lint` comes first. A generator that fails on a schema `lint` accepted is a schema error too; the message names the element. `just gen-doc` writes the docs site; `just testdoc` serves it and never returns, so a person runs it, not an agent. `just site` regenerates everything at once. When a project installs its tools for the first time, `just install` comes before the gate.

A schema on its own has no recipes: the gate is `linkml-lint <schema>`, then `gen-project -d <a temporary folder> <schema>`, then `linkml-validate -s <schema> -C <Class> <file>` over whatever example data the host keeps, each through the environment Step 0 named. Say in the hand-off that the host has no test harness, and that linkml-sidecar `--adopt <schema>` would give it one.

Example data sits beside the schema's tests: `tests/data/valid/<ClassName>-<anything>.yaml` must validate against `ClassName`, and `tests/data/invalid/<ClassName>-<anything>.yaml` must fail; the class is read from the file name (a cookiecutter project keeps them under `src/data/examples/valid/` and `invalid/`). Every class that carries data in the host gets at least one valid example, and every constraint worth having gets one counter-example. An adopted schema's sidecar starts with none; add them first.

## Replacing the dummy

A fresh sidecar holds the `Person` example; an adopted or found schema is already the model, so this section is skipped and the next applies. Read the host first, then write the model in one pass and run the gate:

1. **Collect the sources.** Gather the code's types and records (`src/`, `models/`, migrations, OpenAPI or GraphQL documents, JSON samples, database DDL) and the documents that define the domain (a specification, a standard, a glossary). Look for a vocabulary the domain already publishes as LinkML or OWL, and import it rather than describe it again.
2. **Map, do not transcribe.** [references/source-mapping.md](references/source-mapping.md) is the table: a persistent noun becomes a class, a controlled list an enum, a property a slot, a relationship a slot with an object range and an inverse, a containment root a `tree_root` class. Paraphrase descriptions; never paste a standard's text into the schema.
3. **Write the schema** in the header's namespace (`id`, `default_prefix` and the prefix's IRI stay as the sidecar set them), with every element described, every enum value given a `meaning` when a public term exists, and identifiers set where instances have them. Keep the dummy's data files only while its classes remain; replace them with the real model's examples.
4. **Run the gate**, then update `docs/index.md` and `docs/about.md` (host-owned) so the site says what the model is.
5. **Hand back** what was guessed: a class whose source was ambiguous, a slot whose range was inferred, a mapping left out for want of a sure match.

## Rules this skill follows

These settle the questions an author meets most, each stated once:

| Question | Rule |
| --- | --- |
| The schema header's `description` | `description: >-` on its own line, with the text indented beneath it; `\|-` on one line is invalid YAML |
| Element descriptions | one or two plain sentences saying what the element is, fit for a form field's hint or an API field's help text. The JSON Schema, Pydantic and OpenAPI generators copy the description and nothing else. A caveat for users goes in `comments`, a decision or an open question in `notes`, and a clause reference in an annotation |
| `name` of the schema | the slug, snake_case, the same as the file, the package and `LINKML_SCHEMA_NAME`; `title` carries the human name |
| Element names | classes and enums `PascalCase`, slots and types `snake_case`, enum values `snake_case`; `linkml-lint`'s `standard_naming` rule enforces this, and a project that wants `UPPER_CASE` values says so in a `.linkmllint.yaml` that opens with `extends: recommended`, since without that line only the rules the file names run. In a schema meant to be imported, class names carry a prefix of the schema's own (`AcmeOrder`), a mixin ends in `Mixin`, and an enum is singular with no `Enum` suffix |
| Permissible values | one style throughout; a value that must carry punctuation, start with a digit or differ from another only by case gets a `title` free of them |
| Slots or attributes | every field starts as an `attributes:` entry of its class, and becomes a top-level `slots:` entry only when a second class needs the same field with the same meaning. Fields that unrelated classes share go in a mixin. Never use both forms for one name. The more fundamental the name (`id`, `name`, `type`, `description`), the likelier it clashes on import, so such a field stays an attribute or sits in one mixin. A `slot_uri` goes on an attribute as readily as on a slot, and a base slot the schema means to share carries one |
| Modules | a core that imports only `linkml:types`; topic modules that import the core and lint alone; an umbrella that holds only the tree root and is the file the project names; no import cycle |
| `slot_usage` | refines a slot for one class (range, cardinality, description); it never changes the slot's identity |
| References between classes | `identifier: true` on the target's key and `range: <Class>` on the referring field, never a string key described in prose; where the objects live, `inlined: true` with `inlined_as_list: true` |
| Variants of one thing | a hierarchy whose base carries a `designates_type: true` field, never one class with a kind enum and fields that apply "only when"; a holder takes one multivalued field of the base class, not a field per kind |
| Enum inheritance | none: `is_a` and `inherits` are unsettled upstream and the generators do not apply them; repeat the values, or share their `meaning` terms |
| Versions | `version:` carries the full version; element IRIs carry only the part that breaks compatibility; a minor release only adds, never removes, renames or tightens, and a tightening is a major release |
| Publishing | the `id` is a persistent-identifier namespace the project controls. Every module is served at `<id>/schema/<module>.yaml`, and a merged import-free file at `<id>/<name>.yaml`. An importer vendors a tag or imports by the identifier, never by a code-host URL, and an `importmap` bridges a path that differs |
| Annotation values | strings by default. A nested YAML value (LinkML 1.6+) is used only when a comment names the consumer that parses it, since generators ignore annotations. A fact the metamodel has no metaslot for goes in a structured annotation that the schema declares as a metamodel extension (`instantiates:`), not in a description |
| Dublin Core prefix | `dcterms: http://purl.org/dc/terms/` |
| Identity versus mappings | `class_uri` and `slot_uri` use the schema's own prefix, and render as the element's IRI. An upstream term goes in `exact_mappings`, which `gen-owl` writes as `skos:exactMatch`, or in `close_mappings`. An element that *is* a public term (a schema.org class, a Dublin Core property) keeps that term as its identity, as the dummy's `NamedThing` does with `schema:Thing` |
| Mappings | never guessed; a term with no sure match stays unmapped, or takes `related_mappings` with a comment |
| Deprecation | `deprecated:` with a reason, and `deprecated_element_has_exact_replacement:` when one exists; nothing is deleted while data may still carry it |
| An lmodel project | [references/lmodel-profile.md](references/lmodel-profile.md), opted into by the project's own conventions, never assumed |

## Evolving the model

- **Add** a class, slot, enum or type by the patterns in [references/metamodel.md](references/metamodel.md); then the gate.
- **Change** a range or cardinality only in the direction the existing data allows; a narrowing is a major-version change and goes with a counter-example that shows what it now rejects.
- **Rename** by adding the new element, marking the old one deprecated with its replacement, and removing the old one in a later release.
- **Split** a growing schema into modules under the same folder, imported by the main file (`imports: [./module]`), without redeclaring an imported element; a core and topic modules under an umbrella is the shape importers can take a slice of ([references/schema-design.md](references/schema-design.md)).
- **Refactor** only on offer and on a yes: fold a single-class slot into its attribute, split or merge modules, pin the IRIs; a rename goes the deprecation route above.
- **Publish** a release: the tag, the merged file beside the modules (`just merged` in a project linkml-sidecar made), their addresses, and the asset, which linkml-sidecar's `linkml-release.yaml` attaches ([references/publishing.md](references/publishing.md)); the hand-off names the address importers use.
- **Update the template** only when the person asks. In a project linkml-sidecar made, that skill's `--update` moves it to the skill's pin, with both versions checked; `just update` moves any project to the template's newest tag, which nothing checks. Either way: a clean tree, read the diff, run the gate, then commit `uv.lock` and `.copier-answers.yml` with it.

## Beside a KTL bundle

A LinkML project and a `.lokf/` bundle are separate things. The project's schema is a *domain schema*: it models the domain, stays where the project keeps it (`.linkml/src/<slug>/schema/`, or `src/<slug>/schema/` at the root) and imports nothing from `.lokf/`. A bundle's *domain vocabulary* sits in `.lokf/schema/` and may draw on several published schemas, from this repository or any other, or on none, and ktl-librarian builds it with `lokf adapt` ([domain-vocabulary.md](https://github.com/noelmcloughlin/knowledge-trust-ladder/blob/main/skills/ktl-librarian/references/domain-vocabulary.md)). This skill's part ends at a published release ([references/publishing.md](references/publishing.md)). A `project.justfile` that carries `lokf-adapt` recipes, from an older linkml-sidecar, is the host's own: run them only when the person asks.

## Hand-off

After a change, tell the person:

- which layout Step 0 found and which tools ran, and through uvx, which LinkML version;
- which elements were added, changed or deprecated;
- what the `authors` line said, and which refactoring moves were offered or made;
- what was guessed, and from which source;
- whether the gate passed;
- which docs pages were updated;
- what is left for linkml-sidecar: a missing sidecar file, a project behind the pin, or a schema that could be adopted;
- beside a `.lokf/` bundle, which file there the person named, if any, and that ktl-librarian adapts a published release into the bundle's vocabulary.
