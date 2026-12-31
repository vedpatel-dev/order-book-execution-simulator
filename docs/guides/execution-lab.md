# Order Book Simulator research and interview walkthrough

## What the starting project already had

The archive already implemented order matching, cancel and modify behavior, market making, latency, historical replay, per-order execution metrics, and a TWAP executor. Its matching tests include a reference model. It also includes separate examples for market making, stylized facts, and reinforcement learning.

The addition is a parent-order experiment. It asks whether a simple rule based on displayed depth changes the cost and completion of a large order. It keeps the original matcher and TWAP scheduler so the fills come from the same matching logic as the rest of the simulator. The scheduler now rejects a zero or negative tick interval at construction.

## Why this design

- **Execution cost has a timing tradeoff.** Almgren and Chriss frame liquidation as a tradeoff between execution costs and the risk of waiting. That motivates comparing immediate execution and slicing. This experiment implements simple schedules and measures the tradeoff directly. [Optimal Execution of Portfolio Transactions](https://static1.squarespace.com/static/5df018ec4c9d61288094246c/t/5e39db229a16b072d97fce9b/1580849954431/Optimal%2BExecution%2Bof%2BPortfolio%2BTransaction%2B_%2BAlmgren%26Chriss%2B1999.pdf)
- **A quote only covers the shares displayed at that price.** CME's cost-to-trade methodology walks successive levels for larger sizes. The simulator does the same through actual matching. Cont, Kukanov, and Stoikov connect observed order flow and price changes to market depth. Here depth is an input to sizing. The model leaves future prices independent of our orders. [CME Liquidity Tool methodology](https://www.cmegroup.com/education/articles-and-reports/understanding-the-cme-liquidity-tool-methodology) · [The Price Impact of Order Book Events](https://arxiv.org/abs/1011.6402)
- **Measure the full order.** Implementation shortfall compares a paper execution at the decision price with the actual result. The cost here includes fills, fees, and a mark for unfilled shares. Showing completion alongside cost makes the comparison easier to interpret. [Perold, The Implementation Shortfall](https://www.degruyterbrill.com/document/doi/10.1515/9781400829408-014/html) · [Transaction Cost Analysis A–Z](https://caceis.cld.bz/Transaction-Cost-Analysis-A-Z/30/)
- **Compare schedules on the same path.** If one strategy happens to draw a cheaper market in a separate run, the result can confuse path differences with policy differences. Using the same price and liquidity inputs lets us form a cost difference per path. [Glasserman and Yao, Common Random Numbers](https://business.columbia.edu/sites/default/files-efs/pubfiles/4261/glasserman_yao_guidelines.pdf)
- **Make the experiment easy to defend.** Jane Street emphasizes foundational problem solving, probability, coding, and data analysis. Citadel highlights programming, research, and discussion of past projects. Reddit discussions give mixed accounts of the hiring value of side projects. These informed the scope of the demo and walkthrough. [Jane Street trading interviews](https://www.janestreet.com/trading-interviews/) · [Citadel campus quant research interviews](https://www.citadel.com/careers/career-perspectives/our-quantitative-research-interview-process/) · [Discussion on projects for quant roles](https://www.reddit.com/r/quant/comments/1b81lsq) · [Discussion on coding projects for internships](https://www.reddit.com/r/quantfinance/comments/1en73n5)

## How a trial works

1. Generate 24 book snapshots around a midprice, starting at $100. There are five levels per side at one cent per tick. Depth is drawn independently on each side.
2. In **Steady liquidity**, the midpoint takes small random steps and each level displays 35 to 125 shares. **Liquidity shock** widens the spread and cuts depth to 8 to 28 shares at steps 9 through 17. It also increases price noise. **Rising price** adds a two-tick drift per step to the steady model.
3. Run each policy against a fresh copy of the same snapshot. **Immediate** sends once at arrival. **TWAP** sends roughly remaining shares divided by remaining steps and carries forward unfilled quantity. **Depth aware** sends up to one third of the displayed shares at the nearest two prices on the side it trades against, with a minimum slice of one share when shares remain. TWAP and depth aware try all remaining shares on the final step.
4. Book fills use price priority. A market order can consume several price levels. When book depth runs out, the remainder of the child order expires.

The one-third fraction is an illustrative fixed rule. It was chosen to keep the sizing rule simple and uses only the current snapshot. Day-to-day robustness can be explored by changing the seed and order size. The scenario parameters are synthetic.

## Cost arithmetic

Use `s = +1` for a buy and `s = -1` for a sell. Let `M0` be the midpoint at the parent-order arrival, `Mt` the current midpoint, `MT` the final midpoint, `B` the best opposite quote before a child order, and `P` the actual fill price. Multiply the first three terms by the size of each fill and sum over fills.

| Component | Dollar calculation |
| --- | --- |
| Timing | `s * (Mt - M0) * filled shares` |
| Spread | `s * (B - Mt) * filled shares` |
| Depth | `s * (P - B) * filled shares` |
| Fees | `$0.002 * all filled shares` |
| Unfilled | `s * (MT - M0) * leftover shares` |

The first three terms add to the signed fill cost relative to arrival. Divide the total dollar cost by requested shares times `M0` and multiply by 10,000 to get basis points. When the market moves in your favor, a timing or unfilled term can be negative. The unfilled term is a mark at the deadline and does not execute shares.

For each path, the dashboard subtracts TWAP's shortfall from the other policy's shortfall. It shows the mean difference and the normal approximation `mean ± 1.96 * sample standard deviation / sqrt(number of paths)`. The interval covers Monte Carlo uncertainty inside this model. It does not measure real market uncertainty or include adjustments for comparing several strategies and scenarios.

## How to explain the limits

- A fresh book each step assumes full refresh. Orders eat depth within the current step. They have no effect on later books or on the reference price.
- The experiment uses market orders only. It leaves out passive orders, queue waiting, latency, exchange fees beyond the flat assumption, and market reactions.
- The shock makes spread, depth, and price noise change together. The default case measures the combination. It does not identify each factor's independent effect.
- The strategies have different completion rates. A cheap schedule with few fills may fail the order's actual goal. A realistic follow-up would add a completion constraint or an agreed cost for residual execution.
- A natural research extension is replaying timestamped book data and calibrating spread, depth, and replenishment on a separate period. The inherited replay module is an entry point. Passive fill modeling would require careful assumptions about queue position.

## How Test an order works

The single order demo compares a market order and an immediate-or-cancel limit order. A market order takes available shares from the best price outward. The limit matches only at its price or better and cancels anything left over. At the best quote, the limit gets at most the quantity sitting at that price. This demonstrates the price-versus-completion tradeoff using the same rules for a buy and a sell. [SEC order types](https://www.investor.gov/introduction-investing/general-resources/news-alerts/alerts-bulletins/investor-bulletins-14) · [Nasdaq market model](https://www.nasdaq.com/docs/2024/08/27/NEQD-Market-Model-3.1.5.pdf)

Both orders see the same selected book from the experiment's sample path. Each receives its own copy, so the first order cannot consume liquidity from the second. The table comes from matching-engine fill reports. The average price is the sum of price times shares divided by filled shares. A zero-fill order has no average price. This is a snapshot of displayed liquidity. It does not model latency, hidden orders, fees, or a limit order waiting in the queue. [CME cost-to-trade methodology](https://www.cmegroup.com/education/articles-and-reports/understanding-the-cme-liquidity-tool-methodology)

For quant research, the controlled comparison gives you a specific hypothesis to test by varying order size, available depth, and the price limit. For quant development, the example gives you an execution report you can trace from the order through the matching engine to the UI, with tests for price boundaries, empty books, and share accounting. [Jane Street quantitative research internship](https://www.janestreet.com/join-jane-street/position/8474416002/) · [Citadel Securities engineering](https://www.citadelsecurities.com/careers/career-perspectives/engineering-the-systems-behind-modern-market-making/)

## Where to start reading the code

1. `src/microbook/execution_study.py` generates snapshots, sends orders, and scores fills.
2. `src/microbook/sim/strategy.py` implements the reused TWAP scheduler.
3. `tests/test_execution_study.py` contains hand-calculated buy, sell, depth, and partial-fill examples.
4. `src/microbook/trade_demo.py` compares the two single orders and summarizes the fills.
5. `tests/test_trade_demo.py` checks the match results and browser form, including a buy or sell exactly at the limit.
6. `app.py` reads the form, summarizes repeated trials, and exports the underlying rows.

For an interview walkthrough, start with a five-share buy with three shares at the best ask and two at the next price. Explain why the first three shares pay only the spread component and why the last two add a depth cost. Then show what changes if the order still has shares left at the deadline. Use the 720 and 2,400 share runs to discuss the difference between lower shortfall and a viable execution schedule.
