# SignalCheck 2.1

[**Download the Windows x64 offline package**](https://github.com/zzzying63/project/releases/download/v2.1.0/SignalCheck-2.1.0-Windows-x64.zip) · [Release notes](https://github.com/zzzying63/project/releases/tag/v2.1.0)

**老师试用**　下载上面的完整 ZIP，全部解压并双击 `Start.cmd`。保持默认的 **Local Qwen**，点击 **Run AI stress test**。无需注册、API 密钥、Python 安装或联网。GitHub 自动生成的 Source code 归档仅适合开发，不含模型和运行环境。

## Classroom demo

1. Extract the entire release ZIP on Windows 10/11 x64. Allow 3 GB of free disk space and preferably 8 GB of RAM. Double-click `Start.cmd`. Leave the console open. If the browser does not open, use the local URL displayed in the console.
2. The sample loads automatically. Click **Run AI stress test** with the default question. Look for the window sweep and compare the 60-day and 100-day results.
3. Click **Broker Cost** or **Execution Lag** and run again. The model reads the question and measured sensitivities to select a test. Python reruns that grid with fixed evaluation dates.
4. Expand **Performance across consecutive test periods** to see when the selected rule beat the benchmark. Export the results as CSV, Markdown or JSON. Close the console to stop the app.

The full ZIP includes Python, llama.cpp, Qwen, the sample data and an optional signed Microsoft runtime installer for computers missing the C++ runtime. Run `SelfTest.cmd` for diagnostics. The app listens on 127.0.0.1 only.

## What changed since 2.0

- Local Qwen is the default in the full package, including after reset. The optional DeepSeek workflow still uses two stages. If the second stage fails, the app labels the Python summary and preserves the calculated trials.
- The comparison table uses the same dates, delay and fees for each rule and the benchmark. Subperiods divide one continuous test into up to four blocks of at least 40 returns. Positions carry over. These are descriptive comparisons, not independently trained models.
- Dual SMA trials keep the fast window fixed and omit invalid shorter windows. Win rate includes both entry and exit costs. Flat or inactive strategies receive no robustness rating.
- Changing the question clears outdated AI results. Invalid uploads disable exports. The input digest uses UTF-8 file contents including the original line endings.
- The original 2.0 slides, speech and historical examples remain in the repository. They describe the prior version.

## Two analysis modes

**Local Qwen.** The bundled model classifies the research question into WINDOW, COST or DELAY. Python calculates every trial and builds a structured, rule-based summary. Model decisions can differ from the independent numerical ranking. This is a focused review tool, not general chat.

**Optional DeepSeek.** Select the online provider and supply your own key in the local form or via `DEEPSEEK_API_KEY`. This sends your question, summary measures and trial results to the selected API and can incur charges. Raw CSV rows stay on the computer. The model selects a test and then writes a structured audit. Review its claims against the table. The online mode uses the [DeepSeek API](https://api-docs.deepseek.com/quick_start/pricing/). Configure `DEEPSEEK_BASE_URL` only on the server and only for a trusted HTTPS endpoint. Never commit a key.

## Data and interpretation

The included [Cboe SPX price series](https://cdn.cboe.com/api/global/us_indices/daily_prices/SPX_History.csv) covers 2,514 sessions from 2016-01-04 to 2025-12-31. The price index excludes dividends. To use another series, import UTF-8 CSV with ascending unique Date (YYYY-MM-DD) and positive Close values. Maximum 20,000 rows and 2.5 MB. Validate the provenance and adjustment method of external prices independently.

The strategy observes the close on day t and executes at the next close. At the default 100 days, 5 bp one-way cost and 70% early split, the test runs from 2023-03-02 through 2025-12-31. Cash earns zero. The illustration omits additional slippage, taxes and market impact.

| Rule | Cumulative net return | Max drawdown | Sharpe | Orders |
|---|---:|---:|---:|---:|
| Price vs. 100-day SMA | 58.24% | −8.49% | 1.53 | 17 |
| Price vs. 100-day EMA | 51.85% | −9.60% | 1.38 | 19 |
| Dual SMA 20/100 | 46.56% | −9.31% | 1.24 | 7 |
| Buy and hold | 71.85% | −18.90% | 1.35 | 1 |

The sensitivity score is a project heuristic, not an overfitting probability. Avoid selecting parameters on a period intended for evaluation. Historical results do not predict future returns.

## Development and verification

The Python backend uses the standard library. With Python 3.12 run `python -B -X utf8 app.py`. The source checkout supports the baseline and optional online provider. For local AI, use the release bundle or place the model at `model.gguf` and the Windows CPU engine under `engine/`. Run `python -B -X utf8 test_core.py` and append `--model` to include real local inference. DeepSeek response tests use fixtures and make no billed calls.

The offline release includes [Qwen2.5-1.5B-Instruct Q4_K_M](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF) under Apache 2.0, [llama.cpp b13171](https://github.com/ggml-org/llama.cpp/releases/tag/b13171), [CPython 3.12.10 embedded x64](https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip) and the optional [Microsoft Visual C++ Redistributable](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist). See the license files in the bundle. The Python path file includes the project root.

Software Process & Project Management · Theme 6 · Research and educational use only.
