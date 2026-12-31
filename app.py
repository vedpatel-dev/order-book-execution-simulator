"""Run the execution study in a browser."""

import csv
import sys
from io import StringIO
from pathlib import Path
from statistics import mean

from flask import Flask, Response, render_template, request

# Use the code shipped with the demo even if another version is installed.
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from microbook import Side
from microbook.execution_study import (
    COMPONENTS,
    POLICIES,
    SCENARIOS,
    SHOCK_END,
    SHOCK_START,
    STEPS,
    make_path,
    mean_interval,
    trials,
)
from microbook.trade_demo import compare_orders

app = Flask(__name__)
DEFAULTS = {"scenario": "shock", "side": "BUY", "shares": 720, "paths": 200, "seed": 42}
COLORS = ("#92511a", "#2458a6", "#067369")
CHART_LEFT = 64
CHART_WIDTH = 604
TRADE_DEFAULTS = {"trade_side": "BUY", "trade_shares": 75, "trade_step": 12, "limit_offset": 0}
LIMIT_OPTIONS = {
    -1: "Only at a better price",
    0: "Best available price",
    1: "Allow 1¢ worse",
    2: "Allow 2¢ worse",
    4: "Allow 4¢ worse",
}


def read_integer(key: str, label: str, default: int, low: int, high: int) -> int:
    """Read a whole number within the limits shown in the form."""
    raw = request.args.get(key, str(default))
    try:
        value = int(raw)
    except ValueError as exc:
        raise ValueError(f"{label} must be a whole number.") from exc
    if not low <= value <= high:
        raise ValueError(f"{label} must be between {low:,} and {high:,}.")
    return value


def read_settings() -> dict:
    """Validate the query before starting a simulation."""
    settings = DEFAULTS.copy()
    for key, low, high in (("shares", 1, 10_000), ("paths", 30, 400), ("seed", 0, 2**32 - 1)):
        settings[key] = read_integer(key, key.title(), settings[key], low, high)

    settings["scenario"] = request.args.get("scenario", settings["scenario"])
    settings["side"] = request.args.get("side", settings["side"])
    if settings["scenario"] not in SCENARIOS or settings["side"] not in ("BUY", "SELL"):
        raise ValueError("Choose a listed scenario and order side.")
    return settings


def read_trade_settings() -> dict:
    """Read the single trade controls separately from the experiment."""
    trade = TRADE_DEFAULTS.copy()
    for key, label, low, high in (
        ("trade_shares", "Trade shares", 1, 10_000),
        ("trade_step", "Book step", 1, STEPS),
        ("limit_offset", "Price limit", min(LIMIT_OPTIONS), max(LIMIT_OPTIONS)),
    ):
        trade[key] = read_integer(key, label, trade[key], low, high)

    trade["trade_side"] = request.args.get("trade_side", trade["trade_side"])
    if trade["trade_side"] not in ("BUY", "SELL") or trade["limit_offset"] not in LIMIT_OPTIONS:
        raise ValueError("Choose a listed trade side and price limit.")
    return trade


def run(settings: dict) -> list:
    """Use the same settings for both the dashboard and the CSV."""
    return list(trials(
        settings["seed"], settings["scenario"], Side(settings["side"]), settings["shares"], settings["paths"]
    ))


@app.get("/")
def dashboard() -> str | tuple[str, int]:
    """Show the seed's fill paths and aggregate costs for the selected experiment."""
    try:
        settings = read_settings()
    except ValueError as exc:
        return render_template("dashboard.html", settings=DEFAULTS, scenarios=SCENARIOS, error=str(exc)), 400

    trade_error = None
    try:
        trade = read_trade_settings()
    except ValueError as exc:
        trade = TRADE_DEFAULTS
        trade_error = str(exc)

    comparison = None
    if trade_error is None:
        path = make_path(settings["seed"], settings["scenario"])
        snapshot = path[trade["trade_step"] - 1]
        comparison = compare_orders(snapshot, Side(trade["trade_side"]), trade["trade_shares"], trade["limit_offset"])

    results = run(settings)
    sample = results[0][1]
    rows = []
    step_width = CHART_WIDTH / (STEPS - 1)
    # End the shaded window midway between the last stressed step and the next step.
    shock_band = None
    if settings["scenario"] == "shock":
        shock_band = (CHART_LEFT + (SHOCK_START - 0.5) * step_width, (SHOCK_END - SHOCK_START) * step_width)
    for policy, color in zip(POLICIES, COLORS, strict=True):
        outcomes = [trial[policy] for _, trial in results]
        baseline_differences = [trial[policy].shortfall - trial["TWAP"].shortfall for _, trial in results]
        # Duplicate each change point to show that fills happen at discrete steps.
        points = []
        previous_y = 200.0
        for index, filled in enumerate(sample[policy].cumulative):
            x = CHART_LEFT + step_width * index
            y = 200 - 176 * filled / settings["shares"]
            points.extend((f"{x:.2f},{previous_y:.2f}", f"{x:.2f},{y:.2f}"))
            previous_y = y
        rows.append({
            "name": policy,
            "color": color,
            "points": " ".join(points),
            "fill": 100 * mean(outcome.filled for outcome in outcomes) / settings["shares"],
            "cost": mean(outcome.shortfall for outcome in outcomes),
            "components": [mean(getattr(outcome, name) for outcome in outcomes) for name in COMPONENTS],
            "interval": mean_interval(baseline_differences),
        })
    page = render_template(
        "dashboard.html", settings=settings, scenarios=SCENARIOS, rows=rows,
        trade=trade, comparison=comparison, trade_error=trade_error, limit_options=LIMIT_OPTIONS, steps=STEPS,
        shock_band=shock_band,
    )
    return (page, 400) if trade_error else page


@app.get("/results.csv")
def download_csv() -> Response:
    """Download per-path costs so the paired comparison can be reproduced."""
    try:
        settings = read_settings()
    except ValueError as exc:
        return Response(str(exc), status=400, mimetype="text/plain")

    output = StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow([
        "scenario", "side", "parent_shares", "experiment_seed", "trial", "path_seed",
        "policy", "filled_shares", "shortfall_bps", *(f"{name}_bps" for name in COMPONENTS),
    ])
    for trial, (seed, results) in enumerate(run(settings), start=1):
        for policy, outcome in results.items():
            writer.writerow([
                settings["scenario"], settings["side"], settings["shares"], settings["seed"], trial, seed,
                policy, outcome.filled, outcome.shortfall, *(getattr(outcome, name) for name in COMPONENTS),
            ])
    return Response(output.getvalue(), mimetype="text/csv", headers={
        "Content-Disposition": "attachment; filename=execution-results.csv",
    })


if __name__ == "__main__":
    app.run()
