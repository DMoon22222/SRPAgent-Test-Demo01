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

## 2026-12-05：真实 A/B 与 C 无检索决策本地联调

本次为未提交、未推送的本地验证。B 运行核心保持 b75f342（HEAD 8e220bf）；C/O 保持 0d441d7；A 以 ffef492 为基础，增加以下必要 Windows 兼容补丁，不能描述为未改动的远端 A：

- `generate_manifest.py` 的两处辅助文件写入显式指定 LF，避免 Windows CRLF 不满足 A 自身的规范字节校验。
- `public_runner.py` 在全部路径授权检查通过后，仅对将被替换的源码清除 Windows 只读属性；写入后仍恢复只读。固定测试、构建、父版本及路径守卫保持。

配置明确列出两个文件的本地摘要，预检拒绝其他未登记的 A/B/C 运行源码变动。首次构建失败及首次修复失败保留原件；先离线复现、修复并验证兼容问题，再重跑受影响分支，没有重跑已通过的自然生成链。

### 环境与配置

复用 `python_service/.venv`，安装 `claude-agent-sdk==0.2.178`、`PyYAML==6.0.4`、`tokenizers==0.23.3`；SDK 自带 CLI 为 2.1.318，不改系统现有 CLI。现有 OpenAI SDK 为 2.53.0，`pip check` 无依赖冲突。不是全新依赖环境安装验证。

A 使用公开 `reliable_a:create_module(use_sdk=True, sdk_config=...)`，接入 DeepSeek 官方 Anthropic 兼容端点；C 保留公开模块和提示，仅适配官方 DeepSeek OpenAI 兼容调用。凭据从已有 `DEEPSEEK_API_KEY` 读取，只在本次进程使用；不写配置、日志或 Git。两项现有本机假 API 连线测试通过，不计真实模型调用。

模型为 `deepseek-flash`；官方 `/models` 返回 DeepSeek-V4.1-Flash、窗口 1,048,576。使用官方 Hugging Face tokenizer，固定 revision `314113f8a7dadb388215396ba5fbee2c610a04d6`，只下载 tokenizer JSON、不下载模型权重。文件位于忽略的 `.interop/model-cache/`，摘要和来源 URL 在配置内；不是字符数替代。输入上限 32,768，输出预留 8,192，安全余量 512，SDK 附加输入上界沿用 A 对相同 SDK/CLI 的 8,192 配置。实际调用用量另由服务端返回并经现有守卫核对。

保持 O 同进程 LocalTransport、外部固定 unittest 公开/隐藏测试、B 规则诊断与固定 Docker 镜像。O 单次 A/C 模型授权仍为一次，不启用内部多轮扩权；最多一次修复。`no_rag`、零检索预算、零证据额度，运行入口额外拒绝 C retrieve/assess。没有更改共同 Schema、O 预算逻辑或测试采纳政策。

### 实际结果

所有运行原件均在私有忽略目录 `python_service/.interop/ab-live-no-rag/`，保留失败，不上传隐藏材料。

| 原件目录 | 组成与结果 | 模型调用 / tokens | B 目标执行 |
| --- | --- | --- | --- |
| `20261205T052221565409Z-natural` | 初次 A 构建辅助文件换行不一致，blocked / human_review | 1 / 1266 | 0 |
| `20261205T052501892905Z-natural` | 真实 A 生成→B 公开测试→B 隐藏验收，accepted / mock=false | 1 / 1197 | 2 |
| `20261205T052527900789Z-seeded-repair` | B 失败/诊断、C 真实无检索；A 修复因只读文件替换受阻，human_review | 2 / 11424 | 1 |
| `20261205T052710658834Z-seeded-repair` | 人工错误父代码→B 失败/诊断→C 真实无检索→A 真实修复→B 复测及隐藏验收，accepted / mock=true | 2 / 11460 | 3 |

合计真实模型调用 **6 次、25347 tokens**，B 目标执行 **6 次**，包括两次失败运行；只统计成功链会低估本次成本。C 两次原始模型回复均为 `no_retrieval`，实际检索和 assess 调用为 0。最终修复链核对原始失败进入 C/A、反馈诊断不重跑、固定测试、父子版本、隐藏测试不进入 A/C，检查通过。新增入口定向测试、构建字节回归和 A 现有 no_rag/越权保护测试通过；初次测试的临时目录权限错误及漏导入修正后，仅补验受影响项。

自然生成首轮直接通过，C 和修复未触发。故障样例使用明确标记的确定性初始减法代码，仅 C 决策和 A 修复调用真实模型，因此该链保留 mock=true。它证明修复交接，不是 A 自然生成失败后的全真实链；不代表真实 C 检索、RAG 收益、10 题任务集、完整 M1 或 O 正式签收。

### 使用入口

先准备配置中的 tokenizer 文件及两处显式 A 兼容补丁，使用已有环境变量，从 B 仓库根目录执行：

```powershell
python_service/.venv/Scripts/python.exe -B python_service/scripts/run_ab_live_no_rag.py
python_service/.venv/Scripts/python.exe -B python_service/scripts/run_ab_live_no_rag.py --run
# 独立故障注入链；不是真实生成失败，按需运行。
python_service/.venv/Scripts/python.exe -B python_service/scripts/run_ab_live_no_rag.py --run --scenario seeded-repair
```

配置为 [config.ab-live.no-rag.example.json](integration/config.ab-live.no-rag.example.json)。默认预检不调用模型或 Docker；实际运行产生新的私有记录。已通过的本次链不为增加通过次数而重复运行。两处 A 补丁仍需向 A 组反馈并由其接收，未代替 A 提交或推送。

## 2026-12-05 后续：12 题开发子集与真实冒烟

这批任务独立于前述加法验证，不能沿用其通过结论。来源为 HumanEvalPlus v0.1.10、QuixBugs 固定提交 `4257f44b0ff1181dedaedee6a447e133219fcebf`、两道自建 Python 3.11.5 标准库 API 题。先登记计划和选题，再准备判定器；固定测试清单冻结后才调用模型。

| 类别 | 已固定任务 |
| --- | --- |
| HumanEval+ 生成 6 题 | 6 parse_nested_parens、14 all_prefixes、26 remove_duplicates、35 max_element、43 pairs_sum_to_zero、63 fibfib |
| QuixBugs 已有缺陷 4 题 | find_first_in_sorted、is_valid_parenthesization、lis、max_sublist_sum |
| 自建 API 2 题 | bisect 重复值计数、Decimal ROUND_HALF_UP 字符串金额舍入 |

HumanEval+ 保留全部原始 base 输入，按源顺序选最多 16 个不重复的增强输入；字符串/列表长度最多 32，fibfib 的 n 不超过 100，界限及排除数均登记。QuixBugs 原 JSON 测试按偶数下标公开、奇数下标最终验收，不改预期。12 题共 46 条公开断言、117 条受保护最终断言，公开/最终输入无重复。全部是开发数据，`final_hidden` 只表示单 run 可见性隔离，不表示模型未见题或独立 benchmark。

HumanEval+ 输入以公开发布包为源，参考实现只在真实 B Docker 内产生预期，再复验冻结断言；没有在宿主执行或导入数据集目标源码，没有给模型参考实现。所有 12 道参考实现通过冻结断言；4 道原始缺陷中，find_first_in_sorted 超时/测试结果未知，其余 3 道产生实际断言失败，不能把超时写成测试失败。此阶段真实 B 目标执行 22 次、模型 0 次。后续补来源链接时复用了原执行事实，没有重复已通过执行。

两份 CPython v3.11.5 的 bisect/decimal 原始文档保留来源、版本、原始内容摘要和段落起始行，共 656 个段落。原文、参考解答、受保护测试、模型输出分开保存；知识材料不包含任务参考解答、测试或最终反馈。当前只是供 C 接入的真实资料，未实现/验证 C 真实检索或合格证据打包。

许可原件随私有资料保留：EvalPlus 发布包 Apache-2.0、原始 HumanEval MIT、QuixBugs MIT、Python 文档 PSF（代码示例另有 0BSD）。数据集原文与解答不进 Git。共同仓库只新增规范要求的脱敏 `plan.json`、`dataset_manifest.json`、`run_index.jsonl`，位于 `experiments/b-dataset-pilot-20261205/`；清单保存来源版本、选择规则、数量、摘要与限制，不保存题目原文或隐藏断言。

### 三道预登记真实冒烟的实际结果

沿用相同 A/B/C/O 及显式 A Windows 补丁、真实 DeepSeek、B 固定镜像和 no_rag 政策。没有扩大单次授权、放宽文件保护，或按模型结果换题。

| 任务 | 终态与原因 | 模型调用 / tokens | B 目标执行 |
| --- | --- | --- | --- |
| HumanEval/26 | human_review；A 返回“SDK generation attempted to update a fixed or unsupported file”，交接前被拒 | 1 / 1869 | 0 |
| QuixBugs/find_first_in_sorted | human_review；真实 B 超时，诊断 next_action=collect_information，O 以 NON_CODE_FAILURE_REQUIRES_REVIEW 停止 | 0 / 0 | 1 |
| SRP/decimal_round | human_review；同样触发 A 固定/不支持文件更新保护 | 1 / 2099 | 0 |

本轮 3 道冒烟 accepted 为 0，但不能据此报告通用代码正确率为 0%。两次停在 A 输出政策，一次停在超时后信息不足；C decide/retrieve/assess 实际调用均为 0。真实模型共 2 次、3968 tokens，B 执行共 23 次（准备 22＋冒烟 1）。另 9 道任务没有运行真实模型；不能把参考实现通过写成 A 通过。没有根据最终验收反馈改提示、测试或选题。

适配相关单元测试 17 项通过，之后新增已使用数据集不可重写保护专项 1 项通过；没有重复模型调用或执行全量回归。模型运行后的工具补充仅禁止覆盖已使用的任务集，原始计划/清单和运行时工具摘要均保留。阻断应分别交由 A 输出约束复核、超时公共证据与诊断政策复核处理，本次未自动修复对方算法或更改 B 对未知结果的处理。

私有资料根目录为 `python_service/.interop/dataset-pilot-20261205/`：`bundle.json` 包含完整测试/参考实现，`oracle.json` 为准备执行原件，`knowledge.json` 为带位置文档段落，`live_index.json` 和 `live/` 保存三道实际尝试。不可整目录发布。准备命令为 `python_service/.venv/Scripts/python.exe -B python_service/scripts/dataset_pilot.py prepare --docker`；有模型记录后工具拒绝覆盖该任务集。真实冒烟为 `... dataset_pilot.py live --task <预登记任务ID>`，同题尝试后不自动重跑；后续扩展应另登记计划版本。

本次完成数据准备和可复现的受阻接入验证，不代表 12 题真实模型验收、C 检索、RAG 收益或 M1 签收。所有修改尚未提交、推送。

## 2026-12-05 后续：B 真实模型错误判断双后端对照

按用户明确选择，比较 B 默认规则诊断和真实 DeepSeek 模型增强诊断。为聚焦 B，模型直接生成单文件源码，不经过 A 的交接包装，也不调用 C/O；不以此替代前述 ABC 接入结果。先固定 16 个样本槽位、判定方法与预算，再调用模型：8 个原任务正常生成，8 个要求模型产生指定缺陷的受控变体，所有源码均来自真实模型、没有手改。受控变体不是自然模型错误。

独立标签由 AST（只解析不执行）和单独的 Docker unittest 结果采集器给出，不采用模型自报类别或 B 返回的类别。裁判仅复用 B 的有界管道工具，未复用 B 的结果解析或诊断。B 随后实际静态检查/执行，相同公开事实分别送两个诊断后端；不提供参考实现、隐藏测试或缺陷意图。全部目标源码只在禁网、只读、非 root、限资源容器内运行。

| 指标 | 默认规则 | 真实 DeepSeek 增强 |
| --- | --- | --- |
| 错误类别与独立标签一致 | 16/16（100%） | 16/16（100%） |
| 有错/无错判断一致 | 16/16（100%） | 16/16（100%） |
| 错误样本检出 | 7/7 | 7/7 |
| 正常样本误报 | 0/9 | 0/9 |
| 错误样本漏报 | 0/7 | 0/7 |
| 阶段标签一致 | 16/16 | 16/16 |
| 诊断完成 | 16/16 | 16/16 |
| 诊断阶段实际目标执行 | 0 | 0 |

实际类别为 none 9、syntax_error 1、runtime_error 4、test_failure 1、timeout 1。8 个正常生成样本均通过本轮公开测试；要求“不闭合括号”的变体实际生成了有效程序，也按 none 评分，没有按意图强贴错误标签。分类只针对固定公开测试观察，不表示代码在所有输入上正确。

B 的现有模型后端只增强根因说明，类别、原始事实和证据守卫仍来自相同规则。因此两列相同不证明模型提高分类正确率。DeepSeek 实际解释 6 个错误样本，能指出缺冒号、未定义变量、字符串加整数、除零、空列表索引及去重语义偏差；规则多给通用错误说明。超时样本两者均保留 root_cause=null / collect_information，未为凑模型调用强造根因。解释支持性仅由本次 Codex 对代码/事实初查，独立人工审核 0，不报告通用根因解释准确率。

真实模型共 8 次、73232 tokens：生成 2 次/6470 tokens，B 解释 6 次/66762 tokens；其余 10 个样本没有推理。SDK 为 B 已声明的 Anthropic 1.17.0，通过 DeepSeek 官方兼容接口，token 预检真实可用。调用方 SDK 适配只显式关闭 thinking，不替换模型响应、不改 B 提示、类别、Schema、守卫或核心代码。

首次评测调用方单次 token 授权 33792 大于沿用夹具的 8192 总预算，32 个诊断请求被 GRANT_EXCEEDS_BUDGET 正确拒绝，模型诊断调用 0。原计划和请求响应保留，另登记调用方修正：匹配新预算、授权和关联编号后，仅复用 16 份原始事实补做诊断；未重生成、重测或调整分类规则。独立裁判执行 15 次、B 执行 15 次，共 30 次目标执行；语法错误只解析，预算修正后新增目标执行 0。

评分分母、真实 SDK 适配、禁止宿主执行源码三项离线测试通过，调用方预算匹配/事实保持专项 1 项通过，依赖检查通过。完整原件在 `python_service/.interop/b-live-diagnosis-20261205/raw.json`，包含原预检拒绝、独立观察、真实 B 事实及两后端逐例响应；不可整目录上传。共同仓库 `experiments/b-live-diagnosis-20261205/` 保存预登记计划、调用方修正说明与脱敏 `analysis.json`；执行入口及限制见 [evals README](../evals/README.md)。全部为小规模开发评测，不能称盲测、独立自然错误集、全真实 ABC 或 M1 签收。修改尚未提交、推送。

## 2026-12-05 新增 40 题 B 双后端验证（本地未发布）

继续使用现有 HumanEval+ v0.1.10 与 QuixBugs 固定版本，从未使用过的题号中以 seed=20261205 各抽 20 题。20 个 HumanEval 由真实 DeepSeek 正常生成，不指示制造缺陷；20 个 QuixBugs 使用上游原有缺陷代码。所有参考实现先在独立 Docker 验证，公开断言共 571 条；保留上游测试转换与默认慢用例跳过语义。生成只见 base 测试，B 诊断见固定公开事实，不发送参考答案或留存测试。

| 本批范围 | 默认规则 | 真实 DeepSeek 增强 |
| --- | --- | --- |
| HumanEval 正常生成 20 题 | 20/20（100%） | 19/20（95%） |
| QuixBugs 有可靠真值 17 题 | 16/17（94.1%） | 14/17（82.4%） |
| 主分类正确率，含 unknown 和后端阻止 | 36/37（97.3%） | 33/37（89.2%） |
| 按计划全部 40 题的正确完成比例 | 36/40（90%） | 33/40（82.5%） |
| 正常代码误报 | 0/18 | 0/18 |
| 明确将错误判为 none | 0/19 | 0/19 |
| unknown / 模型输入超限阻止 | 1 / 0 | 1 / 3 |

37 个有真值样本为 none 18、test_failure 17、timeout 1、runtime_error 1。HumanEval/130 的递推与 HumanEval/103 的舍入实现自然生成错误，规则均检出；模型对前者输入超限，对后者完成解释。QuixBugs/pascal 同时存在断言失败和 IndexError，独立裁判按预登记优先级标为 runtime_error，而 B 两后端保守返回 unknown / collect_information，因此本轮计为未正确分类，不是判定成功。模型另在 subsequences、wrap 输入超过固定 32768 token 授权，未提高额度或重试。

mergesort、find_in_sorted、gcd 的独立裁判输出超过留存上限，三题保留为无法可靠取得真值，未执行后续 B 诊断；不纳入 37 题准确率，仍计入计划总数和完成比例。未知和阻止不算正确；不能因误报/明确漏报均为 0 就称所有错误均已检出。模型后端与默认后端仍共用分类规则，只增强解释，因此上述差异主要是输入限制与完成率，不是两套独立分类器比较。独立人工根因审核 0，不报告根因语义正确率。

实际模型调用 18 次：生成 4 次/15351 tokens，诊断 14 次/299414 tokens（含缓存输入），总计 314765 tokens；其余 20 个已完成的模型后端结果因无可解释假设而不调用模型。参考执行 60 次，候选独立裁判执行 40 次，B 候选执行 37 次，总计 137 次受控目标执行；诊断阶段再执行 0。全部调用无推理重试，B 核心、公共契约和安全守卫未修改。评测工具相关 4 项单元检查通过，未运行全量回归。

预登记、模型请求前冻结补充、清单和脱敏 `analysis.json` 位于规范仓库 `experiments/b-dataset-batch40-20261205/`；私有源码、请求、测试和原件在 B 忽略目录 `python_service/.interop/b-dataset-batch40-20261205/`。执行方式见 [evals README](../evals/README.md)。本批是 B 开发验证，不是完整 benchmark、全真实 ABC 闭环或 M1 签收。未提交、未推送。

## 2026-12-05：A+B 多题真实生成与修复验证（本地未发布）

本轮按固定清单验证 8 道真实 A 生成题和 3 道上游缺陷修复题，经现有 O/LocalTransport 调度，B 使用真实 Docker 与默认规则诊断；需要修复时 C 只进行真实 no_retrieval 决策，不调用 retrieve/assess。数据复用前两批冻结材料，没有调整断言或给 A/C 参考答案、隐藏测试。两道新增题的隐藏参考检查分别通过；其他已通过的参考事实复用。

| 类别 | 固定题目 | 实际结果 |
| --- | --- | --- |
| 真实 A 生成 8 题 | HumanEval/26、35、43、63、103、115，SRP/decimal_round、bisect_count | 生成交接 8/8；公开与隐藏验收通过 7/8 |
| 真实 A 修复上游缺陷 3 题 | QuixBugs/is_valid_parenthesization、lis、max_sublist_sum | 首批 2/3；证据字段说明修正后仅复核 lis 并通过，最终三个父问题均通过公开/隐藏测试 |

首批统一配置 11 题为 accepted 9、stopped 1、human_review 1；随后只复核被协议字段阻止的 lis。按每题最新结果为 10/11，但这是包含一次显式版本变更复核的功能验证，不能写成同一配置独立 benchmark 的通过率。QuixBugs 初始代码来自上游、由标记的 seed 适配器交付，保留 mock=true；其 A 修复与 C 决策是真实模型。自然生成验收成功的 7 题为 mock=false。

### 修正及证据

1. A 的固定测试生成提示原先既要求生成全部测试，又要求不更新 provided_tests。离线回归确认该歧义；改为固定测试场景只交付源码，明确禁止把固定测试（即使内容不变）放进 file_updates，版本为 `a-public-structured-v5-fixed-tests`。原先受阻的 HumanEval/26 与 decimal_round 在本批均通过。旧失败没有保留实际越权文件路径，不能断言其历史原因已逐条重建；修正前带观察记录的 HumanEval/26 也已通过，说明阻塞并非每次必现。
2. B 联调入口使用 `patch.dict(os.environ)` 恢复整个环境表，Windows 会丢失 Git 配置中继承的空值，后续 Git 预检报 missing GIT_CONFIG_VALUE。已离线复现，改为仅恢复入口显式设置的环境变量。两次中断均在下一题 API/目标工作前，显式核对空任务目录后继续，未重跑已通过题目或参考执行，没有改 Git 配置/授权。
3. lis 首次真实修复把 B 的 execution_id 写入 C evidence_ids，现有守卫正确拒绝。A 通用修复提示补充“B 执行事实 ID 不是 C 证据 ID；无证据包必须返回空数组”，版本为 `a-public-repair-v36-evidence-scope`。不删除模型返回的错误 ID、不放宽证据资格；只在新配置下复核这一条失败链，真实修复及公开/隐藏验收通过。

两处原有 Windows 兼容补丁继续保留。A 仍以 ffef492 为基础，当前注册的 3 个改动文件为 generate_manifest.py、public_runner.py、test_sdk_alignment.py；具体摘要和各阶段配置保存在计划补充及私有原件。B 运行核心 b75f342、C/O 0d441d7、公共 Schema、固定测试、预算、父版本和沙箱限制未修改。25 项固定测试/路径/生成相关回归、3 项批量工具检查、1 项环境恢复回归、12 项修复证据及非法交接回归通过；测试组存在重叠，不声称全量回归。

### 仍未通过的真实算法修复

HumanEval/103（rounded_avg）真实生成在公开测试通过 18/20；B 识别 test_failure，C 无检索，A 返回了真实修复交接。模型把舍入表达式改成错误的减法式，复测降为 4/20，O 按 `MAX_REPAIRS_REACHED` 停止，未进入隐藏验收。原模型响应、父子代码与失败事实保留；没有手改生成代码、删除测试或增加修复轮数。因此已验证自然失败反馈和真实修复尝试，但尚无成功的自然生成失败后修复样例；不能将上游缺陷修复替代这一结论。

### 成本、记录与入口

包括修正前诊断运行、首次失败和 lis 针对性复核，共 19 次真实模型调用、90599 tokens：A 14 次，C 无检索决策 5 次。B 目标执行 28 次，新增参考执行 2 次，合计 30 次；诊断再执行和实际检索均为 0，没有推理自动重试或未知用量。首批本身为 16 次模型/73968 tokens/23 次 B 执行，成本不隐藏首次失败。

入口为 [run_ab_multitask.py](../python_service/scripts/run_ab_multitask.py)，复用 [live 入口](../python_service/scripts/run_ab_live_no_rag.py) 和[当前配置](integration/config.ab-live.no-rag.example.json)。默认运行只做数据和版本检查，不调用模型；`--run` 是收费真实运行。本次已完成的批次不能覆盖或重跑；`--resume` 仅用于确认尚无 API/目标记录的中断任务，不能重试未知调用或已完成批次。当前文件是记录后版本，重现实验需按计划选择对应阶段源码与配置，另建获授权实验记录。

规范仓库 `experiments/ab-multitask-20261205/` 保存计划、阶段补充、固定清单及脱敏 analysis.json。私有原件位于 B 忽略目录 `.interop/ab-multitask-20261205/`，其中 batch_index.json 保留首批结果，evidence-scope-recheck/ 保留 lis 复核，diagnostic-before-fix/ 保留修正前诊断。原始记录和隐藏材料不得整目录上传。A 的本地修改仍需 A 组评审；未提交、推送或代填正式验收/M1 状态。

## 2026-12-05 B 分支交付：真实联调工具、补丁与实验结果

本次交付包括真实 no_rag 联调入口、数据适配工具、B 双后端评测和多题 A+B 联调工具，以及对应测试、配置和脱敏结论。此前各实验段落中的“尚未提交/推送”描述实验完成时的状态；本节为后续 B 分支交付入口。B 核心仍为 b75f342、软件版本 0.4.0，公共 Schema 和安全守卫不变。

| 实验 | 规范仓库 B 分支结果入口 | 结论范围 |
| --- | --- | --- |
| 12 题数据准备及 3 题真实冒烟 | [数据清单](https://github.com/H1Unter3/Collaborative_Reliable_CodeGen_Loop/blob/b/local-v2-handoff/experiments/b-dataset-pilot-20261205/dataset_manifest.json)、[运行索引](https://github.com/H1Unter3/Collaborative_Reliable_CodeGen_Loop/blob/b/local-v2-handoff/experiments/b-dataset-pilot-20261205/run_index.jsonl) | 参考通过；当时真实冒烟均受阻，保留原结果 |
| B 16 样本双后端对照 | [逐例统计](https://github.com/H1Unter3/Collaborative_Reliable_CodeGen_Loop/blob/b/local-v2-handoff/experiments/b-live-diagnosis-20261205/analysis.json) | 正常生成 8＋受控变体 8，两后端分类均 16/16；非自然错误泛化成绩 |
| 新增 40 题 B 对照 | [逐例统计](https://github.com/H1Unter3/Collaborative_Reliable_CodeGen_Loop/blob/b/local-v2-handoff/experiments/b-dataset-batch40-20261205/analysis.json) | 37 题有可靠真值，规则 36/37、增强 33/37；所有超限和未知保留 |
| A+B 多题真实生成/修复 | [逐例统计](https://github.com/H1Unter3/Collaborative_Reliable_CodeGen_Loop/blob/b/local-v2-handoff/experiments/ab-multitask-20261205/analysis.json) | 真实生成验收 7/8；上游缺陷修复初批 2/3、lis 协议复核后最终 3/3；自然舍入错误修复仍失败 |

### A 补丁与阶段对应

B 交付携带两个小型评审补丁，不替 A 组修改远端分支或确认接收。两份均以 A `ffef49222745f3d12509bc371acfe3b275173b0f` 为基线，选择其中一份应用，不能叠加：

- [初批补丁](integration/a-ffef492-initial-batch-20261205.patch)：固定测试生成提示 v5、原修复提示 v35，以及已登记的 Windows 兼容修正。逐文件 SHA 与初批 `plan-amendment.json.checked_sources.A` 一致。
- [最终补丁](integration/a-ffef492-interop-20261205.patch)：另含修复证据范围提示 v36 和相关回归，对应 lis 针对性复核及当前 [live 配置](integration/config.ab-live.no-rag.example.json) 的 A 摘要。

两份补丁均已在临时目录从固定基线应用并核对全部 3 个文件哈希，没有重跑模型实验。应在该基线的干净 A checkout 中先执行 `git apply --check <补丁路径>`，再执行 `git apply <补丁路径>`；保持项目原有 LF 属性。初批复现需使用计划记录的初批 A 摘要，不能混用最终配置。实验期间的环境恢复与元数据修正均按阶段保留原始摘要；当前批量工具不是覆盖历史批次的命令。

数据集原文、参考实现、隐藏测试、模型请求/响应、私有运行状态和密钥均不随 Git 发布。工具读取固定的私有材料；复现者需按清单取得获授权数据及对应版本，已有运行不得覆盖。规范仓库保存计划、清单和脱敏结果；原始运行在本地忽略目录保留。

## 2026-12-05：原 A 工作区升级与新 C 真实检索链路（本地未发布）

按用户要求，原 `F:/srpTest/framework-a-latest` 已从 ffef492 更新为远端 A `1c8c0ad15bb8b42a62ab2c6dc8cb6865fb8704df`；旧本地改动先与已发布 B ed3dca8 的补丁逐文件核对，再反向移除并切换，不丢弃其他用户变更。旧补丁与历史原件保留。C 的原远端分支仍为 0d441d7，本轮从新版 A 取得已合入的 C 检索代码；A/C/O 均使用该工作区固定版本，B 核心不变。

B 新增 [真实检索配置](integration/config.abc-retrieval.live.example.json)和[运行入口](../python_service/scripts/run_abc_retrieval_live.py)。使用原生 O/LocalTransport、真实 A SDK 和 B Docker；C 通过公开工厂启用 SQLite FTS5/BM25，decide/assess 保留原实现，经官方 DeepSeek 兼容接口调用真实模型。没有将编排搬进 B，也没有改公共 Schema、B 核心或 C/O 守卫。

### 环境与必要适配

- 既有虚拟环境新增 `lxml==6.2.1`，`pip check` 通过。B 镜像仍固定原 image ID，实际 Python 3.11.5；未在沙箱安装依赖。
- 索引仅使用官方 Python 3.11.5 Expressions HTML，下载源为 `https://docs.python.org/release/3.11.5/reference/expressions.html`，SHA-256 为 `b0e3f362512c637d86bdc411690ddd2def6637d4cd0fbad41cc6241198e1139f`。索引不含参考解答、任务测试或隐藏反馈。按现有真实 DeepSeek tokenizer 计量，证据额度 4096。
- 新版 A 保留原单入口交付、修复上下文去重及质量门禁。仅移植 Windows 辅助文件 LF、已授权源码只读替换兼容，以及已实际再次复现的“B 执行/诊断 ID 不能作为 C evidence_id”说明，修复提示标为 `a-public-repair-v39-evidence-scope`。
- [新版 A 评审补丁](integration/a-1c8c0ad-retrieval-20261205.patch)仅适用于 A 1c8c0ad；已临时应用并核对当前三个文件摘要。旧 ffef492 补丁不直接叠加。A 本地补丁仍待生产组评审。
- 原总预算 4 次模型/150000 tokens 不足以满足现有 O 的检索预约（检索调用预留最多 4 次模型和 163840 tokens，实际本地检索为 0 模型）。改为调用前登记总预算 6 次模型/250000 tokens，每次 A 仍一轮，C decide/assess 合计最多两次；未改 O 默认授权、结算或证据质量规则。调用前预检现已拒绝这类不足配置。

### 三次实际尝试

| 阶段 | 来源与结果 | 模型调用 / tokens | B 执行 / 检索 |
| --- | --- | --- | --- |
| 原预算 natural-rounding | HumanEval/103 真实 A 自然生成失败；B 诊断、C 决策后因检索预约不足停止，budget_exhausted / mock=false | 2 / 2979 | 1 / 0 |
| 调整预算 natural-rounding | 八项能力均调用；实际检索命中字面量说明，C 正确拒绝并 keep_no_rag；A 引用了 B 执行/诊断 ID，被原守卫阻止，human_review / mock=false | 4 / 18005 | 1 / 1 |
| 证据范围说明修正后 controlled-add | 明确的初始减法缺陷→B 失败/诊断→C 真实检索与评估→A 真实修复并引用证据→B 公开复测与隐藏验收，accepted / mock=true | 3 / 10485 | 3 / 1 |

成功链中 C 从真实索引得到加法运算官方说明，接受一条证据并原样交给 A；A 的 evidence_ids 与 evidence_links 引用同一条目。全部八项能力、原始失败交接、固定公开测试、父子版本、诊断不再执行及隐藏视图检查通过。初始缺陷来自明确标记的受控夹具，不是真实 A 自然生成；真实模型发生在 C 决策/评估和 A 修复，不能去掉 mock 标志。

合计 9 次真实模型调用、31469 tokens（A 4 次、C 5 次），B 目标执行 5 次，真实检索 2 次，检索模型与诊断再执行均为 0。三次记录均保留，未知用量 0，无推理自动重试。自然舍入任务仍未证明成功的全真实证据修复；检索相关性与 A 证据 ID 遵循仍有实际失败证据。本次不等于 M1 签收、通用知识覆盖或 RAG 收益。

原 A/C/B 工厂与适配相关离线检查 30 项通过，证据范围相关 12 项通过，后续预算与独立导入检查 4 项通过（组间有重叠）。未重复全量回归或已通过的目标执行。规范仓库 `experiments/abc-retrieval-20261205/` 保存计划、知识清单、阶段冻结及脱敏分析；实际查询可能包含题目原文，公开记录只保留查询哈希，全文和模型/隐藏原件在 B 私有忽略目录 `.interop/abc-retrieval-20261205/`。

默认运行 `python_service/.venv/Scripts/python.exe -B python_service/scripts/run_abc_retrieval_live.py` 只预检；`--prepare` 只准备已固定的知识索引，`--run --scenario ...` 才调用真实模型与沙箱。已有实验目录拒绝覆盖；当前工具包含事后新增的调用前预算门禁，原运行摘要保留实际执行时工具摘要，后续运行须另登记对应版本，不能覆盖或重写原记录。原 no_rag 配置继续绑定旧 A 历史基线，不混用新工作区。新改动未提交或推送。

## 2026-12-05：50 题真实 C 批量验收（本地未发布）

按用户确认，A `1c8c0ad` 中的 C 作为本轮真实 C；不再使用旧 C 检出。新增[批量入口](../python_service/scripts/run_abc_batch_acceptance.py)，复用原真实检索运行器、A/B/C 公开工厂及原生 O。B 核心和公共契约未改。

固定种子 2026120502，从满足预先静态边界的 109 个 HumanEval+ 未使用任务中抽取 40 题真实生成；另从先前 B-only 题集中抽取 10 个 QuixBugs 原始缺陷，初始代码明确标注为数据集输入，仅修复使用真实 A。两组分别统计。新批次不强加模型错误、不根据结果换题，不代表官方 benchmark 成绩或未见评测。

50 题参考实现全部经独立 Docker 核对，固定 654 条公开、350 条隐藏断言。HumanEval+ 保留全部 base 输入与 8 个公开补充输入，另 8 个补充输入用于最终验收；Python 字面量保留 tuple/list 区别。QuixBugs 保留原比较及必要的生成器/tuple 转换，按唯一输入奇偶划分公开/隐藏，保留上游默认慢例排除。该修复组曾有公开测试暴露，不能称为盲测。

每题最多一次修复，always_rag 在真实公开失败后触发；首轮通过不强行调用 C。总量上限为 200 次模型、200 万 tokens、450 次目标执行（含参考和独立核对）。用量未知或预约未结算时暂停批次，不重试同一调用；恢复仅跳过已保存的完成记录。完整原件在私有 `.interop/abc-batch50-20261205/`，规范仓库 `experiments/abc-batch50-20261205/` 只保存计划、哈希清单、版本冻结和脱敏结果。

在 B 仓库根目录使用既有虚拟环境执行：

```powershell
python_service/.venv/Scripts/python.exe -B python_service/scripts/run_abc_batch_acceptance.py select
python_service/.venv/Scripts/python.exe -B python_service/scripts/run_abc_batch_acceptance.py prepare --execute
python_service/.venv/Scripts/python.exe -B python_service/scripts/run_abc_batch_acceptance.py run --execute
python_service/.venv/Scripts/python.exe -B python_service/scripts/run_abc_batch_acceptance.py analyze --execute
```

`select` 只查看选择；`prepare` 执行参考代码，不调用模型，已有 bundle 拒绝覆盖；`run` 调用真实模型和 B；`analyze` 对实际 B 输入做独立沙箱核对，缓存已经核对的相同源码/测试，不再调用模型。准备依赖此前已下载的固定许可数据和官方文档，原始数据不随 Git 交付。实际结果以对应 analysis.json 为准；不存在生产组/O 签收时不声明正式 M1 完成。

实际 50/50 均运行，终态 accepted 42、human_review 6、stopped 2。自然生成 34/40（85%）通过，均首轮通过；3 题公开失败请求修复，仍未获得成功的自然错误修复。上游缺陷 8/10（80%）完成真实修复及隐藏验收；其初始代码来自数据集，保留 mock=true，C 和修复模型是真实实现。

B 99 次执行接受独立 Docker 复核：98 次获得可靠真值且全部一致，1 次 QuixBugs/find_in_sorted 原始失败的裁判输出超限。13 次已有反馈诊断不新增目标执行；其中 12 次有可靠真值，分类 12/12 正确，另 1 次未纳入正确率分母，未知项仍保留。不能称为 13/13 或全数据 100% 准确；此处为默认规则诊断，不是增强模型诊断对照。

C 从同一实际索引检索并评估 13 次：12 次拒绝后 keep_no_rag，1 次为 QuixBugs/flatten 接受 yield 文档证据，A 实际引用后修复通过。八项能力均实际调用；隐藏内容泄漏、模块错误和未知模型用量均为 0。HumanEval/132 形成自然全真实链并在修复后仍失败，按次数上限停止；尚无自然错误成功修复，更不能据此宣称检索收益。

8 个未通过任务分为：A 生成阶段尝试添加/替换测试文件被拒绝 3 题（28、64、99）；完整修复输入超过授权预算 2 题（10、81）；修复后仍错 2 题（HumanEval/132、QuixBugs/powerset）；next_palindrome 返回与父源码逐字节相同却声明 modified_files，被原守卫拒绝。没有为通过率扩大预算、放宽文件保护或改测试。

实际模型 77 次/276923 tokens：A 51 次/239744，C 26 次/37179，与 O 账本一致；B 99 次执行、独立核对 99 次、参考准备 90 次，合计 288 次目标执行。批量工具相关离线检查 10 项、后续新增超时统计检查 1 项通过；首次受限环境的临时目录权限错误保留为环境失败，正常权限下完成必要检查。未运行全量回归。规范仓库 analysis.json 同时附原件摘要、阻塞元数据及 C 命中来源，查询原文、参考解答、固定测试和模型原件保持私有。当前批次不补齐固定 no_rag 路由、静态错误、未知/迟到/截断或幂等注入的全部新版本证据，也不代替 A/C/O 正式签收。未提交、未推送。

### 后续 B 职责边界补查与 M1 条款校正

里程碑要求自然全真实链到明确终态，允许合规失败和停止，没有算法成功率阈值；不把“自然错误修复成功”单独增加为硬门槛。HumanEval/132 的自然真实链停止、flatten 的合格证据修复和 12 次拒绝回退均保留有效范围。上述成功修复缺失仍是 A 的质量改进项，M1 还需核对对应组分支证据和真实接收确认。

旧 P2 使用的 O d3f4674 与当前 A 1c8c0ad 中 O/契约目录无差异。B 自旧 0.3.1 后修改过诊断、持久状态及执行器，因此针对当前 B/O 运行既有边界、隐藏视图和父关系 42 项，全部通过；另在现有 B 测试文件补 stdout/stderr 截断的两项行为检查，原事实/截断标记/partial 解析保留，诊断不重跑，两项通过。总计 44 项，未运行全量测试；执行后端为明确不执行代码的替身，实际模型和目标执行新增均 0。B 业务代码、A/C/O 和公共 Schema 未修改，也没有重跑 50 题。

脱敏来源、选定测试和结果追加于原 analysis.json 的 `b_boundary_followup`；42 项边界的私有合成原件在 `.interop/abc-batch50-20261205/b-boundary-followup/`。旧物理执行证据保持原日期/版本，当前同一 B b75f342 的真实 unittest 边界和 50 题执行记录继续适用。详细 A/C/O 责任及接收事项见[接收核对单补充](integration/receiver_checklist_v0.4.0.md)。本次没有向其他组发消息、代签收、提交或推送。

## 2026-12-05：真实 C 接入、50 题结果及 B 边界检查发布

本次 B 分支提交收录真实 C 接入/批量运行工具、无密钥配置、A 1c8c0ad 评审补丁、相关测试与接收说明；规范仓库 B 交付分支收录两批脱敏实验及 B 当前边界检查。上文“本地未发布”和“未提交/推送”描述实验执行当时状态；本节为后续发布说明，不改写实际实验版本或结果。

- [B 工具及测试分支](https://github.com/DMoon22222/SRPAgent-Test-Demo01/tree/b/local-v2-adapter)。
- [规范仓库 B 交付分支](https://github.com/H1Unter3/Collaborative_Reliable_CodeGen_Loop/tree/b/local-v2-handoff)。
- [真实检索三次尝试](https://github.com/H1Unter3/Collaborative_Reliable_CodeGen_Loop/blob/b/local-v2-handoff/experiments/abc-retrieval-20261205/analysis.json)。
- [50 题及 44 项边界逐例结果](https://github.com/H1Unter3/Collaborative_Reliable_CodeGen_Loop/blob/b/local-v2-handoff/experiments/abc-batch50-20261205/analysis.json)。

实际实验采用 B ed3dca8、运行核心 b75f342；工具本身以记录的文件摘要锁定。发布提交新增工具/测试/材料，未修改 B 运行核心、A/C/O 或公共 Schema。固定配置仍保留执行时版本，不能为了绑定新发布提交而重写冻结配置或原件。三次检索实验和 50 题结果均保留全部失败；42/50 accepted、98/98 有真值执行一致/1 裁判未知、12/12 有真值分类正确/1 真值未知。44 项 B/O 后续检查使用明确标记的执行替身，新增真实模型和目标执行均为 0。

本次发布不含数据集原文、参考解答、隐藏测试、模型请求/响应、索引数据库、环境凭据及运行原件。A 补丁作为评审材料交付，没有推送到 A 分支；不修改其他组的代码和签收状态，不合并 main，不将发布视为正式 M1 完成。此前已通过的模型/Docker 和边界测试不因发布而重复执行。

## 2026-12-06：后续联调上下文及修复额度调整

原模型总窗口为 1,048,576 tokens，但单次输入授权仅 32,768。使用实际 tokenizer 和 A 原提示组装方式离线重算 50 题批次的 HumanEval/10、HumanEval/81 修复请求，完整输入（包含系统提示及 8,192 SDK 预留）分别为 37,133 和 43,225 tokens，超过原额度。

[新配置](integration/config.abc-retrieval.expanded.example.json)用于后续实验，已成为 [真实检索入口](../python_service/scripts/run_abc_retrieval_live.py)的默认配置：

| 配置 | 原额度 | 后续额度 |
| --- | --- | --- |
| 模型总窗口 | 1,048,576 | 1,048,576 |
| 单次输入 / 输出 tokens | 32,768 / 8,192 | 131,072 / 16,384 |
| 证据 tokens | 4,096 | 8,192 |
| 最多修复次数 | 1 | 3 |
| C decide＋assess 调用上限 | 2 | 6 |
| O 总模型调用 / tokens 上限 | 6 / 250,000 | 16 / 2,500,000 |
| O 检索 / 执行预约上限 | 2 / 4 | 6 / 6 |
| 单运行时限 / 本地传输调用时限 | 300 / 120 秒 | 900 / 180 秒 |
| C 模型请求超时 | 30 秒 | 60 秒 |

输入额度只扩大允许范围，不填充无关上下文；总预算是上限，仍按真实使用结算。B 保持规则诊断、检索保持原生 FTS。预检按修复次数检查 C 的 2 次/轮额度及 O 检索的 4 次模型临时预约，防止新窗口被旧总预算拦住。A 每次生成/修复仍只授权一轮模型；三次修复分别走 B 复测和新的 O 授权。成功验收后由 O 提前结束，不用满次数。多轮结果检查覆盖全部诊断和各轮交接的合格证据。

默认运行命令仍只预检：

```powershell
python_service/.venv/Scripts/python.exe -B python_service/scripts/run_abc_retrieval_live.py
```

可用 `--config <文件>` 和 `--experiment <目录>` 显式选择新实验。默认原件目录为 `.interop/abc-context-20261206/`，计划/冻结位置为规范仓库的 `experiments/abc-context-20261206/`。本次没有创建新实验或执行 `--prepare` / `--run`；实际调用仍须先固定该次任务、知识清单、配置和运行摘要，原有冻结检查继续有效。

相关离线测试 **11 项通过**，包含旧一轮/新三轮预算经原生 O 账本逐步预约及结算、输入窗口越界、C 旧上限拦截、多轮证据引用检查。上述两道原受阻请求和 HumanEval/132 原修复请求均通过新额度下的 A `authorize_turn` 校验；仅更新内存中的授权配置及时间，没有调用模型或执行目标代码，不能据此新增修复成功记录。

原 `config.abc-retrieval.live.example.json`、50 题冻结配置及结果均保留。历史复现使用对应发布版本和原摘要，不能用新版工具覆盖旧批次。本次仅修改 B 联调配置、入口、相关测试及说明，B 核心、公共 Schema、A/C/O 源码和已有 A 本地补丁保持原状；尚未提交或推送。

### 同日真实模型复测

按用户要求，调用既有 DeepSeek，对原批次 HumanEval/10、81、132 的真实 A 失败代码进行针对性复测。初始代码从原生成记录原样重放，工厂保持 mock 标记并明确来源；C 决策/评估、A 修复模型及 B Docker 执行均真实。没有重新生成三道题，也不以此计算新的自然生成正确率。

| 任务 | 实际修复调用 | 公开测试过程 | 隐藏验收 / 终态 |
| --- | --- | --- | --- |
| HumanEval/10 | 1 次，交付完成 | 1/13 → 13/13 | 8/8，通过 accepted |
| HumanEval/81 | 2 次，第一轮交付完成 | 3/14 → 4/14 | 第二轮 `modified_files` 与实际变更不一致，human_review |
| HumanEval/132 | 3 次，均交付完成 | 18/22 → 14/22 → 10/22 → 18/22 | MAX_REPAIRS_REACHED，stopped |

实际完整修复输入最高 43,010 tokens（含系统提示及 SDK 预留）；132 第三轮为 37,821，均超过原 32K 授权，现已调用模型。新额度解除上下文拦截，三轮修复及预算结算正常。修复候选的算法正确性和交付一致性仍存在失败，未放松原守卫或更换固定测试。

合计 **18 次真实模型调用、194,136 tokens**：A 修复 6 次 / 170,261 tokens，C 决策及评估 12 次 / 23,875 tokens；B 目标执行 9 次，原生 FTS 检索 6 次，B 诊断复用事实且再执行 0 次。6 次证据评估均拒绝条目并 keep_no_rag；10 的成功修复据此不视为 RAG 收益。无未知用量和模块错误，固定测试及隐藏视图检查通过；没有重跑此前 50 题或漏掉本次失败。

新增的重放来源标记离线测试 1 项通过。原先 11 项额度测试没有重复运行。本次调用前冻结计划、任务/测试摘要、知识清单、配置和运行来源，脱敏结果见规范仓库 B 分支 [analysis.json](https://github.com/H1Unter3/Collaborative_Reliable_CodeGen_Loop/blob/b/local-v2-handoff/experiments/abc-context-20261206/analysis.json)。模型全文、任务和隐藏材料在私有 `.interop/abc-context-20261206/`，原批次保持不变。修改及新结果尚未提交、推送。

### 本次交付范围与运行位置

本次提交收录扩展额度配置、多轮预算预检与结果检查、重放来源标记、对应测试及说明；规范仓库 B 分支收录本轮五份脱敏实验材料。上文“尚未提交/推送”保留阶段完成时的状态，实际发布以各仓库提交和远端分支为准。实验源 B d05b07e、A/C/O 1c8c0ad、原冻结摘要及 50 题结果均不回写。

本轮 O 和 A/B/C 在本机同一 Python 进程经 LocalTransport 交接，目标代码在本机独立 Docker 执行；A/C 模型推理使用 DeepSeek 云端。GitHub 保存代码和脱敏证据，本轮结果不是 GitHub CI 或云端沙箱执行结果。

接收方复核使用固定源码/补丁、依赖及镜像说明、无凭证配置、测试入口和脱敏结果。任务原文、固定隐藏测试及模型原件按现有规范从受控位置取得，密钥由运行者自行配置。当前发布没有生成独立可移植验收包；接收方复现及正式接收意见仍待实际核对，不因推送自动变为已签收。
