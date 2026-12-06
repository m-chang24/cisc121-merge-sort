"""
Tests for merge_sort.py.

Python's built-in sorted() is used here ONLY to check the answers.
sorted() is stable too, so sorting by -count gives exactly the order merge
sort should produce (highest count first, ties in their original order).

Run with:  python -m pytest
"""

import ast
import math
import pathlib
import random

from merge_sort import merge_sort


def expected(stops):
    """The correct answer, worked out with Python's built-in (stable) sorted()."""
    return sorted(stops, key=lambda stop: -stop[1])


def make_stops(counts):
    """[5, 3] -> [("Stop 0", 5), ("Stop 1", 3)]"""
    return [(f"Stop {i}", c) for i, c in enumerate(counts)]


# ---------------- Typical cases ----------------

def test_typical_list():
    stops = [("Library", 62), ("Union St", 45), ("ARC", 70), ("KGH", 18)]
    result, _ = merge_sort(stops)
    assert result == [("ARC", 70), ("Library", 62), ("Union St", 45), ("KGH", 18)]


def test_500_random_lists_match_sorted():
    rng = random.Random(121)
    for _ in range(500):
        counts = [rng.randint(0, 999) for _ in range(rng.randint(0, 40))]
        stops = make_stops(counts)
        result, _ = merge_sort(stops)
        assert result == expected(stops)


def test_large_list_works_beyond_app_limit():
    rng = random.Random(7)
    stops = make_stops([rng.randint(0, 999) for _ in range(2000)])
    result, _ = merge_sort(stops)
    assert result == expected(stops)


# ---------------- Edge cases ----------------

def test_empty_list():
    assert merge_sort([]) == ([], 0)


def test_one_stop():
    assert merge_sort([("Library", 62)]) == ([("Library", 62)], 0)


def test_two_stops_in_wrong_order():
    result, comparisons = merge_sort([("A", 1), ("B", 2)])
    assert result == [("B", 2), ("A", 1)]
    assert comparisons == 1


def test_already_sorted():
    stops = make_stops([90, 70, 50, 30, 10])
    assert merge_sort(stops)[0] == stops


def test_reversed():
    stops = make_stops([10, 30, 50, 70, 90])
    assert merge_sort(stops)[0] == list(reversed(stops))


def test_all_tied_keeps_original_order():
    stops = make_stops([30, 30, 30, 30, 30])
    assert merge_sort(stops)[0] == stops


def test_stable_with_some_ties():
    stops = [("A", 5), ("B", 9), ("C", 5), ("D", 9), ("E", 5)]
    result, _ = merge_sort(stops)
    assert result == [("B", 9), ("D", 9), ("A", 5), ("C", 5), ("E", 5)]


def test_zeros_and_max_counts():
    stops = make_stops([0, 999, 0, 999, 500])
    assert merge_sort(stops)[0] == expected(stops)


def test_input_list_is_not_changed():
    stops = make_stops([3, 1, 2])
    copy = list(stops)
    merge_sort(stops)
    assert stops == copy


# ---------------- Efficiency ----------------

def test_comparisons_stay_within_n_log_n():
    rng = random.Random(3)
    for n in range(2, 65):
        stops = make_stops([rng.randint(0, 999) for _ in range(n)])
        _, comparisons = merge_sort(stops)
        assert comparisons <= n * math.ceil(math.log2(n))


# ---------------- Recorded steps (what the app shows) ----------------

def test_steps_start_and_end_correctly():
    stops = make_stops([4, 8, 1, 6, 6])
    steps = []
    result, comparisons = merge_sort(stops, steps)
    assert steps[0]["kind"] == "start"
    assert steps[0]["order"] == stops
    assert steps[-1]["kind"] == "done"
    assert steps[-1]["order"] == result
    assert steps[-1]["comparisons"] == comparisons


def test_every_step_shows_the_same_stops():
    """No stop is ever lost or duplicated in any picture the app draws."""
    rng = random.Random(5)
    stops = make_stops([rng.randint(0, 99) for _ in range(13)])
    steps = []
    merge_sort(stops, steps)
    for step in steps:
        assert sorted(step["order"]) == sorted(stops)
        assert len(step["roles"]) == len(stops)


def test_one_compare_step_per_comparison():
    stops = make_stops([5, 2, 8, 2, 9, 1, 7])
    steps = []
    _, comparisons = merge_sort(stops, steps)
    compare_steps = [s for s in steps if s["kind"] == "compare"]
    assert len(compare_steps) == comparisons
    for step in compare_steps:
        first, second, winner_side = step["choice"]
        if first[1] >= second[1]:
            assert winner_side == "first"
        else:
            assert winner_side == "second"


def test_n_minus_1_splits_and_merges():
    steps = []
    merge_sort(make_stops([3, 1, 4, 1, 5, 9, 2, 6]), steps)
    assert len([s for s in steps if s["kind"] == "split"]) == 7
    assert len([s for s in steps if s["kind"] == "merged"]) == 7


# ---------------- Rule check: no built-in sorting ----------------

def test_merge_sort_does_not_use_built_in_sorting():
    """Read merge_sort.py's code (not its comments) and check that it never
    calls sorted(), .sort(), min() or max()."""
    source = (pathlib.Path(__file__).parent.parent / "merge_sort.py").read_text()
    banned = {"sorted", "sort", "min", "max"}
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Call):
            called = node.func.id if isinstance(node.func, ast.Name) else getattr(node.func, "attr", "")
            assert called not in banned, f"merge_sort.py calls {called}()"
