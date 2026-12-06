# 🚌 Shuttle Stop Crowd Ranking with Merge Sort

A Python + Gradio app that ranks campus shuttle stops from most to least crowded using **merge sort**, and shows every split, comparison and merge step by step so anyone can follow how the algorithm works.

**Live app (Render):** RENDER_LINK_HERE

---

## Chosen Problem
**Problem 2: Shuttle Stop Crowd Ranking.** Campus shuttle stops get crowded unevenly. The user enters each stop and how many people are waiting (`stop_name, crowd_count`). The app sorts the stops by crowd count, shows the full ranking, and tells the user which stop should get the extra shuttle.

## Chosen Algorithm: Merge Sort

**Why it fits this problem:**
- **Stable:** if two stops have the same crowd count, they stay in the order the user entered them. Ties are broken in a fair, predictable way (for example, by route order), and the ranking never shuffles randomly between runs.
- **Always O(n log n):** merge sort does the same amount of work whether the list is random, already sorted or reversed. Quick sort can slow down to O(n²) on lists that are already sorted (with a simple pivot choice), and crowd counts that are updated during the day are often nearly sorted already.
- **Easy to follow visually:** every step is either a *split* (cut a group in half) or a *merge* (combine two sorted groups by comparing their front stops), so a non-expert can follow it.

**Assumptions:**
- Crowd counts are whole numbers of people, so any two can be compared.
- The list is small (up to 20 stops, so every bar fits on screen). The extra O(n) memory merge sort uses while merging is not a problem at this size. The algorithm itself works for any size (it is tested on 2,000 stops).

**Preconditions and how the app checks them:**
Merge sort does **not** need the data to be in any order beforehand. Before sorting, the app checks the input and shows a clear error message, naming the line to fix, if any check fails:
- There are between 1 and 20 stops.
- Each line has a stop name and a count, separated by a colon (`Library: 62`). A comma also works.
- Each name has at most 30 characters, and no two stops share the same name (case is ignored, so `Library` and `library` count as the same stop).
- Each crowd count is a whole number from 0 to 999 (no letters, decimals, negatives, `nan` or `inf`).

**Data types:** the input is a **string** typed by the user, one stop per line. The app turns it into a **list of tuples** `(stop_name: str, crowd_count: int)`, for example `[("Library", 62), ("Union St", 45)]`. Merge sort returns a new list sorted from highest to lowest crowd count.

**What the user sees during the simulation:**
Each stop is a bar whose height is its crowd count.

| Colour | Meaning |
|---|---|
| Grey | Not part of the current step |
| Blue | The **first half** of the group being split or merged |
| Purple | The **second half** of the group being split or merged |
| Yellow outline | The two front stops **being compared** right now |
| Green | Stops already **merged** into sorted order |
| Gold ★ | At the end, the **most crowded** stop, which gets the extra shuttle |

A label (SPLIT, COMPARE, COPY REST, MERGED or DONE), the step number, the level of splitting and the number of comparisons so far are shown under the bars. A caption explains each step in plain words, for example:
> *Compare Stauffer Library (62) with West Campus (70): 70 is bigger, so West Campus goes next.*

---

## Demo

![Demo of the app stepping through merge sort](screenshots/demo.gif)

| Splitting and comparing | Merging two halves |
|---|---|
| ![A comparison step](screenshots/02_compare.png) | ![Merging](screenshots/03_merging.png) |

| Final ranking and recommendation | Guess mode |
|---|---|
| ![Done](screenshots/04_done.png) | ![Guess mode](screenshots/06_guess_answered.png) |

**Features:**
- Type your own stops, or click **🎲 Random example** for a new random list (the app never depends on one hard-coded example).
- **▶ Play / ⏸ Pause** animates the sort, with a speed slider. **⏮ Start**, **◀ Back**, **Next ▶**, **End ⏭** and a step slider let you move through it at your own pace.
- **🎯 Guess mode** turns the simulation into a game: at every comparison you predict which stop goes next, and the app keeps your score.
- The final result explains itself: which stop gets the extra shuttle, how ties were handled, and how many comparisons merge sort used compared with its n × ⌈log₂ n⌉ limit.

---

## Problem Breakdown & Computational Thinking

### Decomposition
The task is broken into seven smaller parts:
1. **Read the input:** turn the text the user typed into a list of `(stop_name, crowd_count)` tuples (`parse_stops` in `stops_input.py`).
2. **Validate the input:** check the preconditions above and stop with a clear error message if any fail (`_parse_line`).
3. **Split:** cut the list in half, again and again, until every group has one stop (`_merge_sort` in `merge_sort.py`).
4. **Merge:** combine two sorted groups into one sorted group by comparing their front stops (`_merge`).
5. **Record each step:** save a snapshot of the list after every split, comparison and merge (`_record`).
6. **Show each step:** draw the snapshot as coloured bars with a caption, and let the user move through the steps (`draw_step` and the controls in `app.py`).
7. **Explain the result:** show the final ranking and which stop should get the extra shuttle (`recommendation`).

### Pattern Recognition
- **The same split repeats at every level:** each group is cut at its middle, `mid = (lo + hi) // 2`, until groups have one stop. A group of one is already sorted, which is what stops the repetition (the base case).
- **The same merge loop repeats for every pair of groups:** compare the front stop of each half, move the one with the bigger crowd count into the result, and repeat until one half is empty; then copy over whatever is left in the other half (it is already sorted, so no more comparisons are needed).
- **The work per level is the same:** every level of merging touches all n stops once, and halving gives about log₂ n levels, so the total work is O(n log n). For 8 stops that is 3 levels and at most 8 × 3 = 24 comparisons (the sample list uses 17).

### Abstraction
**Shown to the user:**
- Each stop as a labelled bar whose height is its crowd count.
- Which two halves are being worked on (blue and purple).
- The two stops being compared (yellow outline) and which one wins, with the reason.
- Each group once it is merged into sorted order (green).
- A plain-English caption for every step, a step label, the splitting level and a running count of comparisons.

**Hidden from the user:**
- Index variables (`lo`, `mid`, `hi`, `i`, `j`, `k`) and the temporary copies made of each half.
- The recursion call stack itself; the user only sees its effect (groups splitting and merging).
- The Python code and how the input text is parsed.

### Algorithm Design (input → processing → output)
- **Input (GUI):** a text box where the user types stops, one per line (`Library: 62`), or a **Random example** button that fills it in. A **Rank stops** button starts the sort.
- **Processing:**
  1. The input is validated. If anything is wrong, an error message explains exactly which line and what to fix, and nothing is sorted.
  2. The text becomes a list of `(str, int)` tuples.
  3. Merge sort (written by hand, with no `sorted()`, `.sort()`, `min()` or `max()`) sorts the list from highest to lowest crowd count and records every step.
- **Output (GUI):**
  - The bar chart and caption for the current step, with **Start**, **Back**, **Next**, **End** and **Play/Pause** controls.
  - An optional **Guess mode**, where the user predicts which stop goes next before each comparison is revealed.
  - At the end: the full ranked table, the comparison count, and a sentence like *"Send the extra shuttle to West Campus (70 people waiting)."*

### Flowchart
```mermaid
flowchart TD
    A["User types stops or clicks Random example"] --> B["User clicks Rank stops"]
    B --> C{"Is the input valid?"}
    C -- No --> D["Show an error message explaining what to fix"]
    D --> A
    C -- Yes --> E["Convert text to a list of (stop_name, crowd_count) tuples"]
    E --> F["merge_sort(group)"]
    F --> G{"Does the group have 1 stop?"}
    G -- Yes --> H["Return it: already sorted"]
    G -- No --> I["Split into first and second halves (record step)"]
    I --> J["merge_sort the first half, then the second half"]
    J --> K["Merge: compare the front stops, the bigger crowd goes next (record each comparison)"]
    K --> L["Copy the rest of the non-empty half, then return the merged, sorted group (record step)"]
    H --> M["All steps recorded"]
    L --> M
    M --> N["Show the steps: Back / Next / Play, or Guess mode"]
    N --> O["Show the final ranking and which stop gets the extra shuttle"]
```

---

## Steps to Run (local)
You need Python 3.10 or newer.

```bash
git clone https://github.com/m-chang24/cisc121-merge-sort.git
cd cisc121-merge-sort
pip install -r requirements.txt
python app.py
```
Then open **http://localhost:7860** in your browser.

`requirements.txt` contains the one package the app needs:
```
gradio==6.33.0
```

To run the automated tests:
```bash
pip install pytest
python -m pytest -v
```

## Render Link
**RENDER_LINK_HERE**

Note: the app runs on Render's free plan, which goes to sleep after about 15 minutes without visitors. If the page takes up to a minute to load the first time, it is waking up.

How it is deployed (Render → New → Web Service, connected to this GitHub repo):
- **Build command:** `pip install -r requirements.txt`
- **Start command:** `python app.py`
- `app.py` listens on `0.0.0.0` and on the port Render provides in the `PORT` environment variable. The Python version is set in `.python-version`.

---

## Testing

### Automated tests (44 tests, all passing)
`tests/test_merge_sort.py` and `tests/test_stops_input.py` check the algorithm and the input handling. Python's built-in `sorted()` is used **only in the tests**, to check that merge sort's answers are correct.

```text
$ python -m pytest -q
............................................                             [100%]
44 passed in 0.15s
```

What the automated tests cover:
- **Correctness:** 500 random lists (0 to 40 stops) and one list of 2,000 stops all match the expected order.
- **Edge cases:** empty list, one stop, two stops, already sorted, reversed, all tied, some tied, counts of 0 and 999.
- **Stability:** tied stops always stay in the order they were entered.
- **Efficiency:** for every size from 2 to 64 stops, the number of comparisons is at most n × ⌈log₂ n⌉.
- **The simulation:** every recorded step shows the same stops (none lost or duplicated), there is one COMPARE step per comparison, and there are exactly n − 1 splits and n − 1 merges.
- **No built-in sorting:** a test reads `merge_sort.py` and fails if it ever calls `sorted()`, `.sort()`, `min()` or `max()`.
- **Input checks:** every invalid input below gives the right error message, and the message names the line to fix.

### Manual tests in the app (expected vs actual)

| # | Input | Expected | Actual | Screenshot |
|---|---|---|---|---|
| 1 | Sample list of 8 stops | Ranked from 70 down to 9; extra shuttle to West Campus; ties (Stauffer Library and ARC, both 62) kept in typed order | ✅ As expected, 17 comparisons | [04](screenshots/04_done.png) |
| 2 | Guess mode, first comparison: Stauffer Library (62) vs Union St (45) | Guessing Stauffer Library is correct and the score updates | ✅ "Correct!", score 1 / 1 | [06](screenshots/06_guess_answered.png) |
| 3 | `Union St: lots` | Error: not a number | ✅ "Line 2: 'lots' is not a number…" | [07](screenshots/07_error_not_a_number.png) |
| 4 | `Library` and `library` | Error: duplicate stop | ✅ "Line 3: 'library' is entered more than once…" | [08](screenshots/08_error_duplicate.png) |
| 5 | Empty box | Error: input is empty, with an example | ✅ As expected | [09](screenshots/09_error_empty.png) |
| 6 | `Library: -5` | Error: negative count | ✅ "the crowd count can't be negative" | [10](screenshots/10_error_negative.png) |
| 7 | `Library: 4.5` | Error: not a whole number | ✅ As expected | [11](screenshots/11_error_decimal.png) |
| 8 | `Library 62` (no colon) | Error: needs a colon | ✅ As expected | [12](screenshots/12_error_missing_colon.png) |
| 9 | 21 stops | Error: 20 or fewer | ✅ As expected | [13](screenshots/13_error_too_many.png) |
| 10 | One stop | Already sorted; 0 comparisons; that stop gets the shuttle | ✅ As expected | [14](screenshots/14_edge_one_stop.png) |
| 11 | Four stops all at 30 | Order unchanged (stable); note explains the tie | ✅ As expected, 4 comparisons | [15](screenshots/15_edge_all_tied.png) |
| 12 | All counts 0 | "Nobody is waiting… no extra shuttle is needed" | ✅ As expected | [16](screenshots/16_edge_all_zero.png) |
| 13 | Already sorted (90, 70, 50, 30, 10) | Order unchanged | ✅ As expected | [17](screenshots/17_edge_already_sorted.png) |
| 14 | Reversed (10, 30, 50, 70, 90) | Fully reversed to 90 … 10 | ✅ As expected | [18](screenshots/18_edge_reversed.png) |
| 15 | ▶ Play | Steps advance automatically; Pause stops; stops at the last step | ✅ As expected | [demo.gif](screenshots/demo.gif) |

---

## Project Structure
```
app.py              Gradio interface: input, simulation, controls, guess mode, results
merge_sort.py       Merge sort written by hand, plus step recording for the simulation
stops_input.py      Reads and validates the input; random examples; the recommendation sentence
requirements.txt    Python packages needed (Gradio)
.python-version     Python version for Render
tests/              Automated tests (pytest)
screenshots/        Demo GIF and test screenshots
```
No data files are needed: users type their own stops, or the app generates random ones (`random_stops_text` in `stops_input.py`).

---

## Author & Acknowledgment
**Author:** Michael Chang, CISC 121, Queen's University

**Sources:**
- CISC 121 lecture slides on sorting algorithms and Big-O.
- [VisuAlgo: Sorting](https://visualgo.net/en/sorting) for ideas on how to show split and merge steps.
- [Gradio documentation](https://www.gradio.app/docs) for the interface components.
- [Render documentation](https://render.com/docs) for deploying a Python web service.

**AI use (Level 4):** I used Claude (Anthropic) to help plan the project, write and comment the code, write the tests and draft this README. I reviewed every file, ran the app and the tests myself, and can explain how each part of the code works.
