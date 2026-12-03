# B 0.4.0 固定候选交付（待联合接收）

> 同步日期：2026-11-07（Asia/Shanghai）；来源为共同框架固定提交 [`5ecb03c`](https://github.com/H1Unter3/Collaborative_Reliable_CodeGen_Loop/blob/5ecb03c3c6a6ab0878657cd9ba3bd8ee71990014/modules/b/handoff_v0.4.0.md)。正文保留 2026-11-04 的准备/登记时点，仅适配本仓库链接；其中验收前及 11 月 5 日的安排属于当时计划。此同步未新增模型、Docker 或目标代码运行，也未补写接收结论。

登记日期：2026-11-04，Asia/Shanghai。公开工厂为 `srp_b:create_module`，公共 schema 2.0、三项业务操作与两个诊断模式不变。最新候选新增官方 Anthropic Python SDK 可选诊断；默认 `rules`。本登记是候选共享与证据索引，尚无 O 正式接收。

| 项目 | 固定内容与实际范围 |
|---|---|
| B 版本 / 实现提交 | `srp-b-local 0.4.0` / `c5e04a4ab2f9d80b98439e42228cc3515e0b0534` |
| B 源码 | [固定提交](https://github.com/DMoon22222/SRPAgent-Test-Demo01/tree/c5e04a4ab2f9d80b98439e42228cc3515e0b0534)；[评审 PR](https://github.com/DMoon22222/SRPAgent-Test-Demo01/pull/1) |
| 共同运行基线 | 框架 0.2.1、架构 0.3；固定 `55e9f3a945d58df60bd59ab8c57f206e3ebb67bd` |
| 入口 / 传输 | `srp_b:create_module` / 同进程 LocalTransport；目标源码仍交独立 Docker |
| 0.4.0 已验证 | 11 月 2 日：132 项 B 测试（含 44 项 SDK 内存 HTTP）、99 项共同框架；依赖安装及 wheel 独立解压加载，复用既有依赖 |
| 11 月 4 日核对 | 26 份源码与已推送 Git 对象一致；另生成真实 AST/规则公开样例，未调用模型或执行目标 |
| 仍待验证 | 真实 Claude 账号/模型/API、0.4.0 新 Docker 运行、干净依赖安装、O 独立接收、真实 A/C 全链 |
| 历史稳定入口 | 0.3.1 接入 `145bc77a271ac2efb22fc7e159090fe605f72602`，工具 `b3239cadf26da6360862f84a6da80f10717e8dcc` |

## 获取、安装与选择模式

接收方需要这两个私有仓库的访问权限。在自己的接收目录克隆 B 与共同框架并 checkout 上表的固定实现/运行基线。进入 B 的 `python_service`，先在兼容 Python >=3.11 的环境安装固定共同框架，再安装本组包：

```powershell
# rules 模式：基础依赖即可
python -m pip install -c requirements-local-v2.lock -e '.[test]'

# anthropic 模式：可选依赖与本次验证的SDK约束
python -m pip install -c requirements-local-v2-anthropic.lock -e '.[test,anthropic]'
```

规则模式用 [0.4.0 配置](integration/config.b-local.v0.4.0.example.json)；SDK 模式用 [Claude 配置模板](integration/config.b-local.claude.example.json)。新配置随本 B 登记 PR 提供，不假定原 55e9f3a 基线已含这些文件；取得后记录配置 SHA-256。A/C 仍为明确的 Mock，默认共同 `config.example.json` 保持原样。

SDK 模式必须将模型占位符替换为账号实际获授权的模型 ID，在本机进程环境注入 `ANTHROPIC_API_KEY`；配置不放密钥值。默认明确使用官方端点，团队批准的网关通过 `anthropic_base_url` 显式配置。模型窗口、tokenizer 和预算须另行锁定；本组不会把演示值填成正式材料。

详细参数、SDK token-count 预检、一次推理授权、真实用量/缓存词元、超时及未知结果、错误脱敏、保护视图和持久重放，见 [固定版本 SDK 说明](https://github.com/DMoon22222/SRPAgent-Test-Demo01/blob/c5e04a4ab2f9d80b98439e42228cc3515e0b0534/docs/claude_sdk_integration.md)。能力发现不调用 SDK；公开诊断不执行或重跑目标源码。

## 当前证据

- [0.4.0 默认规则能力](contracts/v2/capabilities_v0.4.0.json)、[11 月 4 日静态/规则样例](contracts/v2/examples_v0.4.0.json)及[样例核对](verification/claude_registration_samples_v0.4.0.json)。这些样例的模型、检索和目标执行均为 0。
- [11 月 2 日离线验证](verification/claude_sdk_validation.json)：保留其当时未提交的快照描述、测试日期和 26 份 B 仓库相对路径摘要。
- [11 月 4 日发布绑定](verification/claude_sdk_publication.json)：将上述原始快照绑定到实际推送的 c5e04a4；后续文档提交可推进 B 分支。
- [0.3.1 历史交付](p2_handoff_20261030.md)与其真实 Docker/P2 矩阵原样保留，旧样例继续注明原版本。精确源码检查应在相应固定提交执行，不将旧实验改写为 0.4.0 通过。

公开样例用于结构和事实核对；重新调用时须刷新关联标识、期限，并按实际内容重算哈希。

`mixed_validation` 表示已有混合技术证据，具体分版本范围以上表和每份原始摘要为准；它不是 O 签收。B-001 的 done 表示本组候选交付，TEST-001、INTB-001、O-001 和 MILESTONE-001 的正式状态由实际材料决定。

接收时按 [O 核对单](integration/receiver_checklist_v0.4.0.md)记录版本、模式、配置及实际意见；截止进展与仍缺材料见 [11 月 5 日准备报告](m1_readiness_20261105.md)。登记、PR 共享和检查通过均不补造接收人、签名或真实模型结果。

## 2026-11-07 三组混合联调补充

以下是晚于上述 11 月 4 日登记的新记录，不回写原候选的历史验收状态。2026-11-07 22:43（Asia/Shanghai），B 组以固定合成加法任务完成了一次 A/B/C 经 O 的混合联调，终态为 `accepted`，`mock=true`。本次路径上未发现需要修改 B 公共接口的阻塞。

| 组成 | 固定源码提交 | 实际运行范围 |
|---|---|---|
| A | `f1b20bd3b47fdab3060d1ab9b84afe1e95da9ecd` | `reliable_a:create_module`；生成与修复仍为 Mock |
| B | `6d99e31b99d50656fffc51a377752f9992b68dec` | `srp_b:create_module`；真实静态检查、Docker 执行和规则诊断 |
| C / O | `0d441d70c4223884aa300e72294a02761886cf36` | `my_c.adapter:create_module` 与原 O；decide/assess 在运行时适配 DeepSeek，retrieve 为 Mock |
| 模型 | `deepseek-flash`，官方 `https://api.deepseek.com` | 非思考模式、JSON 输出；保留 C 的提示、响应解析和契约校验，SDK 不自动重试 |
| 执行镜像 | `sha256:f5845583361a42bef20999c1795e8d5bfb9ada8ac9e1f0552889e48e04840c32` | 既有本地镜像，无构建、拉取或安全策略变更 |

本次 8 项必需业务能力均有调用，11 项交接检查通过；B 实际执行 3 次，依次为公开测试失败、修复后公开测试通过、受保护最终测试通过。诊断复用原始失败事实，未再次执行代码；固定测试及父版本关系经 O 守卫核对。A/C 请求中未出现隐藏测试正文或身份，运行容器已清理。

DeepSeek 实际调用 2 次：decide 为 419 输入 / 53 输出 tokens，assess 为 944 输入 / 178 输出 tokens，共 1,594 tokens；无模块错误或未知用量。模型拒绝了 Mock 证据，O 正确使用 `keep_no_rag` 回退，传给 A 的证据为空。该次记录没有覆盖真实合格证据进入 A 的路径，也不证明 RAG 收益。

本机私有原件位于 `python_service/.interop/abc-integration-deepseek-20261107T144342004180Z/integration.json`，其同目录保留 O 事件、制品与 B 状态。原件包含受保护验收数据，不随 Git 交付。另一次 C 模型 I/O 被替换的离线联调单独保留在 `.interop/abc-integration-offline-20261107T143048834045Z/`，不计为真实模型证据。

### 可复现入口与无密钥配置

使用 [联调入口](../python_service/scripts/run_abc_integration.py) 和 [DeepSeek 混合配置](integration/config.abc-mixed.deepseek.example.json)。历史运行使用临时入口；新增入口保存相同工厂选择、提供方适配方式和交接检查，不据此声称已重新执行上述真实模型/Docker 运行。

配置中的相对路径以 B 仓库根目录为基准：默认 A/C 位于相邻的 `framework-a`、`framework-c` checkout。接收方先取得对应分支和固定提交；位置不同时修改 `sources.*.path`。入口检查指定版本的运行源码，允许 B 后续仅文档或联调工具的提交；实际 HEAD 和依赖版本仍单独记录。要接入后续真实模块，应另选明确版本和适用配置，不把此 Mock 混合入口作为全真实运行。

Python 需 3.11+，使用同时具备 B 与框架依赖及 `openai` SDK 的环境。本次复用既有 Python 3.12.4 环境，版本为 openai 2.53.0、jsonschema 4.26.0、pydantic 2.13.4，不声称完成干净环境安装。以下命令从 B 仓库根目录执行：

执行模式还需本地已有配置指定的 Docker 镜像；入口不构建或拉取镜像。其他接收环境按 [B 的构建说明](../README.md)准备镜像，并在配置中填写实际 image ID，作为新的环境记录。

```powershell
# 默认只检查路径、固定源码版本与依赖；不取密钥、不调用模型、不启动 Docker。
.\python_service\.venv\Scripts\python.exe -B python_service/scripts/run_abc_integration.py

# 需要重新联调时才使用 --run：会调用收费模型并执行 Docker 测试。
.\python_service\.venv\Scripts\python.exe -B python_service/scripts/run_abc_integration.py --run
```

执行模式优先读取本机进程环境变量 `DEEPSEEK_API_KEY`，未设置时通过隐藏输入读取；不读取 `.env`，不接收命令行密钥，也不将密钥写入配置或结果。DeepSeek 客户端只在进程内替换 C 的模型服务绑定，原 A/B/C 分支代码不因此改写。

每次执行使用独立的 `python_service/.interop/abc-integration/<UTC时间戳>/`，保留版本、无密钥配置、模型请求/响应与真实用量、O 原件及检查结果，不覆盖旧记录。模型调用最多 4 次、修复最多 2 次，保留 O 的调用授权、总预算和 B 沙箱限制；未知结果不自动重试。正常退出码 0 表示本配置的混合接口检查通过，不代表 M1 正式接收。

目前仍缺 A 真实生成/修复、C 真实知识检索和目标 tokenizer、真实合格证据进入 A、规定任务集和其他必要分支，以及生产组/消费组与 O 的正式接收确认。

## 2026-11-22：A 新适配器复核与 B 联调边界适配

本次 A 固定为 `831b51f2690496d3ae1a3d04251ab28c12ab61cf`，C 仍为 `0d441d70c4223884aa300e72294a02761886cf36`；B 核心与 `23b9f0c23bd41824b79b3637fb09e311efe88a6d` 一致，本轮仅调整 B 联调工具、配置及测试。A/C 源码、B 核心、公共 Schema 和 Docker 安全政策未修改。

### 复核发现与适配方式

1. A 的公开 `call()` 已支持把 runner 结果映射成生成/修复信封。自带 `tests/test_reliable_a_envelope.py` 在本机 Windows 正常权限下为 **9 通过、3 失败**。失败落在固定测试字节比较；实际检查到测试夹具被文本写入转换为 CRLF，A 严格字节守卫将其拒绝。最初受限进程的临时目录权限错误另计，不算代码测试结果。A 的真实 SDK 固定测试写入仍需生产方核对 Windows 换行处理。
2. A 新生成信封固定声明 `python -m unittest`，B 当前只支持受控 pytest 目标。保留原始交接运行时，O 最终为 `human_review / NON_CODE_FAILURE_REQUIRES_REVIEW`，B 返回未执行事实，实际目标执行数 0。
3. B 新增的是**显式测试适配器**：用 A 的公开 `create_module(runner=...)` 注入确定性加法夹具，实际经过 A 新信封代码；夹具按 UTF-8 原字节写入固定测试，不执行目标源码。可选映射仅在 O 登记基线前把上述已知命令转换为 `python -m pytest tests`，分配新的 manifest_id；A 原始响应保存在私有 `a-review/original-a-responses.jsonl`，原 manifest 同时留在 `extensions.b_review`。测试与代码对象不改写，修复继承 O 登记的派生清单。其他命令不自动映射，B 核心对不支持命令的拒绝保持。
4. C 使用提交的 decide/retrieve/assess 逻辑，只替换模型判断为离线测试响应；检索仍为明确 Mock。该配置不取密钥、不联网。O 账本中的 2 次模型调用、450 tokens 是模拟计量，**实际外部模型调用为 0**。

这验证的是 B 维护的联调边界和新 A 交接代码；原始 A 直接接入仍受命令差异限制。A 模型生成/修复和证据判断为测试替身，不计为真实算法效果。

### 实际结果与复现

适配后一个固定合成任务终态为 `accepted`、`mock=true`：8 项业务能力均有调用，11 项交接检查通过。B 实际执行 3 次，公开测试首次失败、修复后通过、隐藏验收通过；原始失败传给 C/A，诊断未重跑，固定测试与父版本守卫通过。受控的合格 Mock 证据经过 C 封装后进入 A 修复请求，不能据此声称真实合格证据路径通过。容器已清理。

B 联调工具测试为 **11 项通过**，覆盖旧提供方适配、原始信封保留、测试字节保持、已知命令映射边界和离线模式不取密钥。没有改动 A 测试或为其改写断言，也没有执行全量回归。

使用新增 [A831 离线复核配置](integration/config.abc-a831.offline.example.json)，默认 A 位于相邻的 `framework-a-review` checkout。旧 DeepSeek 配置原样保留；以下命令从 B 仓库根目录执行：

```powershell
# 只检查本地输入。
python -B python_service/scripts/run_abc_integration.py --config docs/integration/config.abc-a831.offline.example.json

# 复现原始交接；预期退出码 1，并保留政策拒绝及未覆盖分支。
python -B python_service/scripts/run_abc_integration.py --config docs/integration/config.abc-a831.offline.example.json --run --raw-a-handoff

# 显式适配后的混合联调；会执行真实 Docker，不调用外部模型。
python -B python_service/scripts/run_abc_integration.py --config docs/integration/config.abc-a831.offline.example.json --run
```

本机私有记录分别为 `python_service/.interop/abc-a831-review/20261122T101555775912Z/`（原始交接）和 `20261122T101614506356Z/`（适配后）。每次复验生成新目录，不覆盖本次记录。临时单元测试目录已清理；运行原件留在忽略目录，不进入 Git。

真实 A 测试尚未执行：本机未安装 Claude Agent SDK，A 能力仍带 Mock 标记且没有真实 context_profiles；SDK 多轮调用与 O 单次授权的兼容性仍需 A/O 确认。真实 C 检索、目标 tokenizer 和全真实 M1 要求仍待补齐。B 侧本次适配未扩大模型授权或放宽任何完整性检查。

## 2026-12-03：按 A ffef492 对接原生 unittest

本次目标版本为 A `ffef49222745f3d12509bc371acfe3b275173b0f`、C `0d441d70c4223884aa300e72294a02761886cf36`。B 在 `23b9f0c` 基础上修改执行层和联调工具，当前为未提交工作区；原 11 月 22 日的清单转换仅用于旧版本复核，不能当作本次原生对接。

### 执行与交接调整

- B 的 `DockerRunner` 新增精确白名单命令 `python -m unittest discover -s tests -p test_*.py -v`，仅授权 `tests/` 下的固定测试。未开放任意参数、Shell 或 `run_tests.sh` 执行；原 pytest 路径保留。
- 标准库采集器 [unittest_runner.py](../python_service/srp_b/unittest_runner.py) 通过 `python3 -I -c` 仅在受控 Docker 内运行，按 unittest discovery 语义采集成功、失败、异常、跳过、expected failure、unexpected success 和子测试，并生成有界 JUnit 供既有解析器消费。没有把 unittest 转换成 pytest，也不在宿主导入目标代码。
- A 的原始 `BuildManifest`、公开测试及哈希不改写。实际执行驱动、采集器版本及摘要放在现有 `ExecutionResult.extensions.srp_b.execution_driver`；`ExecutionContext` 字段集合和公共 Schema 不变。原镜像和禁网、只读、非 root、资源/输出限制及容器清理继续生效。
- `create_a_review_module` 适配 A 新 `RunnerResult` 的父版本、目标尝试、改动文件和证据声明，并显式保留测试替身的 Mock 标记。新配置使用 unittest.TestCase 作为 O 预置测试，原样经过 A 新信封；旧配置继续用于旧版本复现。
- 单独核对省略 `provided_tests` 的 A 调用：A 包装器产生 `producer=A, kind=public` 的测试制品，B 原样接收并执行；`feedback_only` 诊断复用该次事实。首次登记后改测被拒绝，实际新增执行数为 0。此项由本地测试调用方代行 O，不表示共同 O 已完成自动采纳 A 自生成测试的流程修改。

### 本次验证与限制

针对性回归 57 项通过，定位元数据位置问题后新增专项 1 项通过；A 夹具项另在最新 A 版本下验证通过。首次测试收集缺少框架路径，显式选用已存在的框架后运行；没有安装新依赖或执行全量回归。

新 A 原始信封与真实 B 的混合链终态为 `accepted / mock=true`，8 项业务能力、11 项交接检查通过。B 执行 3 次：首次公开测试失败、修复后通过、隐藏验收通过；没有转换 A 命令或生成新的派生构建清单。原始失败、固定测试、父版本和隐藏视图守卫保持。

真实 Docker 边界另有 5 次目标执行，覆盖混合的成功/失败/错误/跳过/子测试（6 条逐项事实）、零测试（not_run、退出码 5）、超时、旧 pytest 成功及 A 自生成公开测试失败。后续诊断和改测拒绝不再次执行。测试驱动先后复用示例的 run、代码版本及 attempt 标识，均被既有守卫拒绝；修正调用方身份后继续未完成场景，已通过的执行没有重跑。

首次混合运行曾因把采集器元数据放入禁止扩展的 ExecutionContext 而返回错误；已改用 ExecutionResult 的既有扩展字段，专项测试及受影响联调通过。失败原件保留，未改写成成功。本次共 9 次目标执行，含该失败运行的 1 次、最终混合链 3 次和边界 5 次，运行探针不计入目标执行。

**实际外部模型调用为 0。** A 使用确定性 runner，C 模型判断使用离线测试响应、检索仍 Mock；O 账本的 2 次模型/450 tokens 为模拟计量，不能计作真实模型消耗或算法效果。当前支持的源码仍为单文件标准库任务，未扩展多文件源码或弱化依赖限制。

私有原件：`.interop/abc-affef-review/20261203T122846188323Z/`（首次失败）、`.interop/abc-affef-review/20261203T123005381936Z/`（最终混合链）、`.interop/unittest-boundaries-20261203T123139819555Z/verification.json`（执行边界与 A 自生成测试）。路径均位于 `python_service` 下，不提交 Git。

### 复现入口

使用 [新 A 原生 unittest 配置](integration/config.abc-affef.offline.example.json)，A checkout 默认位于相邻 `framework-a-latest`。在 B 仓库根目录运行：

```powershell
# 本次 B 核心尚未提交，显式登记改动文件的摘要，不能冒充纯净的 23b9f0c。
python -B python_service/scripts/run_abc_integration.py --config docs/integration/config.abc-affef.offline.example.json --allow-b-working-tree

# 真实 Docker 混合联调，A/C 推理离线，无需密钥。
python -B python_service/scripts/run_abc_integration.py --config docs/integration/config.abc-affef.offline.example.json --allow-b-working-tree --run
```

默认仍要求 B 运行源码匹配配置的固定版本。`--allow-b-working-tree` 仅允许 B 的本次变更，记录改动运行文件内容摘要；不放宽 A/C 版本核对。正式发布后应选择发布的 B revision，再按固定版本运行。O 的自生成测试登记政策、真实 A/C 全链和正式签收仍需对应负责人确认。

发布准备补充：实际 [默认能力声明](contracts/v2/capabilities_unittest_20261203.json)列出 pytest/unittest 及精确 unittest 命令，旧快照保持原样。新增能力字段专项测试通过；在临时隔离构建环境生成 wheel，核对采集器原字节入包、安装到独立目标目录后从 wheel 安装内容加载 B 工厂和能力声明，结果通过。复用现有运行依赖，未声称完成全新依赖环境安装；临时构建/安装及能力发现状态目录均已清理，没有新增模型或 Docker 执行。

### 2026-12-03 发布绑定

本轮 B 实现固定为 [`b75f342d066cc81f29777314458f1d888605200b`](https://github.com/DMoon22222/SRPAgent-Test-Demo01/commit/b75f342d066cc81f29777314458f1d888605200b)，版本仍为 `srp-b-local 0.4.0`，包含上文 A831 复核与原生 unittest 对接。后续配置/文档提交不改变此固定运行源码。最新 A 和 A831 两份复核配置中的 B revision 绑定该实现；入口默认选择最新 A 的离线配置。

以上“未提交”和 `--allow-b-working-tree` 描述保留验证发生时的状态。原始记录中的运行工作区及内容摘要不回写成发布时状态；发布准备仅补充能力发现、说明与安装包检查，没有为新增通过数字重跑 Docker 或模型。

接收方按实际目录调整 sources 路径，在匹配固定源码的 checkout 中可直接执行：

```powershell
python -B python_service/scripts/run_abc_integration.py
python -B python_service/scripts/run_abc_integration.py --run
```

默认只检查；`--run` 使用本轮离线 A/C 夹具及真实 B Docker，不需要模型密钥。原 DeepSeek 配置为 11 月 7 日固定版本复现材料，继续保留，需选择其对应源码。正式 O 接收、A 自生成测试的 O 登记流程及全真实 M1 均不因发布改为已完成。
