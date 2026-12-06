"""
stops_input.py

Everything about the user's input:
  - parse_stops() turns the typed text into a list of (stop_name, crowd_count)
    tuples, or raises ValueError with a message that says exactly what to fix.
  - random_stops_text() makes a random example so the app is never tied to
    one hard-coded list.
"""

import math
import random

MAX_STOPS = 20         # more than this does not fit on screen as bars
MAX_NAME_LENGTH = 30
MAX_COUNT = 999

EXAMPLE_HINT = "Type one stop per line, like:\nLibrary: 62\nUnion St: 45"

# Names used by the "Random example" button.
CAMPUS_STOPS = [
    "Stauffer Library", "ARC", "Union St", "Goodes Hall", "Leggett Hall",
    "Victoria Hall", "West Campus", "Isabel Bader", "KGH", "Princess St",
    "Kingston Centre", "Brock St", "Tindall Field", "Jean Royce", "Duncan McArthur",
    "Mackintosh-Corry", "Chown Hall", "Gordon Hall", "Earl St", "Barrie St",
    "City Park", "Gord Downie Pier",
]


def parse_stops(text):
    """
    Turn text like:
        Library: 62
        Union St: 45
    into [("Library", 62), ("Union St", 45)].

    Each line is "name: count". "name, count" also works (handy for pasted
    CSV rows). Blank lines are ignored.
    Raises ValueError with a plain-English message if anything is wrong.
    """
    if text is None or text.strip() == "":
        raise ValueError("The input is empty. " + EXAMPLE_HINT)

    # Keep each non-blank line, remembering its line number for error messages.
    lines = []
    for line_number, line in enumerate(text.splitlines(), start=1):
        if line.strip() != "":
            lines.append((line_number, line.strip()))

    if len(lines) > MAX_STOPS:
        raise ValueError(f"You entered {len(lines)} stops. Please enter {MAX_STOPS} "
                         f"or fewer so every step fits on screen.")

    stops = []
    seen_names = set()  # lower-case names already used, to catch duplicates
    for line_number, line in lines:
        name, count = _parse_line(line, line_number)

        if name.lower() in seen_names:
            raise ValueError(f"Line {line_number}: '{name}' is entered more than once. "
                             f"Each stop should appear only one time.")
        seen_names.add(name.lower())
        stops.append((name, count))

    return stops


def _parse_line(line, line_number):
    """Turn one line like 'Library: 62' into ('Library', 62)."""
    # Split on the LAST colon (or comma), so the count is always what comes after it.
    colon = line.rfind(":")
    comma = line.rfind(",")
    split_at = colon if colon != -1 else comma
    if split_at == -1:
        raise ValueError(f"Line {line_number} ('{line}') needs a colon between the stop "
                         f"name and the crowd count, like Library: 62")

    name = line[:split_at].strip()
    count_text = line[split_at + 1:].strip()

    if name == "":
        raise ValueError(f"Line {line_number} ('{line}') is missing the stop name.")
    if len(name) > MAX_NAME_LENGTH:
        raise ValueError(f"Line {line_number}: the stop name is too long. Please keep it "
                         f"to {MAX_NAME_LENGTH} characters.")
    if count_text == "":
        raise ValueError(f"Line {line_number} ('{line}') is missing the crowd count.")

    # Only plain digits are accepted (int() alone would also accept things like "4_5").
    if count_text.startswith("-") and _looks_like_number(count_text[1:]):
        raise ValueError(f"Line {line_number}: the crowd count can't be negative.")
    if not count_text.isdecimal():
        if _looks_like_number(count_text):
            raise ValueError(f"Line {line_number}: '{count_text}' is not a whole number. "
                             f"A crowd count is a number of people, like 45.")
        raise ValueError(f"Line {line_number}: '{count_text}' is not a number. "
                         f"Please enter how many people are waiting, like 45.")

    count = int(count_text)
    if count > MAX_COUNT:
        raise ValueError(f"Line {line_number}: {count} is too large. "
                         f"Crowd counts go up to {MAX_COUNT}.")
    return name, count


def _looks_like_number(text):
    """True for text like '45' or '45.5'; False for 'abc', 'nan' or 'inf'."""
    if "_" in text:  # float() would read '4_5' as 45
        return False
    try:
        value = float(text)
    except ValueError:
        return False
    return math.isfinite(value)  # float() also accepts 'nan' and 'inf', which are not counts


def random_stops_text(rng=None):
    """Make a random example: 6 to 10 stops with counts from 0 to 80, one per line."""
    rng = rng or random.Random()
    names = rng.sample(CAMPUS_STOPS, rng.randint(6, 10))
    counts = [rng.randint(0, 80) for _ in names]
    # Sometimes copy one count onto another stop, so users can see how ties are handled.
    if rng.random() < 0.5:
        counts[-1] = counts[0]
    return "\n".join(f"{name}: {count}" for name, count in zip(names, counts))


def recommendation(ranked):
    """
    Explain the result in one or two sentences.
    `ranked` is the list already sorted from most to least crowded.
    """
    if len(ranked) == 0:
        return "There are no stops to rank."

    top_name, top_count = ranked[0]
    if top_count == 0:
        return "Nobody is waiting at any stop, so no extra shuttle is needed right now."

    people = "person" if top_count == 1 else "people"
    message = f"Send the extra shuttle to **{top_name}** ({top_count} {people} waiting)."

    # Collect every other stop tied with the top stop.
    tied = []
    for name, count in ranked[1:]:
        if count == top_count:
            tied.append(name)
    if len(tied) > 0:
        message += (f" Note: {', '.join(tied)} also "
                    f"{'has' if len(tied) == 1 else 'have'} {top_count}. {top_name} is ranked "
                    f"first because it was entered first; merge sort is stable, so tied "
                    f"stops keep their original order.")
    return message
