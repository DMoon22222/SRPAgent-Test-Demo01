# B 组小规模诊断评测

本目录评估 B 对既有事实的规则诊断，不生成/修复代码，不执行目标代码，不提供检索或 O 工作流，也不调用真实 Claude API。

上述范围适用于原有离线规则评测。2026-12-05 新增独立的 [真实模型双后端评测](runners/run_live_diagnosis_eval.py)：真实 DeepSeek 生成 8 个自然代码样本和 8 个明确受控缺陷变体，以独立 AST/另一套 Docker unittest 采集器确定实际标签，再对同一份真实 B 事实比较默认规则与真实 DeepSeek 根因解释。目标代码只在受控 Docker 内执行，诊断不重跑；不经过 A/C/O，也不把受控缺陷当自然错误。

本轮分类/有错无错判断均为规则 16/16、模型增强 16/16。公开测试观察为正常 9、错误 7，正常误报 0/9、错误漏报 0/7；8 个自然生成均通过本轮公开测试。一个要求生成语法错误的变体实际有效，按 none 评分。模型后端的分类仍是同一规则，只对 6 个有证据样本实际调用 DeepSeek 补解释；超时 1 个保留 collect_information，不宣称两后端是独立模型分类器。

真实模型总计 8 次、73232 tokens（生成 2 次/6470，诊断 6 次/66762）；独立裁判 15 次目标执行、B 15 次，诊断 0 次。首次驱动把 32768+1024 单次授权与 8192 总预算混用，32 条诊断预检正确拒绝且推理为 0；保留原件、修正调用方预算后仅补诊断，没有重复生成/目标执行或改变 B 算法。分类正确率不等于具体根因正确率；根因解释仅有 Codex 逐例初查，独立人工审核数仍为 0。

预登记计划、修正说明与脱敏分析位于共同仓库 `experiments/b-live-diagnosis-20261205/`。完整代码、API 输入输出及事实在本 B 仓库忽略目录 `python_service/.interop/b-live-diagnosis-20261205/`，不上传。只读预检命令为 `python_service/.venv/Scripts/python.exe -B evals/runners/run_live_diagnosis_eval.py`；`--run` 会调用真实模型并执行 Docker，已有结果目录禁止重复覆盖。`--run --resume-diagnosis` 仅为本次零推理预算拒绝保留的一次性恢复入口，已经使用，不再重复运行。本轮不代表泛化正确率或 ABC/M1 验收。

## 数据和评分

[diagnosis_cases.jsonl](dataset/diagnosis_cases.jsonl)包含 16 条公开、自编的回归事实样例，优先复用既有测试及规则输入，并明确标注变体来源。每条包含代码上下文、输入事实、独立预标注的分类/阶段/下一动作/证据位置及根因可确定性。它们是诊断测试夹具，不冒充新产生的 Docker 事实或独立随机样本。

预期标签在首轮评分前固定。输入中的动态身份、日期、契约关联和摘要由既有样例工具在运行时重建，输入观察及预期标签保持不变。

[run_diagnosis_eval.py](runners/run_diagnosis_eval.py)调用 B 的真实规则后端和公共 Schema，分别检查：

1. 分类、阶段和下一动作是否符合预标注。
2. 引用是否指向同一事实中的有效、非空位置，摘要是否来自该观察。
3. 引用观察是否包含预标注错误信号，诊断解释是否包含该样例要求的具体说明。
4. 无证据时是否产生特定根因假设或确定置信度。
5. 响应 Schema、身份关联、原始事实保留和零执行/零模型用量。

第 3 项是有限的确定性说明检查标准，不是独立人工语义评审，也不是通用根因正确率。专门的负例测试证明：引用位置真实存在时，编造不相关根因仍会被拒绝。完整说明与限制见[评测报告](../docs/verification/diagnosis_benchmark_20261107.md)。

## 复现

先按项目 [README](../README.md)安装 B 与兼容共同框架。规则评测不需要 API Key，以下命令在 B 仓库根目录运行：

```powershell
& '.\python_service\.venv-local-v2\Scripts\python.exe' -X utf8 -B evals/runners/run_diagnosis_eval.py --output evals/reports/diagnosis_eval_rerun.json --label rerun
```

输出文件已存在时，选择新文件名，避免覆盖已有证据。默认输出是已经保存的最终记录；不加新输出路径会明确拒绝覆盖。Windows 环境需要能正常创建临时目录及 SQLite 文件。

已有前后对照为[基线](reports/diagnosis_eval_baseline.json)、[解释改进后首次结果](reports/diagnosis_eval_after_explanations.json)和[最终文件结果](reports/diagnosis_eval.json)。分类标签、样例数和数据字节摘要在三次运行中一致；具体源码摘要和日期分别记录。

## 有界属性测试

Hypothesis 只作为可选测试工具安装到私有目录，运行时/SDK 锁文件保持原样。在 `python_service` 目录执行：

```powershell
& '.\.venv-local-v2\Scripts\python.exe' -m pip install --target .interop/hardening-tools -r requirements-hardening.txt
$env:PYTHONPATH = (Join-Path (Get-Location) '.interop\hardening-tools')
& '.\.venv-local-v2\Scripts\python.exe' -X utf8 -B -m pytest tests/property -q -p no:cacheprovider --hypothesis-show-statistics
```

三项属性分别检查非法制品、授权预算边界、跨实例重放和同身份异文拒绝，每项最多 30 个生成样例、单例 deadline 2000ms，固定生成模式且不持久化 Hypothesis 数据库。它们使用合成执行计数后端，不启动 Docker。私有工具目录不提交 Git。

真实 Docker 快速检查位于 [pre_integration_docker_smoke.py](../python_service/scripts/pre_integration_docker_smoke.py)，必须显式提供 `--docker`，并为重复运行指定新的 `--output`。报告输出对应 5 项检查，其中 CLEANUP 是观察检查，每轮实际目标执行 4 次。

## 2026-12-05 新的 40 题数据集对照

入口为 [run_dataset_batch_eval.py](runners/run_dataset_batch_eval.py)，复用原有双后端评测设施。固定 seed=20261205，从未使用过的题号抽取 20 道 HumanEval+ v0.1.10 与 20 道 QuixBugs 4257f44。前者正常调用真实 DeepSeek 生成代码；后者使用上游原有缺陷，不指示模型制造错误。20 个自然题分 4 批、每批 5 题生成，不重试。

所有参考实现先经独立 Docker 核对；HumanEval 保留全部 base 输入并增加最多 8 个固定公开输入，其余选中输入留存但不参与本次反馈。QuixBugs 保留上游断言语义、生成器/元组转换和上游默认慢用例跳过条件。全部固定公开测试共 571 条。生成只见 base 测试，诊断消费同一公开执行事实，不重跑目标；参考答案和留存测试不发送给模型。

```powershell
& '.\python_service\.venv\Scripts\python.exe' -X utf8 -B evals/runners/run_dataset_batch_eval.py select
& '.\python_service\.venv\Scripts\python.exe' -X utf8 -B evals/runners/run_dataset_batch_eval.py prepare --execute
& '.\python_service\.venv\Scripts\python.exe' -X utf8 -B evals/runners/run_dataset_batch_eval.py run --execute
```

上述操作依赖私有、许可保留的本地数据，命令不是下载器。`select` 不调用模型或执行目标；后两条需要既有授权、固定本地 Docker 镜像和真实运行环境，`run` 还需要环境变量 `DEEPSEEK_API_KEY`。已存在 `raw.json` 时拒绝覆盖或重复运行。准备结果、数据原文、源码和请求只留在忽略目录 `python_service/.interop/b-dataset-batch40-20261205/`。规范仓库 `experiments/b-dataset-batch40-20261205/` 保存预登记、模型调用前冻结的清单及脱敏统计。缺少真值、输入超限和后端失败均保留；已获得真值但诊断未完成的样本在主正确率中计为未正确完成。不代表 A/C/O 闭环、完整 benchmark 或根因语义准确率。
