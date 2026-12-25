# 第4周 · 规划与协作

## Day 22 · ACN-022 目标与计划

[agents/plan.py](../../src/aconite/agents/plan.py) · 把诊断目标拆为可引用的有序步骤。

先读 plan 的每个 purpose，再看 sequential 如何交给 Board.read 执行。工作区共享调用额度和证据，授权仍由第三周的 Executor 检查。固定计划适合步骤明确的任务，健康场景下会浪费日志和磁盘查询。

## Day 23 · ACN-023 路由树

[agents/routing.py](../../src/aconite/agents/routing.py) · 根据观察值选择后续分支，遇到未知值停止。

从 ROOT 追踪两条路径。MySQL 运行时直接到 healthy，停止时才请求日志。未知状态保留为 insufficient。终止原因表示走到了哪一片叶子，报告则解释具体证据。动态路由能少读数据，但路径覆盖受分支定义限制。

## Day 24 · ACN-024 受限回溯

[agents/backtrack.py](../../src/aconite/agents/backtrack.py) · 证据不足时切换只读路径，共享执行预算。

对比 logs 缺失和 logs 给出其他原因两种情况。前者可返回分叉点查归档，后者不应挑选有利证据。选择路径时保留真实来源名称，board.calls 仍包含失败路径。教学快照假定归档属于同一次故障，真实场景还要核对时间。

## Day 25 · ACN-025 依赖图

[agents/dag.py](../../src/aconite/agents/dag.py) · 按就绪条件执行，处理环、缺失依赖和失败传播。

日志与磁盘都依赖服务状态，汇总依赖两个分支。图先排层，再执行，unknown 会阻止依赖节点，独立兄弟仍可采集。阻塞时提供标有状态的部分结果。依赖就绪只说明前置数据可用，服务健康时是否继续查询仍需业务条件。

## Day 26 · ACN-026 幂等与补偿

[agents/effects.py](../../src/aconite/agents/effects.py) · 用内存操作演示重复提交与有条件撤销。

用同一键重复申请维护标记只取回原回执。补偿比较版本号，即使中间有人改回相同值，也不能当成从未变动。锁只保护本进程内的操作。不可逆操作没有通用补偿，本例不注册为诊断工具。

## Day 27 · ACN-027 多角色协作

[agents/team.py](../../src/aconite/agents/team.py) · 让采集、分析、复核角色隔离上下文并交接证据。

采集者根据状态查询，分析者给出原因和引用，复核者单独判断是否接纳。collaborate 可显式注入 model_analyst(client)，默认使用规则角色。复核拒绝时只返回未获支持的状态。函数参数隔离了上下文，不提供操作系统级沙箱。
