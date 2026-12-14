# SignalCheck 2.0 | DeepSeek-Powered Quantitative Backtest & Overfitting Auditor

**Course:** Software Process & Project Management (SPPM, SCUT School of Economics and Finance)  
**Topic Reference:** Theme 6 — *Automated Quantitative Strategy Backtest Reporter*

SignalCheck 2.0 is a deployable, zero-look-ahead quantitative strategy backtest and overfitting auditing application. It strictly separates **deterministic Python financial math** from **substantive LLM risk reasoning**, supporting both **DeepSeek API (2-stage routing + structured overfitting audit)** and **Local Offline Qwen2.5-1.5B-Instruct (llama.cpp)** as a zero-network classroom fail-safe.

![SignalCheck 2.0 Interface](examples/main_v2.png)

## What's New in v2.0

1. **Dual-Engine Substantive LLM Pipeline**
   - **Primary — DeepSeek API (`deepseek-chat` / `deepseek-reasoner`):** Stage 1 reads the analyst's natural-language question and 3-axis sensitivity probes to select the priority stress sweep (`WINDOW`, `COST`, or `DELAY`) with JSON rationale; Python executes the exact deterministic grid; Stage 2 sends the verified metrics and stress grid back to DeepSeek to produce a structured **Overfitting Audit Report** (risk rating, executive verdict, IS-vs-OOS diagnosis, vulnerabilities, and parameter recommendations).
   - **Offline Fallback — Local Qwen2.5-1.5B-Instruct (GGUF):** Preserves 100% compatibility with the offline Windows x64 package (`engine/llama-completion.exe` + `model.gguf`) so classroom demos never fail even without Wi-Fi.
   - **Zero LLM Math Hallucination:** Every return, drawdown, Sharpe, Sortino, Calmar, and stress-grid figure is computed deterministically in Python; the full prompt and raw LLM trace are expandable in the UI.
2. **Expanded Quantitative Depth & Overfitting Diagnostics**
   - **3 Zero-Look-Ahead Rules:** `Price vs. SMA` (default 100d), `Dual SMA Crossover` (Fast > Slow), and `Price vs. EMA`.
   - **Institutional Metrics:** Net Return, CAGR, Max Drawdown, Annualized Volatility, Sharpe, Sortino, Calmar, Orders, Exposure %, and Closed-Trade Win Rate.
   - **Composite Robustness Score (0–100):** Transparently combines window, cost, delay sensitivity, and In-Sample → Out-of-Sample Sharpe retention.
3. **Institutional Visualization & Audit Exports**
   - Synchronized **Cumulative Equity Curve (Growth of 100)** + **Underwater Drawdown Chart (%)** with hover crosshair.
   - Interactive **Stress-Test Return Bar Chart** comparing all trials against the Buy & Hold benchmark.
   - One-click exports: **Daily CSV**, **Structured Audit Report (`.md`)**, and **Full JSON** (with SHA-256 data provenance and LLM trace).

## Quick Start

1. **With System Python 3.12+ (or embedded `runtime\python.exe`):**
   - Double-click `Start.cmd` (or run `python -B -X utf8 app.py`).
   - Browser opens automatically at `http://127.0.0.1:<port>`. Close the console window to stop.
2. **Using DeepSeek API:**
   - Set environment variable `DEEPSEEK_API_KEY` *or* enter your key directly in the sidebar under **2. LLM Audit Engine**.
   - Click any quick demo pill (**Window**, **Broker Cost**, **Execution Lag**, **Overfitting Audit**) and click **Run AI Stress Test & Audit**.
3. **Offline Mode (No Internet):**
   - If using the full offline Windows x64 release package (containing `engine/` and `model.gguf`), switch Provider to **Local Qwen2.5-1.5B (Offline Fallback)**.

## Automated Verification

Run the 10-test unit suite (zero external dependencies):
```powershell
python -B -X utf8 test_core.py
```
Include `--model` if the local offline GGUF package is extracted.

## Verified Reference Numbers (Cboe S&P 500, 2016–2025, 2,514 Sessions)

Out-of-sample test period: `2023-03-02` to `2025-12-31` (711 daily returns, 5 bp one-way cost, T+1 close execution):

| Strategy Rule (100d) | Net Return | CAGR | Max DD | Sharpe | Calmar / Sortino | Orders | Robustness Score |
|---|---:|---:|---:|---:|---:|---:|---:|
| Price vs. 100d SMA (Base) | 58.24% | 17.66% | -8.49% | 1.53 | 2.08 / 2.22 | 17 | 67.4 / 100 (Moderate) |
| Price vs. 100d EMA | 51.85% | 15.96% | -9.60% | 1.38 | 1.66 / 2.00 | 19 | 87.0 / 100 (Low Risk) |
| Dual SMA (20d / 100d) | 46.56% | 14.51% | -9.31% | 1.24 | 1.56 / 1.77 | 7 | 91.9 / 100 (Low Risk) |
| Buy & Hold Benchmark | 71.85% | 21.16% | -18.90% | 1.35 | 1.12 / 2.01 | 1 | Benchmark (100% Exp.) |

## Data Provenance & Limitations

- **Default Sample:** [Cboe SPX Daily History](https://cdn.cboe.com/api/global/us_indices/daily_prices/SPX_History.csv) (`2016-01-04` to `2025-12-31`, 2,514 sessions, SHA-256 `bf26f6af7dbcd51e3188768fa59beec9cd547eb79f3d4d1ad4dc37354eb74b93`). Price index only — excludes dividends, taxes, and market impact.
- **Archived Evidence:** `examples/example_v2_deepseek.json` and `examples/main_v2.png` record verified live runs.
- Research and educational use only; historical simulations do not predict future performance.
