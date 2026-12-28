# SignalCheck

用历史数据比较三种做法：固定用一条均线、定期用过去的数据重选均线，以及一直持有。你可以在相同日期、相同价格口径下，查看每种做法赚了多少、期间最多跌了多少。SignalCheck 不提供实时行情、实时交易信号或投资建议。

**[下载 Windows x64 完整离线包（v3.1.1）](https://github.com/zzzying63/project/releases/download/v3.1.1/SignalCheck-3.1.1-Windows-x64.zip)** · [快速开始 / Quick start](QuickStart.txt) · [演示 / Walkthrough](Demo.md)

1. **打开。** Windows 10/11 x64：将 ZIP **全部解压**，双击 `Start.cmd`。浏览器会打开本机页面，运行期间请保留命令行窗口。无需另装 Python，也不用注册账号。建议至少 8 GB 内存、3 GB 可用磁盘。
2. **读懂第一张图。** 点击右上角「中文」。默认样本是 SPY（美国股票 ETF），使用计入分红调整的价格。先比较三条收益曲线，再切换到回撤，看看每种策略从高点最多跌了多少。在「验证明细」点一个区间，可以看到当时为何选中某个窗口，以及它后来的表现。
3. **换一个假设。** 在「AI 压力测试」试试「如果交易成本更高呢？」。本地 Qwen 选择测试方向，Python 重算固定策略并汇总结果；它不会预测未来收益。完成后可导出离线 HTML 报告，或用 CSV、Markdown、JSON 复核、分享结果。

![三种策略在同一历史区间的收益曲线 / Comparison of the three historical strategies](examples/overview31.png)

### 样本覆盖哪些日期？

下表是原始数据范围。程序会先用一段历史计算均线和选择参数，所以收益曲线从较晚的日期开始。样本不会自动更新。

| 样本 / Sample | 起止日期 / Dates | 读图提示 / Interpretation |
|---|---|---|
| SPY · 美国股票 ETF | 2000-01-03 – 2026-12-24 | 复权计入分红 / Adjusted for dividends |
| AGG · 美国债券 ETF | 2003-09-29 – 2026-12-24 | 复权计入分配 / Adjusted for distributions |
| SPX · 标普 500 价格指数 | 2016-01-04 – 2026-12-24 | 不含分红 / Price only |

两只 ETF 都以首日 100 为起点。想看分红的影响，可在同一只 ETF 上切换「复权收盘价」和「原始收盘价」，保持其他设置不变。数值表示相对变化，不能当作美元成交价。

**自己的数据与隐私。** 支持 UTF-8 CSV，包含 `Date` 和 `Close` 或 `Adj Close`；日期按 `YYYY-MM-DD` 升序排列且不能重复。默认回测及本地 AI 均可离线使用。只有主动选择云端服务时，问题与分析摘要等信息才会发送到所选服务，可能收费；不会上传逐日 CSV。分享报告前请检查其中的问题和模型文字。

**该下载哪个文件？** 请选择上方的 `SignalCheck-3.1.1-Windows-x64.zip`，内含本地 Qwen 和运行环境。GitHub 自动生成的 Source code 压缩包仅供开发者使用。

**v3.1.1 更新**　修正参数后保留已选的价格口径，防止重复提交模型请求，补充交易日历覆盖范围提示，并改进模型连接测试和 HTML 报告。[查看与 v3.1.0 的差异](https://github.com/zzzying63/project/compare/v3.1.0...v3.1.1)

## English

Compare a fixed moving average, a rule that periodically selects its window from earlier data, and buy & hold. The chart uses the same dates and price basis for all three. Switch from return to drawdown to see how far each fell from its previous peak. These are historical simulations, not forecasts or trading recommendations.

- **Start:** Download the Windows x64 offline package above, extract every file, and double-click `Start.cmd`. Keep its console open; close it to stop. The interface opens in your browser on your own computer.
- **Explore:** Start with SPY on **Overview**, then select a block in **Validation** to compare the training decision with what happened next. **AI stress test** asks a local model which assumption to vary; Python calculates the results. Use **Export** for offline HTML, CSV, Markdown or JSON.
- **Bring your own data:** Import an ascending UTF-8 CSV with unique dates and a positive close or adjusted close. Samples are offline snapshots; the app does not fetch live prices. Cloud AI is optional and may incur charges. It receives the question and summarized evidence, not the daily CSV.

The table above shows the full date ranges. Both ETFs start at 100. Their adjusted series include distributions. No dividends are added a second time. The chart starts after the initial training period. For optional model setup and troubleshooting, see [Quick start](QuickStart.txt).

Choose **SignalCheck-3.1.1-Windows-x64.zip** for the local model and runtime. The source archives are for development. This patch keeps the selected price basis after correcting invalid settings, prevents duplicate model requests and improves calendar warnings, connection tests and HTML reports.

## 方法、验证与旧版本 / Methods, verification and history

- [方法、数据口径、默认结果与开发者运行说明 / Methods, data, reference results and development](docs/Methods.md)
- [v3.1.1 数据来源与审计记录 / Data sources and audit](Audit.md)
- [早期设计存档 / Original brief](docs/history/v1-project-brief.md) · [v3.0 界面 / Earlier interface](https://github.com/zzzying63/project/blob/v3.0.0/examples/overview30.png)
- [历史发行版 / Previous releases](https://github.com/zzzying63/project/releases) · [比较 v3.0 与 v3.1 的更改 / Compare v3.0 and v3.1](https://github.com/zzzying63/project/compare/v3.0.0...v3.1.0)

The fixed and rolling rules can both lose money. Adjusted prices approximate reinvestment; actual fills, taxes, market impact and additional slippage are not modeled. Trying many settings on the same sample can make a rule look better than it is.
