# `.linkml/`: <PROJ_NAME>'s schema sidecar

This is a small **sidecar** that holds <PROJ_NAME>'s data model as a [LinkML](https://linkml.io) schema and generates from it what each consumer reads: JSON Schema, Python dataclasses and Pydantic models, OWL and SHACL, TypeScript, and a documentation site. It does not touch the host's build. Nothing in the repository depends on it, and deleting it leaves the host as it was.

## The 60-second version

- **A LinkML schema** is one YAML file (or a few) that names the classes, their slots (fields), enums and types of a domain, with each term mapped to a public vocabulary where one exists.
- **The generators** turn that one file into every other representation, so the schema is the source and the rest is build output.
- **This folder** is a standard [linkml-project-copier](https://github.com/linkml/linkml-project-copier) project (template <TEMPLATE_REF>) with the parts that assume a repository root switched off. `copier update` keeps it current.

## What's in here

```text
.linkml/
|-- src/<PROJ_SLUG>/schema/<PROJ_SLUG>.yaml   # the schema: the one file to edit
|-- src/<PROJ_SLUG>/datamodel/               # generated Python (dataclasses, Pydantic)
|-- project/                                 # generated artefacts, gitignored (JSON Schema, OWL, SHACL, ...)
|-- docs/                                    # mkdocs site; docs/elements/ is generated
|-- tests/data/{valid,invalid}/              # example data the tests and the example runner check
|-- justfile, project.justfile               # the recipes (below); your own recipes go in project.justfile
|-- pyproject.toml, uv.lock                  # the Python project uv installs into .linkml/.venv
|-- config.public.mk, generators.yaml        # the schema's name and path; the generators' settings
|-- mkdocs.yml                               # the docs site
|-- scripts/linkml-preflight.sh              # what this machine can do; the skills run it first
|-- .copier-answers.yml                      # what the template was told; `just update` reads it
`-- .github/, .pre-commit-config.yaml        # the template's copies: inert here (GitHub and pre-commit read the root only)
```

## Who owns what

| Files | Owner | Change them by |
| --- | --- | --- |
| `justfile`, `pyproject.toml`, `mkdocs.yml` (all but two lines), `.github/`, `.pre-commit-config.yaml`, `.gitignore`, `.editorconfig`, `.yamllint.yaml`, `CODE_OF_CONDUCT.md`, `CONTRIBUTING.md`, `src/<PROJ_SLUG>/__init__.py`, `_version.py`, `tests/__init__.py` | the template | a template update (see [Keep it current](#keep-it-current)); do not edit them |
| `README.md` (this file), `LICENSE`, `docs/index.md`, `docs/about.md`, `src/<PROJ_SLUG>/schema/`, `tests/test_data.py`, `tests/data/` | <PROJ_NAME> | editing; copier never touches them (`_skip_if_exists`) |
| `project.justfile`, `config.public.mk`, the `site_url` and `repo_url` lines of `mkdocs.yml` | both | editing; `copier update` merges |
| `generators.yaml`, the template's `config.yaml` renamed | <PROJ_NAME> | editing; `just update` no longer changes it, so carry over what the template's changelog says changed in `config.yaml` |
| `scripts/linkml-preflight.sh` | the `linkml-sidecar` skill | its `--repair scripts/linkml-preflight.sh`, which replaces a copy an earlier release wrote |

`CODE_OF_CONDUCT.md` and `CONTRIBUTING.md` here are the template's; the host's own govern.

## The doorway

`linkml_schema` at the repository root is `<SCHEMA_FOLDER>/` under an ordinary, visible name, for folder pickers and file managers that hide dot-folders. Git carries the link; a sync service does not, so `just linkml-link` recreates it on a machine where it is missing (Windows: `mklink /J linkml_schema <SCHEMA_FOLDER_WIN>`). Everything below works without it.

## Use it

[`uv`](https://docs.astral.sh/uv/) is required; [`just`](https://just.systems/) is optional (`uvx --from rust-just just` does the same). From the repository root, `just` runs every recipe inside this folder:

```bash
just --justfile .linkml/justfile install      # one-time: uv sync --group dev
just --justfile .linkml/justfile lint         # linkml-lint on the schema
just --justfile .linkml/justfile gen-project  # regenerate project/ and the Python datamodel
just --justfile .linkml/justfile test         # generate into tmp/, pytest, run the examples (does not lint)
just --justfile .linkml/justfile gen-doc      # docs/elements/ from the schema
just --justfile .linkml/justfile testdoc      # serves the docs site and does not return: a person runs it
just --justfile .linkml/justfile site         # gen-project and gen-doc
just --justfile .linkml/justfile merged       # the schema with its imports merged in, for a release
just --justfile .linkml/justfile              # every recipe
```

Or `cd .linkml` and drop `--justfile .linkml/justfile`. Without `just`:

```bash
cd .linkml
uv sync --group dev
uv run linkml-lint <SCHEMA_SRC>
uv run gen-project --config-file generators.yaml -d project <SCHEMA_SRC>/<PROJ_SLUG>.yaml
```

Use these, not a `linkml-lint` or `gen-project` installed elsewhere: the versions are pinned in `uv.lock`.

## Edit the schema

The gate after every change: `lint`, then `gen-project`, then `test`. Example data lives under `tests/data/valid/` and `tests/data/invalid/` as `<ClassName>-<anything>.yaml`; the class is read from the name. The `linkml-author` skill ([lmodel/schema-sidecar](https://github.com/lmodel/schema-sidecar)) edits the schema this way and knows the metamodel; install it with `npx skills add lmodel/schema-sidecar --skill linkml-author --yes`.

## Release it

`linkml-release.yaml`, in `.github/workflows/` (or the folder Forgejo reads), attaches the schema to a release as one file with every import folded in, `<PROJ_SLUG>.linkml.yaml`, beside its checksum. A person starts it with the release's tag. It runs on each published release only when the repository variable `LINKML_RELEASE_ENABLED` is `true`. Whoever imports the schema copies that file at a tag.

## Never run here

- `just setup`: it runs `git init` and commits, which would nest a repository inside this one.
- `just deploy`: it pushes the host's `gh-pages` branch root. The host's workflow, `linkml-sidecar.yaml` in `.github/workflows/` (or the folder Forgejo reads), runs `lint` and `test`, builds the site, and publishes it under the `linkml/` subpath only when the repository variable `LINKML_DOCS_ENABLED` is `true`.

## Keep it current

Each release of the `linkml-sidecar` skill pins one version of the template. Its `--check` says how this folder differs from what that release lays down, and writes nothing. Its `--update` moves the template to that pin with `copier update`, after it has checked both versions copier renders.

```bash
cd .linkml && just update       # copier update --trust --skip-answered, then uv lock --upgrade-package linkml
```

`just update` is the template's own recipe. Run it only when a person asks: it moves this folder to the template's newest tag with `--trust`, and nothing checks that tag first. Either way, run on a clean tree, read the diff, and commit `uv.lock` and `.copier-answers.yml` with it. The template's own files change; yours do not. There is no dry run: `copier update --pretend` fails inside a subfolder of a repository, so the diff is the preview. A template-owned file that is missing comes back from git history (`git restore`), not from an update.

## Beside a knowledge bundle (`.lokf/`)

A [Knowledge Trust Ladder (KTL)](https://w3id.org/ktl/) bundle in `.lokf/` belongs to KTL, which maintains it. Nothing here writes there, and the schema imports nothing from it. A bundle takes the schema once it is published, as the file attached to a release, and ktl-librarian adapts it into the bundle's vocabulary.

## Remove it

Delete `.linkml/`, `linkml_schema` and the workflows `linkml-sidecar.yaml` and `linkml-release.yaml`. Then drop the sidecar aside from `README.md` and the `## Schema` section from `llms.txt`. Nothing else references it.

## Learn more

- LinkML: <https://linkml.io/linkml/>; the schema language reference: <https://linkml.io/linkml/schemas/>
- The template this folder came from: <https://github.com/linkml/linkml-project-copier>
- The documentation site this folder builds: <<DOCS_URL>>
- The host project: <<REPO_URL>>
