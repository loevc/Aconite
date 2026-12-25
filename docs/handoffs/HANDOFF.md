# HANDOFF — Aconite Agent 工程与学习交接

> **当前任务目标**见[24 周 Agent 架构与研发](../learning/GOALS.md)。课程已按天写入至 ACN-168，最后一周为[只读个人研究助手](../learning/week24.md)。仅编写源码与学习笔记，未运行测试或示例。下文保留早期交接背景，后续实施范围以用户明确授权为准。

> **接续更新**：下文保留首次交接快照。用户已授权按[四周计划](../learning/ROADMAP.md)逐日完成代码与笔记，进度以 ACN 提交为准。每阶段本地提交、不推送，遵循[协作约定](../../AGENTS.md)。本轮不编写或运行测试，不连接外部服务。

> 交接日期：2026-12-25。本文为当前会话的独立上下文，不要求 Codex 访问原始会话。
> 状态约定：**已确认**表示用户明确要求或确认的事实；**模型建议**表示导师提出的方案，尚未成为正式架构约束；**待确认**表示需要检查实际环境、源码或由用户决定的事项。教学示例不等于生产配置。

## 1. 原始目标与背景

**已确认**：用户希望亲自学习并实现 Agent 核心机制，最终构建一个足够复杂、具有成长性的智能体系统，而非仅调用框架完成 Demo。用户具有 Java/Go 后端工程经验，熟悉数据库、Redis、Elasticsearch、Kubernetes、DDD 等，可借用这些概念讲解 Python Agent 工程。先手写核心机制，再学习成熟框架与协议。

协作方式：Codex/助手担任技术导师，负责原理讲解、练习设计、实现指导、代码审查。用户亲自完成练习；未经明确授权，不直接修改仓库、不提前给出完整练习答案。用户提出具体实施请求时，按其授权范围执行。

## 2. 项目职责与决策历史

| 仓库 | 已确认职责 |
|---|---|
| Aconite | Agent 开发、学习与长期演进的主体 |
| Virelia | Windows 与 WSL 环境状态维护 |
| Asteria | Skills 与工程规范维护 |

早期曾将 Agent 实践放在 Virelia；用户已明确更正，后续 Agent 实践全部切换到 Aconite。Virelia 不再承担 Agent 主体职责。三个项目保持职责分离，不能在初期全部融合。系统应逐步成长，允许未来复杂化，但不提前引入复杂度。

**模型建议**：各项目独立开发、测试、部署，未来按真实需求通过 API/MCP 等协议协作。尚未确定任何跨仓库通信协议、依赖方向或部署拓扑。不要把 Asteria 或 Virelia 作为 ACN-001 的必需运行时依赖。

## 3. 环境、仓库与文件

**用户此前提供的环境**：Windows 主机 + WSL Debian；RTX 4070 Ti SUPER 16GB；Python 3.12；Docker、Ollama、vLLM、Open WebUI；本地模型 Qwen3:14B。Windows 承载 IDE 和临时业务调试，WSL 承载研发基础设施。具体服务当前是否启动、端口是否可达、模型实际安装情况需现场检查。

- Aconite：目标仓库名称已确认；本地绝对路径、远程 URL、分支、文件结构及当前 Git 状态未核实。不得凭名称推断路径或声称已读取源码。
- Virelia：此前通过连接器查看过公开仓库 https://github.com/loevc/Virelia 的 main 分支 README，内容为 `# Virelia` 和 `ai-local`；未审查其他源码，未修改仓库。该记录仅为历史，不代表当前仓库状态。
- Asteria：工程规范与 Skills 仓库；本轮未检查其最新文件内容。若需要应用规范，应先读取实际可用的项目指令及 Skills。
- 本轮没有已确认的 Aconite 源码文件路径，没有创建或修改任何项目代码，没有运行测试。HANDOFF.md 是交接文档，不代表已提交到仓库。

## 4. 已完成的理论学习与关键设计讨论

以下为教学进度，除明确标注的用户要求外，不应直接当作最终生产架构。

### 4.1 LLM、Context 与推理

已讨论自回归生成、Tokenizer、Embedding、模型权重、KV Cache、Prefill/Decode、TTFT/TPS、上下文窗口与持久化记忆的区别。独立请求不会自动记住用户历史；session ID 是应用层管理标识，不能替代实际传给模型的上下文。上下文越长通常带来更高的推理开销。教学例子：32768 token 窗口，每轮输入 500、输出 1000，粗略可容纳约 21 轮，实际还需预留系统提示、工具定义与输出预算。

### 4.2 Memory / RAG

用户提出：历史消息可持久化，根据当前查询检索相关信息；SQL LIKE 难以可靠覆盖语义，考虑向量数据库；高相似事实需要摘要与更新，维护 message_id 映射；高风险信息应强制检查，必要时用户确认。

模型解释：Embedding 的语义相似度不等于逻辑一致性或事实正确性；“喜欢香菜”和“不喜欢香菜”可能很相似，不能简单归因于 Tokenizer。Top-K 可能遗漏过敏等安全约束，造成真实风险。

**模型建议**：
- 原始历史（Episodic Memory）与当前有效事实（Semantic Memory）分离；保留来源、历史和审计。可类比事件日志与物化视图，但不等同于完整 Event Sourcing。
- MySQL 保存原文及结构化事实，向量索引负责检索；结合关键词、语义检索和元数据过滤。具体向量数据库未选型。
- 最近信息优先适用于普通偏好，不是全局覆盖规则。口味偏好与过敏是独立事实，喜欢某种食物不能推翻过敏声明。
- 事实可维护类别、来源、可信度、生效时间、风险等级、更新策略；安全约束不能只靠向量排序或 Prompt。
- 可考虑近期消息、摘要、语义记忆、归档等层次；暂不实现。

### 4.3 Structured Output 与职责边界

用户最初提出主语、宾语、状态、领域、风险的平行数组结构；模型指出数组关联不清晰，建议按独立 Fact 表达。教学示例：

```json
{
  "facts": [
    {"subject":"user","predicate":"food_preference","object":"香菜","value":"like","temporal":"current","evidence":"现在喜欢了"},
    {"subject":"user","predicate":"food_allergy","object":"香菜","value":true,"temporal":"current","evidence":"还是对香菜过敏"},
    {"subject":"user","predicate":"learning","object":"Python","value":true,"temporal":"current","evidence":"最近开始学习 Python"}
  ]
}
```

**已确认的用户设计立场**：不允许 LLM 直接操作 SQL；模型存在幻觉，数据库操作应交给 Agent/Runtime，保持职责分离。模型输出交给 Runtime 分类、验证和存储。用户提出 Retry + Validation、历史核验与反馈机制。

**模型建议**：Runtime 注入 user_id、tenant_id、session_id、message_id、时间、主键、版本及确定性风险策略，不信任模型生成这些系统字段。校验分为 JSON 语法、Schema、语义证据、业务规则、安全权限。格式错误可有限重试；权限失败不可通过重试绕过；新事实优先核验当前原始消息，不要求历史中已经存在。记录失败样本用于评估、Prompt 优化或后续微调，反馈不会自动改变本地模型权重。使用参数化 SQL、受控 Repository/Executor。

### 4.4 Function Calling、Tool Registry

已讨论三者区别：Structured Output 约束输出结构；Function Calling 表达调用意图及参数；Tool Execution 由程序实际执行。模型不会直接执行 Python 函数。

用户方案：注册工具名称和参数，调用模型时携带工具信息；新增工具通过注册机制接入，不修改核心调度逻辑。

模型建议：工具描述采用 JSON Schema，包含 name、description、parameters、类型、必填项、取值限制。工具定义与 Runtime handler/timeout/permissions 分离，以名称映射；仅执行已注册的 handler，不动态执行模型提供的代码。

```json
{
  "name": "get_weather",
  "description": "查询指定城市的天气预报",
  "parameters": {
    "type": "object",
    "properties": {
      "city": {"type":"string"},
      "days": {"type":"integer","minimum":1,"maximum":7}
    },
    "required": ["city"],
    "additionalProperties": false
  }
}
```

教学函数：`get_current_time() -> str`、`get_weather(city: str) -> dict`、`calculate(expression: str) -> float`。这些不是现有代码；天气示例 Schema 增加了 days，实际实现时必须使签名与 Schema 一致；查询指定时区时需明确时间工具参数。计算器不能直接对不可信表达式使用 eval。

建议先手动注册，未来可演进到装饰器、模块发现、SPI、远程发现。初期通过普通 Prompt 手写调用协议，再对比 Ollama 原生 tools 接口；具体协议尚未定稿（直接回答、单工具、多工具、工具结果关联 ID、错误格式均待设计）。

### 4.5 Tool Discovery 与授权

用户提出按领域路由：模型先返回领域，Runtime 加载对应工具，再交给模型选择；工具不存在时按领域优先级重新发现；用 RWX 标识操作权限。

模型建议：分层路由可进一步结合子领域与语义检索。全量注入 1000 个工具、每个 300 token 的教学假设会消耗 300000 token；即使筛选两个领域共 300 个工具仍约 90000 token，因此需要按需加载。模型可能不知道遗漏工具存在，不能仅依赖 TOOL_NOT_FOUND；可增加受控 `discover_tools(query)` 元工具及发现预算。

权限区分 Capability（工具能力）、Authorization（用户权限）、Task Scope（当前任务授权）、Risk Policy（风险策略）。RWX 是用户提出的自定义分类，不等同 Linux 文件权限；建议读状态为 R、修改配置为 W、重启/关机为 X、删除数据库为高危写操作，具体分类待确认。拥有 RWX 不代表本任务允许全部操作。执行前校验工具、参数、资源范围、授权和风险；高危操作按策略确认、拒绝或审计。

教学工具名称：`mysql_get_status`、`mysql_restart`、`mysql_drop_database`、`wsl_get_status`、`wsl_shutdown`、`mysql_get_logs`、`disk_get_usage`、`mysql_update_config`。均未确认实现；不得实际重启、关机或删除数据库。未来涉及环境能力时，应尊重 Virelia 的职责边界。

### 4.6 Agent Loop、状态与终止机制

用户提出路由树 + 回溯算法、会话 context 保存状态、根据执行节点传递信息、最大 retry 次数。

模型建议：第一版先用普通 Loop，未来按需扩展 Tree Search、DAG、State Machine。回溯决策不等于撤销真实世界副作用；重启、删除、发送消息等操作不能假设可回滚，需考虑幂等、补偿、审计。用户的树形方案保留为未来候选，并非永久否决。

概念流程：用户任务 → 构建上下文 → LLM 决策 → 判断是否结束 → 校验与执行工具 → 保存结果 → 重新构建上下文并继续决策。工具失败、预算耗尽、取消等也需要终止或明确反馈。尚未编写实际循环代码。

状态分层建议：Session State（会话历史）、Task State（目标/授权/进度）、Execution State（工具结果/步骤/执行次数）、LLM Context（单次推理输入视图）。Context 不应作为唯一持久化状态。保留完整执行记录，按需构建模型输入。

Retry 仅限制失败重试，无法阻止成功但重复的工具调用。教学预算示例：max_retries=3、max_steps=20、max_tool_calls=30、max_duplicate_calls=3、max_duration=120s、max_tokens=32000、未来 max_depth=5。全部是示例值，未确认生产配置；重复调用需考虑参数与状态变化。

教学任务：检查 WSL MySQL 是否运行，若停止则诊断原因，不重启服务。模拟结果 WSL Running → MySQL Stopped → 日志磁盘空间不足 → 磁盘 100% → 输出诊断。此为假设场景，不是用户机器的实际故障。

## 5. 当前进度与已暂缓方案

**当前阶段：ACN-001 尚待用户实现。** 已完成上述理论问答，但没有任何已验证的 Aconite 实现或测试。此前 VIR-001 的最小客户端练习迁移为 ACN-001。

| 方案 | 当前状态与原因 |
|---|---|
| Virelia 承载 Agent | 已被用户明确替换，职责不符 |
| 三个仓库初期融合 | 用户明确不采用，要求持续职责分离 |
| LLM 直接执行 SQL | 用户明确否决，幻觉、安全与职责问题 |
| 平行数组表达事实 | 模型指出关联歧义，建议独立 Fact；待实现时确认 |
| 全量工具注入 | 模型建议避免，Token 开销与选择质量问题 |
| 仅靠向量检索处理高风险事实 | 模型建议避免，可能漏检关键约束 |
| 仅靠 Retry 限制循环 | 模型指出无法约束成功的重复调用 |
| 第一版树形回溯、DAG、微服务、重量级 DDD | 暂缓建议，非永久否决；避免过早复杂化 |
| SDK/Agent 框架、原生 Tool Calling | 当前手写练习不使用；后续可以比较或引入 |

## 6. 下一步：ACN-001 最小 LLM Client

目标：让用户亲手完成一个可与本地 Ollama 通信的 Python 客户端。先检查 Aconite 工作区与环境，不自动修改文件。若用户请求指导，提供必要的接口解释、局部提示和测试思路，而非完整答案。

接口：`POST http://localhost:11434/api/chat`（默认示例地址，实际以运行环境为准）。

```json
{
  "model": "qwen3:14b",
  "messages": [{"role":"user","content":"你好，请介绍一下自己"}],
  "stream": false
}
```

响应解析参考（待用实际 Ollama 版本验证）：`message.content` 为回答，`prompt_eval_count` 为输入 token 数，`eval_count` 为输出 token 数，`total_duration` 为服务端总耗时（纳秒）；可用单调时钟测量客户端端到端耗时。若返回额外 thinking 字段，暂不要求处理；不要将缺失统计字段伪造为实际零值。

**验收标准（导师已布置的练习要求）**：

- [ ] 使用 Python 标准 HTTP 库、requests 或 httpx 调用 Ollama。
- [ ] 服务地址、模型名称可配置。
- [ ] 支持终端输入用户问题。
- [ ] 正确解析并输出模型回答。
- [ ] 输出输入与输出 Token 数量。
- [ ] 统计推理耗时，并明确计时口径。
- [ ] 处理连接失败、超时、HTTP 异常。
- [ ] 不使用 Ollama SDK 或 Agent 框架。

建议额外验证正常响应、服务未启动、模型不存在、超时、非预期响应格式；额外测试项不是用户已确认的硬性要求。当前不实现多轮对话、流式输出、Memory、Tool Registry、Agent Loop、DDD 分层或路由树。文件命名、目录结构、HTTP 库选择、配置方式、测试框架均未确认。

## 7. 后续演进计划（模型建议）

| 阶段 | 内容 |
|---|---|
| 00 | LLM Client：HTTP、响应解析、统计（当前 ACN-001） |
| 01 | Conversation：多轮消息、上下文管理 |
| 02 | Structured Output：JSON 协议、校验、有限重试 |
| 03 | Tool Registry：注册、发现、选择、执行 |
| 04 | Agent Loop：动态决策、状态、终止机制；学习 ReAct |
| 05 | Memory & RAG：持久化事实、语义检索、冲突处理 |
| 06 | Agent Security：授权、风险、审计（基础安全从首次工具执行起就应存在） |
| 07 | Advanced Orchestration：Tree、DAG、MCP、Multi-Agent，按需引入 |

早期课程还包括 Prompt/Context 与 Agent Engineering；上表为最新实践顺序建议，不是不可变的产品路线图。

## 8. 待确认事项与 Codex 接续指令

1. 确认当前工作目录是否为 Aconite，读取实际 README、项目指令（如存在的 AGENTS.md）、Git 状态与适用 Skills；不要假设这些文件已经存在。
2. 确认 Python 版本、Ollama 地址及模型可用性；Windows 与 WSL 的 localhost 连通性以实际环境为准。不要未经授权启动、重启或安装服务。
3. 询问或检查用户是否已经完成 ACN-001。若已有代码，优先按验收标准做 Code Review，指出问题及原因；若未完成，继续导师式指导。
4. 后续再确定工具调用 JSON 协议、状态模型、权限语义、持久化与向量数据库选型、预算、跨项目协议。不要把教学示例直接落为生产架构。
5. 用户明确授权实施时才修改代码，遵循实际仓库规范；未经要求不提交、不推送、不跨仓库修改。不得声称未执行的测试已通过。

**交接后的首要任务不是生成完整 Agent，而是帮助用户完成 ACN-001 并进行审查。** 保持中文交流，结合用户已有后端工程知识解释新概念，循序渐进；不要把已讨论的概念误报为已实现的功能。
