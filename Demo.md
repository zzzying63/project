# SignalCheck 3.1.1 · 90 秒操作演示 / 90-second walkthrough

开始前双击 Start.cmd，使用默认 SPY、Adjusted close、100 天 SMA、单边 5 基点。建议浏览器最大化。右上角可以切换中英文。F 键隐藏设置和导出，再按一次恢复。如果录屏或分享，请勿展示密钥。以下数字只对应默认历史样本。

## 0–20 秒　Overview 总览

**镜头**　把鼠标沿图表移动，点击 Drawdown，再切回 Return。

“我们关心的是，用过去的数据不断调整均线，会不会比始终使用 100 天均线更好？绿色是滚动选参，紫色是固定参数，橙色是买入持有。在这段样本里，滚动策略最大回撤约 24.51%，买入持有约 55.19%，但前者累计收益更低。”

“Does updating the moving average outperform a fixed 100-day rule? Green shows rolling selection, purple shows the fixed rule and orange shows buy and hold. In this period the rolling strategy had a smaller drawdown, but earned a lower total return.”

## 20–38 秒　调整价格口径

**镜头**　退出演示模式，指向右下角的 Price basis。切换至 Close，再恢复 Adjusted close。

“同样的 SPY、同样的日期和费率，只看原始价格，买入持有收益约 754%。用计入分红调整的价格，约为 1,232%。所以我们统一信号和收益的价格口径。”

“On the same dates, buy and hold returned about 754 percent on raw closes and 1,232 percent on adjusted closes. We use one price basis for both signals and returns.”

## 38–66 秒　Validation 滚动前向验证

**镜头**　保持 Fixed，点击 Inspect weakest block，指向左边训练评分和右边测试结果。

“我们用过去 504 个交易日的净收益选出夏普比率最高的窗口，再锁定 126 个交易日。这里训练期选出 60 天，接下来的收益是 8.17%，固定策略同期为 15.70%。滚动策略在 49 轮中赢了 22 轮，累计落后约 34.63 个百分点。”

“We rank windows by net Sharpe over the previous 504 sessions, then lock the winner for 126 sessions. The 60-day rule earned 8.17 percent compared with 15.70 percent for the fixed strategy. Rolling selection won 22 of 49 blocks and finished 34.63 percentage points behind.”

## 66–90 秒　AI stress test 与导出

**镜头**　选择 Trading costs，点击 Run AI test。等待表格出现，最后导出 Offline report。

“本地 Qwen 根据问题选取压力测试，Python 重算固定策略的每组交易成本，滚动验证结果保持不变。整个流程离线可用。导出 HTML 后，对方不用安装程序也能打开图表。要复核每轮如何选参，可导出验证明细 CSV。”

“Local Qwen selects the stress test. Python recalculates the fixed rule under different trading costs, leaving the rolling results intact. The demo runs offline. We can share the chart as HTML and inspect each selection in CSV.”

如果设备较慢，等待推理完成后再继续。模型可能选择不同的测试方向，以界面实际显示为准。历史模拟不能预测未来表现。
