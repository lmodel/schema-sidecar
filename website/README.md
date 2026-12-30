# The schema-sidecar website

This folder builds the site that the Knowledge website workflow publishes to GitHub Pages at `https://lmodel.github.io/schema-sidecar/`. Every page comes from a file the repository already holds, so a change to the site is a change to that file.

## Preview it

You need bash, git, [uv](https://docs.astral.sh/uv/) and npm. Run these from this folder:

```bash
scripts/build.sh          # dist/, with the search index, then checks every link between its pages
scripts/build.sh serve    # http://localhost:1313/ under baseURL's path, rebuilt as you edit
scripts/build.sh preview  # the site as it will be published, at http://localhost:1313/
```

`PORT=1400 scripts/build.sh serve` uses another port.

Hugo and Pagefind come from PyPI, at the versions `pyproject.toml` names and the hashes `uv.lock` holds. The PyPI package `hugo` is a rebuild of Hugo by another maintainer, [hugo-python-distributions](https://github.com/agriyakhetarpal/hugo-python-distributions).

Cytoscape, Mermaid and SQLite's WebAssembly build come from the npm registry. The build first runs `scripts/vendor.sh`, which fetches each with npm at the version and hash `hugo.toml` names. It keeps them in `assets/vendor/`, which git ignores.

Where a registry is blocked, name a mirror of it:

- **PyPI:** in `UV_DEFAULT_INDEX`. The build installs the same files from the mirror, checks each against its hash in `uv.lock`, and leaves `uv.lock` as it is.
- **The npm registry:** in the repository's `.npmrc`.

`serve` shows raw HTML as written. It leaves the security policy off, since Hugo's reload script would break it. Its search index is the one built when it started.

## What the site shows

No setting names any of these. The build looks for each and shows what it finds.

| Repository file | On the site |
| --- | --- |
| `.lokf/knowledge/` | a page per concept under `knowledge/`, with its trust label from `knowledge-report.sh`, its sources and its relations both ways. The bundle also gives the health page, the graph, the four files `lokf export` writes, each concept's Markdown and JSON-LD, and the bundle log as an Atom feed, `knowledge/log.xml` |
| `README.md` | the home page, and its Markdown at `index.md`. With none, the home page opens with the bundle's own introduction |
| `SPEC.md` | the specification's page, `spec/`, with a line in the guide's part of the navigation, and its Markdown at `spec.md` |
| `docs/**.md` | a page each under `docs/`, and its Markdown at `docs/<name>.md`, with every address made full |
| `docs/<page>.<language>-simple.md` | a retelling of `docs/<page>.md`. Both pages offer each other above their titles, and the retelling has no line in the navigation. A concept tagged `audience-13-18` retells the one concept it is `derivedFrom` in the same way |
| `CHANGELOG.md` | a page per release under `changelog/`, which search leaves out |
| `.assets/` | the figures, under `assets/` |
| `.lokf/ingest.lock.yaml` | where each source the ingest mirrored came from, on its concept's card |
| `src/<name>/schema/<name>.yaml`, or the same under `.linkml/`, or the file `site.toml`'s `schema` names | the Schema part: a page per class, slot, enumeration and type, written by LinkML's `gen-doc`, each also at `elements/<Name>/`, where a schema's w3id rules point. The home page then leads with the schema |
| `.lokf/schema/catalogue.yaml`, else `.lokf/schema/lokf.yaml` or the copy in the `lokf` package | with no schema of the repository's own, the bundle's part of the navigation has a *Bundle schema* line for the schema the bundle is written in: its domain vocabulary, or else LOKF core. Neither has a Schema part or `elements/` addresses, and the home page does not lead with either |
| the SQLite databases in `data/`, or in the folder `site.toml`'s `browse` names | a page for each under `browse/`, which shows its tables and rows and runs SQL in the reader's browser |
| the YAML and JSON files of each folder of `data/`, and `tests/data/valid` and `tests/data/invalid` beside the schema | a database of each, which the build makes and checks against the schema, with a page of its own under `browse/` |
| an `exhibit.json` card, and the finished pages it names | the pages, in a frame at `exhibit/`, which the navigation and the header name, and the home page leads with them in place of the schema |
| `.github/workflows/knowledge-federation.yaml` | on the graph page, the workspace a domain host's federation serves |

The site has two parts: the guide, which is the repository's own pages, and the knowledge bundle. The navigation lists both, and a closed part says under its name what it holds. The bundle's part of the navigation and its pages have a colour of their own, and each page of the guide or the bundle names its part above its title.

The guide's part lists the quick start under Home: a docs page named `quick-start`, `quickstart` or `getting-started`, or the first heading of one of those names. A repository with none has no such line.

A release page links the repository, the docs and the bundle at the release's tag. The commit that promotes a release's changelog skips CI, so its page appears with the next build: the workflow's weekly run at the latest, or a run by hand.

## What to edit

- **A page's words:** edit the file it comes from: the README, `SPEC.md`, a page under `docs/`, the schema or a concept. A concept changes through the librarian and the curator, like any other change to the bundle.
- **The site's own values:** edit `site.toml`: its address, title and description, the repository, and optionally a logo, the docs pages' groups, more docs folders to leave out, old addresses to redirect, and the data to publish. A comment above each says what it takes.
- **Its look:** edit `assets/css/custom.css`, which is this repository's own and is loaded last. The colours and the trust tones are custom properties at the top of `assets/css/site.css`.

Those two files and this one are the repository's own. Every other file in this folder is a copy of the ktl-website skill's template, and the skill's repair replaces it, so change one of those in the skill's repository.

## Security

- **Raw HTML:** after the build, `scripts/clean-html.py` cleans the raw HTML in the repository's Markdown to the tags GitHub allows in a README. Any other markup, such as a `<meta>` refresh or a `<style>`, is shown as text. An event handler, a style or a `javascript:` address is dropped. So is a class or a `data-` attribute that the site's own rendering did not write, so a file cannot draw a trust label or name itself in a search filter.
- **Scripts:** a Content-Security-Policy in every page stays as a second guard. A script loads only from the site's own `js/` and `pagefind/` folders, where no repository file is served.
- **Files:** from `docs/` and `.assets/` the site serves only figures and PDF files, and from the bundle its Markdown. So it does not serve an HTML or XML document, or a file or folder whose name starts with a dot. `scripts/prepare.sh` reads each SVG as XML and stops the build on one that could run a script.
- **Databases:** a database's page runs SQLite's WebAssembly build from the site's `js/` folder, on a copy of the database opened only for reading. It writes what the database holds as text.
- **Images:** an image from another site loads from that site's own address, with no referrer.

Raw HTML that GitHub allows can still mislead, such as a link whose words name another address, so review still matters.

The two typefaces, Source Serif 4 for headings and Atkinson Hyperlegible Next for text, are served from the site under the SIL Open Font License 1.1, whose text is beside them in `static/fonts/`.
