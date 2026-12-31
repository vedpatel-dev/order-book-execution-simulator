"""Check that the single trade demo reports the real matching results."""

import pytest
from app import app

from microbook import Side
from microbook.execution_study import Snapshot, make_path
from microbook.trade_demo import PriceLevel, TradeSummary, compare_orders

BOOK = Snapshot(10_000, 1, (4, 7, 9), (3, 6, 10))


@pytest.mark.parametrize(
    ("side", "price", "next_price", "first_fill"),
    [(Side.BUY, 100.01, 100.02, 3), (Side.SELL, 99.99, 99.98, 4)],
)
def test_best_quote_limit_partially_fills_without_touching_deeper_levels(side, price, next_price, first_fill):
    result = compare_orders(BOOK, side, 8, 0)
    assert result.limit_price == price
    assert result.limit == TradeSummary(first_fill, 8 - first_fill, price)
    assert result.market.filled == 8
    assert result.market.unfilled == 0
    expected = (first_fill * price + (8 - first_fill) * next_price) / 8
    assert result.market.average_price == pytest.approx(expected)
    assert [level.market_filled for level in result.levels] == [first_fill, 8 - first_fill, 0]
    assert [level.limit_filled for level in result.levels] == [first_fill, 0, 0]


@pytest.mark.parametrize(
    ("side", "price", "filled"),
    [(Side.BUY, 100.02, 9), (Side.SELL, 99.98, 11)],
)
def test_limit_includes_the_boundary_price(side, price, filled):
    result = compare_orders(BOOK, side, 30, 1)
    assert result.limit_price == price
    assert result.limit.filled == filled
    assert result.limit.unfilled == 30 - filled
    assert result.levels[1].limit_filled == result.levels[1].available
    assert result.levels[2].limit_filled == 0


@pytest.mark.parametrize("side", [Side.BUY, Side.SELL])
def test_tighter_limit_has_no_fills_or_average_price(side):
    result = compare_orders(BOOK, side, 1, -1)
    assert result.limit == TradeSummary(0, 1, None)
    assert result.market.filled == 1


@pytest.mark.parametrize("side", [Side.BUY, Side.SELL])
def test_both_orders_agree_when_one_share_fits_at_the_best_quote(side):
    result = compare_orders(BOOK, side, 1, 0)
    assert result.market == result.limit
    assert result.market.filled == 1


@pytest.mark.parametrize("side", [Side.BUY, Side.SELL])
def test_wide_limit_can_exhaust_the_whole_book(side):
    result = compare_orders(BOOK, side, 30, 4)
    available = sum(BOOK.asks if side is Side.BUY else BOOK.bids)
    assert result.market == result.limit
    assert result.market.filled == available
    assert result.market.unfilled == 30 - available
    assert all(level.market_filled == level.limit_filled == level.available for level in result.levels)


@pytest.mark.parametrize(("side", "book"), [
    (Side.BUY, Snapshot(10_000, 1, (4,), ())),
    (Side.SELL, Snapshot(10_000, 1, (), (4,))),
])
def test_no_liquidity_on_the_matching_side(side, book):
    result = compare_orders(book, side, 10, 0)
    assert result.levels == ()
    assert result.limit_price is None
    assert result.market == result.limit == TradeSummary(0, 10, None)


def test_repeat_runs_keep_original_depth():
    result = compare_orders(BOOK, Side.BUY, 8, 0)
    assert result.levels[0] == PriceLevel(100.01, 3, 3, 3)
    compare_orders(BOOK, Side.SELL, 10_000, 2)
    assert compare_orders(BOOK, Side.BUY, 8, 0) == result


@pytest.mark.parametrize("shares", [0, -1])
def test_nonpositive_quantity_is_invalid(shares):
    with pytest.raises(ValueError, match="shares must be positive"):
        compare_orders(BOOK, Side.BUY, shares, 0)


@pytest.mark.parametrize("scenario", ["steady", "shock", "rising"])
def test_fill_accounting_across_seeded_market_paths(scenario):
    for seed in (0, 42, 2**32 - 1):
        for book in make_path(seed, scenario):
            for side in (Side.BUY, Side.SELL):
                for shares in (1, 75, 500):
                    result = compare_orders(book, side, shares, 1)
                    assert result.limit_price is not None
                    assert 0 <= result.limit.filled <= result.market.filled <= shares
                    assert result.market.filled + result.market.unfilled == shares
                    assert result.limit.filled + result.limit.unfilled == shares
                    assert sum(level.market_filled for level in result.levels) == result.market.filled
                    assert sum(level.limit_filled for level in result.levels) == result.limit.filled
                    for level in result.levels:
                        assert 0 <= level.limit_filled <= level.market_filled <= level.available
                        if level.limit_filled:
                            assert side.sign * (level.price - result.limit_price) <= 0


def test_default_demo_has_a_clear_completion_tradeoff():
    response = app.test_client().get("/?paths=30")
    text = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "<title>Order Book Simulator</title>" in text
    assert 'href="#trade-simulator">Test an order</a>' in text
    assert 'href="#strategy-experiment">Compare strategies</a>' in text
    assert "22 <span>of 75 filled" in text
    assert "75 <span>of 75 filled" in text
    assert "Avg. $100.2827 per share" in text
    assert "Execution costs" in text


def test_sell_trade_uses_selected_book_and_preserves_experiment_settings():
    client = app.test_client()
    response = client.get("/?scenario=rising&seed=123&shares=120&paths=30"
                          "&trade_side=SELL&trade_shares=50&trade_step=24&limit_offset=-1")
    text = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "Rising price · Seed 123 · Step 24" in text
    assert "Receive at least" in text
    assert "50 unfilled ·" in text
    assert 'name="shares" value="120"' in text
    assert "Sample path 123 · 120 shares" in text
    assert "trade_side=" not in client.get("/?paths=30").get_data(as_text=True).split("results.csv?")[1].split('"')[0]


@pytest.mark.parametrize("query", [
    "trade_side=unknown", "trade_step=0", "trade_step=25", "trade_shares=0", "trade_shares=10001",
    "trade_shares=1.5", "limit_offset=3", "limit_offset=x", "limit_offset=-2",
])
def test_bad_trade_inputs_return_a_clear_error_without_hiding_the_experiment(query):
    response = app.test_client().get(f"/?paths=30&{query}")
    assert response.status_code == 400
    assert b'role="alert"' in response.data
    assert b"Execution costs" in response.data
