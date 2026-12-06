"""
app.py — Shuttle Stop Crowd Ranking (Merge Sort Visualizer)

A Gradio app that ranks campus shuttle stops from most to least crowded using
merge sort, and replays every split, comparison and merge as coloured bars.

The page is one column with three numbered steps:
  1. Enter the stops
  2. Watch merge sort rank them
  3. Send the extra shuttle (the result)

Run locally:   python app.py   then open http://localhost:7860
On Render:     the same command; the app reads the PORT that Render provides.
"""

import html
import math
import os

import gradio as gr

from merge_sort import merge_sort
from stops_input import parse_stops, random_stops_text, recommendation

# Colour for each role a bar can have (the legend on the page explains them).
COLOURS = {
    "idle": "#C9CFD8",    # grey: not part of this step
    "first": "#2F6FED",   # blue: first half
    "second": "#8B5CF6",  # purple: second half
    "merged": "#12A150",  # green: merged and in sorted order
    "best": "#E0A100",    # gold: most crowded stop (final step)
}

# Short name shown in the tag above each step's caption.
STEP_LABELS = {
    "start": "Start", "split": "Split", "compare": "Compare",
    "copy": "Copy the rest", "merged": "Merged", "done": "Done",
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
# Drawing (turn a recorded step into HTML)
# ---------------------------------------------------------------------------

def draw_step(steps, idx, guess_on, guesses):
    """Return the HTML for step number idx (0-based): caption, bars and legend."""
    if len(steps) == 0:
        return ("<div class='viz-empty'>The simulation will appear here once you rank "
                "your stops in step 1.</div>")

    step = steps[idx]
    order = step["order"]

    # The tallest bar is 100% high; find the biggest count by hand.
    biggest = 1
    for _, count in order:
        if count > biggest:
            biggest = count

    bars = []
    for position, (name, count) in enumerate(order):
        role = step["roles"][position]
        if role == "best" and count == 0:
            role = "merged"  # nobody waiting anywhere: no gold winner
        height = max(3, round(200 * count / biggest))   # tallest bar is 200px
        compared = " is-compared" if position in step["outline"] else ""
        # data-name / data-h / data-bg let the page script animate each bar
        # from where it was on the last step to where it is now.
        bars.append(
            f"<div class='bar-col' data-name='{html.escape(name)}' title='{html.escape(name)}: {count}'>"
            f"<div class='bar-area'><span class='bar-count'>{count}</span>"
            f"<div class='bar{compared}' data-h='{height}' data-bg='{COLOURS[role]}' "
            f"style='height:{height}px;background:{COLOURS[role]}'></div></div>"
            f"<span class='bar-name'>{html.escape(name)}</span>"
            f"</div>"
        )

    # Caption: in guess mode, hide the answer until the user has guessed.
    caption = html.escape(step["caption"])
    verdict = ""
    if step["kind"] == "compare" and guess_on:
        a, b, _ = step["choice"]
        if idx not in guesses:
            caption = (f"Which stop goes next: {html.escape(a[0])} ({a[1]}) or "
                       f"{html.escape(b[0])} ({b[1]})? Pick one below.")
        elif guesses[idx]:
            verdict = "<span class='verdict right'>Correct.</span> "
        else:
            verdict = "<span class='verdict wrong'>Not this time.</span> "

    level = f"Level {step['level']} · " if step["level"] > 0 else ""
    legend = "".join(
        f"<span><i style='background:{COLOURS[key]}'></i>{label}</span>"
        for key, label in [("idle", "Not in this step"), ("first", "First half"),
                           ("second", "Second half"), ("merged", "Merged in order"),
                           ("best", "Most crowded")]
    ) + "<span><i class='ring'></i>Being compared</span>"

    return (
        f"<div class='viz'>"
        f"<div class='viz-head'>"
        f"<span class='tag tag-{step['kind']}'>{STEP_LABELS[step['kind']]}</span>"
        f"<span class='viz-meta'>Step {idx + 1} of {len(steps)} · {level}"
        f"{step['comparisons']} comparison{'s' if step['comparisons'] != 1 else ''} so far</span>"
        f"</div>"
        f"<p class='viz-caption'>{verdict}{caption}</p>"
        f"<div class='bars'>{''.join(bars)}</div>"
        f"<div class='legend'>{legend}</div>"
        f"</div>"
    )


def draw_result(ranked, comparisons):
    """Return the HTML for step 3: the recommendation and the full ranking."""
    if len(ranked) == 0:
        return "<div class='viz-empty'>Your ranking will appear here.</div>"

    n = len(ranked)
    limit = n * math.ceil(math.log2(n)) if n > 1 else 0
    top_count = ranked[0][1]

    rows = []
    for rank, (name, count) in enumerate(ranked, start=1):
        width = 0 if top_count == 0 else round(100 * count / top_count)
        rows.append(
            f"<li><span class='rank'>{rank}</span>"
            f"<span class='rank-name'>{html.escape(name)}</span>"
            f"<span class='rank-bar'><span style='width:{width}%'></span></span>"
            f"<span class='rank-count'>{count}</span></li>"
        )

    # recommendation() writes **bold** in Markdown; turn it into HTML here.
    message = html.escape(recommendation(ranked))
    parts = message.split("**")
    message = "".join(f"<strong>{p}</strong>" if i % 2 == 1 else p for i, p in enumerate(parts))

    return (
        f"<div class='result'>"
        f"<p class='result-lead'>{message}</p>"
        f"<p class='result-stats'>Merge sort ranked {n} stop{'s' if n != 1 else ''} with "
        f"{comparisons} comparison{'s' if comparisons != 1 else ''}. For {n} stop{'s' if n != 1 else ''} it never "
        f"needs more than n × ⌈log₂ n⌉ = {limit}.</p>"
        f"<ol class='ranking'>{''.join(rows)}</ol>"
        f"</div>"
    )


def score_text(steps, guesses):
    """The guess-mode score line, e.g. 'Score: 3 of 4 correct · 13 comparisons left'."""
    total = 0
    for step in steps:
        if step["kind"] == "compare":
            total += 1
    correct = 0
    for was_right in guesses.values():
        if was_right:
            correct += 1
    return (f"<p class='score'>Score: <strong>{correct} of {len(guesses)}</strong> correct · "
            f"{total - len(guesses)} comparison{'s' if total - len(guesses) != 1 else ''} left to guess</p>")


def view(steps, idx, guess_on, guesses):
    """Everything on the page that changes when the current step changes."""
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
        score_box: gr.update(value=score_text(steps, guesses), visible=guess_on and len(steps) > 0),
    }


def stop_playing():
    """Turn the Play timer off and reset the Play button."""
    return {timer: gr.update(active=False), playing_state: False,
            play_btn: gr.update(value="Play")}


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
            error_box: gr.update(value=f"<p>{html.escape(str(error))}</p>".replace("\n", "<br>"),
                                 visible=True),
            result_box: draw_result([], 0),
        })
        return out

    steps = []
    ranked, comparisons = merge_sort(stops, steps)

    out = view(steps, 0, guess_on, {})
    out.update(stop_playing())
    out.update({
        steps_state: steps, guesses_state: {},
        error_box: gr.update(value="", visible=False),
        result_box: draw_result(ranked, comparisons),
    })
    return out


def clear_all(guess_on):
    """Empty the input and reset the simulation and result."""
    out = view([], 0, guess_on, {})
    out.update(stop_playing())
    out.update({steps_state: [], guesses_state: {}, error_box: gr.update(visible=False),
                result_box: draw_result([], 0)})
    return out


def go_to(steps, target, guess_on, guesses):
    """Jump to step `target` (kept between the first and last step)."""
    if len(steps) == 0:
        return view(steps, 0, guess_on, guesses)
    target = min(max(target, 0), len(steps) - 1)
    return view(steps, target, guess_on, guesses)


def toggle_play(steps, idx, playing, speed):
    """Start or pause the automatic replay."""
    if len(steps) == 0 or playing:
        return stop_playing()
    out = {timer: gr.update(value=speed, active=True), playing_state: True,
           play_btn: gr.update(value="Pause")}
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
    guesses = dict(guesses)              # a new dict so Gradio sees the change
    guesses[idx] = (side == winner_side)
    out = view(steps, idx, guess_on, guesses)
    out[guesses_state] = guesses
    return out


def step_heading(number, title, text):
    """HTML for a numbered step heading on the route line."""
    return (f"<div class='step-head'><span class='stop-marker'>{number}</span>"
            f"<h2>{title}</h2><p>{text}</p></div>")


# ---------------------------------------------------------------------------
# Styling
# ---------------------------------------------------------------------------

INK, MUTED, LINE = "#1C2430", "#5B6573", "#E3E6EB"

CSS = f"""
:root {{ --ink:{INK}; --muted:{MUTED}; --line:{LINE}; }}
.gradio-container {{ width: 100% !important; max-width: 920px !important; margin: 0 auto !important;
  background: #F7F8FA; font-variant-numeric: tabular-nums; }}
/* Keep the page a fixed width, so it never shrinks or grows with the caption text */
.gradio-container > .main, .gradio-container > .main > .wrap, .gradio-container main.contain,
.stop, .stop > .block {{ width: 100% !important; }}
body {{ background: #F7F8FA; }}
footer {{ display: none !important; }}

/* Page heading */
.page-head h1 {{ font-size: 2.1rem; line-height: 1.15; font-weight: 700; color: var(--ink);
  margin: 28px 0 10px; letter-spacing: -0.01em; max-width: 22ch; }}
.page-head p {{ font-size: 1.05rem; line-height: 1.55; color: var(--muted); margin: 0 0 18px;
  max-width: 62ch; }}

/* The route line: each step sits on a vertical line with a numbered stop marker */
.stop {{ position: relative; box-sizing: border-box; padding: 0 0 36px 58px !important; gap: 14px !important; }}
.stop::before {{ content: ""; position: absolute; left: 17px; top: 40px; bottom: 0;
  width: 4px; background: var(--ink); border-radius: 2px; }}
.stop.last::before {{ display: none; }}
.step-head {{ position: relative; }}
.stop-marker {{ position: absolute; left: -58px; top: -2px; width: 38px; height: 38px;
  border-radius: 50%; background: #fff; border: 4px solid var(--ink); color: var(--ink);
  font-weight: 700; font-size: 1rem; display: flex; align-items: center; justify-content: center; }}
.step-head h2 {{ font-size: 1.35rem; font-weight: 700; color: var(--ink); margin: 4px 0 4px; }}
.step-head p {{ color: var(--muted); margin: 0; font-size: 0.98rem; line-height: 1.5; max-width: 64ch; }}

/* Error message under the input */
#error-box p {{ margin: 0; padding: 10px 14px; border-left: 4px solid #C62828; background: #FDECEC;
  color: #8E1B1B; border-radius: 0 6px 6px 0; font-size: 0.95rem; line-height: 1.45; }}

/* Simulation */
.viz {{ background: #fff; border: 1px solid var(--line); border-radius: 10px; padding: 20px 20px 14px; }}
.viz-empty {{ background: #fff; border: 1px dashed #C9CFD8; border-radius: 10px; padding: 34px 20px;
  color: var(--muted); text-align: center; }}
.viz-head {{ display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }}
.tag {{ font-size: 0.82rem; font-weight: 700; padding: 3px 10px; border-radius: 999px; color: #fff;
  background: #5B6573; }}
.tag-split {{ background: #2F6FED; }} .tag-compare {{ background: #A87900; }}
.tag-copy {{ background: #8B5CF6; }} .tag-merged {{ background: #12A150; }} .tag-done {{ background: var(--ink); }}
.viz-meta {{ color: var(--muted); font-size: 0.9rem; }}
/* Fixed space for three lines, so the bars and buttons never move between steps */
.viz-caption {{ font-size: 1.12rem; line-height: 1.5; color: var(--ink); margin: 10px 0 18px;
  min-height: 4.5em; max-width: 70ch; }}
.verdict {{ font-weight: 700; }} .verdict.right {{ color: #12A150; }} .verdict.wrong {{ color: #C62828; }}
.bars {{ display: flex; gap: 0; overflow-x: auto; padding: 6px 2px 4px; margin-bottom: 14px; }}
.bar-col {{ flex: 1 1 0; min-width: 34px; max-width: 64px; display: flex; flex-direction: column; }}
.bar-area {{ height: 222px; display: flex; flex-direction: column; justify-content: flex-end;
  border-bottom: 2px solid var(--ink); }}
.bar-count {{ text-align: center; font-size: 0.85rem; font-weight: 700; color: var(--ink);
  margin-bottom: 9px; }}
.bar {{ border-radius: 4px 4px 0 0; margin: 0 4px; }}
.bar.is-compared {{ box-shadow: 0 0 0 2px #fff, 0 0 0 5px #F5C518; }}
.bar-name {{ margin-top: 7px; padding: 0 3px; font-size: 0.74rem; line-height: 1.2; height: 2.4em; text-align: center;
  color: var(--muted); overflow: hidden; word-break: break-word; }}
.legend {{ display: flex; flex-wrap: wrap; gap: 6px 16px; font-size: 0.82rem; color: var(--muted); }}
.legend span {{ display: inline-flex; align-items: center; gap: 6px; }}
.legend i {{ width: 12px; height: 12px; border-radius: 3px; display: inline-block; }}
.legend i.ring {{ background: #fff; box-shadow: inset 0 0 0 3px #F5C518; }}
.score {{ margin: 0; color: var(--ink); font-size: 0.95rem; }}
.guess-prompt p {{ margin: 0; font-weight: 700; color: var(--ink); }}

/* Result */
.result {{ background: #fff; border: 1px solid var(--line); border-radius: 10px; padding: 22px; }}
.result-lead {{ font-size: 1.3rem; line-height: 1.45; color: var(--ink); margin: 0 0 6px; max-width: 60ch; }}
.result-lead strong {{ font-weight: 700; }}
.result-stats {{ color: var(--muted); margin: 0 0 18px; font-size: 0.95rem; }}
.ranking {{ list-style: none; padding: 0; margin: 0; }}
.ranking li {{ display: grid; grid-template-columns: 2.2em minmax(8em, 15em) 1fr 3em; align-items: center;
  gap: 12px; padding: 7px 0; border-top: 1px solid var(--line); }}
.ranking li:first-child .rank-name {{ font-weight: 700; }}
.rank {{ color: var(--muted); font-weight: 700; }}
.rank-name {{ color: var(--ink); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
.rank-bar {{ height: 8px; background: #EEF0F3; border-radius: 4px; overflow: hidden; }}
.rank-bar span {{ display: block; height: 100%; background: var(--ink); border-radius: 4px; }}
.ranking li:first-child .rank-bar span {{ background: #E0A100; }}
.rank-count {{ text-align: right; font-weight: 700; color: var(--ink); }}

/* Gradio controls: plain, quiet, bordered */
.gradio-container .form {{ background: transparent !important; border: 0 !important; gap: 14px !important; }}
.gradio-container button.secondary {{ border: 1px solid #C9CFD8 !important; }}
.gradio-container button.secondary:focus-visible, .gradio-container button.primary:focus-visible {{
  outline: 3px solid #2F6FED; outline-offset: 2px; }}
.gradio-container textarea {{ border: 1px solid #C9CFD8 !important; font-size: 0.98rem !important;
  line-height: 1.55 !important; }}
.controls {{ gap: 8px !important; }}
.guess-row button {{ font-weight: 700; }}

/* Small screens: tighter route line */
@media (max-width: 640px) {{
  .stop {{ padding-left: 44px !important; }}
  .stop::before {{ left: 13px; }}
  .stop-marker {{ left: -44px; width: 30px; height: 30px; font-size: 0.9rem; }}
  .page-head h1 {{ font-size: 1.7rem; }}
  .ranking li {{ grid-template-columns: 1.8em 1fr 3em; }}
  .rank-bar {{ display: none; }}
}}
@media (prefers-reduced-motion: reduce) {{ * {{ transition: none !important; }} }}
"""

# Load the typeface and always show the light theme (the design is built for it).
HEAD = """
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Atkinson+Hyperlegible:wght@400;700&display=swap" rel="stylesheet">
<script>
  // Always show the light theme (the design is built for it).
  const url = new URL(window.location);
  if (url.searchParams.get('__theme') !== 'light') {
    url.searchParams.set('__theme', 'light');
    window.location.replace(url.href);
  }

  // Animate the bars between steps: each stop slides from its old position to its
  // new one, and its height and colour change smoothly instead of jumping.
  (function () {
    const DURATION = 380;                     // milliseconds
    const last = new Map();                   // stop name -> {left, h, bg} on the last step
    const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    function remember(bars) {
      last.clear();
      bars.querySelectorAll('.bar-col').forEach(col => {
        const bar = col.querySelector('.bar');
        last.set(col.dataset.name, {left: col.offsetLeft, h: bar.dataset.h, bg: bar.dataset.bg});
      });
    }

    function animate(bars) {
      const cols = [...bars.querySelectorAll('.bar-col')];
      if (!reduceMotion) {
        // 1. Put every bar back where it was on the last step, with no transition.
        cols.forEach(col => {
          const before = last.get(col.dataset.name);
          if (!before) return;
          const bar = col.querySelector('.bar');
          col.style.transition = 'none';
          col.style.transform = 'translateX(' + (before.left - col.offsetLeft) + 'px)';
          bar.style.transition = 'none';
          bar.style.height = before.h + 'px';
          bar.style.background = before.bg;
        });
        bars.getBoundingClientRect();         // make the browser apply step 1 first
        // 2. Let every bar move to its new place.
        cols.forEach(col => {
          const bar = col.querySelector('.bar');
          col.style.transition = 'transform ' + DURATION + 'ms cubic-bezier(.2,.7,.2,1)';
          col.style.transform = '';
          bar.style.transition = 'height ' + DURATION + 'ms ease, background-color ' + DURATION + 'ms ease';
          bar.style.height = bar.dataset.h + 'px';
          bar.style.background = bar.dataset.bg;
        });
      }
      remember(bars);
    }

    // Gradio may replace the bars or update them in place, so watch for any change,
    // then check once per frame whether the picture is different from the last one.
    let lastSignature = '';
    let queued = false;
    function check() {
      queued = false;
      const bars = document.querySelector('.bars');
      if (!bars) return;
      const signature = [...bars.querySelectorAll('.bar-col')].map(col => {
        const bar = col.querySelector('.bar');
        return col.dataset.name + ':' + bar.dataset.h + ':' + bar.dataset.bg;
      }).join('|');
      if (signature === lastSignature) return;
      lastSignature = signature;
      animate(bars);
    }
    function watch() {
      new MutationObserver(() => {
        if (!queued) { queued = true; requestAnimationFrame(check); }
      }).observe(document.body, {childList: true, subtree: true, characterData: true,
                                 attributes: true, attributeFilter: ['data-name', 'data-h', 'data-bg', 'class']});
      window.__barAnimation = true;
    }
    if (document.body) watch(); else window.addEventListener('DOMContentLoaded', watch);
  })();
</script>
"""

THEME = gr.themes.Base(
    primary_hue="blue",
    neutral_hue="slate",
    font=[gr.themes.Font("Atkinson Hyperlegible"), gr.themes.Font("system-ui"), gr.themes.Font("sans-serif")],
    radius_size="md",
).set(
    body_background_fill="#F7F8FA",
    body_text_color=INK,
    block_background_fill="transparent",
    block_border_width="0px",
    block_shadow="none",
    block_padding="0px",
    block_label_background_fill="transparent",
    block_label_text_color=MUTED,
    block_title_text_color=INK,
    block_title_text_weight="700",
    input_background_fill="#FFFFFF",
    input_border_color="#C9CFD8",
    input_border_color_focus="#2F6FED",
    button_primary_background_fill=INK,
    button_primary_background_fill_hover="#2E3949",
    button_primary_text_color="#FFFFFF",
    button_secondary_background_fill="#FFFFFF",
    button_secondary_background_fill_hover="#EEF0F3",
    button_secondary_border_color="#C9CFD8",
    button_secondary_text_color=INK,
    slider_color=INK,
    checkbox_background_color_selected=INK,
    checkbox_border_color_selected=INK,
)

# ---------------------------------------------------------------------------
# The page
# ---------------------------------------------------------------------------

with gr.Blocks(title="Shuttle Stop Crowd Ranking with Merge Sort") as demo:
    # Values kept between clicks
    steps_state = gr.State([])      # every recorded step of the last sort
    idx_state = gr.State(0)         # which step is on screen (0-based)
    guesses_state = gr.State({})    # step number -> True/False for guess mode
    playing_state = gr.State(False)

    gr.HTML(
        "<div class='page-head'><h1>Which shuttle stop needs the extra bus?</h1>"
        "<p>Enter how many people are waiting at each campus stop. Merge sort ranks the stops "
        "from most to least crowded, and you can watch every split, comparison and merge "
        "along the way.</p></div>"
    )

    # ---------------- Step 1: input ----------------
    with gr.Column(elem_classes=["stop"]):
        gr.HTML(step_heading(1, "Enter the stops",
                             "One stop per line, as name: people waiting. Up to 20 stops, "
                             "with whole-number counts from 0 to 999."))
        stops_box = gr.Textbox(value=SAMPLE_INPUT, lines=9, max_lines=22, show_label=False,
                               placeholder="Library: 62\nUnion St: 45", container=False)
        error_box = gr.HTML(visible=False, elem_id="error-box")
        with gr.Row():
            random_btn = gr.Button("Random example", variant="secondary", scale=0, min_width=180)
            clear_btn = gr.Button("Clear", variant="secondary", scale=0, min_width=90)
            gr.HTML("")  # spacer
            rank_btn = gr.Button("Rank stops", variant="primary", scale=0, min_width=150)

    # ---------------- Step 2: simulation ----------------
    with gr.Column(elem_classes=["stop"]):
        gr.HTML(step_heading(2, "Watch merge sort rank them",
                             "The list is split in half until each group has one stop, then "
                             "groups are merged back together by comparing their front stops."))
        viz = gr.HTML()
        with gr.Row(visible=False, elem_classes=["guess-row"]) as guess_row:
            guess_a = gr.Button("", variant="secondary")
            guess_b = gr.Button("", variant="secondary")
        score_box = gr.HTML(visible=False)
        with gr.Row(elem_classes=["controls"]):
            first_btn = gr.Button("Start", size="sm", variant="secondary", min_width=70)
            back_btn = gr.Button("Back", size="sm", variant="secondary", min_width=70)
            play_btn = gr.Button("Play", size="sm", variant="primary", min_width=90)
            next_btn = gr.Button("Next", size="sm", variant="secondary", min_width=70)
            last_btn = gr.Button("End", size="sm", variant="secondary", min_width=70)
        with gr.Row():
            step_slider = gr.Slider(1, 2, value=1, step=1, label="Step", scale=3)
            speed = gr.Slider(0.3, 2.0, value=0.9, step=0.1, label="Seconds per step when playing",
                              scale=2)
        guess_mode = gr.Checkbox(label="Guess mode: predict which stop goes next at each comparison",
                                 value=False)

    # ---------------- Step 3: result ----------------
    with gr.Column(elem_classes=["stop", "last"]):
        gr.HTML(step_heading(3, "Send the extra shuttle",
                             "The final ranking, from most to least crowded."))
        result_box = gr.HTML()
        with gr.Accordion("How merge sort works", open=False):
            gr.Markdown(
                "- **Split:** cut the list in half, again and again, until every group has one "
                "stop. A group of one is already sorted.\n"
                "- **Merge:** combine two sorted groups by comparing their front stops. The bigger "
                "crowd goes next. When one group runs out, the rest of the other group is copied "
                "over in order.\n"
                "- **Ties:** when two stops have the same count, the one from the first half goes "
                "first, so tied stops stay in the order you typed them. This makes merge sort "
                "*stable*.\n"
                "- **Speed:** each level of merging looks at every stop once, and there are about "
                "log₂ n levels, so merge sort takes O(n log n) time on any input."
            )

    timer = gr.Timer(0.9, active=False)

    # ---------------- Wiring ----------------
    VIEW = [idx_state, viz, step_slider, guess_row, guess_a, guess_b, score_box]
    PLAY = [timer, playing_state, play_btn]
    RANK_OUTPUTS = VIEW + PLAY + [steps_state, guesses_state, error_box, result_box]

    rank_btn.click(rank_stops, [stops_box, guess_mode], RANK_OUTPUTS)
    random_btn.click(lambda: random_stops_text(), None, stops_box).then(
        rank_stops, [stops_box, guess_mode], RANK_OUTPUTS)
    clear_btn.click(lambda: "", None, stops_box).then(clear_all, [guess_mode], RANK_OUTPUTS)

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

    # Show the sample list already ranked when the page first opens.
    demo.load(rank_stops, [stops_box, guess_mode], RANK_OUTPUTS)


if __name__ == "__main__":
    # Render tells the app which port to use through the PORT environment variable.
    # Locally there is no PORT, so it falls back to Gradio's usual 7860.
    port = int(os.environ.get("PORT", 7860))
    demo.launch(server_name="0.0.0.0", server_port=port, css=CSS, head=HEAD, theme=THEME)
