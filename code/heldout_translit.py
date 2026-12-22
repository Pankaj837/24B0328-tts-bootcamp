"""How well do the Task 3 spelling rules work on English words they were not written from?

`translit.py` was built from the 17 English words of the validation set. This scores it on
`heldout_loanwords.csv`: English words with their usual Hindi spelling, taken from the etymologies in
Wiktionary's category "Hindi terms borrowed from English" (fetched 2026-12-23, text under CC BY-SA 4.0).
Kept: single-word Hindi entries borrowed from one lowercase English word, without affixes. Left out: every
word that appears in translit.py, its tests or the bootcamp's own items. Several accepted spellings are
separated by spaces; the closest one counts. The nukta (dot) is ignored, because Hindi writers often omit it.

    python code/heldout_translit.py
"""
import csv
import unicodedata
from pathlib import Path

from translit import translit_word

WORDS = Path(__file__).resolve().parent / "heldout_loanwords.csv"


def edit_distance(a: str, b: str) -> int:
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        diagonal, row[0] = row[0], i
        for j, y in enumerate(b, 1):
            diagonal, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, diagonal + (x != y))
    return row[-1]


def bare(word: str) -> str:
    return unicodedata.normalize("NFD", word).replace("\u093c", "")


def score(path: Path = WORDS) -> dict:
    with open(path, encoding="utf-8", newline="") as f:
        words = [(r["english"], r["hindi"].split()) for r in csv.DictReader(f)]
    errors = []
    for english, accepted in words:
        got = bare(translit_word(english))
        errors.append(min(edit_distance(got, bare(w)) / len(bare(w)) for w in accepted))
    return {"words": len(words), "exact": sum(e == 0 for e in errors), "mean_edit": sum(errors) / len(errors)}


if __name__ == "__main__":
    r = score()
    print(f"{r['words']} unseen words: {r['exact']} exact ({r['exact'] / r['words']:.0%}), "
          f"mean character edit distance {r['mean_edit']:.2f}")
