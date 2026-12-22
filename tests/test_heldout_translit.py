"""The held-out word list really is held out, and the README quotes what the script measures."""
import csv
import re
from pathlib import Path

import heldout_translit as h

ROOT = Path(__file__).resolve().parents[1]


def test_edit_distance():
    assert h.edit_distance("kitten", "sitting") == 3
    assert h.edit_distance("", "abc") == 3 and h.edit_distance("abc", "abc") == 0


def test_no_word_was_seen_while_writing_the_rules():
    seen = set()
    for name in ("code/translit.py", "tests/test_text_frontend.py", "predictions/t2_normalized.csv"):
        seen |= set(re.findall("[a-z]+", (ROOT / name).read_text(encoding="utf-8").lower()))
    with open(h.WORDS, encoding="utf-8", newline="") as f:
        words = [r["english"] for r in csv.DictReader(f)]
    assert len(words) == len(set(words)) and not seen & set(words)


def test_readme_quotes_the_score():
    r = h.score()
    readme = " ".join((ROOT / "README.md").read_text(encoding="utf-8").split())
    assert (f"{r['words']} English loanwords it had not seen, the spelling is exactly right for "
            f"{r['exact'] / r['words']:.0%}") in readme
    assert f"edit distance is {r['mean_edit']:.2f}" in readme
