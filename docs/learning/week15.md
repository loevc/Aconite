# 第15周 · 知识图谱与实体消歧

上一周解决了哪些片段值得阅读。本周把显式关系组织成带方向和时间的边。沿着“人 → 公司 → 城市”理解为什么工作单位所在地不能自动推出个人住址。

## Day 99 · ACN-099 实体标识

[memory/graph.py](../../src/aconite/memory/graph.py) · `Entity`

实体 ID 在所属用户内唯一，类型区分同名人员、项目和地点。名称改变时保留标识，避免已有关系失效。

## Day 100 · ACN-100 名称归一化

[memory/graph.py](../../src/aconite/memory/graph.py) · `canonical`

统一大小写和兼容字符只用于查找候选。规范化可能让不同原文碰撞，因此保留原始名称，不自动合并实体。

## Day 101 · ACN-101 消歧

[memory/graph.py](../../src/aconite/memory/graph.py) · `resolve`

按用户、类型和别名共同定位。找不到与同名冲突需要不同的后续处理，不能依赖列表顺序猜测。

## Day 102 · ACN-102 关系证据

[memory/graph.py](../../src/aconite/memory/graph.py) · `Edge`

关系有方向、来源和有效期。查询时必须保留方向，工作于某机构不意味着代表该机构发言。

## Day 103 · ACN-103 邻接视图

[memory/graph.py](../../src/aconite/memory/graph.py) · `adjacency`

只为可见的实体和许可来源建立边。过滤发生在遍历前，防止利用隐藏节点推断关系。

## Day 104 · ACN-104 有界路径

[memory/graph.py](../../src/aconite/memory/graph.py) · `path`

广度优先搜索按边数找一条短路径，访问集合避免环。最短路径不一定最可信，限制深度也可能漏掉远距离关系。

## Day 105 · ACN-105 解释路径

[memory/graph.py](../../src/aconite/memory/graph.py) · `explain`

空路径代表起点与终点相同，找不到路径仅表明当前范围没有证据。逐边呈现来源，不能自动把多跳关系当成传递事实。
