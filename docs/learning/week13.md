# 第13周 · 时态记忆

沿用第 10 天的有效事实视图，把“北京工作、搬到上海、回北京出差”分别建模为工作地点、住址和目的地。比较事实生效日、记录日和查询日，不用一个更新时间替代三个概念。

## Day 85 · ACN-085 双时间事实

[memory/temporal.py](../../src/aconite/memory/temporal.py) · `Claim`

有效期描述现实何时成立，记录时间描述系统何时得知。统一使用同一时间基准，半开区间避免相邻版本在边界重叠。

## Day 86 · ACN-086 历史视图

[memory/temporal.py](../../src/aconite/memory/temporal.py) · `as_of`

回顾过去的决策时不能引入后来才知道的证据。按用户过滤放在召回与冲突处理之前，避免跨用户混杂。

## Day 87 · ACN-087 冲突保留

[memory/temporal.py](../../src/aconite/memory/temporal.py) · `conflicts`

仅对单值关系做冲突检测。两个同时有效的居住地需要澄清，多个出差目的地可以并存。

## Day 88 · ACN-088 记忆整合

[memory/temporal.py](../../src/aconite/memory/temporal.py) · `consolidate`

相同事实只需展示一次，但每个出处要保留。先按时间筛选再合并，否则历史声明可能被当作当前证据。

## Day 89 · ACN-089 衰减与必读

[memory/temporal.py](../../src/aconite/memory/temporal.py) · `prioritize`

半衰期控制普通记忆的排序权重，不改变事实有效期。高风险记录单独返回，不能依赖较高分数碰巧进入前几名。

## Day 90 · ACN-090 来源隔离

[memory/temporal.py](../../src/aconite/memory/temporal.py) · `partition`

可信来源由应用维护。可疑记录进入待核查集合，不能被自动编入系统指令，未核实的风险也需要提示人工查看。

## Day 91 · ACN-091 主动遗忘

[memory/temporal.py](../../src/aconite/memory/temporal.py) · `withdraw`

移除指定用户来源并列出受影响的关系供重建。此操作只清理当前投影，原始库、向量索引和备份需独立执行保留策略。
