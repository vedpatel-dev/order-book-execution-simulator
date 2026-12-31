"""Compare execution schedules on the same synthetic order books."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from math import sqrt
from random import Random
from statistics import mean, stdev

from .book import LimitOrderBook
from .order import Order
from .sim.strategy import TWAPExecutor
from .types import Side

STEPS = 24
SHOCK_START = 8
SHOCK_END = 17
TICK = 0.01
FEE_PER_SHARE = 0.002
POLICIES = ("Immediate", "TWAP", "Depth aware")
SCENARIOS = {
    "steady": "Steady liquidity",
    "shock": "Liquidity shock",
    "rising": "Rising price",
}
COMPONENTS = ("timing", "spread", "depth", "fees", "unfilled")


@dataclass(frozen=True)
class Snapshot:
    """The reference midpoint and displayed quantities at one decision time."""

    mid_ticks: int
    half_spread: int
    bids: tuple[int, ...]
    asks: tuple[int, ...]

    def book(self) -> LimitOrderBook:
        """Build a fresh copy so each policy can consume the same starting depth."""
        book = LimitOrderBook(TICK)
        for side, sizes in ((Side.BUY, self.bids), (Side.SELL, self.asks)):
            for level, size in enumerate(sizes):
                tick = self.mid_ticks - side.sign * (self.half_spread + level)
                order = Order.limit(f"{side.value}-{level}", side, book.price_of(tick), size)
                book.place_limit(order)
        return book


@dataclass(frozen=True)
class Outcome:
    """Cost pieces in basis points of parent notional, and the fill trajectory."""

    filled: int
    timing: float
    spread: float
    depth: float
    fees: float
    unfilled: float
    cumulative: tuple[int, ...]

    @property
    def shortfall(self) -> float:
        """Add the cost of fills and the marked value of shares left over."""
        return self.timing + self.spread + self.depth + self.fees + self.unfilled


def make_path(seed: int, scenario: str) -> tuple[Snapshot, ...]:
    """Create one market path using a local random number generator."""
    if scenario not in SCENARIOS:
        raise ValueError("Unknown scenario")
    rng = Random(seed)
    mid_ticks = 10_000
    snapshots = []
    for step in range(STEPS):
        stressed = scenario == "shock" and SHOCK_START <= step < SHOCK_END
        if step:
            drift = 2 if scenario == "rising" else 0
            noise = rng.randint(-8, 8) if stressed else rng.randint(-3, 3)
            mid_ticks += drift + noise

        low, high = (8, 28) if stressed else (35, 125)
        bids = tuple(rng.randint(low, high) for _ in range(5))
        asks = tuple(rng.randint(low, high) for _ in range(5))
        half_spread = rng.randint(3, 6) if stressed else rng.randint(1, 2)
        snapshots.append(Snapshot(mid_ticks, half_spread, bids, asks))
    return tuple(snapshots)


def execute(
    path: tuple[Snapshot, ...], side: Side, target: int, policy: str
) -> Outcome:
    """Send one market order per decision at most and account for actual fills."""
    if not path or target <= 0 or policy not in POLICIES:
        raise ValueError("Expected a nonempty path, positive size and known policy")

    deadline = len(path) - 1
    twap = TWAPExecutor(side, target, 0, deadline, tick_interval=1) if policy == "TWAP" else None
    arrival_ticks = path[0].mid_ticks
    timing_ticks = spread_ticks = depth_ticks = filled = 0
    cumulative = []

    for step, snapshot in enumerate(path):
        remaining = target - filled
        if not remaining or (policy == "Immediate" and step > 0):
            cumulative.append(filled)
            continue

        book = snapshot.book()
        if twap is not None:
            order: Order = twap.on_tick(step, book)[0].kwargs["order"]
        else:
            quantity = remaining
            if policy == "Depth aware" and step < deadline:
                sizes = snapshot.asks if side is Side.BUY else snapshot.bids
                # Use the closest two levels and keep some depth for other trades.
                visible = sum(sizes[:2])
                quantity = min(remaining, max(1, visible // 3))
            order = Order.market(f"slice-{step}", side, quantity, ts=step)

        report = book.submit(order)
        if twap is not None:
            twap.on_report(step, report)
        for fill in report.fills:
            fill_ticks = book.to_ticks(fill.price)
            filled += fill.qty
            timing_ticks += side.sign * (snapshot.mid_ticks - arrival_ticks) * fill.qty
            spread_ticks += snapshot.half_spread * fill.qty
            depth_ticks += (side.sign * (fill_ticks - snapshot.mid_ticks) - snapshot.half_spread) * fill.qty
        cumulative.append(filled)

    # Value any remaining shares at the final reference midpoint.
    unfilled_ticks = side.sign * (path[-1].mid_ticks - arrival_ticks) * (target - filled)
    bps_per_tick = 10_000 / (target * arrival_ticks)
    return Outcome(
        filled,
        timing_ticks * bps_per_tick,
        spread_ticks * bps_per_tick,
        depth_ticks * bps_per_tick,
        filled * (FEE_PER_SHARE / TICK) * bps_per_tick,
        unfilled_ticks * bps_per_tick,
        tuple(cumulative),
    )


def trials(
    seed: int, scenario: str, side: Side, target: int, count: int
) -> Iterable[tuple[int, dict[str, Outcome]]]:
    """Generate one independent seeded path per trial and use it for all policies."""
    rng = Random(seed)
    for index in range(count):
        # Use the requested seed for the path shown in the dashboard.
        path_seed = seed if index == 0 else rng.getrandbits(64)
        path = make_path(path_seed, scenario)
        results = {}
        for policy in POLICIES:
            results[policy] = execute(path, side, target, policy)
        yield path_seed, results


def mean_interval(differences: list[float]) -> tuple[float, float, float]:
    """Return the mean and an approximate 95 percent interval for paired costs."""
    if len(differences) < 2:
        raise ValueError("At least two paired observations are needed")
    average = mean(differences)
    margin = 1.96 * stdev(differences) / sqrt(len(differences))
    return average, average - margin, average + margin
