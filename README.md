# SignalCheck 3.1

[**Download the Windows x64 offline package**](https://github.com/zzzying63/project/releases/download/v3.1.0/SignalCheck-3.1.0-Windows-x64.zip) · [Release notes](https://github.com/zzzying63/project/releases/tag/v3.1.0) · [Demo guide](Demo.md)

**老师试用**　下载上方 ZIP，全部解压，双击 `Start.cmd`。点击右上角 **中文**，按 **F** 进入演示模式。默认复权 ETF 回测和本地 Qwen 均可离线使用。GitHub 自动生成的源码包不含模型和运行环境。

SignalCheck tests a moving-average strategy against a fixed rule and buy & hold on matching dates. It is a classroom research tool. Results are historical simulations, not recommendations.

![SignalCheck overview](examples/overview31.png)

## Reproduce the comparison

1. Use Windows 10 or 11 x64, preferably 8 GB of RAM and at least 3 GB of free disk space. Extract the entire release. Open `Start.cmd` and leave the console running. The app binds to 127.0.0.1 only. If a C++ runtime is missing, the release includes the optional Microsoft installer in `support`.
2. **Overview** opens on SPY. Compare the adjusted and unadjusted price bases using the selector, then restore adjusted close. The panel on the right compares buy & hold on identical dates. The gap reflects the price adjustment and compounding. It is not a cash dividend amount.
3. **Validation** shows one bar per test block. Select a bar to inspect the training scores and subsequent performance. Switch the reference from Fixed to Buy & hold. Select **Inspect weakest block** for an example of a decision that did poorly.
4. **AI stress test** investigates the fixed reference on the same dates. A model selects window, transaction cost or execution lag. Python runs the trials. This does not tune the rolling strategy on its own test results.
5. **Export** creates a standalone HTML report, daily equity and drawdown CSV, walk-forward evidence CSV, Markdown summary or full JSON. No API key field is exported. Review your question and any model text before sharing. **F** toggles a cleaner recording view. **Esc** exits it.

## What the default run shows

SPY adjusted close · 2002-08-06 to 2026-12-24 · 6,136 test returns · 5 bp per position change · 100-day SMA reference.

| Policy | Cumulative net return | Maximum drawdown |
|---|---:|---:|
| Walk-forward | 419.14% | −24.51% |
| Fixed SMA | 453.77% | −23.63% |
| Buy & hold | 1,231.53% | −55.19% |

The rolling strategy beat the fixed rule in 22 of 49 blocks but finished 34.63 percentage points behind. The number of winning blocks ignores the size of each return. Buy & hold on raw closes returned 754.44%. The displayed adjustment gap is computed before rounding.

### Validation protocol

- The default selection grid is 60, 80, 100, 120 and 140 sessions, scaled to 0.6–1.4 times the reference. Values are deduplicated, with a minimum of 10 days and a strict lower bound above the fast line for Dual SMA. A shared warm-up covers indicators and stress delays.
- Before execution at close **i**, score each candidate over 504 trailing returns ending at close **i−1**. Training simulations start in cash and include fees. Indicators may use earlier observations for warm-up. EMA uses a causal running history. Training Sharpe uses a zero risk-free rate and 252 sessions per year. Ties favor the reference, then the shorter window. Undefined Sharpes are skipped. If all are undefined the reference is used.
- Lock the winner for 126 returns, advance the training window by 126 and repeat. Orders use the prior close. A signal at t executes at t+1 and first earns the return from t+1 to t+2. The final block can be shorter. An endpoint shared by adjacent blocks is counted only once as a return. Test equity and holdings carry across boundaries and fees apply only on a change in position.
- The same out-of-sample dates, basis and costs apply to every comparator. Wealth compounds continuously. A final open position is marked to market. Cash earns zero. Taxes, extra slippage, market impact and execution at the adjusted price itself are not modeled. Adjusted prices are a historical total-return proxy, not quotes available for actual trading.
- The previous single-split method is in Settings. Its subperiods describe one continuous run with no new fitting. To reproduce the updated SPX control choose SPX, single split, 70%, SMA 100, 5 bp. The fixed net return is 63.20%.
- Trying many configurations on the same historical period still risks selection bias. The fixed-rule sensitivity score is a heuristic, not a probability. Keep a separate untouched period for any subsequent study.

## Data

| Sample | Sessions | Coverage | Available prices |
|---|---:|---|---|
| SPY · US equities | 6,786 | 2000-01-03 to 2026-12-24 | Rebased price and dividend-adjusted series |
| AGG · US bonds | 5,848 | 2003-09-29 to 2026-12-24 | Rebased price and distribution-adjusted series |
| SPX · US price index | 2,761 | 2016-01-04 to 2026-12-24 | Price index only |

[3.1 audit and sources](Audit.md) · The two ETF columns are derived performance indices starting at 100, not execution quotes. The price series scales the close by the first close. For the adjusted index each daily multiplier is the close divided by the previous close less the per-share cash distribution on the ex-date. Reinvestment is an approximation. Dividend is evidence only. The app never adds distributions to adjusted prices a second time. SPX excludes dividends. All data are offline historical snapshots. There is no automatic refresh.

For your own data, import an ascending UTF-8 CSV with unique Date values (YYYY-MM-DD) and positive Close and/or Adj Close values. Adjusted Close and Adj_Close are recognized. The default uses adjusted prices when available, for signals, returns and benchmark together. Do not add cash dividends again. Confirm your provider's adjustment convention. A maximum of 20,000 observations and 2.5 MB applies. Short samples can use shorter windows or single split.

## AI options

| Provider | Setup |
|---|---|
| Local Qwen (default) | Included in the Windows release. Grammar-constrained selection and a Python summary. No account or internet required. |
| DeepSeek | Enter a model ID and key or set `DEEPSEEK_API_KEY` before launching. |
| OpenAI | Choose a Chat Completions model and key or set `OPENAI_API_KEY`. |
| Ollama | Run a separately installed local server at `http://127.0.0.1:11434/v1` and enter an installed model ID. |
| Other compatible APIs | Set `SIGNAL_API_BASE` to a trusted HTTPS API base, usually ending in /v1. Optionally set `SIGNAL_API_MODEL` and `SIGNAL_API_KEY`. |

Use **Test model** for one real routing request with a preset question and no portfolio data. Remote tests can incur charges. The local HTTP option also works with llama.cpp via SIGNAL_LOCAL_PORT (default 11434). The optional adapters expect POST /chat/completions and a text response at choices[0].message.content. They request a JSON routing decision and a structured JSON review. A failed second stage retains the trials and labels the Python summary. Support depends on the specific model and server. Online calls may incur charges. The question, parameters, summaries and trial evidence leave the machine only for the selected network provider. The daily CSV is not submitted. Keys are not stored in browser storage. Set a custom DEEPSEEK_BASE_URL only for a trusted HTTPS endpoint.

## Development

With Python 3.12 run `python -B -X utf8 app.py`. No third-party Python packages are required. Source users need model.gguf and the engine folder from the release for offline inference. Run `python -B -X utf8 test_core.py` and add `--model` to test actual Qwen inference. The Windows bundle includes `SelfTest.cmd`. Provider contract tests use fixtures. No paid online requests are needed.

The full package includes [Qwen2.5-1.5B-Instruct Q4_K_M](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF), [llama.cpp b13171](https://github.com/ggml-org/llama.cpp/releases/tag/b13171), [CPython 3.12.10 embedded x64](https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip) and the optional Microsoft Visual C++ Redistributable. License files accompany the corresponding components.

Daily CSV gives the signal date, selected level, order (+1 buy, −1 sell), position and fee in bp at the close for the next interval. The final row has no further order. Equity at a row is before the next order.

The original v2 slides, speech and earlier examples remain in the project history and repository for reference. Use the 3.1 demo guide for this version.
