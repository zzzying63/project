# SignalCheck 2.0 — 英文双人 Pre 逐字稿与现场演示脚本

- **课程**：Software Process & Project Management (SPPM)
- **小组**：Group 2（Hongxin He, Yiming Fang, Ying Zhang, Zirui Guo, Jiarui Wu）
- **主讲人数**：2 人（**Speaker A** 负责 Slide 1–5，约 **3 分 15 秒**；**Speaker B** 负责 Slide 6–10 含现场软件演示，约 **3 分 20 秒**）
- **总时长目标**：**6 分 35 秒**（精准落在老师要求的 **5–8 分钟** 黄金区间内，之后进入 2–4 分钟 Q&A）
- **语速建议**：约 130–145 词/分钟（自然、清晰、有停顿，不要赶）

---

## ⏱️ 全场节奏总览

| 页码 | 讲者 | 时间段 | 耗时 | 关键动作 / 提醒 |
|---|---|---|---:|---|
| Slide 1 | **Speaker A** | 0:00 – 0:25 | 25s | 开场提问钩子（58.24% 可信吗？） |
| Slide 2 | **Speaker A** | 0:25 – 1:05 | 40s | 联系课程案例（+60% / >70%）与 FINRA/QuantConnect |
| Slide 3 | **Speaker A** | 1:05 – 1:45 | 40s | 点出三类角色、U1–U5 P0 需求与 Depth-over-Breadth 边界 |
| Slide 4 | **Speaker A** | 1:45 – 2:30 | 45s | 指向 4 层架构：Python 零幻觉 + DeepSeek 双阶段 + 离线兜底 |
| Slide 5 | **Speaker A** | 2:30 – 3:15 | 45s | 解释 T+1 防偷看未来、3 种规则对比，自然交棒给 Speaker B |
| Slide 6 | **Speaker B** | 3:15 – 4:30 | 75s | **切到真实运行软件现场演示**（导入 CSV → 水下回撤 → DeepSeek 审计） |
| Slide 7 | **Speaker B** | 4:30 – 5:15 | 45s | 切回 PPT，讲清 Stage 1 路由 + Stage 2 五段式过拟合诊断 |
| Slide 8 | **Speaker B** | 5:15 – 5:55 | 40s | 指向柱状图：60 日掉 21.89 个百分点，不能事后挑 140 日 |
| Slide 9 | **Speaker B** | 5:55 – 6:20 | 25s | 结合 CH1–CH4 讲 3 个 Sprint、10 项测试与真实缺陷修复 |
| Slide 10 | **Speaker B** | 6:20 – 6:40 | 20s | 总结风险收益权衡 + 12/28 报告计划，邀请老师提问 |

---

## 🎤 Part 1: Speaker A（Slides 1–5，约 3 分 15 秒）

### Slide 1 — Title & Team Cover（0:00 – 0:25，25 秒）
> 【动作】全员站到讲台前，微笑面向老师和同学，语速稳健。

"Good morning [or afternoon], Professor and classmates. We are **Group 2**, and today we are excited to present **SignalCheck 2.0** — a DeepSeek-powered quantitative strategy backtest and overfitting auditor.

Let me start with one simple question: our 100-day moving average strategy earned **58.24 percent** in a historical test. Should an investor trust that number? To answer that, we built a working FinTech software tool that stress-tests every assumption behind a backtest. I will cover our motivation, design, and methodology, and then my teammate will run our live demo and walk through the quantitative evidence and Agile delivery."

---

### Slide 2 — Industry Context & Problem Statement（0:25 – 1:05，40 秒）
> 【动作】翻到第 2 页，先指左侧课程案例，再指右侧行业痛点。

"Our project builds directly on the course case study of leading Chinese quantitative institutions. Since 2023, top quant firms have progressed through three phases — from proof-of-concept text trials to production LLM trading and risk systems. Using **DeepSeek**, they shortened strategy research cycles from weeks to days, expanded risk monitoring coverage by **60 percent**, and improved unstructured data efficiency by over **70 percent**.

Within this landscape, we chose **Theme 6: Automated Quantitative Strategy Backtest Reporter**. Why? Because **QuantConnect's** research guide warns that repeatedly tuning parameters on the same history causes severe overfitting, while **FINRA's 2026 oversight report** emphasizes that financial firms must pair AI outputs with strict human review.

SignalCheck 2.0 solves this exact gap: **Python** guarantees 100 percent deterministic financial math, while **DeepSeek** diagnoses overfitting risk in structured natural language."

---

### Slide 3 — Product Vision & User Requirements（1:05 – 1:45，40 秒）
> 【动作】翻到第 3 页，用手势扫过左侧三个 Persona 和右侧 Backlog 表。

"Applying **Stakeholder Analysis** from Chapter 1 and **Agile User Stories** from Chapter 3, we designed SignalCheck 2.0 around three personas: the **Quant Researcher**, the **Risk Reviewer**, and our **Course Product Owner**.

On the right is our MoSCoW-prioritized Product Backlog. Stories **U1 through U5** are P0 must-haves, all completed and verified: importing custom CSV files without coding, comparing moving average rules with zero look-ahead bias, running natural-language DeepSeek stress tests, inspecting the full prompt audit trail, and exporting reproducible evidence.

Following the principle of **depth over breadth**, we deliberately kept live brokerage execution and price forecasting out of scope, and deferred rolling walk-forward testing (**U6**) to our post-presentation roadmap."

---

### Slide 4 — System Architecture & DeepSeek 2-Stage Pipeline（1:45 – 2:30，45 秒）
> 【动作】翻到第 4 页，顺着从左到右 4 个架构框讲解。

"Here is our four-layer system architecture, designed around one strict engineering rule: **zero LLM math hallucination**.

First, the **Data Layer** validates real daily CSV files with SHA-256 provenance checks. Second, our **Python Quant Core** computes three strategy rules, ten institutional metrics, and initial three-axis sensitivity probes.

Third is our **Dual-Engine LLM Layer**. In primary mode, **DeepSeek** executes a substantive two-stage pipeline: in **Stage 1**, it reads the analyst's question and sensitivity probes to select the right stress-test grid in JSON; Python then computes the exact grid; in **Stage 2**, DeepSeek receives those verified numbers to generate a structured overfitting audit report.

And for classroom reliability, we also retain a **local offline Qwen 1.5B engine** as a zero-network fail-safe."

---

### Slide 5 — Data Provenance & Zero-Bias Methodology（2:30 – 3:15，45 秒）
> 【动作】翻到第 5 页，重点指出时间轴和底部对比表，最后眼神看向 Speaker B 交棒。

"All baseline results use **2,514 authentic Cboe S&P 500 daily closes** from 2016 to 2025. Because this is a price index, returns exclude dividends — a boundary we clearly document.

To eliminate **look-ahead bias**, signals observed after close *t* are executed at close *t+1*, earning only the return from *t+1* to *t+2*. Both the strategy and Buy & Hold pay **5 basis points** per order. After warm-up, we split chronologically 70/30, giving **711 out-of-sample sessions** from March 2023 to December 2025.

Looking at the table below, all three supported rules — **SMA, EMA, and Dual SMA** — cut Buy & Hold's **-18.90 percent** drawdown roughly in half. The 100-day SMA achieved the highest **Sharpe ratio of 1.53** and **Calmar ratio of 2.08**.

Now, I will hand over to my teammate for our live software demonstration."

---

## 🎤 Part 2: Speaker B（Slides 6–10，约 3 分 20 秒）

### Slide 6 — Live Software Demonstration（3:15 – 4:30，75 秒含切屏实操）
> 【动作】先在 Slide 6 说两句开场，立刻 `Alt + Tab` 切换到已经通过 `Start.cmd` 打开的 **SignalCheck 2.0 浏览器窗口**。
> 【提前准备】上台前先双击 `Start.cmd` 打开界面，确认顶部绿色徽章显示 `DeepSeek Key Ready`。

"Thank you. Let me now show **SignalCheck 2.0** running live on our laptop.

*(【切屏到浏览器】)*
Notice the top bar confirms **DeepSeek API is ready** alongside our zero-look-ahead Python core. Let's click **Import daily CSV** and load the authentic **SPX_2016_2025.csv** dataset.

*(【动作：导入 `data/SPX_2016_2025.csv`，等待 0.5 秒指标刷新】)*
Immediately, our six KPI cards display the out-of-sample trade-off: **58.24 percent** net return versus **71.85 percent** for Buy & Hold, while **maximum drawdown drops sharply from -18.90 percent to -8.49 percent**, lifting the Sharpe ratio to **1.53**. On the far right, our transparent **Composite Robustness Score** is **67.4 out of 100**, flagging Moderate Overfitting Risk.

*(【动作：把鼠标移到 2025 年 4 月波谷位置，触发双图联动悬停提示】)*
Look at the **Underwater Drawdown chart** right below the equity curve — during the April 2025 selloff, when the index plunged nearly 19 percent, the 100-day rule stayed safely in cash.

*(【动作：点击左侧快速问题胶囊 `Window`，再点击绿色按钮 `Run AI Stress Test & Audit`】)*
Now let's click **Run AI Stress Test & Audit**. DeepSeek analyzes our question and the initial sensitivity probes, selects the **WINDOW** stress sweep, triggers Python to compute all nine moving-average windows, and generates this structured **Overfitting Audit Report** — complete with an executive verdict, vulnerabilities, recommendations, a visual bar chart, and an expandable **Full LLM Prompt Trace** at the bottom. Users can also export Daily CSV, JSON, or a Markdown audit report in one click.

*(【切回 PPT Slide 7】)*"

---

### Slide 7 — Substantive LLM Integration（4:30 – 5:15，45 秒）
> 【动作】翻到第 7 页，左边点出三轴探针数字，右边点出五段式诊断结构。

"Let's zoom in on why our LLM integration is **substantive**, not a decorative chatbot.

In **Stage 1**, Python runs three single-variable probes: shifting the window drops return by **13.09 percentage points**, raising cost by 10 basis points drops it by **2.67**, and adding a one-day delay drops it by **0.79**. DeepSeek weighs both the analyst's natural-language question and these numeric scores to dispatch the right stress test.

In **Stage 2**, DeepSeek interprets the verified Python grid and In-Sample versus Out-of-Sample metrics — noting that Sharpe actually rose from 0.53 early to 1.53 in test — to deliver a structured five-part audit: risk rating, executive verdict, IS-to-OOS diagnosis, quantified vulnerabilities, and actionable recommendations."

---

### Slide 8 — Quantitative Evidence & Multi-Axis Sensitivity（5:15 – 5:55，40 秒）
> 【动作】翻到第 8 页，手指指向红色最矮柱子（60d）和最右柱子（140d）。

"Here is the quantitative evidence from the nine-window sweep over identical test dates.

Shortening the moving average from 100 days to **60 days** slashes net return by **21.89 percentage points** — from 58.24 percent down to **36.35 percent** — confirming that parameter choice is our largest fragility. Across the other two axes, raising broker costs to 55 basis points cuts return by **12.93 percentage points**, and a T+3 delay cuts it by **13.62 percentage points**.

Notice one critical insight: even the best-performing **140-day window** earned 63.45 percent, still below Buy & Hold — and picking 140 days after seeing this chart would turn a robustness test into **selection bias**."

---

### Slide 9 — Scrum Agile Delivery, QA & Risk Management（5:55 – 6:20，25 秒）
> 【动作】翻到第 9 页，简明有力，突出课程理论落地。

"From a **Software Process and Project Management** perspective, we delivered SignalCheck 2.0 across **three one-week Scrum sprints** totaling **24 story points**, following daily stand-ups, Kanban WIP limits, and a strict **Definition of Done** backed by **10 automated unit tests**.

Our Risk Register reflects real engineering lessons: when QA revealed that a broad prompt could cause the small model to miss the largest loss, we added an **independent numeric ranking check** alongside the LLM's decision, and paired DeepSeek with an offline Qwen fallback to eliminate classroom network risk."

---

### Slide 10 — Conclusions, Limitations & Q&A（6:20 – 6:40，20 秒）
> 【动作】翻到第 10 页，语气温和自信，结束时全员微微鞠躬致谢。

"To conclude: our 100-day strategy offers a clear **drawdown-versus-return trade-off**, and combining deterministic Python backtesting with substantive **DeepSeek** auditing gives investors an honest, reproducible risk check.

We remain transparent about our boundaries — price-index data excludes dividends, and parameters must be frozen before fresh testing. Following your feedback today, we will add rolling walk-forward validation and dividend-adjusted ETFs for our **December 28 final report**.

Thank you very much! We are now ready for your questions."

---

## 🛡️ 强制 2–4 分钟 Q&A 高频问题速查卡（中英对照）

### Q1: Why use DeepSeek if Python can already rank the sensitivity losses?
> **中文思路**：Python 只能机械排最大跌幅，但风控复核人常针对特定假设（手续费/延迟）提自然语言问题，且需要结合样本内外退化给出结构化过拟合诊断与改进建议。
- **英文回答**：
  "A Python ranking only tells you which probe lost the most. In real risk reviews, analysts ask targeted questions about broker fees or execution lag, and need a structured narrative diagnosing In-Sample versus Out-of-Sample stability and parameter discipline. DeepSeek handles intent routing and structured risk diagnosis, while Python guarantees 100 percent exact arithmetic."

### Q2: Why do you keep local Qwen2.5-1.5B alongside DeepSeek?
> **中文思路**：DeepSeek 是主引擎，离线 Qwen 是工程容灾（防止教室断网导致软件不可用）。
- **英文回答**：
  "DeepSeek API is our primary substantive LLM engine as recommended by the course. We kept local Qwen2.5-1.5B via `llama.cpp` as a zero-network fail-safe, so the software stays fully deployable and reliable even if classroom Wi-Fi fails."

### Q3: How do you guarantee there is no look-ahead bias in your backtest?
> **中文思路**：`t` 日收盘看信号，`t+1` 日收盘成交，从 `t+1` 到 `t+2` 才开始计收益，且写了手算单元测试锁死。
- **英文回答**：
  "Our rule observes the closing price on day *t*, executes at the next close *t+1*, and only earns the return from *t+1* to *t+2*. We enforce this with a hand-checkable unit test fixture (`test_trade_timing`) in `test_core.py` that blocks any release if violated."

### Q4: Does the 60-to-140-day sweep prove the 100-day strategy is overfitted?
> **中文思路**：不证明过拟合，它衡量的是参数敏感度；真正的过拟合是看完表后事后挑最高的 140 日。
- **英文回答**：
  "No — it quantifies parameter sensitivity, showing a 27.10 percentage point spread across windows. Overfitting happens if a researcher cherry-picks the 140-day winner after seeing this table. That is why our audit report explicitly warns users to freeze parameters before testing a fresh period."

### Q5: How did Scrum / Agile practices actually improve your project?
> **中文思路**：举一个真实迭代改动的例子——Sprint 3 测试中发现开放问题会让小模型漏选最大跌幅，因此迭代加入了独立数值排序对照 + 升级到 DeepSeek 双阶段审计。
- **英文回答**：
  "During Sprint 3 QA, testing caught a real defect where a broad question caused the small local model to choose COST even though WINDOW had the largest downside. That sprint feedback directly drove us to add an independent numeric ranking check in the UI and upgrade to DeepSeek's two-stage JSON audit pipeline."

### Q6: Why did you only use a price index without dividends?
> **中文思路**：诚实承认边界，Cboe 公开 SPX 日线数据真实可追溯（带 SHA-256 校验），已将含股息 ETF（如 SPY）列入 12/28 最终报告迭代计划。
- **英文回答**：
  "We prioritized authentic, publicly verifiable Cboe S&P 500 data with SHA-256 provenance rather than simulated series. Because SPX is a price index excluding dividends, we document this boundary clearly and plan to incorporate dividend-adjusted ETFs like SPY in our December 28 final report."
