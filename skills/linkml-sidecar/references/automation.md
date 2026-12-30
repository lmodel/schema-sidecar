# Step 5 automation: the two workflows

Step 5 offers two workflows, and each comes in a GitHub and a Forgejo version:

| Workflow | For | Does |
| --- | --- | --- |
| `linkml-sidecar.yaml` | a sidecar | checks the schema on every change, and builds and publishes its docs |
| `linkml-release.yaml` | a sidecar, or a project at the root | attaches the schema to a release, as one file with every import folded in |

On GitHub, copy them from `templates/github/` to the host's `.github/workflows/`; on Forgejo and Codeberg, from `templates/forgejo/` ([below](#forgejo-and-codeberg)). Neither has a placeholder, so every host carries the same bytes and a later fix is a plain copy.

A project at the root keeps the template's own workflows as its gate, so it needs only `linkml-release.yaml`. In a sidecar the template's workflows stay under `.linkml/.github/` as inert copies: GitHub reads `.github/workflows/` at the root only.

## The gate: `linkml-sidecar.yaml`

| Job | Runs when | Does |
| --- | --- | --- |
| `lint-and-test` | a pull request or a push to any branch touching `.linkml/**` or the workflow; dispatch | in `.linkml/`: `uv sync --locked --group dev`, `just lint` and `just test`, on Python 3.12 |
| `docs` | the same triggers as `lint-and-test`, on the repository's default branch only, after `lint-and-test` passes | `just gen-doc`, `mkdocs build`; the site kept as the `linkml-docs` artifact |
| `publish-docs` | after `docs`, only while the repository variable `LINKML_DOCS_ENABLED` is `true` | the artifact published under the `linkml/` subpath of the host's `gh-pages` branch; peaceiris replaces that subpath and nothing else, so a site the host already publishes there is left alone and the page of a deleted class is removed |

`--locked` means the lock the host committed is what runs; a sidecar whose `uv.lock` is not in git fails at the install step with an error. The preflight warns about that case.

To set it up:

1. Commit `.linkml/` with its `uv.lock` (Step 4) and the workflow.
2. To publish the docs, create the repository variable `LINKML_DOCS_ENABLED` with the value `true` (Settings, Secrets and variables, Actions, Variables), and point Pages at the `gh-pages` branch if it is not already. The site appears at the host's Pages URL plus `/linkml/`, which is what `DOCS_URL` should have been set to.
3. A root `dependabot.yml` can keep the sidecar's Python dependencies current with a `uv` entry whose `directory` is `/.linkml`. The action pins of both workflows are bumped by the host's existing `github-actions` entry, if it has one. Suggest the entry to the host in one line; do not scaffold it.
4. If the host runs no ShellCheck or `actionlint` over its tree, suggest, in one line, coverage for `.linkml/scripts/linkml-preflight.sh` and the workflows.

## The release file: `linkml-release.yaml`

A schema is often several modules, and an importer needs them all. This workflow folds them into one file with `just merged` and attaches it to a release, so an importer takes one file at a tag.

| Job | Runs when | Does |
| --- | --- | --- |
| `build` | a person starts it for a tag; or a release is published while the repository variable `LINKML_RELEASE_ENABLED` is `true` | reads the schema as it stood at the tag, with a token that cannot write: `uv sync --locked --group dev`, `just test`, `just merged`, and the file's checksum |
| `attach` | after `build` | checks the file against its checksum, signs its build provenance on a public repository, and uploads all of it to the release; it installs nothing |

The release gains these files. A second run for the same tag replaces them.

| File | Holds |
| --- | --- |
| `<slug>.linkml.yaml` | the schema, with every import folded in |
| `<slug>.linkml.yaml.sha256` | its SHA-256 checksum, which `sha256sum -c` reads |
| `<slug>.linkml.yaml.intoto.jsonl` | on a public GitHub repository, the signed record of the run that made it; `gh attestation verify <slug>.linkml.yaml -R <owner>/<repo>` checks it |

The names hold no version, so an address stays the same from release to release: `https://github.com/<owner>/<repo>/releases/latest/download/<slug>.linkml.yaml` is the newest, and `.../releases/download/<tag>/<slug>.linkml.yaml` the one at a tag.

To set it up:

1. Copy the workflow and commit it to the default branch, where GitHub looks for a workflow a person starts. A project this skill did not lay needs the `merged` recipe too, which `--repair project.justfile` adds.
2. Start it once by hand for a release that exists: Actions, LinkML release, Run workflow, or `gh workflow run linkml-release.yaml -f tag=<tag>`.
3. To run it on every release from then on, create the repository variable `LINKML_RELEASE_ENABLED` with the value `true`. Leave it unset while the schema is still the dummy, or when the host's releases are not releases of the schema. Each release then shows the run as skipped.

In three cases, publishing a release is not enough:

- **A tag older than the workflow.** A release runs the workflow its own tag holds, so an older tag starts nothing: start the workflow by hand. When that tag has no `merged` recipe, or an earlier one, the run stops and says so, and the next tag is the first that can carry the file.
- **A release another workflow makes with GitHub's built-in token.** GitHub starts no workflow from it. End that job with `gh workflow run linkml-release.yaml -f tag="$TAG"`, and give the job `actions: write`.
- **A repository with immutable releases.** Nothing can be attached once a release is published. Push the tag, make the release a draft, start the workflow by hand, and publish the draft when the files are there.

`just test` stops on a name that two modules define and on a prefix they give two addresses. `just merged` stops when two modules give one setting two values. One file cannot hold both, so rename one of them.

## Pins

Every `uses:` names a commit, with the version in a trailing comment for Dependabot. `peaceiris/actions-gh-pages`'s pin was read from the release tag on 2026-10-07. Dependabot updates only linkml-sidecar's own workflows, so its `scripts/validate-repository.sh` fails until a bump is copied into these templates too.

## Forgejo and Codeberg

The templates in `templates/forgejo/` do the same work on Forgejo Actions, as Codeberg runs them; the header of each says what differs from the GitHub version and why. To set them up:

1. Put them in the folder the preflight's `workflows` line names. Forgejo reads only the first of `.forgejo/workflows/`, `.gitea/workflows/` and `.github/workflows/` that exists, so a new `.forgejo/workflows/` beside an existing `.github/workflows/` would hide every workflow there from it.
2. On Codeberg, turn on Actions in the repository's settings, under Units, Overview; they are off by default. The jobs run on Codeberg's `codeberg-small` runner, which Codeberg offers to public repositories under a free licence. On a self-hosted Forgejo, change the `runs-on` lines to a label its runners carry; the host owns that copy from then on.
3. To publish the docs, set the repository variable `LINKML_DOCS_ENABLED` to `true`. The site appears at `https://<owner>.codeberg.page/<repo>/linkml/`, which is what `DOCS_URL` should have been set to. A self-hosted Forgejo has no Pages, so leave the variable unset there; the docs job then builds the site and stops.
4. `linkml-release.yaml` starts as it does on GitHub, by hand or with `LINKML_RELEASE_ENABLED`. It attaches the schema and its checksum, with no provenance. The newest file is at `https://<host>/<owner>/<repo>/releases/download/latest/<slug>.linkml.yaml`.

## Other forges

On GitLab, Gitea or a forge with no CI of its own, the `uv sync --locked --group dev`, `just lint`, `just test`, `just merged <file>` and `mkdocs build` steps port unchanged: all are plain shell in `.linkml/`. Run them as a job of the host's existing CI with `.linkml` as its working directory, and upload the merged file with the forge's own release command. GitLab Pages serves a `public/` folder from the pipeline, so copy `.linkml/site` to `public/linkml/` in the host's own Pages job. Gitea runs the GitHub Actions syntax, so the Forgejo templates are the nearer start there, but they have not been run on Gitea.

A self-hosted runner that installs through a company package mirror needs a lock made against that mirror: [portability.md](portability.md) has the rule.
