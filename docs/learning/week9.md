# 第9周 · 任务与执行状态

第 6 天的循环将历史存在栈内。本周把“任务走到哪里”显式放进不可变快照，调用者用过渡函数生成下一版本，给下周的落盘留出边界。

## Day 57 · ACN-057 任务身份

[runtime/state.py](../../src/aconite/runtime/state.py) · `Phase`、`Task`

任务编号跨重试保持不变。版本表达每次状态变化，步数只统计实际开始的动作，二者不能混作幂等键。

## Day 58 · ACN-058 合法过渡

[runtime/state.py](../../src/aconite/runtime/state.py) · `transition`

只列出允许的边，未列出的终态没有出口。等待中不应丢弃未决回执，撤销任务也不等于撤回外部动作。

## Day 59 · ACN-059 资源预算

[runtime/state.py](../../src/aconite/runtime/state.py) · `Quota`

使用外部传入的绝对截止时间，恢复进程时不会重新获得一整段执行时间。计量与预算需使用同一种单位。

## Day 60 · ACN-060 发起动作

[runtime/state.py](../../src/aconite/runtime/state.py) · `begin`

先记录即将发生的动作，随后才交给执行器。同一快照只允许一个未决操作，避免后来的结果覆盖先前回执。

## Day 61 · ACN-061 结果入账

[runtime/state.py](../../src/aconite/runtime/state.py) · `settle`

回执必须对应当前动作。即使实际消耗高于预估也照实入账，下一步再阻止超额执行。

## Day 62 · ACN-062 取消边界

[runtime/state.py](../../src/aconite/runtime/state.py) · `cancel`

中断只在安全边界生效。有未决外部操作时返回需要对账的信号，不能凭调用者超时断言失败。

## Day 63 · ACN-063 驱动决策

[runtime/state.py](../../src/aconite/runtime/state.py) · `next_action`

恢复时根据同一份快照判断下一步。对账优先于新任务和预算判断，避免额度耗尽后忽略已发生的副作用。
