> 历史档案 · 这里保留最初的课程要求、设计思路和当时的验收数字。文中的旧数据与演示文件见 [v1.0.0 快照](https://github.com/zzzying63/project/tree/v1.0.0)。使用当前版本请看[快速开始](../../QuickStart.txt)。

# SignalCheck 项目大纲、验收要求与完整提示词

**英文题目**　SignalCheck: How robust is a moving average strategy?  
**选题来源**　SPPM_Theme_2026Dec.pdf 第 2 页参考方向 6，自动化量化策略回测报告工具。  
**要回答的问题**　100 日均线策略在一段历史中有盈利。如果研究者改用另一条均线、券商提高费用或交易晚一天执行，这个结论还可靠吗？

## 1. 打开软件，复现演示

1. 将 `SignalCheck-Windows-x64.zip` 完整解压，进入 SignalCheck，双击 `Start.cmd`。使用 Windows x64 和 Edge 或 Chrome。保留命令行窗口，关闭它即可停服。模型和 Python 已随包提供，无需联网或配置密钥。
2. 首屏自动加载样本。正式演示点击 **Import daily CSV**，选择 `data/SPX_2016_2025.csv`。确认 2,514 行、窗口 100 日、单边成本 5 bp、早期比例 70%。首屏只做基准回测。
3. 保留默认英文问题，点击 **Run AI stress test**。展示 WINDOW 分支的 9 个结果，展开 **Model prompt and decision** 查看实际提示词。再把问题改成 “What if my broker charges more per trade?”，重新运行，观察 COST 分支。
4. **Daily CSV** 下载起点为 1 的净值序列，图上为便于阅读放大到 100。**Export JSON** 保存输入摘要、日期、曲线、指标及本次推理记录。模型未运行时 JSON 没有 review 字段。**Reset** 恢复样本。
5. 现场故障时先核实是否完整解压并检查控制台本机网址。若仍无法启动，可用 `examples` 内的真实运行截图、CSV 和 JSON 说明历史运行，明确说明这是存档。不得把存档当现场推理。

## 2. 课程要求与本次范围

| 来源 | 课程要求 | 本次落实方式 |
|---|---|---|
| Theme 第 1–2 页 | 从量化机构用大模型处理信息、辅助研究和风险管理的案例出发，深入一个场景 | 聚焦研究复核，验证一个策略对假设的依赖程度 |
| Theme 第 2–4 页 | 至少一个商用可得的大模型实质参与核心分析。推荐 DeepSeek，也允许其他平台 | 本地 Qwen2.5-1.5B-Instruct，选择实际执行的压力测试。未使用 DeepSeek，展示时如实说出模型名 |
| Theme 第 3–4 页 | 使用真实公开金融数据、接受外部输入、参数配置、完整运行、解释及查看或导出结果 | Cboe 日线、可导入 CSV、回测、图表、后续试验、CSV 与 JSON 导出 |
| Theme 第 3–4 页 | 可部署的软件。网页、桌面、Python GUI、规范命令行均可 | Windows x64 本机浏览器应用，只监听 127.0.0.1 |
| Theme 第 2–3 页 | 敏捷管理、完整项目计划、详细用户需求供 PO 评估 | 下文列出用户故事、优先级、验收、角色、迭代、资源及风险 |
| Presentation 第 1 页 | 3–5 人，男女成员均参与，指定一名组长或项目经理。现场全员上台，最多两人轮流讲 | PPT 暂按 4 人预留，需据实补组号、全员英文全名或拼音及学号，并标明组长 |
| Presentation 第 1 页 | 英文 PPT 和英文口头展示，5–8 分钟，另有强制 2–4 分钟师生问答 | 8 页，建议 6 分 10 秒，双人分段，含演示时间 |
| Presentation 第 1–2 页 | 准备期 2026-11-24 至 12-15，12-15 展示。展示与最终文档各占 50% | 本次按请求只做软件、展示与项目大纲，不撰写最终 Word 报告 |

**课程后续节点**　12 月 28 日为最终文档截止日，纸质报告须当日 15:00 前交至教授办公室。课程要求根据展示反馈更新 PPT，电子 PPT 和报告以 `GroupNumber_SPPM2026Dec_PresentationTitle.zip` 命名打包发给 `esubmit@qq.com`。这里仅记录课程安排，本次未发送邮件。软件包与课程文档提交包用途不同。

**软件评价权重**　功能与可靠性 40%，大模型融合深度 25%，金融实用性 20%，案例背景严谨度 15%。课堂展示另看金融科技意义、标题和目标、结构、课程概念、创新与深度、AI 方案、市场研究、数据可视化、项目规划、现场软件、团队协作及英文表达。

## 3. 用户需求与 PO 验收

用户角色为项目设计假设，未进行访谈或问卷。研究员关心结论是否随设置改变，复核人要知道哪条假设最脆弱，PO 需要能独立复跑。课程案例中的量化投研实践启发了“保留模型判断及原始证据”的设计。[FINRA 2026 年监管观察第 26–27 页](https://www.finra.org/sites/default/files/2025-12/2026-annual-regulatory-oversight-report.pdf#page=27)讨论金融机构的摘要应用、幻觉和人工审查。[QuantConnect 研究指南](https://www.quantconnect.com/docs/v2/cloud-platform/backtesting/research-guide)提示反复调参会加大过拟合风险。以上为公开资料调研，不能推出实际客户规模或使用满意度。

| ID / 优先级 | 用户故事 | 可以直接验收的条件 |
|---|---|---|
| U1 / P0 | 研究员想替换价格文件，避免改代码 | UTF-8 CSV 含 Date,Close。列名不区分大小写，日期升序唯一，收盘价为正且有限。错误显示行号或原因。按 Reset 可以恢复 |
| U2 / P0 | 研究员要比较固定策略和被动持有 | 设置整数窗口 10–250、成本 0–100 bp、早期占比 50%–80%。两个策略用相同区间、相同成本口径，显示收益、最大回撤、Sharpe 和订单数 |
| U3 / P0 | 风控复核人希望用自然语言决定优先测试的问题 | 输入不超过 180 字符的简短英文问题。程序计算四次小范围试验，再调用本地模型。三个示例分别触发 9、7、5 个实算结果，不能读取预制结果代替推理 |
| U4 / P0 | 复核人要追查模型是否误判 | 可看原始提示词、模型选择、独立排序及各行收益差。引擎缺失、超时或非法输出明确报错，无假推理 |
| U5 / P0 | PO 要在无网教室复现 | 解压后一键运行。导出 JSON 能定位参数和模型选择，CSV 末值与页面收益相符。切换输入后旧结果失效 |
| U6 / P1 | 研究员想测试结论能否跨时段复现 | 后续加入滚动样本外验证、含股息的可交易标的和真实成交费用。本版不声称已完成 |

**工程边界**　CSV 最多 20,000 行、2.5 MB，预热后每段至少 40 个日收益。单机单次推理，150 秒超时。无需云端服务，默认不上传文件。浏览器仅临时持有结果，刷新后重新计算。建议 8 GB 内存，机器性能影响耗时。导出文件含研究问题，应避免输入个人信息。

## 4. 回测方法与复现数字

- [Cboe SPX 原始 CSV](https://cdn.cboe.com/api/global/us_indices/daily_prices/SPX_History.csv) 于 2026-12-14 读取，截取 2016-01-04 至 2025-12-31 的 2,514 个交易日。将 DATE、SPX 改为 Date、Close，日期转为 ISO 格式，无插值。样本为价格指数，不计股息。用户另传数据需核对来源、缺失日和复权口径。
- 预热位置为 ceil(1.4 × W) + 4，保证最长窗口与延迟都有历史可用。其后按收益个数取前 70%（向下取整），余下为测试期。两段从现金重新建仓，可以使用更早的历史形成信号。固定规则不训练、不寻优。手动修改基础窗口会改变起始日，同一组压力测试则锁定日期。
- t 日收盘价严格高于包含当天的 W 日简单均值，目标仓位为 1，否则为 0。t+1 日收盘执行，首次获得 t+1 到 t+2 的收益。每次仓位变化乘以 (1 − 成本基点 / 10000)，基准买入一次也收费，期末按市值计量。现金利息为零，不计额外税费和滑点。
- 累计收益为末值除以初值减 1。最大回撤为每日净值相对历史峰值跌幅的最小值。Sharpe 为日净收益平均值除以样本标准差再乘 √252，无风险收益假设为零。零波动显示空值。
- 初筛分别将窗口设为 0.8W、1.2W，将成本加 10 bp，将执行延迟改为两日。各维度取最不利收益变化的相反数。全部无损失时比较绝对变化。独立排序只用于对照，最终追加哪一组由模型实际输出决定。

| 2023-03-02 至 2025-12-31，711 个日收益 | 累计净收益 | 最大回撤 | 年化 Sharpe | 订单数 |
|---|---:|---:|---:|---:|
| 100 日均线 | 58.24% | −8.49% | 1.53 | 17 |
| 买入并持有 | 71.85% | −18.90% | 1.35 | 1 |

窗口从 100 日改成 60 日，收益降至 36.35%，减少 21.89 个百分点。九种窗口的收益均未超过基准。该样本中策略最大回撤较浅，同时放弃了部分上涨收益。压力测试不能证明发生过拟合，也不能预测未来。应提前锁定参数，用未查看过的新区间验证，避免按当前九行数据挑赢家。

## 5. Agile project plan for PO review

**Product goal.** A junior analyst can import daily prices and explain how one changed assumption affects the result. A reviewer can independently reproduce the run. The release covers one long-or-cash moving average strategy. Portfolio optimization, live orders and forecasts are out of scope.

**People and decisions.** The project manager owns the backlog and coordinates reviews with the course PO. A data lead validates provenance and imports. A quant developer owns timing and metrics. The AI and QA owner maintains the local model, regression suite and release package. In a three-person team, combine the first two responsibilities. A fifth member can independently check exports and rehearse recovery. All members should take part in research, implementation reviews and testing. The following schedule is a proposed allocation, not a record of meetings or work already done by students.

| Planned dates | Story and effort estimate | Deliverable and exit criterion | Owner |
|---|---|---|---|
| Nov 24–30 | U1, 3 points | Source record, CSV interface and error cases. PO can replace a file and recover after an invalid import. | Data lead |
| Dec 1–7 | U2, 5 points | Baseline comparison. Review one order by hand and reconcile the fee and first earned return. | Quant developer |
| Dec 8–14 | U3, 5 points. U4 and U5, 3 points each | Local inference, branch comparison, exports and packaged demo. Verify three questions and reopen the exports on a fresh extraction. | AI and QA owner |
| Dec 15 | Presentation and feedback | Run the demo, record PO objections, assign owners and prioritize the next experiment. | Project manager |

**Planning assumptions.** The proposed release uses 19 relative story points, a Windows x64 laptop, local CPU inference and public price data. No paid API is needed. Hardware availability and classroom compatibility need confirmation before presenting. The demo depends on data validation, then numerical checks, then inference and final packaging.

**Working agreement.** Keep tasks in Backlog, Ready, In progress, Review and Done. Each owner handles one active task. Hold a ten-minute daily check on progress and blockers. At each sprint review, show the PO a runnable increment and record one acceptance decision per story. Run a retrospective and assign the next action. New features displace lower-priority work only after the PO agrees. Keep U6 outside this release.

**Definition of done.** A second member reviews the code and data source, the numerical and integration tests pass, failure states are visible, and the exported evidence matches the UI. A team sign-off must use real names and dates. No team approval is implied here.

| Risk | Signal and response | Owner |
|---|---|---|
| Look-ahead bias | A trade earns the signal-day move. Block release until the lag test passes. | Quant developer |
| Model misclassification | A broad prompt selects a smaller loss. Show both the model decision and independent ranking. Ask a more precise question. | AI owner |
| Data drift | Row count or dates change. Use the frozen CSV and compare its hash with README.md. | Data lead |
| Classroom failure | Model fails to load. Check full extraction and available RAM. Mark archived evidence clearly if used. | QA owner |
| Selection bias | Someone chooses a winner from the displayed grid. Freeze parameters and require a fresh period. | Project manager |

**实际工程记录**　开发测试中，开放问题曾触发 COST，而初筛最大损失为 WINDOW。应用保留了模型选择，另列数值排序。更改问题后，自动化测试还发现上一轮的隐藏结果可能被误读，现已清空旧明细，避免导出旧结果。上述为软件开发和实测记录，不能代替组员真实的会议、评审或分工记录。

## 6. 可复制的完整项目生成提示词

以下提示词可以交给具备文件读写、联网取数和本机执行能力的编程助手使用。组员信息缺失时保留可编辑位置。

```text
你是软件过程与项目管理课程的开发协作者。请读取 SPPM_Theme_2026Dec.pdf 和 SPPM_Presentation_2026Dec.pdf 全文，区分课程要求、可选示例和本次交付范围。采用参考主题 6，项目名 SignalCheck，英文题目为 How robust is a moving average strategy? 请直接实现、执行、测试和交付完整软件，随后依据运行结果制作英文 PowerPoint 演示文稿和中文 Markdown 项目大纲。无需最终报告，不替用户发送邮件，不编造团队成员、会议记录、业绩或调研数据。

一、集中解决一个问题。量化研究员需要判断均线策略对窗口、交易成本及执行延迟有多敏感。PO 和风险复核人需要核实推理和收益计算。保留所有试验行，不给买卖建议，不提供自动交易。

二、实现一套 Windows x64 离线应用。交付 Start.cmd、嵌入式 Python 3.12、标准库 HTTP 后端、英文 HTML/CSS/JavaScript 界面、回测与模型模块、模型文件和 CPU 推理引擎、真实样本、示例导出、自动化测试、README 与许可证。双击后在 127.0.0.1 随机端口启动并打开浏览器，关闭控制台停止服务。无需 pip、API 密钥或网络。限制请求大小，校验来源，不能让文件名、提示词或模型输出成为 shell 命令。只在用户操作后导出，不能上传行情。

三、访问 https://cdn.cboe.com/api/global/us_indices/daily_prices/SPX_History.csv ，按真实交易日期筛选 2016-01-04 至 2025-12-31，保留 SPX 收盘价。将 DATE、SPX 标准化为 Date、Close，按升序保存 UTF-8 CSV。记录网址、日期、处理步骤和 SHA-256。如无法获取，明确说明并要求真数据，严禁随机行情顶替。用户可另传最多 2.5 MB 和 20,000 行的日线 CSV，检查表头、空值、重复、倒序、非法日期、非正或非有限价格、样本不足。给出可操作的错误说明和重置入口。

四、参数采用简单均线 W 10–250 日，单边成本 f 0–100 bp，早期占比 50%–80%，默认 100、5、70%。预热 ceil(1.4W)+4 个位置，从预热结束至末日按收益个数顺序切分，早期向下取整，每段至少 40 个日收益。每段独立从现金开始。t 日收盘严格高于含当天的 W 日均值时持有目标为 1，否则为 0。在下一个交易日收盘按目标换仓，从该收盘至再下一收盘才获取收益。每次变仓乘以 1-f/10000，末日无强制卖出，买入持有基准建仓时同样付费。现金收益和无风险利率取零。累计净收益、峰谷最大回撤、年化 Sharpe（样本标准差，252 日，零波动为空）和订单数全部由程序计算。显示早期与测试期、净值图、参数、日期及样本边界，不把价格指数当含股息总收益。不得偷看未来。

五、用 https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF 的官方 Q4_K_M 和 llama.cpp Windows CPU 引擎做真实本地推理。下载后核对哈希和许可。课程推荐 DeepSeek，允许其他商用可得模型，明确说明实际用的是 Qwen。计算四次单变量探测，即 0.8W、1.2W、f+10 bp 和 T+2。用相对基准策略的收益变化百分点衡量敏感度，每个维度取最不利变化的负值，若全部无下降则使用各维度最大绝对变化。将研究员英文问题、基础设置、净收益、订单数、各项分数传给模型，用语法约束只输出 WINDOW、COST 或 DELAY。问题明确时匹配研究意图，否则优先最大分数。模型实际决定后续测试，不能用关键词逻辑代替推理。WINDOW 遍历 0.6W 至 1.4W，步长 0.1W 并取整。COST 在原值上加 0、5、10、15、20、30、50 bp。DELAY 测试 T+1 至 T+5。保持测试日期和其余变量相同。展示全表、最低值、差额、解释、模型原始提示和选择，并独立对照数值排序。发生推理失败、非法回复或超时时明确报错。模型不能生成收益数字或执行代码。

六、导出每日基准与策略净值 CSV，以及含输入摘要、参数、模型、提示词、探测值和完整压力测试的 JSON。使用真实样本测试回测，另用最小手算数组做时点和扣费单元测试。测试错误文件恢复、参数边界、零波动、相同评价日期、三个问题和导出。将全部依赖压缩为 Windows x64 ZIP，解压到新目录再从 Start.cmd 测到浏览器导出，检查图表和数字。列明实际测试、局限及未验证环境。

七、按以下英文演示提示词制作 8 页 PowerPoint。再写一个 Markdown 大纲，完整列出课程硬性要求、评分、用户故事及验收标准、敏捷计划、角色、资源、依赖、风险、测试、运行步骤、真实来源及完整提示词。区分拟议计划和已完成的工程工作。交付软件、演示文稿和大纲，不制作最终 Word 报告。
```

## 7. 软件内实际使用的大模型提示词

系统指令与下方用户消息按 Qwen ChatML 格式传入。以下是默认案例完整输入。其他运行由 `analysis_core.py` 的 `prompt_for` 实时替换参数、订单数、分数和研究问题。温度 0，随机种子 42，最多生成 8 个 token。

```text
<|im_start|>system
You classify quantitative evidence. Obey the output format.<|im_end|>
<|im_start|>user
Select one stress test for a moving average backtest. The base window is 100 days, cost is 5 bp and test return is 58.24% with 17 orders.
WINDOW = parameter choice or overfitting. Sensitivity score 13.09
COST = brokerage fees, slippage or trading costs. Sensitivity score 2.67
DELAY = late execution or slow orders. Sensitivity score 0.79
Scores measure downside in percentage points, or absolute change if no downside.
Choose the test that answers the analyst question. If no question, choose the HIGHEST score.
Analyst question: Could a different moving average length change this result?
Answer one word only (WINDOW, COST or DELAY).<|im_end|>
<|im_start|>assistant
```

语法约束为 `root ::= "WINDOW" | "COST" | "DELAY"`。用户清空问题时程序传入 “Which sensitivity score is the highest?”。模型返回维度代号，输出表及结论文字由程序根据该分支实算和模板生成。对任意自由问题的准确性未做大规模评估。

| 浏览器实测问题 | 本机模型返回 | 触发的追加试验 |
|---|---|---|
| Could a different moving average length change this result? | WINDOW | 60 至 140 日，间隔 10 日，共 9 项 |
| What if my broker charges more per trade? | COST | 5、10、15、20、25、35、55 bp，共 7 项 |
| What if orders arrive a day late? | DELAY | T+1 至 T+5，共 5 项 |

## 8. 可复制的英文演示文稿生成提示词

```text
Create an editable, 16:9 English PowerPoint presentation for the Software Process & Project Management course. The audience is the professor and classmates. The title is “SignalCheck: How robust is a moving average strategy?” Use eight slides, two speakers at most, and a 6-minute-10-second target including the live demo. Prepare a separate 2–4 minute Q&A. Write English speaker notes on each slide. Do not write a final report.

Use the actual software, exported JSON and daily CSV as the source of all numerical claims. Check every figure before making the slides. If the actual run differs from the figures below, reconcile the data, fees, split and execution timing first. Use the corrected evidence throughout. Never fabricate user interviews, team activity, deployment results or student identities. The course recommends DeepSeek but accepts other platforms. Identify the offline Qwen model accurately.

Use a navy and teal palette, large readable type, high contrast and one clear subject per slide. Use an actual screenshot for the demo, an editable table for probe outcomes, a native editable column chart for sensitivity, and a simple sprint table. Keep units visible. Cite data, software versions and industry sources in the relevant notes.

1. Cover, speaker A, 25 seconds. Show the product name, question, course, date of 15 December 2026, group number, all 3–5 members’ full names and student IDs, and the project lead. Leave editable spaces only for unknown identities.
2. User need and industry context, A, 45 seconds. Connect the course case on quantitative research to the analyst’s need for a second test. Use FINRA’s 2026 report on AI review and QuantConnect’s Research Guide on repeated tuning. Distinguish desk research from user interviews.
3. Data and experiment, A, 50 seconds. Show 2,514 Cboe SPX closes from 2016–2025. Explain the 100-day long-or-cash rule, next-close execution, 5 bp one-way cost, a buy-and-hold comparison and the last 30% of eligible returns after warm-up. Explain that the price index excludes dividends.
4. Live software, A, 75 seconds. Show a real screenshot. Import the sample, keep default parameters, compare net return and drawdown, and click Run AI stress test. The reference run earned 58.24% versus 71.85% and had a maximum drawdown of −8.49% versus −18.90%. Hand over to speaker B.
5. Model decision, B, 55 seconds. Explain how Qwen2.5-1.5B-Instruct reads the question and numeric sensitivities, then selects a window, cost or delay experiment. Show measured changes of −13.09, −2.67 and −0.79 percentage points for 80 days, 15 bp and one additional day respectively. Python runs the selected grid. The independent ranking can disagree with the model.
6. Evidence, B, 50 seconds. Plot the nine window lengths from 60 to 140 trading days against actual cumulative returns from the exported JSON. Highlight the 21.89 percentage point reduction from 100 to 60 days. Explain why picking the winner would bias evaluation.
7. Agile plan, B, 45 seconds. Show planned dates, owners and acceptance tests for data, numerical integrity, local model integration, packaging and PO review. Include the observed failure where an open-ended query missed the largest loss and how the comparison helps the reviewer. Do not describe scheduled meetings as completed.
8. Conclusion and discussion, B, 25 seconds. Explain the return and drawdown trade-off. Recommend freezing the settings before a new period. No forecast or trading recommendation. Invite questions.

Rehearse the live workflow, inspect all slides for clipping and chart errors, and provide the editable presentation. Include source links in notes. Do not send the submission to anyone.
```

## 9. 讲台速查与英文问答

| 幻灯片 | 讲者 | 建议计时 | 台上操作 |
|---|---|---|---|
| 1–2 | A | 0:00–1:10 | 用“赚了 58%，是否足以相信策略”引入，再说明研究员和审核人的不同需求 |
| 3 | A | 1:10–2:00 | 解释收盘信号与下一个交易日成交的区别 |
| 4 | A | 2:00–3:15 | 切软件，导入、对照、点击运行，再交给 B |
| 5 | B | 3:15–4:10 | 打开提示词，指出模型选哪个维度，程序负责哪些计算 |
| 6 | B | 4:10–5:00 | 解释 21.89 个百分点与 21.89% 的区别 |
| 7–8 | B | 5:00–6:10 | 指出模型误判、复核措施和后续计划，进入额外 2–4 分钟问答 |

**Why use an LLM when a program can rank the losses?**  
A ranking answers which probe lost the most. A reviewer may instead ask about late orders or higher broker fees. Qwen interprets that question alongside the numbers and chooses the experiment. Python calculates the returns and shows the independent ranking.

**Why did you choose Qwen over DeepSeek?**  
The assignment allows other commercial models. We chose an openly available Qwen model so that the full workflow can run offline on a classroom laptop. We did not benchmark the two models against each other.

**How do you avoid look-ahead bias?**  
The rule observes the close on day t and trades at the next close. It can only earn the return after that trade. We also test the first eligible return with a hand-checkable price sequence.

**Does a smaller drawdown make this strategy better?**  
That depends on the research objective. In this period the rule had a smaller peak-to-trough decline and a lower cumulative return. The index excludes dividends, and the test does not reproduce all trading frictions.

**Does the window test prove overfitting?**  
No. It shows that the result depends on the window. We would fix a rule before evaluating a fresh sample. Selecting the best window from this table would contaminate that evaluation.

**What if the model is wrong?**  
The reviewer sees the prompt, the selected branch and the independent sensitivity check. A mismatch is a reason to inspect the question. The model cannot change prices or place orders.

## 10. 交付前核对

- [x] Windows x64 解压副本通过 Start.cmd 启动，使用 Edge 自动化检查真实 CSV、三个模型分支、导出、重复日期拒绝和重置。
- [x] `runtime\python.exe -B -X utf8 test_core.py --model` 共 8 项测试通过。测试手算数组仅用于验证扣费和交易时点，演示数据来自真实市场。
- [x] 英文 8 页展示含备注、软件截图、原生表格和可编辑图表。查看器可导出 .pptx。
- [ ] 按真实人数补齐组号、姓名、学号和组长，确定实际主讲人。将拟议分工与小组真实工作对齐。
- [ ] 在上课电脑上完成一次全员计时彩排，确认投屏和软件窗口切换。提交时按课程要求另行整理电子材料。

