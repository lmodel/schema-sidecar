## Where the schema is

This sidecar was given a schema the repository already had: `<SCHEMA_FILE>`. `config.public.mk` names its folder (`LINKML_SCHEMA_SOURCE_DIR`), so every recipe above reads the schema where it is; nothing was moved, copied or linked. Edit it there, and keep its example data here under `tests/data/`. `just lint` reads that file and the modules it imports, not every YAML file beside it: the `lint` line of `justfile` names the file, where the template's names the folder. `src/<PROJ_SLUG>/schema/` holds only a README that says the same, because the template expects the folder.

## Remove it

Delete `.linkml/` and the workflows `linkml-sidecar.yaml` and `linkml-release.yaml`; nothing else references it. The schema stays where it is, as it was; no doorway, README aside or `llms.txt` section was added for an adopted schema.
