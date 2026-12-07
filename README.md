# Shuttle Stop Crowd Ranking with Merge Sort

A Python and Gradio app that ranks campus shuttle stops from most to least crowded using **merge sort**, and shows every split, comparison and merge step by step so anyone can follow how the algorithm works.

**Live app (Render):** https://cisc121-merge-sort.onrender.com  
**Course:** CISC 121, Queen's University

---

## Chosen Problem
**Problem 2: Shuttle Stop Crowd Ranking.** Campus shuttle stops get crowded unevenly, and a dispatcher with one extra shuttle needs to know where it will help the most. This app takes each stop's crowd count (`stop_name, crowd_count`), ranks the stops from most to least crowded using merge sort, and recommends the stop that should get the extra shuttle.

## Chosen Algorithm: Merge Sort

Merge sort is a good fit for this problem for three reasons.

First, it is **stable**: when two stops have the same crowd count, they stay in the order the user entered them. That gives the dispatcher a fair and predictable tie-break (for example, route order) instead of a ranking that could shuffle between runs.

Second, it always runs in **O(n log n)** time, whether the list is random, already sorted or reversed. Quick sort, by comparison, can slow down to O(n²) on lists that are already sorted when it uses a simple pivot, and crowd counts that are updated during the day are often close to sorted already. Merge sort's predictable speed means the ranking never takes longer on an unlucky input.

Third, it is **easy to follow visually**. Every step is either a *split* (cut a group in half) or a *merge* (combine two sorted groups by comparing their front stops), which makes it a good algorithm to teach through a step-by-step simulation.

**Assumptions:**
- Crowd counts are whole numbers of people, so any two can be compared.
- The list is small (up to 20 stops, so every bar fits on screen). At this size, the extra O(n) memory merge sort uses while merging is not a concern. The algorithm itself works for any size and is tested on 2,000 stops.

**Preconditions and how the app checks them:** merge sort does **not** need the data to be in any particular order beforehand, so the only preconditions are about the input being valid. Before sorting, the app checks every line and, if anything is wrong, shows an error message that names the line and explains how to fix it. Nothing is sorted until the input passes all of these checks:
- There are between 1 and 20 stops.
- Each line has a stop name and a count, separated by a colon (`Library: 62`). A comma also works.
- Each name has at most 30 characters, and no two stops share a name (case is ignored, so `Library` and `library` count as the same stop).
- Each crowd count is a whole number from 0 to 999, so letters, decimals, negative numbers, `nan` and `inf` are rejected.

**Data types:** the user types a **string**, one stop per line. The app turns it into a **list of tuples** `(stop_name: str, crowd_count: int)`, for example `[("Library", 62), ("Union St", 45)]`. Merge sort returns a new list sorted from highest to lowest crowd count and leaves the original list unchanged.

**What the user sees during the simulation:** each stop is drawn as a bar whose height is its crowd count, and colour shows the bar's role in the current step:

| Colour | Meaning |
|---|---|
| Grey | Not part of the current step |
| Blue | The **first half** of the group being split or merged |
| Purple | The **second half** of the group being split or merged |
| Yellow outline | The two front stops **being compared** right now |
| Green | Stops already **merged** into sorted order |
| Gold | At the end, the **most crowded** stop, which gets the extra shuttle |

Above the bars, a tag names the type of step (Split, Compare, Copy the rest, Merged or Done), along with the step number, the level of splitting and the number of comparisons made so far. A caption then explains the step in plain words, for example:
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

The page is laid out as three guided steps: enter the stops, watch merge sort rank them, and see which stop gets the extra shuttle. The user can type their own stops or click **Random example** to generate a new list, so the app never depends on one hard-coded example.

In the simulation, **Play / Pause** runs through the sort at an adjustable speed, while **Start**, **Back**, **Next**, **End** and a step slider let the user move through it at their own pace. Between steps, each bar slides to its new position and changes colour smoothly, so it is easy to see exactly which stop moved.

**Guess mode** turns the simulation into a game. At every comparison, the user predicts which stop goes next before the answer is revealed, and the app keeps score. Finally, the result is explained in plain language: which stop gets the extra shuttle, how any ties were handled, and how many comparisons merge sort used compared with its n × ⌈log₂ n⌉ upper bound.

---

## Problem Breakdown & Computational Thinking

### Decomposition
The task breaks down into seven smaller parts, each handled by its own function:
1. **Read the input:** turn the text the user typed into a list of `(stop_name, crowd_count)` tuples (`parse_stops` in `stops_input.py`).
2. **Validate the input:** check the preconditions above and stop with a clear error message if any fail (`_parse_line`).
3. **Split:** cut the list in half, again and again, until every group has one stop (`_merge_sort` in `merge_sort.py`).
4. **Merge:** combine two sorted groups into one sorted group by comparing their front stops (`_merge`).
5. **Record each step:** save a snapshot of the list after every split, comparison and merge (`_record`).
6. **Show each step:** draw the snapshot as coloured bars with a caption, and let the user move through the steps (`draw_step` and the controls in `app.py`).
7. **Explain the result:** show the final ranking and which stop should get the extra shuttle (`recommendation` and `draw_result`).

### Pattern Recognition
Merge sort is built from two patterns that repeat over and over.

The first is the **split**. Every group is cut at its middle, `mid = (lo + hi) // 2`, and the same split is applied to each half until a group has only one stop. A group of one is already sorted, which is the base case that stops the repetition.

The second is the **merge loop**, which runs the same way for every pair of groups: compare the front stop of each half, move the one with the bigger crowd count into the result, and repeat until one half is empty. Whatever is left in the other half is already sorted, so it is copied over without any more comparisons.

Because every level of merging touches all n stops once, and halving the list gives about log₂ n levels, the total work is O(n log n). For the 8-stop sample list, that is 3 levels and at most 8 × 3 = 24 comparisons; the sample actually uses 17.

### Abstraction
The simulation shows what is needed to understand the algorithm and hides the bookkeeping that would distract from it.

**Shown to the user:**
- Each stop as a labelled bar whose height is its crowd count.
- Which two halves are being worked on (blue and purple).
- The two stops being compared (yellow outline) and which one wins, with the reason.
- Each group once it is merged into sorted order (green).
- A plain-English caption for every step, a step tag, the splitting level and a running count of comparisons.

**Hidden from the user:**
- The index variables (`lo`, `mid`, `hi`, `i`, `j`, `k`) and the temporary copies made of each half.
- The recursion call stack itself; the user sees its effect (groups splitting and merging) instead.
- The Python code and how the input text is parsed.

### Algorithm Design (Input → Processing → Output)
**Input:** the user types stops into a text box, one per line (`Library: 62`), or clicks **Random example** to fill it in, then clicks **Rank stops**.

**Processing:** the input is validated first; if anything is wrong, an error message explains exactly which line to fix and nothing is sorted. Valid text becomes a list of `(str, int)` tuples, and merge sort, written by hand without `sorted()`, `.sort()`, `min()` or `max()`, sorts it from highest to lowest crowd count while recording every step.

**Output:** the GUI shows the bar chart and caption for the current step, with Start, Back, Next, End and Play/Pause controls and an optional Guess mode. At the end, it shows the full ranking, the number of comparisons, and a sentence such as *"Send the extra shuttle to West Campus (70 people waiting)."*

### Flowchart
![Flowchart](screenshots/flowchart.png)

---

## Steps to Run (Local)
You need Python 3.10 or newer. Clone the repository, install the requirements and start the app:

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
**https://cisc121-merge-sort.onrender.com**

The app runs on Render's free plan, which goes to sleep after about 15 minutes without visitors. If the page takes up to a minute to load the first time, it is waking up.

It is deployed as a Render Web Service connected to this GitHub repository, with the build command `pip install -r requirements.txt` and the start command `python app.py`. `app.py` listens on `0.0.0.0` and on the port Render provides in the `PORT` environment variable, and the Python version is set in `.python-version`.

---

## Testing

### Automated Tests (44 tests, all passing)
`tests/test_merge_sort.py` checks the algorithm and `tests/test_stops_input.py` checks the input handling. Python's built-in `sorted()` is used **only in the tests**, as a reference to confirm that merge sort's answers are correct.

```text
$ python -m pytest -q
............................................                             [100%]
44 passed in 0.15s
```

The tests cover:
- **Correctness:** 500 random lists (0 to 40 stops) and one list of 2,000 stops all match the expected order.
- **Edge cases:** an empty list, one stop, two stops, already sorted, reversed, all tied, some tied, and counts of 0 and 999.
- **Stability:** tied stops always stay in the order they were entered.
- **Efficiency:** for every size from 2 to 64 stops, the number of comparisons is at most n × ⌈log₂ n⌉.
- **The simulation:** every recorded step shows the same stops (none lost or duplicated), there is one compare step per comparison, and there are exactly n − 1 splits and n − 1 merges.
- **No built-in sorting:** a test reads `merge_sort.py` and fails if it ever calls `sorted()`, `.sort()`, `min()` or `max()`.
- **Input checks:** every invalid input in the table below gives the right error message, and the message names the line to fix.

### Manual Tests in the App (Expected vs. Actual)
Each of these was run in the app itself, and the screenshot shows the actual result.

| # | Input | Expected | Actual | Screenshot |
|---|---|---|---|---|
| 1 | Sample list of 8 stops | Ranked from 70 down to 9; extra shuttle to West Campus; ties (Stauffer Library and ARC, both 62) kept in typed order | Pass, 17 comparisons | [04](screenshots/04_done.png) |
| 2 | Guess mode, first comparison: Stauffer Library (62) vs Union St (45) | Guessing Stauffer Library is correct and the score updates | Pass: "Correct." shown, score 1 of 1 | [06](screenshots/06_guess_answered.png) |
| 3 | `Union St: lots` | Error: not a number | Pass: "Line 2: 'lots' is not a number…" | [07](screenshots/07_error_not_a_number.png) |
| 4 | `Library` and `library` | Error: duplicate stop | Pass: "Line 3: 'library' is entered more than once…" | [08](screenshots/08_error_duplicate.png) |
| 5 | Empty box | Error: input is empty, with an example | Pass | [09](screenshots/09_error_empty.png) |
| 6 | `Library: -5` | Error: negative count | Pass: "the crowd count can't be negative" | [10](screenshots/10_error_negative.png) |
| 7 | `Library: 4.5` | Error: not a whole number | Pass | [11](screenshots/11_error_decimal.png) |
| 8 | `Library 62` (no colon) | Error: needs a colon | Pass | [12](screenshots/12_error_missing_colon.png) |
| 9 | 21 stops | Error: 20 or fewer | Pass | [13](screenshots/13_error_too_many.png) |
| 10 | One stop | Already sorted; 0 comparisons; that stop gets the shuttle | Pass | [14](screenshots/14_edge_one_stop.png) |
| 11 | Four stops all at 30 | Order unchanged (stable); the result explains the tie | Pass, 4 comparisons | [15](screenshots/15_edge_all_tied.png) |
| 12 | All counts 0 | "Nobody is waiting… no extra shuttle is needed" | Pass | [16](screenshots/16_edge_all_zero.png) |
| 13 | Already sorted (90, 70, 50, 30, 10) | Order unchanged | Pass | [17](screenshots/17_edge_already_sorted.png) |
| 14 | Reversed (10, 30, 50, 70, 90) | Fully reversed to 90 … 10 | Pass | [18](screenshots/18_edge_reversed.png) |
| 15 | Play button | Steps advance automatically; Pause stops; playback stops at the last step | Pass | [demo.gif](screenshots/demo.gif) |

---

## Project Structure
```
app.py              Gradio interface: three guided steps (input, simulation, result), controls, guess mode
merge_sort.py       Merge sort written by hand, plus step recording for the simulation
stops_input.py      Reads and validates the input; random examples; the recommendation sentence
requirements.txt    Python packages needed (Gradio)
.python-version     Python version for Render
tests/              Automated tests (pytest)
screenshots/        Demo GIF, flowchart and test screenshots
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

**AI use (Level 4):** Claude (Anthropic) was used to help plan the project, write and comment the code, write the tests, design the interface and draft this README. I reviewed every file, ran the app and the tests myself, and can explain how each part of the code works.
