"""Tests for the helper scripts that need the bootcamp kit (not in this repo) only at run time."""

import json
import sys
import types

import pytest

# t1_tag_errors.py imports canon/alternatives from the kit's metrics.py; a minimal stand-in is enough
# to test the tagging rules, which only compare lengths.
_metrics = types.ModuleType("metrics")
_metrics.canon = lambda s: "".join(s.split())
_metrics.alternatives = lambda s: [a for a in s.split("|") if a]
sys.modules.setdefault("metrics", _metrics)

import run_task3  # noqa: E402
import t1_tag_errors  # noqa: E402

ITEMS = {
    "h": {"spoken": "abcdefghij", "category": "hard"},
    "g": {"spoken": "abcdefghij", "category": "hinglish"},
    "i": {"spoken": "abcdefghij", "category": "hindi"},
}


def tag(item, **row):
    return t1_tag_errors.tag_item({"id": item, **row}, ITEMS, sim_threshold=0.75)[0]


@pytest.mark.parametrize(
    "reasons, expected",
    [
        ("too much silence", "skipped_words"),
        ("speaking rate 2.1 outside range (too slow)", "skipped_words"),
        ("speaking rate 30.5 outside range (too fast)", "repeated_words"),
        ("duration 41.0s over limit", "repeated_words"),
        ("clipping share 0.004", "other"),  # was tagged repeated_words, contradicting the docstring
    ],
)
def test_failed_items_follow_the_documented_rules(reasons, expected):
    assert tag("i", failed="True", reasons=reasons) == expected


def test_length_ratio_sim_and_category_rules_in_order():
    assert tag("h", hyp="abcdef", sim="0.9") == "skipped_words"  # ratio 0.6 < 0.70
    assert tag("h", hyp="abcdefghijklmn", sim="0.9") == "repeated_words"  # ratio 1.4 > 1.30
    assert tag("h", hyp="abcdefghij", sim="0.70") == "speaker_mismatch"
    assert tag("h", hyp="abcdefghij", sim="0.9") == "number_error"
    assert tag("g", hyp="abcdefghij", sim="0.9") == "english_word_error"
    assert tag("i", hyp="abcdefghij", sim="0.9") == "other"


def test_skip_val_keeps_the_existing_validation_timings(tmp_path):
    path = tmp_path / "task3_timing.json"
    old = {"seed": 0, "val_control_s": 609.2, "val_idea_s": 607.0, "t3_idea_s": 1150.6,
           "val_control_per_item_s": {"val_hi_01": 20.3}, "val_idea_per_item_s": {"val_hi_01": 20.0},
           "t3_idea_per_item_s": {"ev_hg_01": 17.7}}
    path.write_text(json.dumps(old), encoding="utf-8")
    new = {"seed": 0, "val_control_s": 0.0, "val_idea_s": 0.0, "t3_idea_s": 52.1,
           "val_control_per_item_s": {}, "val_idea_per_item_s": {}, "t3_idea_per_item_s": {"ev_hg_01": 17.5}}

    merged = run_task3.merge_timing(new, path, skip_val=True)
    assert merged["val_control_s"] == 609.2 and merged["val_idea_per_item_s"] == {"val_hi_01": 20.0}
    assert merged["t3_idea_s"] == 52.1 and merged["t3_idea_per_item_s"] == {"ev_hg_01": 17.5}
    assert run_task3.merge_timing(new, path, skip_val=False) == new


def test_sim_at_the_threshold_is_not_a_mismatch():
    assert tag("h", hyp="abcdefghij", sim="0.75") == "number_error"


def test_reference_length_is_the_closest_alternative():
    assert t1_tag_errors.best_ref_len("abc|abcdefgh", "abcdefg") == 8
    assert t1_tag_errors.best_ref_len("abcdefgh|abc", "ab") == 3
    assert t1_tag_errors.best_ref_len("", "ab") == 0
