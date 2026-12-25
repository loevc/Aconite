# 第2周 · 记忆与检索

## Day 8 · ACN-008 原始事件记忆

[memory/events.py](../../src/aconite/memory/events.py) · 用 SQLite 持久化按用户和会话隔离的原文。

用 with Events(path, owner) 管理连接，append 返回带来源 ID 的 Message。history 按会话查看，source 可在同一用户的不同会话之间追溯。文件路径由应用指定，使用 :memory: 时关闭连接会丢失数据。SQL 只在 Runtime 中构造，单机明文库不适合存放真实敏感信息。

## Day 9 · ACN-009 事实与来源

[memory/journal.py](../../src/aconite/memory/journal.py) · 把提取结果关联到原文，幂等写入。

先由 Journal.append 保存消息，再用 Day 3 的 extract 获取候选，最后调用 project(message.id, facts)。同一条消息可产生多个事实，所以引用由消息 ID 和分句序号组成。原文提交与投影相互独立，提取失败不会擦掉源数据。
