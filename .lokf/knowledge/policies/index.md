# Policies

* [AI covenant](ai-covenant.md) - Community norms for AI use: contributors own what they submit whatever tools helped, AI review comments are suggestions, AI systems must not post comments or replies in issues, discussions, chat or mail, and AI co-authorship in commit messages is discouraged.
* [Code of conduct](code-of-conduct.md) - The Contributor Covenant code of conduct that covers participation in this repository.
* [Releasing](releasing.md) - How a release is cut: semantic-release.yml waits for a reviewer of the release environment and then promotes Unreleased in CHANGELOG.md to the next version, a maintainer runs publish.yml by hand with that version, gh skill publish creates the tag and the release for both skills, and publish.yml dispatches the knowledge bundle's zip and pypi.yml, which uploads the package where PYPI_RELEASE_ENABLED says.
* [Security policy](security.md) - How to report a vulnerability in schema-sidecar, which release gets fixes, what holds each workflow and script that executes in this repository (read-only tokens, environments, pinned actions, harden-runner), and what is not covered.
