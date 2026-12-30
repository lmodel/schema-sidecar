# Where a LinkML schema lives, and how the skills find it

A LinkML schema can live in any repository. It need not come from linkml-project-copier or its predecessor, linkml-project-cookiecutter, and the folder a project sits in has no fixed name. So linkml-sidecar and linkml-author find the schema by the signals in the table below, never by its folder, and the preflight (`templates/scripts/linkml-preflight.sh`, or the copy a sidecar installs under `.linkml/scripts/`) does the looking. This page is the rule it applies; the scaffold applies the same one in Python.

## The signals, and how long each lasts

| Signal | What it tells | Lifetime |
| --- | --- | --- |
| `.copier-answers.yml` whose `_src_path` names `linkml-project-copier` | a copier project | as long as copier does |
| `config.public.mk` | a project from copier or from the older cookiecutter, which both render it; it names the schema (`LINKML_SCHEMA_NAME`, `LINKML_SCHEMA_SOURCE_DIR`) | a convenience file upstream may retire; when it is gone, the answers' `project_slug` names the schema (`src/<slug>/schema/<slug>.yaml`) |
| a `*.yaml` or `*.yml` file that imports `linkml:types` or names the `linkml:` prefix and has a top-level `classes:`, `slots:`, `enums:`, `types:`, `subsets:` or `imports:` key | a schema on its own | the language's own |

A `.linkml/` directory is a strong sign that LinkML is in use, but not of what it holds: upstream LinkML may name it for configuration files, and the sidecar names it for a whole project. One file tells the two uses apart: `.linkml/.copier-answers.yml` means the sidecar, and anything else in there is left alone. Both uses keep the generators' settings at `.linkml/generators.yaml`: a sidecar renames the template's `config.yaml` to that, and `--repair generators.yaml` moves a root project's file there.

## Where the preflight looks

The candidates, in the order the first match wins: `.linkml/`, the repository root, the directory the preflight was started in, then every directory one level down, hidden or not. A second project found is reported as `also`, and a person says which one is meant.

With no project anywhere, the preflight finds the schema files by content, among what git tracks or would track, or else in the whole tree. It skips the folders that by convention hold copies, fixtures or rendered output: `.git`, `.github`, `.venv`, `node_modules`, `tmp`, `site`, `project`, `docs`, `tests`, `test`, `fixtures`, `templates`, `vendor`, `.lokf` and `.linkml`, and a `.linkml-staging-*` folder an interrupted scaffold run left.

## What each line means for each skill

| The preflight says | linkml-author | linkml-sidecar |
| --- | --- | --- |
| `ok sidecar .linkml/ from <template> at <tag>` | works there | nothing to install; `--check` says how it differs from what the skill lays down now, `--repair` restores one missing file, and `--update` moves the template to the pin |
| `warn preflight .linkml/scripts/linkml-preflight.sh is not the copy this skill writes now` | nothing; it runs linkml-sidecar's own copy when that skill is installed | `--check` says whether an earlier release laid it, and `--repair scripts/linkml-preflight.sh` then replaces it |
| `info sidecar <dir>/ is a LinkML schema project`, or `this repository is itself one` | works there, with the project's own recipes | refuses: the project has the toolchain already |
| `info sidecar .linkml/ holds configuration files` | looks on | installs around them; a name both hold is refused, never overwritten |
| `warn sidecar .linkml/ holds <project files> but no answers` | works there if it is a project | refuses until a person says which it is |
| `ok schema <file>` (one or more) | works on the file in place | `--adopt <file>` gives it the toolchain; several files: a person chooses |
| `info authors schema folder <dir>/: <n> people, <m> commits (<names>)`, or `no person, only <k> bot commits` | weighs whether to offer a refactor, by its [schema-design.md](https://github.com/lmodel/schema-sidecar/blob/main/skills/linkml-author/references/schema-design.md); the line is a fact, not a verdict | nothing |
| `missing sidecar no LinkML project or schema` | waits for one | installs the sidecar with the dummy |

## Where a new project goes

With no project or schema yet, the scaffold picks the layout by what the folder holds, and the preflight's `layout` line says which:

| The folder | Layout | The schema |
| --- | --- | --- |
| nothing but git's files, a README, a license, and an agent's folders (`.claude/`, `.agents/`, `.github/` without workflows) | `root`: the copier project is the repository, with the template's own README, docs, license and workflows | `src/<slug>/schema/<slug>.yaml` |
| anything else | `sidecar`: the project in `.linkml/`, a `linkml_schema` doorway, the hoisted workflows | `.linkml/src/<slug>/schema/<slug>.yaml` |
| a schema outside any project | `sidecar` with `--adopt` | where it is |

`--layout` overrides the choice. A folder with no git yet counts as empty, and the root project's `just setup` makes the repository. An empty folder below a repository's root is refused until `--layout` says which, since `just setup` there would nest a repository. Both layouts keep the generators' settings in `.linkml/generators.yaml`, so at the root `.linkml/` holds that file and the preflight's copy, `scripts/linkml-preflight.sh`.

### The sidecar run

In order, the scaffold:

1. **Refuses** a sidecar in `.linkml/`, a `.linkml` that is a link, a schema project at the root or one directory down, a `.linkml/` holding project files without answers, and, without `--adopt` or `--dummy`, a schema the host already holds. It installs around configuration files alone in `.linkml/`.
2. **Checks the facts** against the template's own rules (the name and slug patterns, the license list, an IRI that names no code host; an adopted schema's `id` is exempt, since it was chosen before). A quote, a backslash or a control character in the description, the author's name, the email or the owner is refused, because the template writes them into `pyproject.toml` as they are. An address (`REPO_URL`, `DOCS_URL`, `SCHEMA_ID`) is refused without its scheme, when it is malformed, and when it carries a user name or a password, which the sidecar's files would take into git; the refusal does not repeat it.
3. **Verifies the pin**: `git ls-remote` on the template's address, whatever its form, and the tag must name the commit the script records. A clone on disk named by `LINKML_TEMPLATE_SRC` is asked the same through `git rev-parse`, and a relative path is read from the host, where copier runs. A plain folder is reported as unverified in a `handoff:` line, and a folder inside the host is refused. Only then is the template run with `--trust`, and copier is given the commit, not the tag: it renders the files that were read, whatever the tag names a moment later. Copier looks for its source on disk before it asks the network, so a host path named like the template's address is refused too.
4. **Pre-seeds the files this skill owns** into a staging directory beside `.linkml/`, substituting the facts as literal text through Python's `str.replace`, never sed:

   | Template | Destination in `.linkml/` |
   | --- | --- |
   | the host's `LICENSE` (or `templates/linkml/LICENSE.missing`) | `LICENSE` |
   | `templates/linkml/README.md` | `README.md`: the sidecar's own README, with the ownership map and the never-run list; with `--adopt`, a section that says where the schema is |
   | `templates/linkml/docs/index.md`, `docs/about.md` | `docs/index.md`, `docs/about.md` |
   | `templates/linkml/schema/plain/` | `src/<slug>/schema/<slug>.yaml` (DUMMY; linkml-author replaces), `tests/test_data.py`, `tests/data/**`. With `--adopt`: `tests/test_data.py` alone, and `src/<slug>/schema/README.md` saying where the schema is |
   | `templates/scripts/linkml-preflight.sh` | `scripts/linkml-preflight.sh` (`chmod +x`): linkml-author runs it to find the project |

   Each is in the template's `_skip_if_exists` list or outside the template, so copier leaves it alone now and on every `just update`.
5. **Runs copier** for everything else, into the same staging directory: `uvx --from 'copier>=9.4.0,<10' --with jinja2-time copier copy --trust --defaults --vcs-ref <the pinned commit> --data-file <answers> gh:linkml/linkml-project-copier <staging>`, with answers from `templates/answers.yml`; a package install reads its copy in `assets/`, checked offline. Git and copier run with every credential prompt off, and copier for ten minutes at most. A run that is stopped removes its staging directory and stops copier.
6. **Neutralises the root assumptions** that remain: the `site_url` and `repo_url` lines of `mkdocs.yml` become `DOCS_URL` and `REPO_URL`; the `linkml-link` and `merged` recipes are appended to `project.justfile` (the file copier merges). With `--adopt`, `config.public.mk`'s `LINKML_SCHEMA_SOURCE_DIR` is pointed at the schema's folder instead, relative to `.linkml/`, the `lint` line of `justfile` is made to name the schema file, and only the `merged` recipe is added. `config.yaml` becomes `generators.yaml`, named in `config.public.mk`, so the generators' settings sit at `.linkml/generators.yaml`; a host's own `.linkml/generators.yaml` keeps the template's name. It checks that no `.linkml/.git` appeared and that `.copier-answers.yml` records the pin.
7. **Moves the staged files into `.linkml/`**, around whatever is already there. A name both hold is a clash, and so is a folder there that is a link: nothing moves, the names are printed, and the run ends with exit 3. A failure at any earlier step removes the staging directory and nothing else.
8. **Adds the Step 2 pointers**, then prints the hand-off facts and the Step 4 commands. A `README.md` or `llms.txt` that is not UTF-8, or that is a link leading out of the repository, is left alone and named in a `handoff:` line. Nothing is written through such a link. A `LICENSE` that is a link is followed only to a file git tracks in the repository, and any other is refused before the run starts, since its text is copied into `.linkml/` and committed.

### The root run

The scaffold does the same work at the root, with these differences, by the items of the list above:

- **Pre-seeding (item 4)** lays only the dummy schema, its test and its data, and the preflight in `.linkml/scripts/`. The template's README, docs, license and workflows stand, since the project is the repository.
- **The answers (item 5)** name the folder's own license file, or none, and the two switches, `GH_ACTION_PYPI` and `GH_ACTION_DOCS_PREVIEW`.
- **After copier (item 6)** the scaffold patches `mkdocs.yml`, appends the `merged` recipe and moves the generators' settings to `.linkml/generators.yaml`.
- **The move (item 7)** keeps a README or license the folder holds, as copier keeps it, and a `.gitignore` gains the template's lines. Any other name both hold stops the run with exit 3 before anything moves.
- **The pointers (item 8)** are not added: the project is the repository, so there is no doorway, README aside or `llms.txt` section.
- **Of the Step 5 workflows**, only `linkml-release.yaml` applies: the template's own workflows run the gate and deploy the docs.

## How the tools run

Always through the host's own environment, never through a `linkml-lint` or `gen-project` found on the path: the versions the host tested with are the ones that count. The `tools` line names the first that applies: the project's `justfile` (`just --justfile <project>/justfile <recipe>`, or `uvx --from rust-just just` without `just`), its `Makefile` (`make -C <project> <target>`), `uv run` or `poetry run` when the host's `pyproject.toml` names `linkml`, else `uvx --from linkml <tool>` with the version uvx resolved named in the hand-off.

## Adoption

A schema found outside any project can be given the sidecar's toolchain without moving it. `--adopt <file>` installs the sidecar with no dummy, sets the slug from the file's stem and the id from the file, and points `config.public.mk`'s `LINKML_SCHEMA_SOURCE_DIR` at the file's folder, relative to `.linkml/`. Every recipe derives its paths from that one line, so lint, the generators, the docs and the tests read the schema where it is. The file is never moved, copied, linked or edited.

It may sit anywhere outside `.linkml/` and `.lokf/`, the host's root included. The template's `just lint` names the schema's folder, and `linkml-lint` then reads every YAML file below it: the host's data, a vendored schema, or at the root the whole repository. So the scaffold changes that one line of `.linkml/justfile` to name the schema file. `just lint` then reads the file and the modules it imports, and a module that nothing imports is not linted. `--repair justfile` makes the same change in a sidecar an earlier release laid. The recipes take the folder's name unquoted, so a name with a space or a shell character is refused.

The folder the template expects, `src/<slug>/schema/`, holds a README that says where the schema is, and no data: the host's classes are not the dummy's, so the hand-off asks for one example per class. The file must be `<slug>.yaml`, because the template names the schema after the slug and reads `.yaml`. `--adopt` refuses a file inside `.lokf/`, a KTL knowledge bundle's folder, which KTL maintains.

## Check and update

`--check` reads a finished sidecar, or a project the scaffold laid at the root, and writes nothing. Each fact is a `handoff:` line, and each thing the skill can put right is a `next:` line with its option:

| Line | It says | Put right by |
| --- | --- | --- |
| `template:` | where the version the answers record stands against the pin: at it, behind, ahead, or no released tag; or that `.copier-answers.yml` is not in the form copier writes | `--update`, when it is behind at a version the scaffold lists a commit for |
| `preflight:` | whether `.linkml/scripts/linkml-preflight.sh` is this skill's copy, one an earlier release wrote, missing, or neither | `--repair scripts/linkml-preflight.sh`; a copy that is neither is an edit, or a later release's, and stays |
| `missing:` | the files the skill lays in a sidecar that are gone | `--repair <file>` |
| `license:` | `.linkml/LICENSE` differs from the host's license | delete it, then `--repair LICENSE` |
| `recipes:` | `project.justfile` lacks the doorway or the `merged` recipe, or its `merged` recipe is one an earlier release wrote, or neither that nor this skill's | `--repair project.justfile`; a `merged` recipe that is neither is an edit, the project's own or a later release's, and stays |
| `generators:` | the settings are still in `config.yaml`, or a `config.yaml` sits beside the `generators.yaml` the recipes read | `--repair generators.yaml`, once a person agrees, for the first; for the second, compare the two and delete `config.yaml` |
| `lint:` | an adopted schema's lint line names the folder | `--repair justfile` |

`--update` moves a finished project's template to the pin with `copier update --trust --defaults --vcs-ref <the pinned commit>`. It runs only where the project is committed and unchanged, since copier compares against what is committed, and the diff should hold the update alone.

Copier renders two versions for an update: the one the answers record, to tell the project's changes from the template's, and the pinned one. It takes the template's address and the recorded version from `.copier-answers.yml`. So the scaffold reads that file as copier's YAML parser does, and refuses one that is not in the form copier writes, such as a file that names an answer twice.

The scaffold then fetches the template once from the recorded address, into a folder of its own, and checks both tags in that copy. The pinned tag must name the pinned commit, and the recorded tag the commit the scaffold lists for it (`KNOWN_TAGS` in `linkml-scaffold.py`). It refuses a version it does not list a commit for. Copier then reads that copy, with its git kept off the network, so a source that moves a tag after the check changes nothing. That takes git 2.31 or later.

Afterwards it copies the host's license again when copier removed `.linkml/LICENSE`, keeps an adopted schema's lint line on the file, replaces a preflight or a `merged` recipe an earlier release wrote, and names any file left with a conflict. Nothing is committed: read the diff, run the gate, and commit it with `uv.lock` and `.copier-answers.yml`. The update moves the template only; `uv lock --upgrade-package linkml-runtime --upgrade-package linkml` in the project moves LinkML itself. `just update` remains the template's own recipe: it moves to the template's newest tag, which nothing checks.

## An older sidecar beside a KTL bundle

Up to 0.5.2, linkml-sidecar connected a sidecar to a Knowledge Trust Ladder (KTL) bundle itself, in one of three forms. The preflight's `lokf` line warns about the first two. Each moves to the plain layout on the project's side, as below. The bundle's side is KTL's: after either of the first two moves, `.lokf/justfile` may still name the project's own file, and ktl-librarian's [domain-vocabulary.md](https://github.com/noelmcloughlin/knowledge-trust-ladder/blob/main/skills/ktl-librarian/references/domain-vocabulary.md) says what it names instead.

- **The schema imports LOKF core**, as up to 0.4.x. Remove the `lokf` import and each `is_a` on a LOKF class, and give the top classes an identifier slot of the schema's own. Delete `.linkml/.linkmllint.yaml` and the `--render-imports` in `config.public.mk`. Move the examples under `tests/data/problem/valid/` to `tests/data/valid/`, as instances without `type`, and run `--repair tests/test_data.py`.
- **The schema sits in `.lokf/schema/`**, as in 0.5.0. Run `git mv .lokf/schema/<slug>.yaml .linkml/src/<slug>/schema/` and delete the `README.md` beside it. Set `LINKML_SCHEMA_SOURCE_DIR="src/<slug>/schema"` in `.linkml/config.public.mk`, set the `target=` line of `project.justfile`'s `linkml-link` recipe to `.linkml/src/<slug>/schema`, and relink `linkml_schema` there. Then follow the first bullet. `--repair` and `--pointers-only` refuse such a sidecar until it is moved.
- **`project.justfile` carries `lokf-adapt` recipes**, as from 0.5.1. They are the host's own now: nothing rewrites them, and the skills run them only when a person asks.
