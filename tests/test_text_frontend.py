"""Tests for the Task 2 normalizer and the Task 3 transliterator."""

import csv
from pathlib import Path

import pytest

from normalize import normalize, num_to_words
from translit import translit_text, translit_word

PRED = Path(__file__).resolve().parents[1] / "predictions"


def read(name):
    with open(PRED / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


@pytest.mark.parametrize(
    "n, words",
    [
        (0, "शून्य"),
        (15, "पंद्रह"),
        (99, "निन्यानवे"),
        (100, "एक सौ"),
        (12345, "बारह हज़ार तीन सौ पैंतालीस"),
        (250000, "दो लाख पचास हज़ार"),
        (10000000, "एक करोड़"),
        (1230000000, "एक सौ तेईस करोड़"),
    ],
)
def test_indian_system_numbers(n, words):
    assert num_to_words(n) == words


@pytest.mark.parametrize(
    "text, spoken",
    [
        ("₹500", "पाँच सौ रुपये"),
        ("₹12.50", "बारह रुपये पचास पैसे"),
        ("₹3 करोड़", "तीन करोड़ रुपये"),
        ("₹2.5 लाख", "दो दशमलव पाँच लाख रुपये"),  # the fraction used to be dropped
        ("2.5 लाख", "दो दशमलव पाँच लाख"),
        ("15/08/2024", "पंद्रह अगस्त दो हज़ार चौबीस"),
        ("3.75%", "तीन दशमलव सात पाँच प्रतिशत"),
        ("RBI", "आर बी आई"),
        ("1,500 लोग", "एक हज़ार पाँच सौ लोग"),
        ("1,234.5", "एक हज़ार दो सौ चौंतीस दशमलव पाँच"),  # the comma used to split it in two
        ("₹2,340.50", "दो हज़ार तीन सौ चालीस रुपये पचास पैसे"),
    ],
)
def test_normalize(text, spoken):
    assert normalize(text) == spoken


def test_plain_hindi_is_unchanged():
    s = "किसान ने बताया कि इस साल बारिश समय पर हुई।"
    assert normalize(s) == s and translit_text(s) == s


def test_reproduces_submitted_task2_text():
    rows = read("t2_normalized.csv")
    assert len(rows) == 64
    assert [r["id"] for r in rows if normalize(r["text"]) != r["normalized_text"]] == []


def test_reproduces_submitted_task3_text():
    source = {r["id"]: r["text"] for r in read("t2_normalized.csv")}
    rows = read("t3_idea_text.csv")
    assert len(rows) == 64
    assert [r["id"] for r in rows if translit_text(normalize(source[r["id"]])) != r["text"]] == []


@pytest.mark.parametrize("word, devanagari", [("slow", "स्लो"), ("weekend", "वीकेंड"), ("shopping", "शॉपिंग")])
def test_translit_examples(word, devanagari):
    assert translit_word(word) == devanagari


@pytest.mark.parametrize(
    "word, devanagari",
    [
        ("thanks", "थैंकस"),  # "th" used to come out as ट + ह
        ("three", "थरी"),
        ("oil", "ऑयल"),  # used to start with a bare vowel sign
        ("boy", "बॉय"),
        ("eight", "एट"),  # used to get a stray vowel sign after the vowel
        ("weight", "वेट"),
        ("night", "नाइट"),
        ("high", "हाइ"),
    ],
)
def test_translit_digraphs_and_vowel_signs(word, devanagari):
    assert translit_word(word) == devanagari


def test_translit_leaves_devanagari_alone_and_converts_latin_words():
    out = translit_text("मेरा internet slow है")
    assert out == "मेरा " + translit_word("internet") + " स्लो है"
