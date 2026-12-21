# 变更日志

[English](CHANGELOG.md) | 中文

本文件记录本项目的所有重要变更。

本格式基于 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，
本项目遵循 [语义化版本](https://semver.org/spec/v2.0.0.html)。

## [未发布]

### 变更

- **依赖**：`rich` 的约束由 `~=13.0` 放宽为 `>=13,<16`，安装时可能解析到 rich 14 或 15。
  CI 依据 `pyproject.toml` 安装依赖，因此矩阵测试针对的是实际解析到的版本
  （rich 15 已在 Dependabot 的 PR #9 上验证为全绿）。`environment.yml` 与 README
  依赖表已同步更新，并把 `environment.yml` 的 `mypy` 下限对齐到
  `pyproject.toml` 的 `>=1.11.0`。
- **文档体系**：统一 README 与文档站规范——为两份 README 增加目录、补充“贡献指南”章节、
  扩展文档索引与项目结构说明；统一全部双语页面的语言切换格式；规范标题、代码块语言标注、
  表格及中文排版；将 `examples/` 说明页重命名为 `README.md` / `README_CN.md` 约定；
  在贡献指南中新增“文档规范”章节；新增 `scripts/check_docs.py` 并接入 CI 与文档部署流程
  （文档站改用 `mkdocs build --strict` 构建）。

### 修复

- **文档**：中英文文档对已互校并与代码实况同步——修正 `create-domains` 的数据文件列名、
  `--multi-tree-mode` / `--palette` / `--wait` 的适用范围、多根节点的严重级别
  （ERROR 而非 CRITICAL）、模板数量口径（33 种类型、34 个专用子命令），
  以及 README、CLI、API、故障排查与教程各页的翻译漂移。
- **示例**：基础上传示例不再打印 API key 的前后各 4 位字符，消除 CodeQL
  `py/clear-text-logging-sensitive-data` 告警。
- **示例**：API 与模板示例不再于导出前轮询 `query_status()`。iTOL 未提供就绪状态接口，
  且每次 `query_status()` 调用都会触发一次完整 SVG 导出，因此示例改为一次固定等待，
  与 `ITOLAPIClient.upload_and_export()` 的行为一致；基础上传示例同时显式传入
  `poll_interval`，因为导出前的等待时长由它（而非 `wait_time`）决定。

## [1.0.3] - 2026-08-26

### 新增

- **基准**：模板可扩展性基准的存档结果（`benchmarks/template_scalability_results.json`）新增 50,000 叶
  数据点（论文表 S7 即取自该数据点）。该数据点由显式运行
  `python benchmarks/benchmark_scalability.py --sizes 100,1000,10000,50000` 得到：默认
  `TREE_SIZES` 仍为 `[100, 1_000, 10_000]`，超过 10,000 叶的规模仍需自行指定。

### 变更

- **验证器**：重复末端（叶）标签由警告升级为硬错误（原始 Newick 预解析检查与解析后树检查两处）。
  重复标签会在基于集合的单系诊断中静默合并不同的叶，因此必须在分类前拒绝此类输入。
- **API 客户端**：对非幂等 POST 请求的每次重试现在会输出明确警告（`_LoggingRetry`），
  提示服务器可能已处理上一次请求，因为 iTOL 批量接口不提供幂等键；
  用户应在重试后检查项目内是否产生重复上传。

## [1.0.2] - 2026-08-22

### 新增

- 基准产物版本戳：全部基准结果 JSON 内嵌 `_provenance`（`pyitol_version` + `git_commit`），
  由 `benchmarks/_bench_utils.py` 的 `bench_provenance()` 提供。

### 变更

- 在参考环境（Apple M5 / 32 GiB / macOS 26.6.2，Python 3.11.15）重跑全部基准（B1–B5），
  刷新 `benchmarks/` 下的规范结果文件（canonical）。

### 修复

- `benchmark_itol_acceptance.py`：诊断重发改用客户端解析后的 API 密钥（兼容环境变量 / 密钥文件），
  并使 zip 内树文件名与 `treeName` 对齐，从而暴露真实的服务端错误，
  而非误导性的报错原文 `ERR 0: Please provide your iTOL API key`。

## [1.0.1] - 2026-08-21

### 变更

- 投稿元数据修复：pyproject Documentation URL、CITATION.cff 与 RELEASE.md 的 DOI 记录
  （Zenodo 22046669）；版本回退值同步为 1.0.1。代码逻辑与 1.0.0 完全一致。

## [1.0.0] - 2026-08-21

PyiTOL 首次发布。
