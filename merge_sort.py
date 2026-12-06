"""
merge_sort.py

Merge sort, written by hand (no sorted() or list.sort()), for ranking shuttle
stops from MOST crowded to LEAST crowded.

Each stop is a tuple: (stop_name, crowd_count), for example ("Library", 62).

The sort can also record every step (each split, comparison and merge) into a
list called `steps`, which the app uses to draw the simulation.
"""


def merge_sort(stops, steps=None):
    """
    Sort a list of (stop_name, crowd_count) tuples from highest to lowest count.

    stops -- the list to sort. It is NOT changed; a sorted copy is returned.
    steps -- optional empty list. If given, one dictionary per step is added
             to it so the app can replay the sort (see _record below).

    Returns (sorted_stops, number_of_comparisons).
    """
    work = list(stops)          # copy, so the caller's list is never changed
    stats = {"comparisons": 0}  # a dict so the helper functions can update it

    _record(steps, "start", work, stats,
            caption=f"Starting list: {_count(len(work), 'stop')} in the order you entered them.")

    if len(work) > 1:
        _merge_sort(work, 0, len(work) - 1, 1, steps, stats)

    _record(steps, "done", work, stats,
            caption=f"Done. {_count(len(work), 'stop')} ranked from most to least crowded "
                    f"after {_count(stats['comparisons'], 'comparison')}.")
    return work, stats["comparisons"]


def _merge_sort(work, lo, hi, level, steps, stats):
    """Sort work[lo..hi] (both ends included) in place."""
    # Base case: a group with one stop is already sorted, so there is nothing to do.
    if lo >= hi:
        return

    # Find the middle. The first half is lo..mid, the second half is mid+1..hi.
    mid = (lo + hi) // 2

    _record(steps, "split", work, stats, lo=lo, mid=mid, hi=hi, level=level,
            caption=f"Level {level}: split this group of {_count(hi - lo + 1, 'stop')} into a "
                    f"first half of {mid - lo + 1} and a second half of {hi - mid}.")

    # Recursion: sort each half on its own...
    _merge_sort(work, lo, mid, level + 1, steps, stats)
    _merge_sort(work, mid + 1, hi, level + 1, steps, stats)

    # ...then merge the two sorted halves into one sorted group.
    _merge(work, lo, mid, hi, level, steps, stats)


def _merge(work, lo, mid, hi, level, steps, stats):
    """Merge the sorted halves work[lo..mid] and work[mid+1..hi] back into work."""
    first = work[lo:mid + 1]       # copy of the sorted first half
    second = work[mid + 1:hi + 1]  # copy of the sorted second half

    i = 0   # position of the front stop still waiting in `first`
    j = 0   # position of the front stop still waiting in `second`
    k = lo  # next position in `work` to fill

    # While both halves still have stops, compare their front stops.
    while i < len(first) and j < len(second):
        a = first[i]
        b = second[j]
        stats["comparisons"] += 1

        # The bigger crowd goes first. On a tie (>=), take the stop from the
        # FIRST half, so tied stops keep the order they were entered (stable).
        if a[1] >= b[1]:
            winner, winner_side = a, "first"
            reason = (f"both have {a[1]}, so {a[0]} (from the first half) goes next "
                      f"to keep tied stops in their original order"
                      if a[1] == b[1] else f"{a[1]} is bigger, so {a[0]} goes next")
        else:
            winner, winner_side = b, "second"
            reason = f"{b[1]} is bigger, so {b[0]} goes next"

        _record(steps, "compare", work, stats, lo=lo, mid=mid, hi=hi, level=level,
                merging=(k, first[i:], second[j:]),
                choice=(a, b, winner_side),
                caption=f"Compare {a[0]} ({a[1]}) with {b[0]} ({b[1]}): {reason}.")

        # Move the winner into the next open spot.
        work[k] = winner
        k += 1
        if winner_side == "first":
            i += 1
        else:
            j += 1

    # One half is empty now. The other half is already sorted, so its
    # remaining stops are copied over in the same order.
    leftover = first[i:] if i < len(first) else second[j:]
    if len(leftover) > 0:
        empty_half = "second" if i < len(first) else "first"
        _record(steps, "copy", work, stats, lo=lo, mid=mid, hi=hi, level=level,
                merging=(k, first[i:], second[j:]),
                caption=f"The {empty_half} half is empty, so the other half's remaining "
                        f"{_count(len(leftover), 'stop')} {'is' if len(leftover) == 1 else 'are'} "
                        f"copied over in order. No comparison needed.")
    while i < len(first):
        work[k] = first[i]
        i += 1
        k += 1
    while j < len(second):
        work[k] = second[j]
        j += 1
        k += 1

    _record(steps, "merged", work, stats, lo=lo, mid=mid, hi=hi, level=level,
            caption=f"Merged {_count(hi - lo + 1, 'stop')} into one group, now in order "
                    f"from most to least crowded.")


# ---------------------------------------------------------------------------
# Step recording (only used for the visual simulation, not needed to sort)
# ---------------------------------------------------------------------------

def _record(steps, kind, work, stats, caption, lo=None, mid=None, hi=None,
            level=0, merging=None, choice=None):
    """
    Add one step to `steps` (does nothing if steps is None).

    Each step stores:
      kind        -- "start", "split", "compare", "copy", "merged" or "done"
      order       -- the stops in the order they should be drawn right now
      roles       -- one colour role per position: "idle", "first", "second",
                     "merged" or "best"
      outline     -- positions to outline in yellow (the two being compared)
      caption     -- a plain-English sentence about the step
      choice      -- for "compare" steps: (first_stop, second_stop, winner_side)
      comparisons -- comparisons made so far
      level       -- how deep in the splitting this step is (1 = whole list)
    """
    if steps is None:
        return

    n = len(work)
    roles = ["idle"] * n
    outline = []

    if merging is None:
        # Not in the middle of a merge: draw the list as it is.
        order = list(work)
        if kind == "split":
            for p in range(lo, mid + 1):
                roles[p] = "first"
            for p in range(mid + 1, hi + 1):
                roles[p] = "second"
        elif kind == "merged":
            for p in range(lo, hi + 1):
                roles[p] = "merged"
        elif kind == "done":
            roles = ["merged"] * n
            if n > 0:
                roles[0] = "best"
    else:
        # In the middle of a merge: draw the stops already placed, then the
        # stops still waiting in each half, so the user sees them move.
        k, first_left, second_left = merging
        order = work[:k] + first_left + second_left + work[hi + 1:]
        for p in range(lo, k):
            roles[p] = "merged"
        for p in range(k, k + len(first_left)):
            roles[p] = "first"
        for p in range(k + len(first_left), k + len(first_left) + len(second_left)):
            roles[p] = "second"
        if kind == "compare":
            outline = [k, k + len(first_left)]  # the front stop of each half

    steps.append({
        "kind": kind,
        "order": order,
        "roles": roles,
        "outline": outline,
        "caption": caption,
        "choice": choice,
        "comparisons": stats["comparisons"],
        "level": level,
    })


def _count(n, word):
    """_count(1, 'stop') -> '1 stop'; _count(3, 'stop') -> '3 stops'."""
    return f"{n} {word}" if n == 1 else f"{n} {word}s"
