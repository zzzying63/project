# SignalCheck | 离线均线策略复核工具

**[下载 Windows x64 完整离线包](https://github.com/zzzying63/project/releases/download/v1.0.0/SignalCheck-Windows-x64.zip)** （1.14 GB）

请从 [Releases](https://github.com/zzzying63/project/releases) 下载名为 `SignalCheck-Windows-x64.zip` 的附件。GitHub 自动生成的 Source code 压缩包只包含项目源文件，缺少运行环境、推理引擎和模型。

SHA-256 `19e95c02e580cda9a54aea87ba71bb8223d6e8f864333a671f78d47e9b6f660c`

## 快速启动

1. Windows 10/11 x64。建议至少 8 GB 内存，解压前预留 3 GB 空间。完整解压到本机，例如 D:\SignalCheck。不要在 ZIP 的预览窗口中直接运行。
2. 双击 Start.cmd，保持命令行窗口开启。若浏览器未自动打开，复制窗口显示的 http://127.0.0.1:端口 至 Edge 或 Chrome。关闭该窗口停止服务。无需 Python 安装、API 密钥或网络。
3. 启动后已加载样本。也可以点击 Import daily CSV，选择 data/SPX_2016_2025.csv。选择 100 日、5 bp 和 70%，保留默认问题，点击 Run AI stress test。预期 Qwen 返回 WINDOW，出现 9 行实算结果。更改任何参数后重新运行。
4. 导出 Daily CSV（每日净值，起点 1）和 Export JSON（指标、参数、数据内容摘要、曲线以及已运行的模型分析）。只做基准计算时 JSON 无 review 字段。examples 为一次真实运行的存档，程序不会读取它们。不要把个人信息填入会被导出的问题中。

![SignalCheck interface](examples/main.png)

## Demo questions

- Could a different moving average length change this result?
- What if my broker charges more per trade?
- What if orders arrive a day late?

模型依据研究问题和四次小范围试算的摘要选择一个维度，再由 Python 执行该组追加测试。模型输出只有 WINDOW、COST 或 DELAY。候选范围与解释模板由程序定义。模型选择可能偏离最大损失，尤其在空问题时，需查看 Initial sensitivity checks 对照。查看 Model prompt and decision 可核实实际输入和返回。程序不会自动下单。

## 输入与边界

UTF-8 CSV，使用 Date,Close 列名，日期 YYYY-MM-DD 严格递增，每行一条日收盘价。建议至少 500 行，价格为正数，最多 20,000 行，文件上限 2.5 MB。程序预留 ceil(1.4 × 窗口) + 4 个预热位置，随后前后段均需至少 40 个收益观测。数据不足时请增加历史、缩短均线或调整切分。外部数据真实性、复权口径和缺失交易日需由使用者核实。使用相同窗口设置的内置压力测试才保证相同评价期。手动改动基础窗口会改变预热和起止日期。

默认样本为价格指数，未计股息、税费和额外滑点，现金收益为零。每个区段独立从现金开始建仓，末日按收盘价估值。Sharpe 采用 252 个交易日、样本标准差、零无风险收益，零波动显示空值。历史结果仅供课程研究。

## 工程与自检

- app.py 仅监听本机随机端口。index.html 是无外部依赖的浏览器界面。analysis_core.py 负责 CSV、回测、提示词、本地推理和压力测试。
- 在解压目录打开命令行运行 .\runtime\python.exe -B -X utf8 test_core.py --model 。删除 --model 可只测数值与输入。模型按 CPU 运行，一次一个请求，超时 150 秒。检查 engine 和 model.gguf 是否完整，必要时在兼容的 Windows x64 机器上运行。若缺少 MSVCP140.dll，请使用微软官方 Visual C++ x64 运行库。
- 发生错误时不以固定回复伪装推理。可点 Reset 恢复样本。程序不会修改原始数据或自动上传信息。

## 数据及第三方组件

- [Cboe SPX daily history](https://cdn.cboe.com/api/global/us_indices/daily_prices/SPX_History.csv)，2026-12-14 取数。只保留 2016–2025 年 DATE 和 SPX，标准化为 Date,Close，未插值。样本 SHA-256 为 bf26f6af7dbcd51e3188768fa59beec9cd547eb79f3d4d1ad4dc37354eb74b93。仅供本次课程研究，若需公开分发请先核实数据授权。
- [Qwen2.5-1.5B-Instruct-GGUF](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF)，官方 Q4_K_M 文件更名为 model.gguf。Apache 2.0，见 LICENSE-Qwen.txt。SHA-256 为 6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e。
- [llama.cpp b13171](https://github.com/ggml-org/llama.cpp/releases/tag/b13171)，Windows CPU x64 推理组件，见 engine/LICENSE-llama.txt 与 LICENSE-LLVM-OpenMP。
- [CPython 3.12.10 Windows embedded](https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip)，见 runtime/LICENSE.txt。python312._pth 增加上级目录用于加载项目代码。

