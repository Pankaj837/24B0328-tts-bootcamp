# Hindi / Hinglish TTS Bootcamp — Fixing IndicF5's Failure Modes

[![CI](https://github.com/Pankaj837/24B0328-tts-bootcamp/actions/workflows/ci.yml/badge.svg)](https://github.com/Pankaj837/24B0328-tts-bootcamp/actions/workflows/ci.yml)

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)
![TTS](https://img.shields.io/badge/TTS-IndicF5-ff6f00)
![Hindi](https://img.shields.io/badge/Language-Hindi%20%7C%20Hinglish-138808)

My submission for a text-to-speech bootcamp built on **IndicF5**, a flow-matching TTS model for Indian languages.
The task: measure where the model fails on Hindi and Hinglish text, fix it without retraining, and make it faster.
Everything is done in the **text frontend**, in plain Python rules.

## Results (validation set, seed 0)

| Stage | What changed | CER ↓ | Speaker SIM ↑ |
|---|---|:---:|:---:|
| Task 1 | IndicF5 baseline | 0.241 | 0.830 |
| Task 2 | + number, date, ₹ and abbreviation normalization | 0.123 | 0.837 |
| Task 3 | + English-to-Devanagari transliteration for Hinglish | **0.065** | **0.838** |
| Task 4 | Task 3 with half the flow-matching steps (32 → 16) | 0.074 | not measured |

- **Overall CER down 73 %** (0.241 → 0.065) with voice similarity unchanged
- **Hard items (numbers, dates, currency): CER 0.455 → 0.099** after normalization
- **Hinglish items: CER 0.302 → 0.069** (77 % relative) after transliteration
- **1.89× faster synthesis** (575 s → 305 s) than the baseline system at 32 steps, while staying within the 1.2× CER
  ceiling; voice similarity at 16 steps was not measured

**The Hinglish result is optimistic.** The transliteration rules were written from the correct spellings of the 17 English
words in the same six validation sentences that the Hinglish score is measured on. Checked after submission on 613
English loanwords it had not seen, the spelling is exactly right for 15% of them, against 59% (10 of 17) on the words the
rules came from, and the mean character edit distance is 0.36 against 0.14. The first run, before any later fix, gave 91
exact words (14.8%) and 0.37; the spelling fixes described under Tests were then checked on the same list and brought it
to 94, so the list is no longer completely unseen and 91 is the fair held-out figure. The rules still get simple words such as
*seat* and *tweet* right, but expect a smaller gain on new Hinglish text than the table shows. The test is
[`code/heldout_translit.py`](code/heldout_translit.py); its word list comes from
[Wiktionary](https://en.wiktionary.org/wiki/Category:Hindi_terms_borrowed_from_English) (CC BY-SA 4.0).

## What I built

- **[`code/normalize.py`](code/normalize.py)** — rule-based `normalize(text)`: Indian-system number words
  (lakh / crore / hazar), dates, ₹ amounts with paise, decimals, and letter-by-letter abbreviations (RBI, GST, ATM).
  All 8 hard validation items normalize to an exact match of the spoken form.
- **[`code/translit.py`](code/translit.py)** — rule-based `translit_text(text)`: rewrites English words inside Hindi
  sentences into Devanagari with spelling rules (consonant clusters, magic-e, a silent final e, anusvara, c/g softness)
  instead of a lookup table, so it gives an answer for any word, though often not the standard spelling (see above).
- Error tagging, a control run to separate Task 2's and Task 3's effects, and timing under identical conditions.

## Read more

| File | Contents |
|---|---|
| [`idea.md`](idea.md) | The Task 3 idea: failure targeted, method, prediction vs result |
| [`report.md`](report.md) | Analysis: which items improved, why SIM barely moved, what to try next |
| [`results.json`](results.json) | All submitted numbers |
| [`code/README.md`](code/README.md) | Exact reproduction commands for every task, plus disclosed deviations |
| [`predictions/`](predictions/) | Generated audio and intermediate CSVs |

## Tests

```bash
pip install pytest
pytest -q
```

The tests cover Indian-system number words, rupee amounts, dates, percentages and abbreviations, and the
transliterator, and confirm that the code still reproduces the submitted Task 2 text for all 64 items and the
Task 3 text for 62 of them (`predictions/t2_normalized.csv`, `predictions/t3_idea_text.csv`; the other two are
spelling fixes, below). They also check the Task 1 error-tagging rules
and the Task 3 timing file handling. GitHub Actions runs them on every push.

After submission, testing found one normalizer bug: a decimal rupee amount with a unit, such as "₹2.5 लाख", lost its
fraction ("दो लाख रुपये"). It now reads "दो दशमलव पाँच लाख रुपये". No submitted item contained such an amount, so every
reported number is unaffected.

Three more text-frontend fixes followed. A unit word typed without its nukta (हजार, करोड) or with a one-character
ड़ was not recognised, so "₹5 हजार" read "पाँच रुपये हजार"; it now reads "पाँच हजार रुपये". Years before 2000 were
read as plain numbers (1947 as "एक हज़ार नौ सौ सैंतालीस"); they are now read in hundreds ("उन्नीस सौ सैंतालीस"). And the
transliterator spelled "sch" and "tch" wrongly and missed the long vowel in words like *type*: two submitted
Hinglish items had "स्कहूल" for *school* and "मैटच" for *match*, now "स्कूल" and "मैच". The submitted text, audio and
scores are kept as they were; the Hinglish CER would likely be a little lower with the fixed spellings, but it was
not re-measured.

A later review of the helper scripts fixed two more bugs, neither of which affects a submitted file:
`code/t1_tag_errors.py` tagged an item that failed metrics.py's sanity check for clipping as `repeated_words`
and one that spoke too fast as `other`, contrary to its documented rules (no tagged item went through that
branch: `predictions/t1_val_errors.csv` has no `repeated_words` or `other` tags), and
`code/run_task3.py --skip-val` overwrote the validation timings in `task3_timing.json` with zeros (the committed
file comes from the full run and is intact). The submitted version is tagged
[`submission`](https://github.com/Pankaj837/24B0328-tts-bootcamp/tree/submission).

## Limits found in a later review

- **The Task 1 row was made in a different environment.** It scores the kit's pre-made baseline audio; Tasks 2 to 4 were
  synthesised on Kaggle. Synthesis there is deterministic (the 18 validation items whose text Task 3 did not change are
  bit-identical between `val_control/` and `val_idea/`), so the small rises on the plain Hindi items val_hi_05 and val_hi_06
  come from the change of environment, not from random noise, and part of the 73% may too. A same-environment baseline
  (`out/baseline_val`, made in the Task 4 session) was not scored.
- **The per-item metric files were not kept.** The scores come from the kit's `metrics.py` output on Kaggle, which is not
  in this repo, so they cannot be rechecked from here; the Hinglish 77% rests on 6 sentences and one seed.
- **Known spelling errors in the transliterator:** a final "y" gets a short vowel (पैरटि for *party*, बाटेरि for
  *battery*), "office" and "service" get a long vowel (ऑफाइस, सेरवाइस), "sc" is clustered before e/i (स्किएंस for
  *science*), and "share" becomes शेर, a different Hindi word. They are left as they are: fixing them by checking against
  the held-out list would use up what is left of it as a test.
- **Normalizer, after submission:** NEET and ISRO are said as words (नीट, इसरो), OTP and PIN digits and 10-digit phone
  numbers are read one by one, years after सन/साल/वर्ष or before के दशक/ईस्वी are read in hundreds, and 10वीं reads दसवीं.
  This changes three submitted evaluation items (ev_hd_05, ev_hd_09, ev_hd_11); their submitted text and audio are kept.
  "₹2 लाख 50 हज़ार" still reads "दो लाख रुपये पचास हज़ार".

The bootcamp kit (baseline wrapper, `metrics.py`, data) is not part of this repo; see `code/README.md` for how each
step was run on Kaggle.
