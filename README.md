# Order Book Simulator

**Live demo:** [https://order-book-execution-simulator.vercel.app](https://order-book-execution-simulator.vercel.app)

**Ved Patel · Portfolio project** · [LinkedIn](https://www.linkedin.com/in/vedpatel-dev/) · [GitHub](https://github.com/vedpatel-dev)

How does the cost of a large order change when you trade immediately, split it over time, or size each slice to the visible order book? This project answers that question with a reproducible simulation. It reuses Microbook's price-time priority matching engine and TWAP scheduler.

## What I built

- Synthetic market scenarios for steady liquidity, a liquidity shock, and a rising price.
- A depth aware strategy that sizes each order based on the shares available in the order book.
- Execution cost measured in basis points (bps), split into timing, spread, depth, fees, and unfilled shares.
- A comparison of Immediate, TWAP, and depth aware strategies on the same simulated market paths.
- A web dashboard with a CSV download of the results, plus tests for these features.

## Run on a new computer

Install [Python 3.12](https://www.python.org/downloads/), unzip the archive, and open a terminal in the `Order-Book-Simulator` folder. The app uses Flask. The simulation runs in Python and uses synthetic data. The browser view uses HTML and CSS. You need no market data account, API key, database, Node.js, or JavaScript build.

**macOS or Linux**

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python app.py
```

**Windows PowerShell**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Open [http://127.0.0.1:5000](http://127.0.0.1:5000). Press Ctrl+C in the terminal to stop the server. If port 5000 is in use, replace `app.py` in the last command with `-m flask --app app run --port 8765` and open [http://127.0.0.1:8765](http://127.0.0.1:8765).

## Test an order

The first panel compares a market order and an order with an immediate price limit on two copies of the same book. With the default 75 share buy at step 12, the market order fills 75 and the best-price limit fills 22. Read down the price table to see where the extra fills came from. Try **Allow 1¢ worse**, then **Only at a better price**. You can also try Sell or move from step 12 to step 1 to see another snapshot from the same path.

The limit is a maximum price for a buy and a minimum price for a sell. Both orders cancel any shares that cannot trade immediately. The average price uses only filled shares. The simulation uses synthetic books so that any setup can be reproduced with the same scenario, seed, and step.

## Try the strategy experiment

1. Keep **Liquidity shock**, **Buy**, **720 shares**, **200 paths**, and **seed 42**. The chart shows cumulative fills on the first path. The table summarizes all 200.
2. Increase the size to **2,400 shares** and click **Run experiment**. Look at fill rate before choosing a policy by shortfall.
3. Choose **Rising price** and try both order sides. For buys, waiting in a rising market usually adds timing cost. The sign changes for sells.
4. Click **Download results CSV** to get one row per strategy per path, including fill count, seed, and each cost component. Pair rows by trial number when comparing costs.

### Example results

All rows below use 200 buy paths and seed 42. Each strategy cell gives average shortfall in basis points followed by average fill rate.

| Scenario and order | Immediate | TWAP | Depth aware |
| --- | ---: | ---: | ---: |
| Steady, 720 shares | 2.11 / 55.3% | 2.00 / 100.0% | 2.10 / 100.0% |
| Liquidity shock, 120 shares | 2.06 / 100.0% | 3.19 / 100.0% | 1.85 / 100.0% |
| Liquidity shock, 720 shares | 2.60 / 55.3% | 3.36 / 100.0% | 2.50 / 100.0% |
| Liquidity shock, 2,400 shares | 1.55 / 16.6% | 3.95 / 100.0% | 2.22 / 52.0% |
| Rising price, 720 shares | 22.65 / 55.3% | 25.00 / 100.0% | 14.80 / 100.0% |

In the 720 share shock case, the depth-aware strategy saved 0.86 bps vs TWAP, with an approximate 95% interval of −1.26 to −0.46 bps for the difference. In steady liquidity, the corresponding interval was −0.26 to +0.45 bps. Under the larger shock order, TWAP was the only strategy to reach 100% average completion. The lower shortfall of the incomplete strategies comes from trading fewer shares and valuing the missed shares at the final reference price.

See [Research and interview walkthrough](docs/guides/execution-lab.md) for the model, cost formulas, tradeoffs, and sources.

## Tests

Use the virtual environment Python from the setup section. On Windows, substitute `.\.venv\Scripts\python.exe`.

```sh
.venv/bin/python -m pip install -r requirements-test.txt
.venv/bin/python -m pytest -q
```

## Optional Vercel demo

The root `app.py` exports Flask's `app` object, the dependency lives in `requirements.txt`, and `.python-version` selects 3.12. The included `vercel.json` selects the Flask preset. Use the extracted folder containing `app.py` as the project root. First check that the dashboard runs an experiment and that the CSV downloads on a preview deployment. The local version was tested. No Vercel deployment was created. [Vercel Flask deployment guide](https://vercel.com/docs/frameworks/backend/flask)

## Project credit

Order Book Simulator adds the synthetic scenarios, depth-aware schedule, parent-order cost accounting, paired comparison, dashboard, CSV export, the interactive trade simulator, and tests. The inherited matching engine, TWAP, replay, original examples, and original documentation are from **Market Microstructure Simulator** by Alex Chidera Umeasalugo. The original MIT copyright and permission notice are in [LICENSE](LICENSE). Keep that file with copies or substantial portions of the upstream code.

## Original simulator reference

A **price-time priority matching engine** and an **event-driven market simulator**
for studying liquidity provision, execution quality and adverse selection, in pure
Python with no runtime dependencies.

- **Matching engine.** Integer tick grid, O(1) cancel, `GTC`/`IOC`/`FOK`, market and
  post-only orders, self-trade prevention, exchange-style modify semantics and
  FIX-like execution reports. Its correctness is checked against an independent
  reference model with property-based testing.
- **Closed-loop market.** Zero-intelligence noise traders and informed traders
  around a latent fundamental value, so prices are *discovered* and liquidity
  providers face real adverse selection.
- **Realistic preset.** Stochastic volatility, self-exciting order flow and
  institutions splitting large orders. `MarketConfig.realistic()` reproduces fat
  tails, volatility clustering, uncorrelated returns, long memory in order signs
  and square-root price impact, measured with the `microbook.stylized` toolkit.
- **Research layer.** Order-entry latency, strategy timers and callbacks; four market
  makers including Avellaneda–Stoikov; markouts, slippage vs arrival, spread
  capture, PnL and inventory analytics; deterministic, seed-controlled experiments.

**[Documentation](https://space-paragon1.github.io/Market-Microstructure-Simulator/)** (getting started, concepts, guides and the API reference)

```bash
pip install microstructure-sim            # the import name is microbook
pip install "microstructure-sim[plot]"    # plus matplotlib, for the example figures
pip install "microstructure-sim[rl]"      # plus gymnasium, for the RL environment
```

---

## Results

`examples/compare_market_makers.py` runs every strategy in the same market over
16 seeds × 20,000 time steps. For a given seed, every strategy faces the identical
fundamental path and exogenous order arrivals (common random numbers). The 192
simulations take about 26 s on a laptop.

![Market-maker experiments](docs/figures/mm_experiments.png)

**1. Strategy comparison** (latency 0; `t` = ticks per share)

| Strategy | PnL | s.e. | Sharpe | Mean \|inv\| | Spread capture | Markout @1 | Markout @100 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Symmetric MM | 4.43 | 0.16 | 6.47 | 1.88 | 0.56 t | 0.44 t | 0.29 t |
| **Adaptive MM** | **5.04** | 0.21 | **6.89** | 1.97 | 0.59 t | 0.49 t | 0.35 t |
| Adaptive MM, no imbalance lean | 4.46 | 0.22 | 5.97 | 1.98 | 0.61 t | 0.50 t | 0.34 t |
| Avellaneda–Stoikov (rolling τ) | 4.53 | 0.17 | 6.38 | 1.81 | 0.58 t | 0.46 t | 0.31 t |

**2. Latency** (Adaptive MM)

| Latency (steps) | 0 | 5 | 20 | 50 |
|---|---:|---:|---:|---:|
| PnL | 5.04 ± 0.21 | 1.59 ± 0.26 | −7.27 ± 0.59 | −18.63 ± 1.19 |
| Markout @100 | 0.35 t | 0.33 t | 0.18 t | −0.26 t |

**3. Informed flow** (Adaptive MM)

| Informed arrivals / step | 0.0 | 0.2 | 0.4 | 0.8 |
|---|---:|---:|---:|---:|
| PnL | 5.50 ± 0.09 | 6.78 ± 0.13 | 5.04 ± 0.21 | 0.52 ± 0.22 |
| Sharpe | 16.3 | 12.4 | 6.9 | 0.5 |
| Markout @100 | 0.48 t | 0.41 t | 0.35 t | 0.16 t |

What the experiments show:

- **Markouts decay with horizon for every maker.** Part of the spread earned at
  the fill is given back as the price moves against it. That is adverse
  selection, measured directly.
- **The order-book-imbalance signal is worth about +0.6 PnL** (5.04 vs 4.46). It is
  the only difference between those two runs.
- **Latency is ruinous for a liquidity provider.** Slow quotes become stale. At
  50 steps the 100-step markout turns negative: the maker is systematically picked
  off.
- **Informed flow cuts both ways.** It brings volume, so PnL first rises, but
  Sharpe and markouts fall monotonically, and at high intensity adverse selection
  overwhelms the spread.
- Avellaneda–Stoikov needs γ calibrated to the *realized* mid volatility, which
  is about 3.6× lower than the fundamental's, because the book lags and smooths
  the latent value. With a γ chosen against the fundamental, its inventory skew
  is negligible and it carries inventory through trends.

![Single run](docs/figures/market_run.png)

*Single seed. The book tracks the latent fundamental with a lag; the Adaptive MM's
inventory mean-reverts around zero. Rankings on one seed differ from the 16-seed
averages above.*

### Does the simulated market look real?

Real markets share a set of statistical signatures, the *stylized facts* (Cont
2001; Bouchaud et al. 2018). `examples/stylized_facts.py` measures them in the
default market and in `MarketConfig.realistic()` (8 seeds × 200,000 steps, read
as seconds; 20 s on a laptop):

| Statistic | `MarketConfig()` | `.realistic()` | Real markets |
|---|---:|---:|---:|
| Tail index (Hill, 10-step returns) | 7.1 | **2.7** | ≈ 3 (2–5) |
| Excess kurtosis at 10 / 100 / 1,000 steps | 4.5 / 0.2 / −0.6 | 40 / 4.0 / 1.6 | large, falling with horizon |
| Return autocorrelation, lag 1 (100-step returns) | 0.52 | **−0.01** | ≈ 0 |
| Return autocorrelation, lag 1 (10-step returns) | 0.04 | −0.08 | ≈ 0 or slightly < 0 (bid-ask bounce) |
| \|Return\| autocorrelation at 10 / 100 / 1,000 steps | 0.11 / 0.02 / 0.00 | 0.32 / 0.10 / 0.03 | > 0, slow decay |
| Order-sign autocorrelation, lag 1 / 10 / 100 / 1,000 | 0.39 / 0.36 / 0.14 / −0.01 | 0.39 / 0.31 / 0.05 / 0.02 | ≈ c·lag^−0.5 |
| Order-sign decay, fitted exponent | – | **0.52** | ≈ 0.5 |
| Impact prefactor Y in I = Yσ√(Q/V) | – | **0.49 ± 0.02** | 0.5–1 |

![Stylized facts](docs/figures/stylized_facts.png)

The preset reproduces every fact in the table, and held-out seeds (11–18) give
the same numbers within their error bars. Long memory in order signs comes
from metaorders split into many small child orders. One metaorder then spans
hundreds of trades, as institutional executions do. The same splitting lets a
metaorder move the price faster than arbitrage pulls it back, which gives a
concave, square-root impact curve (fitted exponent 0.51).

What it does not capture: in this model the impact of a metaorder is a race
between its execution and arbitrage, so Y is roughly proportional to execution
speed. With one child order every 10 / 4 / 2 / 1 steps, Y is 0.0 / 0.14 /
0.27 / 0.49, with everything else fixed. In real markets the participation rate
matters much less. The preset matches the square-root law at its calibrated
speed, but the law does not emerge at every speed. The tail index (2.7) is also
slightly below the typical 3.

#### Against real data

The literature values above come from many markets and studies.
`examples/real_data_facts.py` measures one real market directly, with the same
code: every public BTC/USD trade on Kraken on 4 June 2024 (UTC), 26,649 trades
from 15,976 aggressive orders, downloaded from Kraken's public API (the date is
fixed, so anyone gets the same data):

<!-- --8<-- [start:real-data] -->
| Statistic | Simulator (`.realistic()`) | Kraken BTC/USD, 2024-06-04 |
|---|---:|---:|
| Tail index (Hill, 10 s returns) | 2.74 | 3.04 |
| Excess kurtosis at 10 s / 100 s / 1,000 s | 40.1 / 4.0 / 1.6 | 28.0 / 6.7 / 0.9 |
| Return autocorrelation, lag 1 (100 s returns) | −0.01 | 0.05 |
| Return autocorrelation, lag 1 (10 s returns) | −0.08 | 0.11 |
| \|Return\| autocorrelation at 10 s / 100 s / 1,000 s | 0.32 / 0.10 / 0.03 | 0.14 / 0.10 / 0.08 |
| Order-sign autocorrelation, lag 1 / 10 / 100 / 1,000 | 0.39 / 0.31 / 0.05 / 0.02 | 0.28 / 0.17 / 0.03 / 0.02 |
| Order-sign decay, fitted exponent | 0.53 | 0.46 |

The simulator column averages 8 seeds of 200,000 steps, a step read as one
second; the Kraken column is one day. They agree on every fact: fat tails that
thin out with the horizon, little linear autocorrelation, volatility
clustering, and order signs with long memory decaying at about lag^−0.5. The
magnitudes differ, and some differences are in the data rather than the model:

- **Crypto, not equities.** The preset is calibrated to equity-like statistics.
  Bitcoin trades around the clock, with no open or close, and one exchange sees
  only part of the market's flow.
- **Trade prices, not mids.** The public data has trades but no quotes, so the
  real price path is the last trade price. On a day with one aggressive order
  every five seconds, many 10-second intervals have no trade and the price is
  stale; stale prices give the positive lag-1 autocorrelation of 10-second
  returns (0.11). The simulator's mid moves with every quote and shows the usual
  small negative value from bid-ask bounce.
- **Clock time vs trade time.** Both columns sample on a clock in seconds, but
  the simulator's activity is the same at every hour, while real activity follows
  the time of day: it is busiest when the US and European markets are open. That
  daily pattern alone keeps the autocorrelation of |returns| positive at long
  lags, which is part of why it is higher in the real data at 1,000 s (0.08
  against 0.03).
- **One day is one sample.** The Kraken numbers carry the noise of a single
  day; the fitted exponent and the long-lag autocorrelations move from day to
  day. Run another day with `--start`.
<!-- --8<-- [end:real-data] -->

Price impact is not compared: it needs metaorders, and public trade data does
not say which trades belong to one.

---

## Matching engine

```python
from microbook import LimitOrderBook, Order, Side, STPMode, TimeInForce

lob = LimitOrderBook(tick_size=0.01, stp=STPMode.CANCEL_RESTING)
lob.submit(Order.limit("a1", Side.SELL, 100.02, 5, owner="mm"))
lob.submit(Order.limit("a2", Side.SELL, 100.03, 10))

r = lob.submit(Order.limit("b1", Side.BUY, 100.03, 20))  # sweeps 2 levels, rests 5
print(r.status, [(f.price, f.qty) for f in r.fills], r.resting_qty)
# OrderStatus.PARTIALLY_FILLED [(100.02, 5), (100.03, 10)] 5

r = lob.submit(Order.limit("b2", Side.SELL, 100.03, 8, tif=TimeInForce.IOC))
print(r.status, r.filled_qty, r.canceled_qty)  # CANCELED 5 3

r = lob.modify("b1", new_qty=0)  # cancel via modify
print(lob.depth(), lob.check_invariants())
```

`examples/quickstart.py` tours every feature.

| Message | Semantics |
|---|---|
| `LIMIT` `GTC` | match while crossing, rest the remainder |
| `LIMIT` `IOC` | match while crossing, cancel the remainder |
| `LIMIT` `FOK` | fill completely or do nothing (pre-checked, no side effects) |
| `MARKET` | sweep the opposite side, never rests |
| `post_only` | rejected if it would take liquidity |
| `modify` reduce | same price, smaller size: amended in place, **keeps priority** |
| `modify` reprice / increase | loses priority (cancel/replace); a crossing reprice trades and returns its fills |
| self-trade | `NONE`, `CANCEL_RESTING` or `CANCEL_INCOMING`, keyed on `Order.owner` |
| invalid input | duplicate id, off-tick price, bad modify → `REJECTED`, book untouched |

**Data structures.** Prices are stored as integer ticks, so float keys can never
alias and off-grid prices are rejected. Each side keeps a sorted list of price
keys with the best price at the *end*, so reading or removing the touch is O(1).
Each level is an `OrderedDict` (FIFO, O(1) removal by id) with an incrementally
maintained aggregate size.

**Correctness.** `tests/test_book_model.py` drives random sequences of submits,
cancels, modifies and duplicate submits through the engine and through a
deliberately naive reference book (a flat list re-sorted on every message), under
all three STP modes. After every step the two must agree exactly on fills,
statuses and depth, and `check_invariants()` must pass. Injecting a FIFO
violation, an off-by-one in the crossing test, or a stale level-size cache each
makes the test fail.

**Performance** (`benchmarks/bench_book.py`: 200k messages, 55% passive adds, 35%
cancels, 10% aggressive; Apple M2, CPython 3.12):

| | v0.1 | 1.0 |
|---|---:|---:|
| Throughput | 139k msg/s | **491k msg/s** |
| Cancel p50 / p99 | 13.8 µs / 44.4 µs | **0.50 µs / 1.00 µs** |
| Aggressive p50 | 2.00 µs | 1.96 µs |
| Passive add p50 | 0.54 µs | 0.88 µs |

Passive adds are slower because they now pay for duplicate-id protection, tick
validation and an execution report. Cancels dominate real message traffic, so
throughput still improves 3.5×. The full simulator, including agents and
analytics, runs at about 200k events/s (`benchmarks/bench_sim.py`).

**Optional native build.** The engine (`book.py`, `order.py`, `types.py`) can be
compiled with [mypyc](https://mypyc.readthedocs.io/). This needs a C compiler:

```bash
HATCH_BUILD_HOOK_ENABLE_MYPYC=true pip install --no-binary microstructure-sim microstructure-sim

# from a checkout: build through the sdist, which compiles in a temporary copy
HATCH_BUILD_HOOK_ENABLE_MYPYC=true python -m build -o native/ && pip install native/*.whl
```

Avoid `pip install .` and `python -m build --wheel` with the hook enabled: mypyc
compiles in place and leaves `.so` files in `src/microbook/`. Those shadow the
Python sources, so an editable install would silently ignore your edits.

The code is the same and CI runs the whole test suite against the compiled
wheel, including the golden digests, so seeded results are identical. One
difference: mypyc drops class docstrings, so `help(LimitOrderBook)` is empty in a
compiled install (the documentation site has them). Best of 3 runs of the benchmark above, both at 1.0 on the same Apple M2:

| | pure Python | compiled |
|---|---:|---:|
| Throughput | 491k msg/s | **591k msg/s** |
| Passive add p50 | 0.88 µs | **0.58 µs** |
| Aggressive p50 | 1.96 µs | **1.46 µs** |
| Cancel p50 | 0.50 µs | **0.38 µs** |

The whole simulator gains only 10–20%, because agents and strategies stay
interpreted (they are meant to be subclassed). The gain is too small to justify
platform-specific wheels, so the published wheel is pure Python.

---

## Simulator

```mermaid
flowchart LR
    Q[("event heap<br/>(time, seq)")] -->|SUBMIT / CANCEL / MODIFY| B[LimitOrderBook]
    B -->|ExecutionReport + fills| S[MarketSimulator]
    S -->|portfolio, metrics| P[Portfolio / ExecutionMetrics]
    S -->|on_fill / on_report| ST[Strategies & agents]
    Q -->|SNAPSHOT → on_tick<br/>TIMER → on_timer| ST
    ST -->|Actions, delayed by latency| Q
```

- **Deterministic.** Events are ordered by `(time, seq)`, ties resolve FIFO, and
  every random stream is seeded per agent. The test suite asserts bit-identical
  reruns.
- **Strategies never touch the book.** They read it and return `Action`s; order
  messages arrive after the strategy's `latency`, while decisions use the
  then-current book. Arrival mid is recorded at *decision* time, so implementation
  shortfall includes latency.
- **Accounting.** Fills are attributed to the maker and the taker. `Portfolio`
  uses average cost with maker/taker fees. Every participant is an agent, so total
  PnL is exactly zero-sum, and that is tested.

**Market agents** (`microbook.sim.agents`, assembled by `build_market`):

| Agent | Behaviour |
|---|---|
| `FundamentalValue` | latent Gaussian random walk, optional jumps and stochastic volatility; invisible to the book |
| `NoiseTrader` | zero-intelligence population (Smith, Farmer et al., 2003): Poisson limit orders placed relative to the opposite touch, Poisson or self-exciting (`HawkesProcess`) market orders, proportional random cancellation |
| `InformedTrader` | IOC orders when the book is mispriced vs the fundamental by more than a threshold, optionally sized by the mispricing |
| `MetaorderTrader` | uninformed institutions splitting Pareto-sized orders into child market orders (Lillo, Mike & Farmer 2005); completed metaorders feed the impact analysis |

**Strategies:**

| Strategy | Idea |
|---|---|
| `MarketMaker` | symmetric quotes around mid, fixed inventory skew |
| `AdaptiveMarketMaker` | volatility-scaled spread, inventory skew, order-book-imbalance lean, hard limits |
| `AvellanedaStoikovMarketMaker` | reservation price `s − qγσ²τ` and optimal spread `γσ²τ + (2/γ)ln(1+γ/k)`, finite or rolling horizon, online σ |
| `TWAPExecutor` | time-sliced market orders; unfilled remainder rescheduled |

Market makers derive from `TwoSidedQuoter`, which rounds passively onto the grid,
never quotes through the opposite touch (post-only), and leaves unchanged quotes
alone so they keep queue priority.

### Writing a strategy

```python
from microbook import Order, Side
from microbook.sim import Action, MarketConfig, Strategy, build_market, strategy_report


class WideSpreadBuyer(Strategy):
    """Buy 5 shares whenever the spread is wider than one tick; check every 50 steps."""

    def on_start(self, now, lob):
        return [Action.timer(now + 50)]

    def on_timer(self, now, lob):
        actions = [Action.timer(now + 50)]
        spread = lob.spread()
        if spread is not None and spread > 1.5 * lob.tick_size:  # 2+ ticks, robust to float round-off
            actions.append(Action.submit(Order.market(self.next_order_id(), Side.BUY, 5), now))
        return actions


market = build_market(MarketConfig(seed=1), [WideSpreadBuyer("wsb", latency=2)], horizon=10_000)
sim = market.run(10_000)
print(strategy_report(sim, ["wsb"])["wsb"])
```

Hooks: `on_start`, `on_tick` (every `SNAPSHOT`), `on_timer`, `on_fill(now, fill, side, is_maker, lob)`
and `on_report(now, report)`. Each returns a list of `Action`s.

### Metrics

| Metric | Definition |
|---|---|
| Slippage vs arrival | fill VWAP − mid at decision time (buys; mirrored for sells), over orders with a known arrival mid |
| Spread capture | maker fills: distance from the **pre-trade** mid, per share |
| Markout @h | `side × (mid(t+h) − fill price)`, volume-weighted; its decay with *h* measures adverse selection |
| Fill ratio / participation | filled ÷ submitted; own volume ÷ market volume |
| PnL stats | final, max drawdown, per-sample PnL volatility, Sharpe (mean/std of increments × √n, not annualised) |

---

## Replaying historical data

`microbook.replay` feeds order-by-order exchange data through the matching engine.
It reads the [LOBSTER](https://lobsterdata.com) format, the standard academic
reconstruction of NASDAQ TotalView-ITCH (academic sample days are available on
request from LOBSTER).

```python
from microbook.replay import build_replay, check_reconstruction, load_lobster
from microbook.sim import AdaptiveMarketMaker, AdaptiveConfig, strategy_report

day = load_lobster("AAPL_2012-06-21_message_10.csv", "AAPL_2012-06-21_orderbook_10.csv")
print(check_reconstruction(day))  # rebuilt book vs the exchange's snapshots

mm = AdaptiveMarketMaker(AdaptiveConfig(size=50, latency=5), name="mm")
replay = build_replay(day, [mm], time_unit=1e-3)  # 1 clock unit = 1 ms
sim = replay.run()
print(strategy_report(sim, ["mm"], horizons=(100, 1_000, 10_000))["mm"])
```

- **Reconstruction.** New orders, partial cancels and deletions are applied as
  they are. An execution is replayed as an IOC from the aggressor's side, so it
  is matched by the engine's own price-time priority. Orders resting before the
  file starts are seeded as one aggregate order per level. `check_reconstruction`
  compares the rebuilt book with the recorded snapshot after every message.
- **Backtests.** Any `Strategy` trades alongside the historical flow, with its
  latency and analytics. A strategy is filled when history reaches its place in
  the queue, or when an incoming order crosses its quote. The historical book is
  then corrected, so a passive strategy with small orders leaves the recorded
  book exactly intact (tested). The flow does not react to the strategy, so
  market impact is ignored. Taking liquidity, or swallowing a whole incoming
  order, makes the rest of the replay counterfactual; `HistoricalFlow.stats`
  counts both.
- **Validation without licensed data.** `synthetic_day()` generates
  LOBSTER-format days from an independent FIFO reference model (it does not use
  the engine), and `write_lobster()` saves them. On these the reconstruction is
  exact at all levels after every message.

`examples/replay_lobster.py` runs all three steps (reconstruction, a market-maker
latency sweep, the day's stylized facts) on LOBSTER files, or on a synthetic day
if none are given.

---

## Reinforcement learning

`microbook.rl.MarketMakingEnv` is a [Gymnasium](https://gymnasium.farama.org)
environment (`pip install "microstructure-sim[rl]"`). Every `decision_interval`
steps the agent picks how many ticks behind the touch to quote on each side.
Observations are inventory, spread, book imbalance, the last mid move,
volatility and time left. The reward is the PnL change in ticks, minus an
optional quadratic inventory penalty. Quote handling is shared with the
library's market makers (post-only, queue-preserving, inventory limit), so a
policy trained here is directly comparable to them. The environment works with
any Gymnasium-compatible library.

```python
from microbook.rl import MarketMakingEnv
from microbook.sim import MarketConfig

env = MarketMakingEnv(MarketConfig.realistic(), horizon=5_000, inventory_penalty=2e-5)
obs, info = env.reset(seed=0)
obs, reward, terminated, truncated, info = env.step(env.action_space.sample())
```

`examples/rl_market_making.py` trains a 7-parameter linear policy with the
cross-entropy method (numpy only, about a minute) and evaluates it on 32
held-out seeds:

| Policy | PnL per episode ($) | Mean peak \|inventory\| |
|---|---:|---:|
| Random offsets | −5.57 ± 1.11 | 37.5 |
| Always join the touch | −11.01 ± 1.12 | 43.8 |
| Hand-written `MarketMaker` rule (shift 2 ticks against inventory) | 1.00 ± 0.07 | 6.2 |
| **Learned** | **1.10 ± 0.05** | 6.7 |

Starting from "1 tick out, no skew", the learner rediscovers the 2-tick
inventory shift and adds a strong order-book-imbalance lean and volatility
widening. Paired by seed, it is ahead of the hand-written rule by 9.8 ± 7.2
ticks, which is not a significant difference. Quoting without inventory control
loses money to informed traders.

---

## Project layout

```
src/microbook/
├── book.py               # LimitOrderBook: matching engine
├── order.py, types.py    # Order, Side, Fill, ExecutionReport, enums
├── stylized.py           # stylized facts: tails, ACFs, order-sign memory, impact
├── replay.py             # LOBSTER I/O, historical replay, reconstruction check
├── rl.py                 # Gymnasium market-making environment (optional extra)
└── sim/
    ├── simulator.py      # MarketSimulator: event loop, latency, attribution
    ├── strategy.py       # Strategy, Action, TwoSidedQuoter, MarketMaker, TWAPExecutor
    ├── strategies_mm.py  # AdaptiveMarketMaker, AvellanedaStoikovMarketMaker
    ├── agents.py         # FundamentalValue, Noise/Informed/MetaorderTrader, HawkesProcess
    ├── scenarios.py      # MarketConfig (+ realistic preset), build_market
    ├── portfolio.py      # average-cost PnL with maker/taker fees
    ├── execution_metrics.py, analytics.py, metrics.py
    └── orderflow.py      # open-loop Poisson flow (controlled tests)
examples/                 # quickstart, static_flow, compare_market_makers, stylized_facts,
                          # real_data_facts, replay_lobster, rl_market_making
benchmarks/               # bench_book, bench_sim, profile_book
tests/                    # model-based, property-based, API-snapshot and docs-snippet tests
```

## Development

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pre-commit install                               # ruff lint + format on every commit

pytest --cov                                     # tests + coverage (95% branch)
ruff check . && ruff format --check .            # lint / format
mypy                                             # strict type checking

python examples/compare_market_makers.py --plot docs/figures   # regenerate results
python examples/stylized_facts.py --plot docs/figures          # regenerate realism figure
python benchmarks/bench_book.py                                # engine benchmark
```

## Stability and versioning

<!-- --8<-- [start:stability] -->
From 1.0.0, microbook follows [Semantic Versioning](https://semver.org): a patch
release fixes bugs, a minor release adds features, and only a major release removes
or changes public API. Until 1.0.0, a minor release may break the API, and every
break is listed in the [changelog](https://github.com/Space-Paragon1/Market-Microstructure-Simulator/blob/main/CHANGELOG.md)
with what to use instead.

**The public API** is every name in `__all__` of `microbook`, `microbook.sim`,
`microbook.stylized`, `microbook.replay` and `microbook.rl`, together with the
documented parameters, attributes and return values of those names. Nothing else is
public:

- Import from the packages above, not from submodules such as `microbook.sim.agents`.
  The submodule layout can change in any release.
- Names starting with an underscore are internal.
- The text formatting of reports and tables (`format_table`, the examples' output)
  can change in any release.

`tests/test_public_api.py` pins the public names, so an accidental change fails CI.

**Deprecation.** A public name that is renamed or replaced keeps working, with a
`DeprecationWarning` that names its replacement, for at least one minor release, and
is removed only in the next major release. The changelog lists every deprecation.

**Reproducibility.** A given version, seed and configuration produces identical
fills on every supported Python, with or without the compiled build. Golden digests
in `tests/test_sim_determinism.py` check this in CI. A release that changes seeded
output (a recalibration or a bug fix) says so in the changelog. Simulated numbers
from different minor versions are therefore not guaranteed to match.

**Python versions.** The supported CPython versions are the ones tested in CI and
listed in the package classifiers. Support for a version is dropped only in a minor
release, with a changelog note.
<!-- --8<-- [end:stability] -->

## Limitations

- Single instrument, discrete integer clock, and no hidden or iceberg orders. Fees
  are per share.
- The agents are stylized and their parameters are chosen for plausible depth,
  spread and tracking. They are **not** fitted to market data, so treat the results
  as qualitative mechanisms rather than calibrated estimates.
- Pure Python (optionally compiled with mypyc): fast enough for research loops
  (hundreds of thousands of messages per second), not a production matching engine.

What is planned, and what is deliberately out of scope, is in [ROADMAP.md](ROADMAP.md).

## Contributing

Bug reports, questions and pull requests are welcome. [CONTRIBUTING.md](CONTRIBUTING.md)
covers setup, the checks a change must pass, and how to add a strategy or an agent.
Everyone taking part follows the [code of conduct](CODE_OF_CONDUCT.md); security
problems are reported privately, as [SECURITY.md](SECURITY.md) describes.

## Citing

If you use microbook in your research, please cite it. GitHub's "Cite this
repository" button reads [CITATION.cff](CITATION.cff), or use:

```bibtex
@software{umeasalugo_microbook,
  author  = {Umeasalugo, Alex Chidera},
  title   = {microbook: a price-time priority matching engine and event-driven market microstructure simulator},
  url     = {https://github.com/Space-Paragon1/Market-Microstructure-Simulator},
  version = {1.0.0},
  license = {MIT}
}
```

Cite the version you used, so others can reproduce your numbers: seeded results
are identical within a version.

## License

MIT. For education and research; it does not connect to any market.

## Guided walkthrough

Choose **Take a tour** in the header. Use Next, Back or the left and right arrow keys. Finish or Escape returns to your starting view. The nine steps use only the current page. No API key or external service is needed.

1. **Choose a side and size**. After the tour, try buying 720 shares. The first form tests one trade. The second form compares strategies over time.
2. **Set a price boundary**. A buy limit caps what you pay. A sell limit sets the lowest price you accept. A tighter limit can leave more shares unfilled.
3. **Compare the same market**. Compare orders runs both choices on the same snapshot. This tour reads your current results and leaves the inputs alone.
4. **Compare filled shares first**. Find the filled quantity on each card. A better average price can hide an unfinished order. Even a market order can run out of displayed shares.
5. **Trace each fill**. Read across a price row. Compare the available quantity with the shares taken by each order. Both start with the full book.
6. **Change market conditions**. Use this second form to test a full schedule. Keep the seed fixed when comparing runs. Paths controls how many simulated markets are averaged.
7. **Run one shared experiment**. Run experiment gives all three strategies the same paths. Immediate trades once. TWAP spreads the order across steps. Depth aware uses available size.
8. **Read the fill curve**. A higher line means more of the order has filled by that step. This chart shows one sample path. The table below averages many paths.
9. **Check the cost of speed**. Compare fill percentage with shortfall. Lower shortfall is cheaper for the same completion level. Finish the tour and try changing only the number of shares.
