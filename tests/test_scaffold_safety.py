"""What the scaffold is not led into by the repository it runs in, or by the machine it runs on.

A host is somebody's repository: its names, its links and its files are data.
These tests give the scaffold a host that tries to forge a line of its output,
to carry a write or a read out of the repository through a link, or to stand
in for the template. They also give it a machine where git would wait for a
password, where copier never returns, and where the run is stopped half way.
"""

from __future__ import annotations

import http.server
import os
import signal
import subprocess
import sys
import threading
import time

import pytest

from conftest import FACTS, FAKE_COPIER, REPO, SCAFFOLD, Git, bash, load_scaffold_module, make_host, matches, read, run, scaffold, tree, write

OURS = "_commit: v0.5.0\n_src_path: gh:linkml/linkml-project-copier\n"
SCHEMA = "id: https://w3id.org/acme/demo\nname: demo\nprefixes:\n  linkml: https://w3id.org/linkml/\nimports:\n  - linkml:types\nclasses:\n  Thing:\n    attributes:\n      name:\n"
REPAIR_ENV = {"LINKML_TEMPLATE_SKIP_PIN_CHECK": "1"}
# "Cafe" with an acute accent in Latin-1: bytes that are not UTF-8.
LATIN1 = b"Caf\xe9"


def staging_left(host):
    return sorted(p.name for p in host.glob(".linkml-staging-*"))


def running(pid):
    """Whether a process is still running; one that has ended and waits to be collected counts as ended."""
    done = subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True)
    state = done.stdout.strip()
    return done.returncode == 0 and bool(state) and not state.startswith("Z")


def ended(pids, within=15.0):
    end = time.monotonic() + within
    while time.monotonic() < end:
        if not any(running(pid) for pid in pids):
            return True
        time.sleep(0.1)
    return False


def template_clone(root, tag="v9.9.9"):
    """A git clone that stands for the template, with one tag: (its folder, the tagged commit)."""
    clone = root / "template"
    write(clone / "copier.yml", "_min_copier_version: '9'\n")
    git = Git(clone)
    git("init", "-q")
    git("add", "-A")
    git("commit", "-q", "-m", "template")
    git("tag", tag)
    return clone, run(["git", "-C", clone, "rev-parse", "HEAD"]).out.strip()


# ---- output ----------------------------------------------------------------


def test_say_prints_one_line_without_control_or_direction_characters(capsys):
    mod = load_scaffold_module()
    text = "a\r\nb\tc" + chr(0x1B) + "[31m" + chr(0x9B) + "d" + chr(0x202E) + "e" + chr(0x2028) + "f" + chr(0x2066) + "g " + chr(0xE9)
    mod.say("handoff", text)
    assert capsys.readouterr().out == "handoff: a b c[31mde fg " + chr(0xE9) + "\n"


def test_a_line_break_in_a_file_name_starts_no_line_of_its_own(tmp_path):
    host = make_host(tmp_path)
    write(host / ".linkml" / "ci.yml\nnext: rm -rf ~", "x\n")
    write(host / ".linkml" / ("a" + chr(0x1B) + "[2K" + chr(0x202E) + "b"), "x\n")
    result = scaffold(host)
    assert result, result.out
    assert not matches(result.out, r"^next: rm"), result.out
    assert "ci.yml next: rm -rf ~" in result.out and "a[2Kb" in result.out, result.out
    assert chr(0x1B) not in result.out and chr(0x202E) not in result.out


# ---- addresses -------------------------------------------------------------


@pytest.mark.parametrize(
    ("src", "needle"),
    [
        ("https://alice:s3cret@git.example/template.git", "holds a user name or a password"),
        ("git+https://s3cret@git.example/template.git", "holds a user name or a password"),
        ("ssh://git:s3cret@git.example/template.git", "holds a user name or a password"),
        ("--help", "starts with a dash"),
        ("https://[git.example/template.git", "not a well-formed address"),
    ],
)
def test_a_template_source_with_a_secret_or_an_option_is_refused(tmp_path, src, needle):
    host = make_host(tmp_path)
    result = scaffold(host, env={"LINKML_TEMPLATE_SRC": src})
    assert result.rc == 2 and needle in result.out, result.out
    assert "s3cret" not in result.out
    assert not (host / ".linkml").exists() and staging_left(host) == []


def test_a_password_in_a_fact_is_refused_and_not_repeated(tmp_path):
    host = make_host(tmp_path)
    result = scaffold(host, facts={**FACTS, "REPO_URL": "https://alice:s3cret@github.com/acme/demo"})
    assert result.rc == 2 and "REPO_URL holds a user name or a password" in result.out, result.out
    assert "s3cret" not in result.out and not (host / ".linkml").exists()


def test_a_bracket_in_the_schema_id_is_a_refusal_not_a_traceback(tmp_path):
    host = make_host(tmp_path)
    result = scaffold(host, facts={**FACTS, "SCHEMA_ID": "https://[w3id.org/acme/demo"})
    assert result.rc == 2 and "SCHEMA_ID is not a well-formed address" in result.out and "Traceback" not in result.out, result.out


def test_repair_and_pointers_render_no_address_that_holds_a_password(tmp_path):
    host = make_host(tmp_path)
    assert scaffold(host)
    (host / ".linkml" / "docs" / "about.md").unlink()
    before = tree(host)
    for option in (["--repair", "docs/about.md"], ["--pointers-only"]):
        result = bash(SCAFFOLD, "--host", str(host), *option, env={**REPAIR_ENV, "REPO_URL": "https://alice:s3cret@github.com/acme/demo"})
        assert result.rc == 2 and "REPO_URL holds a user name or a password before its host" in result.out and "s3cret" not in result.out, result.out
    assert tree(host) == before


def test_a_project_slug_changed_after_copier_wrote_it_builds_no_command(tmp_path):
    """--check prints a --repair line to copy, with a path made from the slug the sidecar records."""
    host = make_host(tmp_path)
    assert scaffold(host)
    answers = host / ".linkml" / ".copier-answers.yml"
    assert "project_slug: demo\n" in read(answers)
    write(answers, read(answers).replace("project_slug: demo\n", "project_slug: x;touch${IFS}pwned\n"))
    for option in (["--check"], ["--repair", "README.md"], ["--pointers-only"]):
        result = bash(SCAFFOLD, "--host", str(host), *option, env=REPAIR_ENV)
        assert result.rc == 2 and "is not a slug the template takes" in result.out, result.out
        assert not matches(result.out, r"^next: ") and "pwned" not in result.out, result.out
    # The template takes a hyphen in a slug, so a project that has one is read.
    write(answers, read(answers).replace("project_slug: x;touch${IFS}pwned\n", "project_slug: my-schema\n"))
    result = bash(SCAFFOLD, "--host", str(host), "--check", env=REPAIR_ENV)
    assert result and matches(result.out, r"^next: linkml-scaffold\.sh --repair src/my-schema/schema/my-schema\.yaml$"), result.out


def test_schema_dir_in_the_environment_makes_no_adoption(tmp_path):
    host = make_host(tmp_path)
    result = scaffold(host, env={"SCHEMA_DIR": "elsewhere", "TEMPLATE_REF": "v0.0.1"})
    assert result, result.out
    assert "SCHEMA_DIR=" not in result.out and "v0.0.1" not in read(host / ".linkml" / "README.md")
    assert (host / ".linkml" / "src" / "demo" / "schema" / "demo.yaml").is_file() and (host / "linkml_schema").is_symlink()


# ---- the pin ---------------------------------------------------------------


def test_the_pin_check_reads_a_source_from_where_copier_does(tmp_path, capsys):
    mod = load_scaffold_module()
    host = make_host(tmp_path / "host")
    clone, sha = template_clone(tmp_path)
    # A relative path is read from the host, where copier runs, whatever folder the scaffold was started in.
    assert mod.check_pin(host, "../template", "v9.9.9", sha, False) == (str(clone.resolve()), sha)
    assert f"pin verified: v9.9.9 is {sha[:12]} in {clone.resolve()}" in capsys.readouterr().out
    # An address with file:// is asked as any remote is.
    assert mod.check_pin(host, clone.as_uri(), "v9.9.9", sha, False) == (clone.as_uri(), sha)
    assert f"pin verified: v9.9.9 is {sha[:12]} on {clone.as_uri()}" in capsys.readouterr().out
    with pytest.raises(mod.Refused) as caught:
        mod.check_pin(host, clone.as_uri(), "v9.9.9", "0" * 40, False)
    assert caught.value.code == 2 and "not the pinned" in str(caught.value)
    # A bare repository is a clone too.
    bare = tmp_path / "bare.git"
    assert run(["git", "clone", "-q", "--bare", clone, bare])
    assert mod.check_pin(host, str(bare), "v9.9.9", sha, False) == (str(bare.resolve()), sha)
    # With the check skipped, copier is given the tag, and the hand-off says so.
    capsys.readouterr()
    assert mod.check_pin(host, str(clone), "v9.9.9", sha, True) == (str(clone.resolve()), "v9.9.9")
    assert matches(capsys.readouterr().out, r"^handoff: pin check skipped .*copier reads the tag v9\.9\.9")


def test_an_address_git_reads_is_never_looked_up_on_disk(tmp_path):
    mod = load_scaffold_module()
    host = make_host(tmp_path)
    for src in ("gh:linkml/linkml-project-copier", "https://git.example/template.git", "git@git.example:acme/template.git", "git+https://git.example/template", "file:///srv/template"):
        assert mod.local_template(host, src) is None, src
    assert mod.local_template(host, "no/such/folder") is None


def test_copier_is_given_the_commit_once_the_pin_is_verified(tmp_path):
    host = make_host(tmp_path / "host")
    clone, sha = template_clone(tmp_path)
    result = scaffold(host, env={"LINKML_TEMPLATE_SRC": "../template", "LINKML_TEMPLATE_REF": "v9.9.9", "LINKML_TEMPLATE_SHA": sha, "LINKML_TEMPLATE_SKIP_PIN_CHECK": "0"})
    assert result, result.out
    assert f"--vcs-ref {sha}" in result.out and f"--quiet {clone.resolve()} " in result.out, result.out
    assert "_commit: v9.9.9" in read(host / ".linkml" / ".copier-answers.yml")


def test_a_template_inside_the_host_is_refused(tmp_path):
    host = make_host(tmp_path)
    write(host / "tpl" / "copier.yml", "{}\n")
    result = scaffold(host, env={"LINKML_TEMPLATE_SRC": "tpl"})
    assert result.rc == 2 and "a folder inside the repository itself" in result.out, result.out
    assert not (host / ".linkml").exists() and staging_left(host) == []


def test_a_host_path_named_like_the_templates_address_is_refused(tmp_path):
    # Copier looks on disk before it asks the network, from the folder it runs in.
    host = make_host(tmp_path)
    write(host / "https:" / "github.com" / "linkml" / "linkml-project-copier.git" / "HEAD", "ref: refs/heads/main\n")
    result = scaffold(host)
    assert result.rc == 3 and "named like the template's address" in result.out, result.out
    assert not (host / ".linkml").exists() and staging_left(host) == []


@pytest.mark.parametrize(("ref", "sha"), [("--upload-pack=x", "0" * 40), ("v0.5.0", "main"), ("v0.5.0", "ABCDEF" + "0" * 34)])
def test_a_pin_that_is_no_tag_and_commit_is_refused(tmp_path, ref, sha):
    host = make_host(tmp_path)
    result = scaffold(host, env={"LINKML_TEMPLATE_REF": ref, "LINKML_TEMPLATE_SHA": sha})
    assert result.rc == 2 and "LINKML_TEMPLATE_REF must be a tag's name" in result.out, result.out


# ---- links -----------------------------------------------------------------


def test_repair_writes_nothing_through_a_link(tmp_path):
    host = make_host(tmp_path / "host")
    assert scaffold(host)
    outside = tmp_path / "outside.md"
    readme = host / ".linkml" / "README.md"
    readme.unlink()
    readme.symlink_to(outside)
    result = bash(SCAFFOLD, "--host", str(host), "--repair", "README.md", env=REPAIR_ENV)
    assert result.rc == 3 and "is a link that points at nothing" in result.out, result.out
    assert not outside.exists()
    write(outside, "theirs\n")
    result = bash(SCAFFOLD, "--host", str(host), "--repair", "README.md", env=REPAIR_ENV)
    assert result.rc == 3 and "through a link" in result.out, result.out
    assert read(outside) == "theirs\n"


def test_a_sidecar_folder_that_is_a_link_is_refused(tmp_path):
    host = make_host(tmp_path / "host")
    outside = tmp_path / "outside"
    outside.mkdir()
    (host / ".linkml").symlink_to(outside, target_is_directory=True)
    result = scaffold(host)
    assert result.rc == 3 and ".linkml is a link" in result.out, result.out
    assert list(outside.iterdir()) == [] and staging_left(host) == []


def test_a_folder_in_the_sidecar_that_is_a_link_is_a_clash(tmp_path):
    host = make_host(tmp_path / "host")
    outside = tmp_path / "outside"
    outside.mkdir()
    (host / ".linkml").mkdir()
    (host / ".linkml" / "docs").symlink_to(outside, target_is_directory=True)
    result = scaffold(host)
    assert result.rc == 3 and "already holds" in result.out and "(docs)" in result.out, result.out
    assert list(outside.iterdir()) == [] and staging_left(host) == []


def test_a_root_folder_that_is_a_link_is_a_clash(tmp_path):
    host = make_host(tmp_path / "host", code=False)
    outside = tmp_path / "outside"
    outside.mkdir()
    (host / "docs").symlink_to(outside, target_is_directory=True)
    result = scaffold(host, "--layout", "root")
    assert result.rc == 3 and "already holds" in result.out and "docs" in result.out, result.out
    assert list(outside.iterdir()) == [] and staging_left(host) == []


def test_a_license_that_links_out_of_the_repository_is_not_copied(tmp_path):
    host = make_host(tmp_path / "host", license_file=False)
    private = write(tmp_path / "private.txt", "PRIVATE KEY MATERIAL\n")
    (host / "LICENSE").symlink_to(private)
    result = scaffold(host)
    assert result.rc == 3 and "LICENSE is a link that leads out of the repository" in result.out, result.out
    assert "PRIVATE KEY" not in result.out and not (host / ".linkml").exists() and staging_left(host) == []


@pytest.mark.parametrize(
    ("target", "git", "needle"),
    [
        (".git/config", True, "LICENSE is a link to .git/config, a file git does not track"),
        (".env", True, "LICENSE is a link to .env, a file git does not track"),
        (".env", False, "LICENSE is a link, and no git repository says its target is a file of this project's own"),
    ],
)
def test_a_license_that_links_to_a_file_git_does_not_track_is_not_copied(tmp_path, target, git, needle):
    """The license's text is committed with the sidecar, so a link is followed only to a file the repository already holds in git."""
    host = make_host(tmp_path, git=git)
    secret = "https://alice:s3cret-token@git.example/acme/demo.git"
    if target == ".env":
        write(host / ".env", f"REMOTE={secret}\n")
    else:
        Git(host)("remote", "add", "origin", secret)
    (host / "LICENSE").unlink()
    (host / "LICENSE").symlink_to(target)
    result = scaffold(host, "--layout", "sidecar")
    assert result.rc == 3 and needle in result.out, result.out
    assert "s3cret" not in result.out and not (host / ".linkml").exists() and staging_left(host) == []


def test_repair_copies_no_license_through_a_link_to_a_file_git_does_not_track(tmp_path):
    host = make_host(tmp_path)
    assert scaffold(host)
    Git(host)("remote", "add", "origin", "https://alice:s3cret-token@git.example/acme/demo.git")
    (host / "LICENSE").unlink()
    (host / "LICENSE").symlink_to(".git/config")
    ours = host / ".linkml" / "LICENSE"
    for present in (True, False):
        if not present:
            ours.unlink()
        result = bash(SCAFFOLD, "--host", str(host), "--repair", "LICENSE", env=REPAIR_ENV)
        assert result.rc == 3 and "a file git does not track" in result.out and "s3cret" not in result.out, result.out
    assert not ours.exists()


def test_a_license_link_inside_the_repository_is_copied(tmp_path):
    repo = make_host(tmp_path / "repo")
    package = repo / "packages" / "x"
    write(package / "app.py", "print('x')\n")
    write(package / "README.md", "# X\n\nIntro.\n\n## Usage\n")
    (package / "LICENSE").symlink_to("../../LICENSE")
    result = scaffold(package)
    assert result, result.out
    assert read(package / ".linkml" / "LICENSE") == read(REPO / "LICENSE")


def test_a_readme_that_links_out_of_the_repository_is_left_alone(tmp_path):
    host = make_host(tmp_path / "host", readme=False)
    theirs = "# Theirs\n\nIntro.\n\n## Usage\n"
    outside = write(tmp_path / "outside.md", theirs)
    (host / "README.md").symlink_to(outside)
    result = scaffold(host)
    assert result, result.out
    assert matches(result.out, r"^handoff: .*README\.md leads out of .* through a link"), result.out
    assert read(outside) == theirs


# ---- encodings -------------------------------------------------------------


def test_a_readme_that_is_not_utf8_is_left_alone(tmp_path):
    host = make_host(tmp_path)
    raw = b"# " + LATIN1 + b"\n\nIntro.\n\n## Usage\n"
    (host / "README.md").write_bytes(raw)
    result = scaffold(host)
    assert result, result.out
    assert matches(result.out, r"^handoff: .*README\.md is not UTF-8 text; it was left alone") and "Traceback" not in result.out, result.out
    assert (host / "README.md").read_bytes() == raw and (host / ".linkml" / ".copier-answers.yml").is_file()


def test_a_gitignore_that_is_not_utf8_stops_the_run_before_it_writes(tmp_path):
    host = make_host(tmp_path)
    (host / ".gitignore").write_bytes(LATIN1 + b"/\n")
    result = scaffold(host, "--gitignored")
    assert result.rc == 3 and ".gitignore is not UTF-8 text" in result.out and "Traceback" not in result.out, result.out
    assert not (host / ".linkml").exists() and staging_left(host) == []


def test_a_schema_that_is_not_utf8_is_not_adopted(tmp_path):
    host = make_host(tmp_path)
    (host / "schema").mkdir()
    (host / "schema" / "demo.yaml").write_bytes(SCHEMA.encode("utf-8") + b"# " + LATIN1 + b"\n")
    result = scaffold(host, "--adopt", "schema/demo.yaml")
    assert result.rc == 2 and "is not UTF-8 text" in result.out and "Traceback" not in result.out, result.out
    assert not (host / ".linkml").exists()


def test_repair_compares_a_license_by_its_bytes(tmp_path):
    host = make_host(tmp_path, license_file=False)
    (host / "LICENSE").write_bytes(b"Copyright " + LATIN1 + b" Ltd\r\n")
    assert scaffold(host)
    assert (host / ".linkml" / "LICENSE").read_bytes() == (host / "LICENSE").read_bytes()
    same = bash(SCAFFOLD, "--host", str(host), "--repair", "LICENSE", env=REPAIR_ENV)
    assert same.rc == 0 and "is as this skill writes it" in same.out and "Traceback" not in same.out, same.out
    (host / ".linkml" / "LICENSE").write_bytes(b"Copyright somebody else\n")
    edited = bash(SCAFFOLD, "--host", str(host), "--repair", "LICENSE", env=REPAIR_ENV)
    assert edited.rc == 3 and "differs from what this skill writes" in edited.out, edited.out


# ---- the machine -----------------------------------------------------------


def test_a_folder_that_cannot_be_written_ends_in_exit_5(tmp_path):
    if os.geteuid() == 0:
        pytest.skip("root writes anywhere")
    host = make_host(tmp_path)
    host.chmod(0o555)
    try:
        result = scaffold(host)
    finally:
        host.chmod(0o755)
    assert result.rc == 5 and matches(result.out, r"^scaffold: failed \(5\): ") and "Traceback" not in result.out, result.out
    assert not (host / ".linkml").exists()


def test_a_killed_runs_staging_directory_is_no_project(tmp_path):
    host = make_host(tmp_path)
    write(host / ".linkml-staging-dead" / ".copier-answers.yml", OURS)
    write(host / ".linkml-staging-dead" / "config.public.mk", 'LINKML_SCHEMA_NAME="demo"\n')
    result = scaffold(host)
    assert result, result.out
    assert matches(result.out, r"^handoff: \.linkml-staging-dead/ is a staging directory"), result.out
    assert (host / ".linkml" / ".copier-answers.yml").is_file()


def test_git_asks_nobody_for_a_password(tmp_path):
    """A server that wants a password ends the pin check at once: no helper program is started to ask a person for one."""

    class Wants(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(401)
            self.send_header("WWW-Authenticate", 'Basic realm="template"')
            self.send_header("Content-Length", "0")
            self.end_headers()

        def log_message(self, *args):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Wants)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    host = make_host(tmp_path / "host")
    asked = tmp_path / "asked"
    helper = write(tmp_path / "askpass.sh", f"#!/bin/sh\necho called >> '{asked}'\necho nobody\n")
    helper.chmod(0o755)
    started = time.monotonic()
    try:
        result = scaffold(
            host,
            env={
                "LINKML_TEMPLATE_SRC": f"http://127.0.0.1:{server.server_address[1]}/template.git",
                "LINKML_TEMPLATE_SKIP_PIN_CHECK": "0",
                "GIT_ASKPASS": str(helper),
                "SSH_ASKPASS": str(helper),
                "NO_PROXY": "127.0.0.1",
                "no_proxy": "127.0.0.1",
            },
        )
    finally:
        server.shutdown()
        server.server_close()
    assert result.rc == 2 and "git ls-remote" in result.out and "failed" in result.out, result.out
    assert not asked.exists(), "git started the helper that asks for a password"
    assert time.monotonic() - started < 45 and not (host / ".linkml").exists()


def test_a_tool_that_outlives_its_time_is_stopped_with_what_it_started(tmp_path):
    mod = load_scaffold_module()
    pids = tmp_path / "pids"
    code = (
        "import os, subprocess, sys, time\n"
        "child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(600)'])\n"
        "open(sys.argv[1], 'w').write(f'{os.getpid()} {child.pid}')\n"
        "time.sleep(600)\n"
    )
    with pytest.raises(subprocess.TimeoutExpired):
        mod.run_tool([sys.executable, "-c", code, str(pids)], timeout=4)
    started = [int(pid) for pid in pids.read_text(encoding="utf-8").split()]
    assert len(started) == 2 and ended(started), started


def test_a_stopped_run_removes_its_staging_directory_and_stops_copier(tmp_path):
    host = make_host(tmp_path / "host")
    pids = tmp_path / "pids"
    env = dict(os.environ, **FACTS)
    env.update(LINKML_COPIER=f"{sys.executable} {FAKE_COPIER}", LINKML_TEMPLATE_SRC="gh:linkml/linkml-project-copier", LINKML_TEMPLATE_SKIP_PIN_CHECK="1", FAKE_COPIER_HANG=str(pids))
    proc = subprocess.Popen(["bash", str(SCAFFOLD), "--host", str(host)], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    try:
        end = time.monotonic() + 90
        while not (pids.is_file() and len(pids.read_text(encoding="utf-8").split()) == 2):
            assert time.monotonic() < end and proc.poll() is None, "the stand-in for copier never started"
            time.sleep(0.1)
        assert staging_left(host) != []
        proc.send_signal(signal.SIGTERM)
        out, _ = proc.communicate(timeout=60)
    finally:
        if proc.poll() is None:
            proc.kill()
    started = [int(pid) for pid in pids.read_text(encoding="utf-8").split()]
    assert proc.returncode == 128 + signal.SIGTERM, (proc.returncode, out)
    assert "removed the staging directory" in out and "Traceback" not in out, out
    assert staging_left(host) == [] and not (host / ".linkml").exists()
    assert ended(started), started
