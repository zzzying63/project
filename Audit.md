# SignalCheck 3.1.1 · 验收记录

## 数据完整性

截至 2026-12-24，SPY 从 2000-01-03 开始，6,786 行，109 次分红。AGG 从 2003-09-29 开始，5,848 行，279 次分红。SPX 从 2016-01-04 开始，2,761 行。各自覆盖期内，对照美股交易日历，无缺日、重复日期、空价格或非交易日。原始 SPX 中 2026-12-06 是周日，复制了前一交易日的值，已排除。

ETF 使用各自连续的完整历史数据计算两条基准为 100 的指数。价格指数为当日收盘价除以首日收盘价乘 100。复权指数以当日收盘价除以前收盘价减去当日每股分红后的余额作为增长倍数。Dividend 单位为美元每份。两条路径均由同一口径计算，按日收益对照来源复权序列，绝对误差小于 0.00001。不同快照的绝对复权价不能直接拼接。2015 年末旧 SPY 与 2025 年数据直接拼接会显示约 −14.38%，按统一口径应约为 −1.40%。

- [SPY historical observations](https://finance.yahoo.com/quote/SPY/history/) · [AGG historical observations](https://finance.yahoo.com/quote/AGG/history/) · [Cboe SPX](https://cdn.cboe.com/api/global/us_indices/daily_prices/SPX_History.csv)
- [NYSE calendar](https://www.nyse.com/trade/hours-calendars) · [exchange_calendars 4.13.4](https://github.com/gerrymanoim/exchange_calendars) generated weekday closures for 2000–2026. See data/LICENSE-calendar.txt.
- 交叉检查另参考 [SPY historical snapshot by Aliraza948](https://www.kaggle.com/datasets/aliraza948/spdr-s-and-p-500-etf-spy)。新版不拼接不同快照。自定义文件仅以美股日历作提示，不自动填补缺值。

## 2026-12-28 复核

北京时间早上 6 点复核时，最近一个已收盘的美股交易日为 12 月 24 日。三份样本合计 15,395 行，交易日、现金分配与来源一致。按项目精度逐日比对，Cboe 的 23 行微小差异在保留两位小数后全部消失。无需新增行情或插值。日历核对仅覆盖 2000–2026 年，导入范围外的数据时无法据此判断有无缺日。

## 修复与复查

- 3.0 在 100.05 连续平价的样本上错误下了 3 个 SMA 订单。新版在接近相等时精确复算均线，平价样本无交易和费用。
- CSV 的 Adjusted 标记不再当作价格。原始、复权、股息字段分别校验。每日导出包含价格序列、信号日、下期持仓、交易和费用，可逐日复算资金曲线。
- 模型设置提供实际请求测试。默认离线，不在本地模型缺失时自行改用云端。展示模型调用次数、耗时与实际摘要来源。模型文字可能误读数字，检测到不可能的多头亏损表述时改用 Python 摘要。以实算表格为准。
- 验证包含时间顺序、滚动跨期费用、末轮、未来数据扰动、缺日、股息与复权、模型异常、凭据隔离和导出。SelfTest.cmd 会运行真实离线推理。已用本机 llama.cpp 服务器进行 Chat Completions 接口实测。未使用付费 API 密钥，OpenAI、DeepSeek 及其他服务仅测试接口约定，第三方模型的服务状态需自行点击测试。
- 当前为离线历史快照，非实时行情。未计税、市场冲击及额外滑点。仅供历史研究，不提供交易建议。
