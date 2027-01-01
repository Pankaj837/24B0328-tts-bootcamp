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
    # Changed after submission: OTP digits are read one by one, NEET and ISRO are said as words.
    assert sorted(r["id"] for r in rows if normalize(r["text"]) != r["normalized_text"]) == ["ev_hd_05", "ev_hd_09", "ev_hd_11"]


def test_reproduces_submitted_task3_text():
    source = {r["id"]: r["text"] for r in read("t2_normalized.csv")}
    rows = read("t3_idea_text.csv")
    assert len(rows) == 64
    # Two submitted items were spelled wrongly before the sch and tch rules were added after submission
    # (स्कहूल for "school", मैटच for "match"); the code now spells them स्कूल and मैच.
    changed = sorted(r["id"] for r in rows if translit_text(normalize(source[r["id"]])) != r["text"])
    assert changed == ["ev_hd_05", "ev_hd_09", "ev_hd_11", "ev_hg_04", "ev_hg_09"]   # the first three: see the Task 2 test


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
        ("height", "हाइट"),
        ("guide", "गाइड"),
        ("night", "नाइट"),
        ("high", "हाइ"),
        ("school", "स्कूल"),  # used to be स्कहूल
        ("match", "मैच"),  # used to be मैटच
        ("type", "टाइप"),  # a y before the silent e is long too; used to be टिप
        ("style", "स्टाइल"),
    ],
)
def test_translit_digraphs_and_vowel_signs(word, devanagari):
    assert translit_word(word) == devanagari


def test_translit_leaves_devanagari_alone_and_converts_latin_words():
    out = translit_text("मेरा internet slow है")
    assert out == "मेरा " + translit_word("internet") + " स्लो है"


@pytest.mark.parametrize(
    "text, spoken",
    [
        ("₹5 हजार", "पाँच हजार रुपये"),  # हजार without the nukta used to give "पाँच रुपये हजार"
        ("₹2.5 हजार", "दो दशमलव पाँच हजार रुपये"),
        ("₹5 \u0915\u0930\u094b\u095c", "पाँच करोड़ रुपये"),  # ड़ typed as one character
        ("15/08/1947", "पंद्रह अगस्त उन्नीस सौ सैंतालीस"),  # used to be "एक हज़ार नौ सौ सैंतालीस"
        ("26 जनवरी 1950", "छब्बीस जनवरी उन्नीस सौ पचास"),
        ("01/01/1900", "एक जनवरी उन्नीस सौ"),
        ("15/08/2023", "पंद्रह अगस्त दो हज़ार तेईस"),
    ],
)
def test_unit_spellings_and_years(text, spoken):
    assert normalize(text) == spoken


# Added in the round 8 review: each catches a planted mistake that the tests above let through.
@pytest.mark.parametrize("n, words", [(38, "अड़तीस"), (45, "पैंतालीस"), (59, "उनसठ"), (67, "सड़सठ"), (71, "इकहत्तर"),
                                      (89, "नवासी"), (-5, "माइनस पाँच")])
def test_more_cardinals(n, words):
    assert num_to_words(n) == words


@pytest.mark.parametrize(
    "text, spoken",
    [
        ("₹12.5", "बारह रुपये पचास पैसे"),            # one decimal digit is 50 paise, not 5
        ("₹7.05", "सात रुपये पाँच पैसे"),
        ("31/12/1999", "इकतीस दिसंबर उन्नीस सौ निन्यानवे"),
        ("01/01/2000", "एक जनवरी दो हज़ार"),
        ("12/10/1100", "बारह अक्टूबर ग्यारह सौ"),
        ("05/06/1050", "पाँच जून एक हज़ार पचास"),      # before 1100 a year is read as a cardinal
        ("WHO", "डब्ल्यू एच ओ"),
        ("A के बाद", "A के बाद"),                     # one capital letter is not an abbreviation
        ("ISRO और NEET", "इसरो और नीट"),
        ("आपका OTP 4827 है", "आपका ओ टी पी चार आठ दो सात है"),
        ("PIN 0042", "पिन शून्य शून्य चार दो"),
        ("नंबर 9876543210 है", "नंबर नौ आठ सात छह पाँच चार तीन दो एक शून्य है"),
        ("सन 1947 में", "सन उन्नीस सौ सैंतालीस में"),
        ("1990 के दशक", "उन्नीस सौ नब्बे के दशक"),
        ("साल 1984 में", "साल उन्नीस सौ चौरासी में"),
        ("1500 रुपये", "एक हज़ार पाँच सौ रुपये"),      # without a year word it is read as a cardinal
        ("10वीं कक्षा", "दसवीं कक्षा"),
        ("1ला दिन", "1ला दिन"),
        ("पहली बार, 2वाँ और 6वीं", "पहली बार, दूसरा और छठी"),
    ],
)
def test_round8_normalize(text, spoken):
    assert normalize(text) == spoken


@pytest.mark.parametrize("word, devanagari", [("cute", "क्यूट"), ("tube", "ट्यूब"), ("vision", "विज़न")])
def test_translit_magic_u_and_sion(word, devanagari):
    assert translit_word(word) == devanagari
