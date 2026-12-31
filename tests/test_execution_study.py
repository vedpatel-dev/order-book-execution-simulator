"""Check the study with small order books whose costs can be calculated by hand."""

import csv
from io import StringIO

import pytest
from app import app

from microbook import Side
from microbook.execution_study import POLICIES, Snapshot, execute, make_path, mean_interval, trials


@pytest.mark.parametrize("side", [Side.BUY, Side.SELL])
def test_spread_depth_and_fee_for_full_fill(side):
    path = (Snapshot(10_000, 1, (3, 5), (3, 5)),)
    result = execute(path, side, 5, "Immediate")
    assert result.filled == 5
    assert result.timing == result.unfilled == 0
    assert result.spread == pytest.approx(1.0)
    assert result.depth == pytest.approx(0.4)
    assert result.fees == pytest.approx(0.2)
    assert result.shortfall == pytest.approx(1.6)


@pytest.mark.parametrize(("side", "sign"), [(Side.BUY, 1), (Side.SELL, -1)])
def test_unfilled_shares_are_marked_at_the_deadline(side, sign):
    path = (
        Snapshot(10_000, 1, (2,), (2,)),
        Snapshot(10_010, 1, (2,), (2,)),
    )
    result = execute(path, side, 4, "Immediate")
    assert result.cumulative == (2, 2)
    assert result.unfilled == pytest.approx(sign * 5)
    assert result.shortfall == pytest.approx(0.6 + sign * 5)


def test_twap_rolls_unfilled_shares_forward_and_accounts_for_timing():
    path = (Snapshot(10_000, 1, (1,), (1,)), Snapshot(10_004, 2, (9,), (9,)))
    result = execute(path, Side.BUY, 8, "TWAP")
    assert result.cumulative == (1, 8)
    assert result.timing == pytest.approx(3.5)
    assert result.unfilled == 0.0
    assert result.spread == pytest.approx(1.875)


def test_depth_aware_uses_trade_side_and_cannot_see_future_depth():
    first = Snapshot(10_000, 1, (3, 3), (9, 9))
    light = Snapshot(10_010, 1, (2, 2), (2, 2))
    heavy = Snapshot(10_010, 1, (50, 50), (50, 50))
    buy_light = execute((first, light), Side.BUY, 20, "Depth aware")
    buy_heavy = execute((first, heavy), Side.BUY, 20, "Depth aware")
    sell_heavy = execute((first, heavy), Side.SELL, 20, "Depth aware")
    assert buy_light.cumulative == (6, 10)
    assert buy_heavy.cumulative == (6, 20)
    assert sell_heavy.cumulative == (2, 20)


def test_seed_reproduces_paths_and_each_policy_uses_the_same_snapshot():
    settings = (42, "shock", Side.BUY, 720, 3)
    outcomes = list(trials(*settings))
    assert outcomes == list(trials(*settings))
    assert len({seed for seed, _ in outcomes}) == 3
    for seed, results in outcomes:
        for policy in POLICIES:
            expected = execute(make_path(seed, "shock"), Side.BUY, 720, policy)
            assert results[policy] == expected


def test_mean_interval_is_centered_on_paired_difference():
    assert mean_interval([2, 2, 2]) == (2, 2, 2)
    assert mean_interval([0, 1, 2, 3]) == pytest.approx((1.5, 0.23482544, 2.76517456))


def test_dashboard_and_export_use_selected_settings():
    client = app.test_client()
    client.testing = True
    query = "?scenario=rising&side=SELL&shares=120&paths=30&seed=31"
    page = client.get("/" + query)
    assert page.status_code == 200
    assert b"Sample path 31" in page.data
    assert b"Mean across 30 shared paths" in page.data
    assert b"Download results CSV" in page.data

    response = client.get("/results.csv" + query)
    assert response.status_code == 200
    assert response.mimetype == "text/csv"
    assert "attachment" in response.headers["Content-Disposition"]
    records = list(csv.DictReader(StringIO(response.get_data(as_text=True))))
    expected = list(trials(31, "rising", Side.SELL, 120, 30))
    assert len(records) == 90
    for record in records:
        seed, strategies = expected[int(record["trial"]) - 1]
        assert int(record["path_seed"]) == seed
        result = strategies[record["policy"]]
        assert int(record["filled_shares"]) == result.filled
        assert float(record["shortfall_bps"]) == result.shortfall


@pytest.mark.parametrize("route", ["/", "/results.csv"])
@pytest.mark.parametrize("query", ["paths=401", "shares=0", "seed=nonsense", "side=NONE", "scenario=other"])
def test_invalid_settings_return_bad_request(route, query):
    assert app.test_client().get(f"{route}?{query}").status_code == 400


@pytest.mark.parametrize(("scenario", "shaded"), [("shock", True), ("steady", False), ("rising", False)])
def test_chart_marks_only_the_liquidity_shock(scenario, shaded):
    response = app.test_client().get(f"/?scenario={scenario}&paths=30")
    assert response.status_code == 200
    assert (b'class="shock-key"' in response.data) is shaded
    assert b"How fast does each strategy fill?" in response.data
