# 第3周 · 工具发现与授权

## Day 15 · ACN-015 工具目录与领域发现

[tools/catalog.py](../../src/aconite/tools/catalog.py) · 按领域筛选可见工具，对比描述开销。

对同一组可见名称，比较 cost(visible) 与 cost(select({"database"}, visible))。领域过滤减少模型输入，也可能漏掉磁盘工具。一个目录条目固定一个资源，风险和权限不交给模型填写。

## Day 16 · ACN-016 有界再发现

[tools/discovery.py](../../src/aconite/tools/discovery.py) · 候选不足时扩展领域并限制发现次数。

以 database、host 为优先顺序。第一次展开数据库工具，日志出现空间不足后再请求 host。expand 每次最多加入一个新领域。发现次数和工具执行次数分别计数，换领域不能扩张授权。

## Day 17 · ACN-017 身份与任务授权

[tools/access.py](../../src/aconite/tools/access.py) · 交叉约束能力、身份、资源与任务范围。

同一个用户可有读日志与模拟重启两项授权，诊断任务只给读日志。只要 user grants 或 task scope 缺少完整三元组，require 就拒绝。Access 是任务快照，长任务需要外部机制刷新撤权状态。

## Day 18 · ACN-018 风险策略

[tools/approval.py](../../src/aconite/tools/approval.py) · 为高风险操作绑定一次性审批，拒绝越权。

按 bind、人工确认、consume 的顺序阅读。审批绑定用户、任务、能力和冻结参数，无法补齐缺失权限。60 秒只是教学值。票据保存在单个进程里，未使用的过期票据需在长期服务中清理。

## Day 19 · ACN-019 审计轨迹

[tools/audit.py](../../src/aconite/tools/audit.py) · 串联请求、拒绝、失败和成功，限制记录内容。

追踪 execute 的 requested 与终态事件，按 trace 关联一次执行。越权和缺少确认记录 denied，参数或处理函数异常记录 failed。若只有开始记录，可能是进程中断，不能据此推断操作未发生或盲目重试。

## Day 20 · ACN-020 MCP 消息边界

[tools/mcp.py](../../src/aconite/tools/mcp.py) · 手写初始化、列举与调用的本地协议子集。

按 initialize → notifications/initialized → tools/list → tools/call 阅读。请求 ID 用于匹配响应，审计 trace 用于追踪内部调用，两者职责不同。参考 MCP 2025-06-18 的[生命周期](https://modelcontextprotocol.io/specification/2025-06-18/basic/lifecycle)与[工具接口](https://modelcontextprotocol.io/specification/2025-06-18/server/tools)。这里只实现消息子集，未提供完整服务端。

## Day 21 · ACN-021 受控工具链

[tools/gateway.py](../../src/aconite/tools/gateway.py) · 通过同一策略接入本地工具与协议入口。

沿 exchange 阅读数据库日志、补充发现主机工具、读取磁盘和模拟越权请求。对照返回消息与 executor.events。第三周复盘时区分发现、授权、确认与审计。协议编号不是幂等键，同一请求重复送达仍需单独处理。
