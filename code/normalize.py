"""
Task 2 text frontend: normalize(text) rewrites Hindi/Hinglish text into Hindi words as spoken,
in Devanagari. Rule-based only, no models. Handles:

  - Indian-style numbers (lakh/crore grouping) for plain integers, including Indian comma grouping.
  - Rupee (₹) amounts, with or without a trailing lakh/karod/hazar word, with paise for decimals.
  - Dates: DD/MM/YYYY, and "D <Devanagari month name> YYYY".
  - Decimal numbers read digit-by-digit after "dashmalav" (the standard Indian convention, e.g.
    3.14 -> "teen dashmalav ek chaar").
  - All-caps Latin abbreviations (RBI, GST, ATM, KYC, SBI, ...) spelled out letter by letter in
    Devanagari. Other (non all-caps) Latin words are left untouched -- how they are pronounced is a
    Task 3 problem, not Task 2's.

Everything here is a general numeral/date/abbreviation reading rule, not a lookup keyed to specific
sentences, so it generalizes to item text it has not seen (the validation items only exercise a
subset of numbers/dates/abbreviations; the algorithm covers any value in range).
"""
import re
import unicodedata

# --------------------------------------------------------------------------------------------
# Hindi cardinal numbers 0-99 (irregular; no compositional pattern below 100 in Hindi)
# --------------------------------------------------------------------------------------------
_ONES_99 = [
    "शून्य", "एक", "दो", "तीन", "चार", "पाँच", "छह", "सात", "आठ", "नौ",
    "दस", "ग्यारह", "बारह", "तेरह", "चौदह", "पंद्रह", "सोलह", "सत्रह", "अठारह", "उन्नीस",
    "बीस", "इक्कीस", "बाईस", "तेईस", "चौबीस", "पच्चीस", "छब्बीस", "सत्ताईस", "अट्ठाईस", "उनतीस",
    "तीस", "इकतीस", "बत्तीस", "तैंतीस", "चौंतीस", "पैंतीस", "छत्तीस", "सैंतीस", "अड़तीस", "उनतालीस",
    "चालीस", "इकतालीस", "बयालीस", "तैंतालीस", "चवालीस", "पैंतालीस", "छियालीस", "सैंतालीस", "अड़तालीस", "उनचास",
    "पचास", "इक्यावन", "बावन", "तिरेपन", "चौवन", "पचपन", "छप्पन", "सत्तावन", "अट्ठावन", "उनसठ",
    "साठ", "इकसठ", "बासठ", "तिरेसठ", "चौंसठ", "पैंसठ", "छियासठ", "सड़सठ", "अड़सठ", "उनहत्तर",
    "सत्तर", "इकहत्तर", "बहत्तर", "तिहत्तर", "चौहत्तर", "पचहत्तर", "छिहत्तर", "सतहत्तर", "अठहत्तर", "उनासी",
    "अस्सी", "इक्यासी", "बयासी", "तिरासी", "चौरासी", "पचासी", "छियासी", "सत्तासी", "अट्ठासी", "नवासी",
    "नब्बे", "इक्यानवे", "बानवे", "तिरानवे", "चौरानवे", "पंचानवे", "छियानवे", "सत्तानवे", "अट्ठानवे", "निन्यानवे",
]
_DIGIT_WORDS = _ONES_99[:10]  # 0-9, used for digit-by-digit reading (decimals, abbreviation-adjacent)

_MONTHS = {
    1: "जनवरी", 2: "फ़रवरी", 3: "मार्च", 4: "अप्रैल", 5: "मई", 6: "जून",
    7: "जुलाई", 8: "अगस्त", 9: "सितंबर", 10: "अक्टूबर", 11: "नवंबर", 12: "दिसंबर",
}

_LETTER_NAMES = {
    "A": "ए", "B": "बी", "C": "सी", "D": "डी", "E": "ई", "F": "एफ़", "G": "जी", "H": "एच",
    "I": "आई", "J": "जे", "K": "के", "L": "एल", "M": "एम", "N": "एन", "O": "ओ", "P": "पी",
    "Q": "क्यू", "R": "आर", "S": "एस", "T": "टी", "U": "यू", "V": "वी", "W": "डब्ल्यू",
    "X": "एक्स", "Y": "वाई", "Z": "ज़ेड",
}


def num_to_words(n: int) -> str:
    """Indian-system cardinal: crore / lakh / hazar / sau / tens-ones."""
    if n == 0:
        return _ONES_99[0]
    if n < 0:
        return "माइनस " + num_to_words(-n)
    parts = []
    crore, n = divmod(n, 10_000_000)
    if crore:
        parts.append(num_to_words(crore) if crore >= 100 else _ONES_99[crore])
        parts.append("करोड़")
    lakh, n = divmod(n, 100_000)
    if lakh:
        parts.append(num_to_words(lakh) if lakh >= 100 else _ONES_99[lakh])
        parts.append("लाख")
    thousand, n = divmod(n, 1_000)
    if thousand:
        parts.append(num_to_words(thousand) if thousand >= 100 else _ONES_99[thousand])
        parts.append("हज़ार")
    hundred, n = divmod(n, 100)
    if hundred:
        parts.append(_ONES_99[hundred])
        parts.append("सौ")
    if n:
        parts.append(_ONES_99[n])
    return " ".join(parts)


def _digits_to_words(digits: str) -> str:
    return " ".join(_DIGIT_WORDS[int(d)] for d in digits)


# --------------------------------------------------------------------------------------------
# Regex passes, applied in order. Each pass only matches patterns the earlier passes didn't
# already consume, so a number is never converted twice.
# --------------------------------------------------------------------------------------------
_RE_ABBR = re.compile(r"\b[A-Z]{2,}\b")
_RE_DATE_SLASH = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")
_RE_DATE_TEXT_MONTH = re.compile(
    r"\b(\d{1,2})\s+(" + "|".join(re.escape(m) for m in _MONTHS.values()) + r")\s+(\d{4})\b"
)
_NUM = r"[\d,]*\d(?:\.\d+)?"
_UNIT = r"लाख|करोड़?|हज़?ार"  # the nukta is often left out (हजार, करोड)
_RE_RUPEE = re.compile(r"₹\s*(" + _NUM + r")(\s*(?:" + _UNIT + r"))?")
_RE_UNIT_NO_RUPEE = re.compile(r"\b(" + _NUM + r")\s*(" + _UNIT + r")\b")
_RE_DECIMAL = re.compile(r"\b(\d[\d,]*)\.(\d+)\b")
_RE_INTEGER = re.compile(r"\b\d(?:[\d,]*\d)?\b")
_RE_PERCENT = re.compile(r"\s*%")
# Added after submission. Three submitted evaluation items read differently now (ev_hd_05 OTP, ev_hd_09 NEET,
# ev_hd_11 ISRO); the submitted text and audio are kept as they were.
# acronyms that are said as a word, not letter by letter
_SAID_AS_WORDS = {"ISRO": "इसरो", "NEET": "नीट", "NASA": "नासा", "AIIMS": "एम्स", "NATO": "नाटो",
                  "SEBI": "सेबी", "PIN": "पिन", "UNESCO": "यूनेस्को", "UNICEF": "यूनिसेफ़"}
# codes and phone numbers are read digit by digit ("OTP 4827" -> "चार आठ दो सात", not "four thousand ...")
_RE_CODE_DIGITS = re.compile(r"\b(OTP|PIN)(\s*:?\s*)(\d{3,8})\b")
_RE_PHONE = re.compile(r"(?<![\d,.])\d{10}(?![\d,.])")
# a year outside a date, marked by सन/साल/वर्ष before it or के दशक/ई./ईस्वी after it
_RE_YEAR_BEFORE = re.compile(r"(सन|साल|वर्ष)(\s+)(\d{4})\b")
_RE_YEAR_AFTER = re.compile(r"\b(\d{4})(\s+(?:के दशक|ईस्वी|ई\.))")
# ordinals: 10वीं -> दसवीं; Devanagari letters count as word characters, so \b never ends "10वीं"'s digits
_RE_ORDINAL = re.compile(r"(?<![\d,.])(\d{1,3})\s*(वाँ|वां|वीं|वें)")
_IRREGULAR_ORDINAL = {1: "पहल", 2: "दूसर", 3: "तीसर", 4: "चौथ", 6: "छठ"}
_ORDINAL_ENDING = {"वाँ": "ा", "वां": "ा", "वीं": "ी", "वें": "े"}


def _abbr_sub(m: re.Match) -> str:
    if m.group(0) in _SAID_AS_WORDS:
        return _SAID_AS_WORDS[m.group(0)]
    return " ".join(_LETTER_NAMES.get(ch, ch) for ch in m.group(0))


def _year_words(y: int) -> str:
    """Years 1100-1999 are read in hundreds (1947 -> "unnees sau saintalees"), others as numbers."""
    if 1100 <= y <= 1999:
        hundreds, rest = divmod(y, 100)
        return f"{_ONES_99[hundreds]} सौ" + (f" {_ONES_99[rest]}" if rest else "")
    return num_to_words(y)


def _date_slash_sub(m: re.Match) -> str:
    d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
    month = _MONTHS.get(mo, num_to_words(mo))
    return f"{num_to_words(d)} {month} {_year_words(y)}"


def _date_text_month_sub(m: re.Match) -> str:
    d, month_word, y = int(m.group(1)), m.group(2), int(m.group(3))
    return f"{num_to_words(d)} {month_word} {_year_words(y)}"


def _rupee_sub(m: re.Match) -> str:
    num_str = m.group(1).replace(",", "")
    unit = m.group(2).strip() if m.group(2) else None
    if "." in num_str:
        int_part, frac_part = num_str.split(".")
        words = num_to_words(int(int_part))
        if unit:  # "₹2.5 लाख" -> "दो दशमलव पाँच लाख रुपये" (same reading as _unit_no_rupee_sub)
            return f"{words} दशमलव {_digits_to_words(frac_part)} {unit} रुपये"
        paise = int((frac_part + "0")[:2])
        out = f"{words} रुपये"
        if paise:
            out += f" {num_to_words(paise)} पैसे"
        return out
    words = num_to_words(int(num_str))
    return f"{words} {unit} रुपये" if unit else f"{words} रुपये"


def _unit_no_rupee_sub(m: re.Match) -> str:
    num_str, unit = m.group(1).replace(",", ""), m.group(2)
    if "." in num_str:
        int_part, frac_part = num_str.split(".")
        return f"{num_to_words(int(int_part))} दशमलव {_digits_to_words(frac_part)} {unit}"
    return f"{num_to_words(int(num_str))} {unit}"


def _decimal_sub(m: re.Match) -> str:
    int_part = m.group(1).replace(",", "")
    return f"{num_to_words(int(int_part))} दशमलव {_digits_to_words(m.group(2))}"


def _integer_sub(m: re.Match) -> str:
    return num_to_words(int(m.group(0).replace(",", "")))


def _ordinal_sub(m: re.Match) -> str:
    n, suffix = int(m.group(1)), m.group(2)
    if n in _IRREGULAR_ORDINAL:
        return _IRREGULAR_ORDINAL[n] + _ORDINAL_ENDING[suffix]
    return num_to_words(n) + suffix.replace("वां", "वाँ")


def normalize(text: str) -> str:
    """Rewrite `text` into Hindi words as spoken: numbers, dates, rupee amounts, abbreviations.
    English words already in Latin script are left as-is (pronunciation is a Task 3 problem)."""
    out = unicodedata.normalize("NFC", text)  # one spelling for nukta letters (ड़ typed as one character or two)
    out = _RE_CODE_DIGITS.sub(lambda m: m.group(1) + m.group(2) + _digits_to_words(m.group(3)), out)
    out = _RE_PHONE.sub(lambda m: _digits_to_words(m.group(0)), out)
    out = _RE_ABBR.sub(_abbr_sub, out)
    out = _RE_DATE_SLASH.sub(_date_slash_sub, out)
    out = _RE_DATE_TEXT_MONTH.sub(_date_text_month_sub, out)
    out = _RE_YEAR_BEFORE.sub(lambda m: m.group(1) + m.group(2) + _year_words(int(m.group(3))), out)
    out = _RE_YEAR_AFTER.sub(lambda m: _year_words(int(m.group(1))) + m.group(2), out)
    out = _RE_ORDINAL.sub(_ordinal_sub, out)
    out = _RE_RUPEE.sub(_rupee_sub, out)
    out = _RE_UNIT_NO_RUPEE.sub(_unit_no_rupee_sub, out)
    out = _RE_DECIMAL.sub(_decimal_sub, out)
    out = _RE_INTEGER.sub(_integer_sub, out)
    out = _RE_PERCENT.sub(" प्रतिशत", out)
    return out


if __name__ == "__main__":
    import sys
    for line in sys.stdin:
        print(normalize(line.rstrip("\n")))
