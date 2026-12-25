# 第3周 · 工具发现与授权

## Day 15 · ACN-015 工具目录与领域发现

[tools/catalog.py](../../src/aconite/tools/catalog.py) · 按领域筛选可见工具，对比描述开销。

对同一组可见名称，比较 cost(visible) 与 cost(select({"database"}, visible))。领域过滤减少模型输入，也可能漏掉磁盘工具。一个目录条目固定一个资源，风险和权限不交给模型填写。

## Day 16 · ACN-016 有界再发现

[tools/discovery.py](../../src/aconite/tools/discovery.py) · 候选不足时扩展领域并限制发现次数。

以 database、host 为优先顺序。第一次展开数据库工具，日志出现空间不足后再请求 host。expand 每次最多加入一个新领域。发现次数和工具执行次数分别计数，换领域不能扩张授权。
