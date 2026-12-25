# 第4周 · 规划与协作

## Day 22 · ACN-022 目标与计划

[agents/plan.py](../../src/aconite/agents/plan.py) · 把诊断目标拆为可引用的有序步骤。

先读 plan 的每个 purpose，再看 sequential 如何交给 Board.read 执行。工作区共享调用额度和证据，授权仍由第三周的 Executor 检查。固定计划适合步骤明确的任务，健康场景下会浪费日志和磁盘查询。
