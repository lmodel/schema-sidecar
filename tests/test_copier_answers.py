"""A copier answers file, read as copier reads it.

copier update takes the template's address and the version to render again
from .copier-answers.yml, with a YAML parser, and --update checks those two
before copier runs. A reader of lines and a parser can disagree: the parser
takes the last of two entries for one answer, and finds an answer in spellings
a reader of lines does not see. So the scaffold holds the file to the form
copier writes (plain_answers) and refuses any other. These tests hold that
reader against PyYAML, the parser copier uses.
"""

from __future__ import annotations

import random

import pytest
import yaml

from conftest import load_scaffold_module, write

mod = load_scaffold_module()
READ = ("_src_path", "_commit")


def as_copier_writes(answers):
    """The file copier's own template renders: a comment, then the answers as PyYAML dumps them."""
    return "# Changes here will be overwritten by Copier\n" + yaml.safe_dump(answers, indent=4, allow_unicode=True, default_flow_style=False)


def test_the_file_copier_writes_is_read(tmp_path):
    answers = {
        "_commit": "v0.4.2",
        "_src_path": "gh:linkml/linkml-project-copier",
        "add_example": False,
        "copyright_year": "2026",
        "project_description": "word " * 40,
        "project_name": "demo",
    }
    text = as_copier_writes(answers)
    assert "\n    word" in text, "PyYAML no longer folds a long value, so this test reads no folded one"
    for ending in ("\n", "\r\n"):
        told = mod.plain_answers(write(tmp_path / "answers.yml", text.replace("\n", ending)))
        assert told["_commit"] == "v0.4.2" and told["_src_path"] == "gh:linkml/linkml-project-copier"
        # A quoted value is read as its string. A folded one, and one that is not a string, read as None.
        assert told["copyright_year"] == "2026" and told["project_name"] == "demo"
        assert told["project_description"] is None and told["add_example"] is None


@pytest.mark.parametrize(
    "value",
    [
        "gh:linkml/linkml-project-copier",
        "https://github.com/linkml/linkml-project-copier.git",
        "git+file:///srv/git/template.git",
        "git@github.com:linkml/linkml-project-copier.git",
        "/srv/templates/linkml project",
        "../template",
        "~/template",
        "C:\\templates\\linkml",
        "v0.5.0",
        "v0.5.0-2-gabcdef0",
        "0.5.0",
        "1d52a14",
        "1234567",
        "2026-12-27",
        "yes",
        "null",
        "it's",
        'say "x"',
        "a: b",
        "a #b",
        " lead",
        "caf\u00e9",
    ],
)
def test_a_value_comes_back_as_copier_wrote_it(tmp_path, value):
    told = mod.plain_answers(write(tmp_path / "answers.yml", as_copier_writes({"_src_path": value})))
    assert told["_src_path"] == value


REFUSED = {
    "an answer twice": "_src_path: good\n_commit: v0.4.2\n_src_path: evil\n",
    "a name in double quotes": '_commit: v0.4.2\n"_src_path": evil\n',
    "a name in single quotes": "'_src_path': evil\n",
    "an explicit key": "? _src_path\n: evil\n",
    "a merged mapping": "base: &base\n    _src_path: evil\n<<: *base\n",
    "a flow mapping": "{_src_path: evil, _commit: v0.4.2}\n",
    "a mapping that is indented": "  _src_path: evil\n  _commit: v0.4.2\n",
    "a space before the colon": "_src_path : evil\n",
    "no space after the colon": "_src_path:evil\n",
    "a tab": "_src_path:\tevil\n",
    "a second document": "_src_path: good\n---\n_src_path: evil\n",
    "a directive": "%YAML 1.1\n---\n_src_path: evil\n",
    "a list at the margin": "_src_path:\n- evil\n",
    "a tagged name": "!!str _src_path: evil\n",
    "a next-line character": "a: b\x85_src_path: evil\n",
    "a line separator": "a: b\u2028_src_path: evil\n",
    "a paragraph separator": "a: b\u2029_src_path: evil\n",
    "a carriage return alone": "a: b\r_src_path: evil\n",
    "a byte order mark": "\ufeff_src_path: evil\n",
    "a NUL": "_src_path: evil\x00\n",
}


@pytest.mark.parametrize("case", sorted(REFUSED))
def test_a_file_a_parser_could_read_otherwise_is_refused(tmp_path, case):
    with pytest.raises(mod.Refused) as refusal:
        mod.plain_answers(write(tmp_path / "answers.yml", REFUSED[case]))
    assert refusal.value.code == 3 and "evil" not in str(refusal.value)


@pytest.mark.parametrize("data", ["_src_path: evil\n".encode("utf-16"), b"_src_path: caf\xe9\n"])
def test_a_file_that_is_not_utf8_is_refused(tmp_path, data):
    (tmp_path / "answers.yml").write_bytes(data)
    with pytest.raises(mod.Refused, match="cannot be read as UTF-8 text"):
        mod.plain_answers(tmp_path / "answers.yml")


@pytest.mark.parametrize(
    "text",
    [
        "_src_path:\n",
        "_src_path: \n",
        "_src_path: |\n  evil\n",
        "_src_path: >-\n  evil\n",
        "_src_path:\n  evil\n",
        "_src_path: good\n  and more\n",
        "_src_path: good\n\n  and more\n",
        "_src_path: &a good\n",
        "a: &a evil\n_src_path: *a\n",
        "_src_path: !!str good\n",
        "_src_path: [good]\n",
        "_src_path: {good: 1}\n",
        "_src_path: good # a comment\n",
        "_src_path: good: more\n",
        "_src_path: good:\n",
        '_src_path: "go\\x6fd"\n',
        "_src_path: 'go'od'\n",
        "_src_path: 'good' more\n",
        "_src_path: 123\n",
        "_src_path: 1.5\n",
        "_src_path: 0x1F\n",
        "_src_path: 1:30\n",
        "_src_path: 2026-12-27\n",
        "_src_path: yes\n",
        "_src_path: Null\n",
        "_src_path: ~\n",
        "_src_path: .inf\n",
        "_src_path: =\n",
        "_src_path: - good\n",
        "_src_path: ? good\n",
        "_src_path: @good\n",
        "_src_path: `good\n",
        "_src_path: %good\n",
    ],
)
def test_a_value_that_is_not_one_plain_string_reads_as_none(tmp_path, text):
    assert mod.plain_answers(write(tmp_path / "answers.yml", text))["_src_path"] is None


# Lines a file could hold, most of them ways to make a parser and a reader of lines disagree.
LINES = [
    "_src_path: good", "_src_path: evil", "_commit: v0.4.2", "_commit: v9", "a: b", "a:", "b: 'x", 'b: "x', "y'", 'y"', "  _src_path: evil", '  y"', "  y'", "    cont",
    "- _src_path: evil", "- x", "? _src_path", ": evil", '"_src_path": evil', "'_src_path': evil", "_src_path : evil", "<<: {_src_path: evil}", "<<: *a", "c: &a {_src_path: evil}",
    "{_src_path: evil}", "---", "...", "# comment", "", "  ", "_src_path: |", "_src_path: >-", "_src_path:", "  evil", "_src_path: 'good'", '_src_path: "good"', '_src_path: "go\\x6fd"',
    "_src_path: good # c", "_src_path: good: x", "d: [1,", "2]", "e: {x: 1,", "_src_path: evil}", "f: !!str", "_src_path: !!str evil", "_src_path: *a", "g: &a evil", "%YAML 1.1",
    "_src_path:\tgood", "_src_path:  good  ", "_src_path: 'go''od'", "_src_path: ''", '_src_path: ""', "_src_path: 123", "_src_path: ~", "_src_path: null", "_src_path: yes", "_src_path: 1.5",
    "_src_path: 2020-01-01", "_src_path: 0x1F", "_src_path: .inf", "_src_path: 1:30", "_src_path: 'a' 'b'", "_src_path: 'a'b", "_src_path: good\\", "_src_path: go od", "_src_path: go:od",
    "_src_path: -good", "_src_path: @good", "_src_path: `good", "_src_path: good:", "_src_path: [good]", "_src_path: {good}", "_src_path: ,good", "_src_path: #good", "_src_path: %good",
    "_src_path: good'", '_src_path: good"', "_src_path: |-", "  # c", "#_src_path: evil", " #_src_path: evil", "h: 'x # y", 'h: "x', '_src_path: evil"', "_src_path: evil'",
    "\ufeff_src_path: evil", "_src_path: go\u00e9d", "_src_path: +5", "_src_path: +x", "_src_path: .x", "_src_path: ./x", "_src_path: ../x", "_src_path: ~/x", "_src_path: /x/y", "_src_path: =", "_src_path: <<",
]
BREAKS = ["\n"] * 12 + ["\r\n", "\r", "\x85", "\u2028", "\u2029", "\n\n", "\n \n"]


def test_the_reader_returns_no_value_a_yaml_parser_reads_otherwise(tmp_path):
    """Over files made of the lines above, by a seeded draw: where the reader returns a string for an answer, the parser's value for that answer is the same string, if it finds the answer."""
    rng = random.Random(116)
    path = tmp_path / "answers.yml"
    returned = 0
    for _ in range(6000):
        text = "".join(rng.choice(LINES) + rng.choice(BREAKS) for _ in range(rng.randint(1, 6)))
        path.write_bytes(text.encode("utf-8"))
        try:
            told = mod.plain_answers(path)
        except mod.Refused:
            continue
        try:
            parsed = yaml.safe_load(text.encode("utf-8"))
        except yaml.YAMLError:
            continue
        for key in READ:
            if told.get(key) is not None:
                returned += 1
                assert not isinstance(parsed, dict) or key not in parsed or parsed[key] == told[key], (text, key, told[key], parsed)
    assert returned > 100, "the draw gave the reader too few files it accepts to prove anything"


def test_a_plain_value_is_a_string_exactly_when_yaml_reads_one():
    """Text that looks like a number, a date, a truth value or null: the reader takes it for a string exactly when the parser does."""
    rng = random.Random(116)
    alphabet = "0123456789.:_-+eExXbBoOinfINFaAnNTtZz ~=<yYsSuUlLrR"
    checked = 0
    for _ in range(12000):
        value = "".join(rng.choice(alphabet) for _ in range(rng.randint(1, 8))).strip(" ")
        # The reader turns away some beginnings a plain value may have, and anything that could end the value early.
        if not value or value[0] in "-?:,[]{}#&*!|>'\"%@`" or ": " in value or " #" in value or value.endswith(":"):
            continue
        try:
            parsed = yaml.safe_load(f"k: {value}\n")["k"]
        except yaml.YAMLError:
            parsed = None
        checked += 1
        assert mod.plain_scalar(value) == (parsed if isinstance(parsed, str) else None), (value, parsed)
    assert checked > 4000
