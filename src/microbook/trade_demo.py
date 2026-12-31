"""Compare two immediate orders against the same book snapshot."""

from dataclasses import dataclass

from .execution_study import Snapshot
from .order import Order
from .types import ExecutionReport, Side, TimeInForce


@dataclass(frozen=True)
class TradeSummary:
    """The shares executed, shares canceled and average price of the fills."""

    filled: int
    unfilled: int
    average_price: float | None


@dataclass(frozen=True)
class PriceLevel:
    """Shares originally available and shares taken at one price."""

    price: float
    available: int
    market_filled: int
    limit_filled: int


@dataclass(frozen=True)
class TradeComparison:
    """The quotes and results for two orders sent in separate simulations."""

    best_bid: float | None
    best_ask: float | None
    limit_price: float | None
    market: TradeSummary
    limit: TradeSummary
    levels: tuple[PriceLevel, ...]


def compare_orders(snapshot: Snapshot, side: Side, shares: int, limit_offset: int) -> TradeComparison:
    """Compare a market order with a limit based on the best opposite quote.

    The offset is in ticks. A positive offset accepts a worse price. A negative
    offset asks for a better price. Any shares left over are canceled.
    """
    if shares <= 0:
        raise ValueError("shares must be positive")

    market_book = snapshot.book()
    best_bid = market_book.best_bid()
    best_ask = market_book.best_ask()
    depth_side = "asks" if side is Side.BUY else "bids"
    depth = market_book.depth(levels=max(len(snapshot.bids), len(snapshot.asks)))[depth_side]
    market_report = market_book.submit(Order.market("market-demo", side, shares))

    limit_price = None
    limit_report = None
    if depth:
        # A higher limit helps a buyer trade more. A lower limit helps a seller.
        best_tick = market_book.to_ticks(depth[0][0])
        limit_price = market_book.price_of(best_tick + side.sign * limit_offset)
        limit_order = Order.limit("limit-demo", side, limit_price, shares, tif=TimeInForce.IOC)

        # Start over so the market order cannot remove shares from the limit order.
        limit_book = snapshot.book()
        limit_report = limit_book.submit(limit_order)

    market_by_price = _fills_by_price(market_report)
    limit_by_price = _fills_by_price(limit_report)
    levels = []
    for price, available in depth:
        levels.append(PriceLevel(price, available, market_by_price.get(price, 0), limit_by_price.get(price, 0)))

    return TradeComparison(
        best_bid, best_ask, limit_price,
        _summarize(market_by_price, shares), _summarize(limit_by_price, shares), tuple(levels),
    )


def _fills_by_price(report: ExecutionReport | None) -> dict[float, int]:
    filled: dict[float, int] = {}
    if report is not None:
        for fill in report.fills:
            filled[fill.price] = filled.get(fill.price, 0) + fill.qty
    return filled


def _summarize(fills: dict[float, int], requested: int) -> TradeSummary:
    filled = 0
    total_value = 0.0
    for price, shares in fills.items():
        filled += shares
        total_value += price * shares
    average_price = total_value / filled if filled else None
    return TradeSummary(filled, requested - filled, average_price)
