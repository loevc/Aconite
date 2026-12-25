# 第22周 · 多角色任务委派

第 27 天分离了采集、分析、复核三个角色。本周重点是多个独立分析者如何在相同目标下共享额度并处理分歧。这里采用可信的进程内 Worker 回调，参数隔离不等价于主机隔离。

## Day 148 · ACN-148 委派契约

[agents/delegation.py](../../src/aconite/agents/delegation.py) · `Assignment`

每份委派显式携带任务、接收者、允许访问的证据和执行额度。使用独立编号防止相同任务下不同角色的结果串线。

## Day 149 · ACN-149 最小委派

[agents/delegation.py](../../src/aconite/agents/delegation.py) · `delegate`

子任务只能使用父任务有效权限的子集。执行身份沿用原用户，委派编号进入任务标识，使原任务审批不能直接复用。

## Day 150 · ACN-150 预算划分

[agents/delegation.py](../../src/aconite/agents/delegation.py) · `allocate`

整数除法留下的余额依次分给前几个角色。父任务应先留出汇总额度，未使用份额不能同时返还和继续消费。

## Day 151 · ACN-151 角色上下文

[agents/delegation.py](../../src/aconite/agents/delegation.py) · `packet`

先核对每条证据的实际身份与敏感度，再交给角色。传入材料应已由外层过滤，不把其他角色的对话附在任务里。

## Day 152 · ACN-152 结果接收

[agents/delegation.py](../../src/aconite/agents/delegation.py) · `Report`、`receive`

发送者身份来自可信调度器。引用必须属于委派集合，已消耗额度由执行器提供，不能由模型自行声明。

## Day 153 · ACN-153 分歧处理

[agents/delegation.py](../../src/aconite/agents/delegation.py) · `consensus`

只聚合回答同一个问题的报告。缺少证据、重复回执或意见分歧时交给人工复核，即使多数一致也不自动执行动作。

## Day 154 · ACN-154 协作编排

[agents/delegation.py](../../src/aconite/agents/delegation.py) · `coordinate`

调度器提供受限输入和计量，角色只返回观点与引用。缺失角色不能当作同意，真实并发需独立控制超时与取消。
