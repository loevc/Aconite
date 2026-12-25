# 第3周 · 工具发现与授权

## Day 15 · ACN-015 工具目录与领域发现

[tools/catalog.py](../../src/aconite/tools/catalog.py) · 按领域筛选可见工具，对比描述开销。

对同一组可见名称，比较 cost(visible) 与 cost(select({"database"}, visible))。领域过滤减少模型输入，也可能漏掉磁盘工具。一个目录条目固定一个资源，风险和权限不交给模型填写。
