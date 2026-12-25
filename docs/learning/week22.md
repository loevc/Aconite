# 第22周 · 多角色任务委派

第 27 天分离了采集、分析、复核三个角色。本周重点是多个独立分析者如何在相同目标下共享额度并处理分歧。这里采用可信的进程内 Worker 回调，参数隔离不等价于主机隔离。

## Day 148 · ACN-148 委派契约

[agents/delegation.py](../../src/aconite/agents/delegation.py) · `Assignment`

每份委派显式携带任务、接收者、允许访问的证据和执行额度。使用独立编号防止相同任务下不同角色的结果串线。

## Day 149 · ACN-149 最小委派

[agents/delegation.py](../../src/aconite/agents/delegation.py) · `delegate`

子任务只能使用父任务有效权限的子集。执行身份沿用原用户，委派编号进入任务标识，使原任务审批不能直接复用。
