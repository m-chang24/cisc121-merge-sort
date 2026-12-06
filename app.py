"""
app.py — Shuttle Stop Crowd Ranking (Merge Sort Visualizer)

A Gradio app that ranks campus shuttle stops from most to least crowded using
merge sort, and replays every split, comparison and merge as coloured bars.

Run locally:   python app.py   then open http://localhost:7860
On Render:     the same command; the app reads the PORT that Render provides.
"""

import html
import math
import os

import gradio as gr

from merge_sort import merge_sort
from stops_input import parse_stops, random_stops_text, recommendation

# Colour for each role a bar can have (see the legend in the app).
COLOURS = {
    "idle": "#a8b1bd",    # grey: not part of this step
    "first": "#3b82f6",   # blue: first half
    "second": "#8b5cf6",  # purple: second half
    "merged": "#22a06b",  # green: merged and in sorted order
    "best": "#eab308",    # gold: most crowded stop (final step)
}

STEP_LABELS = {
    "start": "START", "split": "SPLIT", "compare": "COMPARE",
    "copy": "COPY REST", "merged": "MERGED", "done": "DONE",
}

SAMPLE_INPUT = """Stauffer Library: 62
Union St: 45
ARC: 62
KGH: 18
West Campus: 70
Goodes Hall: 33
Leggett Hall: 9
Princess St: 51"""


# ---------------------------------------------------------------------------
# Drawing one step as HTML
# ---------------------------------------------------------------------------

def draw_step(steps, idx, guess_on, guesses):
    """Return the HTML for step number idx (0-based): legend, bars and caption."""
    if len(steps) == 0:
        return "<div class='ms-empty'>Enter some stops and click <b>Rank stops</b> to start.</div>"

    step = steps[idx]
    order = step["order"]
    biggest = max([count for _, count in order] + [1])  # avoid dividing by zero

    bars = []
    for position, (name, count) in enumerate(order):
        role = step["roles"][position]
        if role == "best" and count == 0:
            role = "merged"  # nobody waiting anywhere: no gold winner
        height = max(4, round(190 * count / biggest))
        compared = position in step["outline"]
        bars.append(
            f"<div class='ms-col'>"
            f"<div class='ms-count'>{'★ ' if role == 'best' else ''}{count}</div>"
            f"<div class='ms-bar{' ms-outline' if compared else ''}' "
            f"style='height:{height}px;background:{COLOURS[role]}'></div>"
            f"<div class='ms-name' title='{html.escape(name)}'>{html.escape(name)}</div>"
            f"</div>"
        )

    # Caption: in guess mode, hide the answer until the user has guessed.
    caption = html.escape(step["caption"])
    if step["kind"] == "compare" and guess_on:
        a, b, _ = step["choice"]
        if idx not in guesses:
            caption = (f"🤔 Which stop goes next: <b>{html.escape(a[0])} ({a[1]})</b> or "
                       f"<b>{html.escape(b[0])} ({b[1]})</b>? Click your guess below. "
                       f"(Rule: the bigger crowd goes first; on a tie, the stop from the first half.)")
        elif guesses[idx]:
            caption = "✅ Correct! " + caption
        else:
            caption = "❌ Not quite. " + caption

    level = f" · Level {step['level']}" if step["level"] > 0 else ""
    return (
        f"<div class='ms-viz'>"
        f"<div class='ms-legend'>"
        f"<span><i style='background:{COLOURS['idle']}'></i>Not in this step</span>"
        f"<span><i style='background:{COLOURS['first']}'></i>First half</span>"
        f"<span><i style='background:{COLOURS['second']}'></i>Second half</span>"
        f"<span><i class='ms-outline-key'></i>Being compared</span>"
        f"<span><i style='background:{COLOURS['merged']}'></i>Merged (sorted)</span>"
        f"<span><i style='background:{COLOURS['best']}'></i>Most crowded</span>"
        f"</div>"
        f"<div class='ms-bars'>{''.join(bars)}</div>"
        f"<div class='ms-meta'><span class='ms-badge ms-{step['kind']}'>{STEP_LABELS[step['kind']]}</span>"
        f"Step {idx + 1} of {len(steps)}{level} · Comparisons so far: {step['comparisons']}</div>"
        f"<div class='ms-caption'>{caption}</div>"
        f"</div>"
    )


def score_text(steps, guesses):
    """The guess-mode score line, e.g. 'Guess score: 3 / 4 correct'."""
    total = 0
    for step in steps:
        if step["kind"] == "compare":
            total += 1
    correct = 0
    for was_right in guesses.values():
        if was_right:
            correct += 1
    return (f"🎯 **Guess score: {correct} / {len(guesses)} correct** "
            f"({total - len(guesses)} comparison(s) left to guess)")


def view(steps, idx, guess_on, guesses):
    """Everything that changes when the current step changes."""
    step = steps[idx] if len(steps) > 0 else None
    can_guess = (guess_on and step is not None and step["kind"] == "compare"
                 and idx not in guesses)
    a_label, b_label = "", ""
    if step is not None and step["kind"] == "compare":
        a, b, _ = step["choice"]
        a_label, b_label = f"{a[0]} ({a[1]})", f"{b[0]} ({b[1]})"
    return {
        idx_state: idx,
        viz: draw_step(steps, idx, guess_on, guesses),
        step_slider: gr.update(minimum=1, maximum=max(2, len(steps)), value=idx + 1,
                               interactive=len(steps) > 0),
        guess_row: gr.update(visible=can_guess),
        guess_a: gr.update(value=a_label),
        guess_b: gr.update(value=b_label),
        score_md: gr.update(value=score_text(steps, guesses), visible=guess_on and len(steps) > 0),
    }


def stop_playing():
    """Turn the Play timer off and reset the Play button."""
    return {timer: gr.update(active=False), playing_state: False,
            play_btn: gr.update(value="▶ Play")}


# ---------------------------------------------------------------------------
# Event handlers
# ---------------------------------------------------------------------------

def rank_stops(text, guess_on):
    """Validate the input, run merge sort, and show step 1 plus the final ranking."""
    try:
        stops = parse_stops(text)
    except ValueError as error:
        out = view([], 0, guess_on, {})
        out.update(stop_playing())
        out.update({
            steps_state: [], guesses_state: {},
            error_box: gr.update(value=f"⚠️ {html.escape(str(error))}".replace("\n", "<br>"),
                                 visible=True),
            result_md: "", result_table: gr.update(value=[]),
        })
        return out

    steps = []
    ranked, comparisons = merge_sort(stops, steps)

    n = len(stops)
    limit = n * math.ceil(math.log2(n)) if n > 1 else 0
    summary = (f"### Result\n{recommendation(ranked)}\n\n"
               f"*{n} stop(s) ranked with **{comparisons} comparison(s)**. "
               f"Merge sort never needs more than n × ⌈log₂ n⌉ = {limit} for {n} stops.*")
    table = [[rank, name, count] for rank, (name, count) in enumerate(ranked, start=1)]

    out = view(steps, 0, guess_on, {})
    out.update(stop_playing())
    out.update({
        steps_state: steps, guesses_state: {},
        error_box: gr.update(value="", visible=False),
        result_md: summary, result_table: gr.update(value=table),
    })
    return out


def go_to(steps, target, guess_on, guesses):
    """Jump to step `target` (clamped to the first/last step)."""
    if len(steps) == 0:
        return view(steps, 0, guess_on, guesses)
    target = min(max(target, 0), len(steps) - 1)
    return view(steps, target, guess_on, guesses)


def toggle_play(steps, idx, playing, speed):
    """Start or pause the automatic replay."""
    if len(steps) == 0:
        return stop_playing()
    if playing:
        return stop_playing()
    out = {timer: gr.update(value=speed, active=True), playing_state: True,
           play_btn: gr.update(value="⏸ Pause")}
    if idx >= len(steps) - 1:      # at the end: replay from the start
        out[idx_state] = 0
    return out


def tick(steps, idx, guess_on, guesses):
    """Called by the timer while playing: move one step forward."""
    if len(steps) == 0 or idx >= len(steps) - 1:
        return stop_playing()
    # In guess mode, wait on a comparison until the user has guessed.
    if guess_on and steps[idx]["kind"] == "compare" and idx not in guesses:
        return {}
    out = view(steps, idx + 1, guess_on, guesses)
    if idx + 1 >= len(steps) - 1:
        out.update(stop_playing())
    return out


def make_guess(side, steps, idx, guess_on, guesses):
    """Record the user's guess ('first' or 'second') for the current comparison."""
    if len(steps) == 0 or steps[idx]["kind"] != "compare" or idx in guesses:
        return view(steps, idx, guess_on, guesses)
    winner_side = steps[idx]["choice"][2]
    guesses = dict(guesses)              # new dict so Gradio sees the change
    guesses[idx] = (side == winner_side)
    out = view(steps, idx, guess_on, guesses)
    out[guesses_state] = guesses
    return out


# ---------------------------------------------------------------------------
# The interface
# ---------------------------------------------------------------------------

CSS = """
.ms-viz {padding: 6px 4px;}
.ms-legend {display:flex; flex-wrap:wrap; gap:6px 16px; font-size:13px; margin-bottom:10px;}
.ms-legend span {display:flex; align-items:center; gap:6px;}
.ms-legend i {display:inline-block; width:14px; height:14px; border-radius:3px;}
.ms-legend i.ms-outline-key {box-shadow: inset 0 0 0 3px #facc15; background:transparent;}
.ms-bars {display:flex; align-items:flex-end; gap:6px; height:250px; padding:4px 2px 0;
          border-bottom:2px solid var(--border-color-primary);}
.ms-col {flex:1 1 0; min-width:0; max-width:72px; display:flex; flex-direction:column;
         justify-content:flex-end; align-items:stretch; height:100%;}
.ms-count {text-align:center; font-size:13px; font-weight:600; margin-bottom:3px;}
.ms-bar {border-radius:5px 5px 0 0; transition: height .25s ease, background .25s ease;}
.ms-outline {box-shadow: 0 0 0 4px #facc15; position:relative; z-index:1;}
.ms-name {font-size:11.5px; text-align:center; margin-top:6px; line-height:1.2; height:2.4em;
          overflow:hidden; word-break:break-word;}
.ms-meta {margin-top:14px; font-size:13px; opacity:.85; display:flex; align-items:center; gap:10px;}
.ms-badge {font-weight:700; font-size:11px; letter-spacing:.06em; padding:3px 8px; border-radius:999px;
           color:#fff; background:#64748b;}
.ms-badge.ms-split {background:#3b82f6;} .ms-badge.ms-compare {background:#ca8a04;}
.ms-badge.ms-copy {background:#8b5cf6;} .ms-badge.ms-merged {background:#22a06b;}
.ms-badge.ms-done {background:#b45309;}
.ms-caption {margin-top:8px; font-size:16px; line-height:1.45; min-height:3em;}
.ms-empty {padding:60px 20px; text-align:center; opacity:.7; font-size:16px;}
#ms-error {color:#b91c1c; background:#fef2f2; border:1px solid #fecaca; border-radius:8px;
           padding:10px 12px; font-size:14px;}
"""

with gr.Blocks(title="Shuttle Stop Crowd Ranking — Merge Sort") as demo:
    gr.Markdown(
        "# 🚌 Shuttle Stop Crowd Ranking with Merge Sort\n"
        "Which campus shuttle stop needs an extra bus? Enter each stop and how many people are "
        "waiting. The app ranks the stops from **most to least crowded** using **merge sort**, "
        "and lets you watch every step: the list is **split** in half until each group has one "
        "stop, then the groups are **merged** back together by comparing their front stops."
    )

    # Values kept between clicks
    steps_state = gr.State([])      # every recorded step of the last sort
    idx_state = gr.State(0)         # which step is on screen (0-based)
    guesses_state = gr.State({})    # step number -> True/False for guess mode
    playing_state = gr.State(False)

    with gr.Row():
        # ---------------- Left: input ----------------
        with gr.Column(scale=1, min_width=280):
            stops_box = gr.Textbox(
                label="Shuttle stops (one per line: name: people waiting)",
                value=SAMPLE_INPUT, lines=12, max_lines=22,
                placeholder="Library: 62\nUnion St: 45",
                info="Up to 20 stops. Counts are whole numbers from 0 to 999.",
            )
            error_box = gr.HTML(visible=False, elem_id="ms-error")
            rank_btn = gr.Button("Rank stops", variant="primary")
            with gr.Row():
                random_btn = gr.Button("🎲 Random example")
                clear_btn = gr.Button("Clear")
            guess_mode = gr.Checkbox(
                label="🎯 Guess mode: predict which stop goes next at each comparison",
                value=False)

        # ---------------- Right: simulation ----------------
        with gr.Column(scale=2, min_width=420):
            viz = gr.HTML()
            with gr.Row(visible=False) as guess_row:
                guess_a = gr.Button("", variant="secondary")
                guess_b = gr.Button("", variant="secondary")
            score_md = gr.Markdown(visible=False)
            with gr.Row():
                first_btn = gr.Button("⏮ Start", size="sm", min_width=70)
                back_btn = gr.Button("◀ Back", size="sm", min_width=70)
                play_btn = gr.Button("▶ Play", size="sm", variant="primary", min_width=70)
                next_btn = gr.Button("Next ▶", size="sm", min_width=70)
                last_btn = gr.Button("End ⏭", size="sm", min_width=70)
            with gr.Row():
                step_slider = gr.Slider(1, 2, value=1, step=1, label="Jump to step")
                speed = gr.Slider(0.3, 2.0, value=0.9, step=0.1,
                                  label="Seconds per step (Play)")

    with gr.Row():
        with gr.Column(scale=1):
            result_md = gr.Markdown()
        with gr.Column(scale=1):
            result_table = gr.Dataframe(headers=["Rank", "Stop", "People waiting"],
                                        datatype=["number", "str", "number"],
                                        interactive=False, label="Full ranking")

    with gr.Accordion("How to use this app, and how merge sort works", open=False):
        gr.Markdown(
            "**How to use**\n"
            "1. Type your stops (or click **Random example**) and click **Rank stops**.\n"
            "2. Press **▶ Play** to watch the sort, or step through it with **◀ Back** / **Next ▶**.\n"
            "3. Turn on **Guess mode** to predict each comparison before it is revealed.\n\n"
            "**How merge sort works**\n"
            "- **Split:** cut the list in half, again and again, until every group has one stop. "
            "A group of one is already sorted.\n"
            "- **Merge:** combine two sorted groups by comparing their front stops. The bigger crowd "
            "goes next. When one group runs out, the rest of the other group is copied over in order.\n"
            "- **Ties:** when two stops have the same count, the one from the first half goes first, "
            "so tied stops stay in the order you typed them (merge sort is *stable*).\n"
            "- **Speed:** every level of merging looks at each stop once, and there are about log₂ n "
            "levels, so merge sort takes O(n log n) time on any input."
        )

    timer = gr.Timer(0.9, active=False)

    # ---------------- Wiring ----------------
    VIEW = [idx_state, viz, step_slider, guess_row, guess_a, guess_b, score_md]
    PLAY = [timer, playing_state, play_btn]
    RANK_OUTPUTS = VIEW + PLAY + [steps_state, guesses_state, error_box, result_md, result_table]

    rank_btn.click(rank_stops, [stops_box, guess_mode], RANK_OUTPUTS)
    stops_box.submit(rank_stops, [stops_box, guess_mode], RANK_OUTPUTS)
    random_btn.click(lambda: random_stops_text(), None, stops_box).then(
        rank_stops, [stops_box, guess_mode], RANK_OUTPUTS)
    clear_btn.click(lambda: "", None, stops_box).then(
        lambda g: {**view([], 0, g, {}), **stop_playing(), steps_state: [], guesses_state: {},
                   error_box: gr.update(visible=False), result_md: "",
                   result_table: gr.update(value=[])},
        [guess_mode], RANK_OUTPUTS)

    nav_inputs = [steps_state, idx_state, guess_mode, guesses_state]
    first_btn.click(lambda s, i, g, gs: go_to(s, 0, g, gs), nav_inputs, VIEW)
    back_btn.click(lambda s, i, g, gs: go_to(s, i - 1, g, gs), nav_inputs, VIEW)
    next_btn.click(lambda s, i, g, gs: go_to(s, i + 1, g, gs), nav_inputs, VIEW)
    last_btn.click(lambda s, i, g, gs: go_to(s, len(s) - 1, g, gs), nav_inputs, VIEW)
    step_slider.release(lambda s, v, g, gs: go_to(s, int(v) - 1, g, gs),
                        [steps_state, step_slider, guess_mode, guesses_state], VIEW)
    guess_mode.change(lambda s, i, g, gs: view(s, i, g, gs), nav_inputs, VIEW)

    guess_a.click(lambda s, i, g, gs: make_guess("first", s, i, g, gs), nav_inputs,
                  VIEW + [guesses_state])
    guess_b.click(lambda s, i, g, gs: make_guess("second", s, i, g, gs), nav_inputs,
                  VIEW + [guesses_state])

    play_btn.click(toggle_play, [steps_state, idx_state, playing_state, speed],
                   PLAY + [idx_state])
    speed.change(lambda v: gr.update(value=v), speed, timer)
    timer.tick(tick, nav_inputs, VIEW + PLAY)

    # Show the sample input already sorted when the page first opens.
    demo.load(rank_stops, [stops_box, guess_mode], RANK_OUTPUTS)


if __name__ == "__main__":
    # Render tells the app which port to use through the PORT environment variable.
    # Locally there is no PORT, so it falls back to Gradio's usual 7860.
    port = int(os.environ.get("PORT", 7860))
    demo.launch(server_name="0.0.0.0", server_port=port, css=CSS,
                theme=gr.themes.Soft())
