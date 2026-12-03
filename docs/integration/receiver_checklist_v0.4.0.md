# O / 消费方接收核对单：B 0.4.0 候选

> 同步日期：2026-11-07（Asia/Shanghai）；来源为共同框架固定提交 [`5ecb03c`](https://github.com/H1Unter3/Collaborative_Reliable_CodeGen_Loop/blob/5ecb03c3c6a6ab0878657cd9ba3bd8ee71990014/modules/b/receiver_checklist_v0.4.0.md)。正文保留 2026-11-04 的准备/登记时点，仅适配本仓库链接；其中验收前及 11 月 5 日的安排属于当时计划。此同步未新增模型、Docker 或目标代码运行，也未补写接收结论。

准备日期：2026-11-04。材料随 B 共同登记 PR 共享；未向具体人员发送消息，接收人、日期和意见尚待实际填写。本表对应 TEST-001、INTB-001，后续配合 O-001/MILESTONE-001。版本与证据见 [交付说明](../local_v2_handoff_v0.4.0.md)。

## 先确认验收采用的版本与模式

| 可获取版本 | 固定提交 / 入口 | 已有验证范围 | 接收方选择 |
|---|---|---|---|
| 0.3.1 历史规则基线 | `145bc77a271ac2efb22fc7e159090fe605f72602`；工具 `b3239cadf26da6360862f84a6da80f10717e8dcc` | 本组 P1、真实 Docker/P2 混合技术矩阵；正式接收待完成 | 待确认 |
| 0.4.0 / rules | `c5e04a4ab2f9d80b98439e42228cc3515e0b0534`；[规则配置](config.b-local.v0.4.0.example.json) | 静态/规则样例、离线契约回归；新版本 Docker 复核待完成 | 待确认 |
| 0.4.0 / anthropic | 同一固定实现；[Claude 模板](config.b-local.claude.example.json) | 真实 SDK + 内存 HTTP 验证；真实账号/模型/API 与新版本 Docker 待完成 | 待确认 |

统一工厂为 `srp_b:create_module`，公开能力为 static/execute/diagnose，诊断支持 static_feedback/feedback_only。O 选择版本和模式后，登记 A/B/C/O commit、公共契约摘要、依赖、实际镜像、配置 SHA-256 和原件存储位置。保持各组真实/Mock/注入来源标记。

## 接收方需提供或核对的材料

| 项目 | 对接组 | 所需内容 | 当前实际材料 / 意见 |
|---|---|---|---|
| TEST-001 锁定 | O 汇总，各组提供本组信息 | 事前锁定的共同开发任务清单（计划至少 10 个）、公开/最终测试 ID 与哈希、知识快照、总预算/单次授权政策、原件位置 | 待提供 |
| 实际上下文 | A/O，C 核对目标计量 | 实际模型窗口、context_profiles、tokenizer ID/版本及核对依据 | 待提供 |
| B 消费字段 | A/C/O | FailureSource、DiagnosisReport、ExecutionContext、连续历史、父关系、固定测试、引用生命周期及保护视图的核对意见 | 待确认 |
| SDK 模式实测（如选择） | B/O 部署环境 | 已授权实际模型 ID、端点/SDK 版本、真实关联请求、响应/实际 Usage、超时与未知结果处理记录；密钥仅留本机 | 未执行真实 API |
| 独立复现 | O / 实际接收方 | 从固定源码安装，预检后运行本次正式任务与分支，记录 IDs、实际用量、终态/停止原因、失败/缺口及回退版本 | 待完成 |
| 实际接收 | 生产方、消费方和 O | 实际确认人、时间、意见、接受范围与未覆盖项 | 待确认 |

SDK 接入不授权修改公共契约、固定测试、调用授权或预算。未知结果不自动重做；已知完成重放保持原响应和 usage_id。SDK 配置的模型占位符必须替换为实际获授权模型，演示 tokenizer、模板空栏和 B 本组测试不充当正式材料。

## 可执行的复核顺序

1. 按 [交付说明](../local_v2_handoff_v0.4.0.md)安装选定固定版本与共同基线；从公开工厂取得能力，核对配置与实例实际来源。规则模式无需模型凭据。
2. 执行该版本的契约、静态和诊断预检。0.4.0 的 SDK 离线测试入口为 B `python_service/tests/test_local_v2_claude.py`；0.3.1 的精确快照/P2 工具应在旧固定提交运行，不能直接套在修改后的 0.4.0。
3. 核对实际 Docker image ID、Python/pytest、代码/测试/config 哈希及隔离政策；运行正式材料中的公开测试、诊断、连续修复和必要异常分支。所有目标代码交 B 沙箱执行。
4. 如选 SDK 模式，先核验 model_calls/输入输出/rounds 和期限授权，再执行实际 API 验证；保留实际/未知用量及受控原件，记录明确拒绝与未知状态。
5. 按里程碑核对隐藏最终验收、公开接收视图、最终失败停止和预算结算；形成 INTB-001 实际意见。再与真实 A/C 配合进入 P3 自然全链及规定分支。

## 接收记录模板（尚未签收）

| 字段 | 实际值 |
|---|---|
| 接收人 / 组别 / 日期 | 待填 |
| 选定 B commit / 模式 | 待填 |
| A/C/O commit 与真实/Mock范围 | 待填 |
| 任务 / 测试 / 配置 / 镜像摘要 | 待填 |
| run_id / trace_id / call_id / attempt_id | 待填 |
| 受控原件位置 / 公开摘要 | 待填 |
| 结果（not_run / passed / failed / blocked）与停止原因 | 待填 |
| 接受范围、未覆盖项、处理意见及回退版本 | 待填 |

本单的发布状态为“接收入口已共享、确认待提供”。没有代填签名，也没有替 O 修改 TEST-001/INTB-001 的实际完成状态。

## 2026-12-03 接收补充：原生 unittest

上文是 11 月 4 日候选快照。接收本轮更新时，以 [当前交付的发布绑定](../local_v2_handoff_v0.4.0.md)选择新固定 B 提交，不把新功能归到原 c5e04a4。

- 从公开工厂核对 `extensions.srp_b.supported_test_frameworks`、`unittest_command`，确认 pytest 和标准 unittest discovery 都在声明范围。
- 原样传入 A 的代码、公开测试和构建清单，使用 `python -m unittest discover -s tests -p test_*.py -v`；目标代码只在独立 Docker 执行。
- 核对成功、失败、错误、跳过、子测试的实际结果；零测试不得判 passed，超时与未知结果不得伪造完整通过。
- 核对 `ExecutionResult.extensions.srp_b.execution_driver` 的采集器和声明命令，以及固定测试、父版本和执行配置哈希。
- A 生成公开测试的接收、固定与反馈诊断已有本地技术证据；O 自动采纳测试的正式政策与三组真实链仍待确认。
- 按 [最新 A 联调配置](config.abc-affef.offline.example.json)复现时明确标注 A/C 离线替身；接收人和签收意见仍由实际接收方填写。
