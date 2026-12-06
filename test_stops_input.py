"""
Tests for stops_input.py: reading the user's input, error messages,
random examples and the final recommendation.

Run with:  python -m pytest
"""

import random

import pytest

from stops_input import parse_stops, random_stops_text, recommendation


# ---------------- Valid input ----------------

def test_valid_input():
    assert parse_stops("Library: 62\nUnion St: 45") == [("Library", 62), ("Union St", 45)]


def test_extra_spaces_and_blank_lines_are_ignored():
    text = "\n   Library :   62  \n\n\nUnion St:45\n   \n"
    assert parse_stops(text) == [("Library", 62), ("Union St", 45)]


def test_comma_also_works():
    assert parse_stops("Library, 62") == [("Library", 62)]


def test_name_containing_a_colon_uses_the_last_colon():
    assert parse_stops("Stop: Main Gate: 12") == [("Stop: Main Gate", 12)]


def test_boundary_counts_0_and_999():
    assert parse_stops("A: 0\nB: 999") == [("A", 0), ("B", 999)]


def test_exactly_20_stops_is_allowed():
    text = "\n".join(f"Stop {i}: {i}" for i in range(20))
    assert len(parse_stops(text)) == 20


# ---------------- Invalid input: each gives a clear message ----------------

@pytest.mark.parametrize("text, message_part", [
    ("", "empty"),
    ("   \n  \n", "empty"),
    ("Library 62", "needs a colon"),
    (": 62", "missing the stop name"),
    ("Library:", "missing the crowd count"),
    ("Library: lots", "is not a number"),
    ("Library: 4.5", "not a whole number"),
    ("Library: -5", "can't be negative"),
    ("Library: 1000", "too large"),
    ("Library: nan", "is not a number"),
    ("Library: 4_5", "is not a number"),
    ("Library: 62\nlibrary: 10", "more than once"),
    ("X" * 31 + ": 5", "too long"),
    ("\n".join(f"Stop {i}: {i}" for i in range(21)), "20 or fewer"),
])
def test_bad_input_gives_helpful_error(text, message_part):
    with pytest.raises(ValueError) as error:
        parse_stops(text)
    assert message_part in str(error.value)


def test_error_message_names_the_line_number():
    with pytest.raises(ValueError) as error:
        parse_stops("Library: 62\nUnion St: 45\nARC: abc")
    assert "Line 3" in str(error.value)


# ---------------- Random examples ----------------

def test_random_examples_are_always_valid():
    rng = random.Random(1)
    for _ in range(200):
        stops = parse_stops(random_stops_text(rng))
        assert 6 <= len(stops) <= 10


# ---------------- Recommendation shown to the user ----------------

def test_recommendation_names_the_most_crowded_stop():
    message = recommendation([("ARC", 70), ("Library", 62)])
    assert "ARC" in message and "70" in message


def test_recommendation_explains_a_tie():
    message = recommendation([("Library", 62), ("ARC", 62), ("KGH", 5)])
    assert "ARC also has 62" in message and "stable" in message


def test_recommendation_when_nobody_is_waiting():
    assert "no extra shuttle" in recommendation([("A", 0), ("B", 0)])


def test_recommendation_uses_person_for_one():
    assert "1 person" in recommendation([("A", 1)])
