# 第2周 · 记忆与检索

## Day 8 · ACN-008 原始事件记忆

[memory/events.py](../../src/aconite/memory/events.py) · 用 SQLite 持久化按用户和会话隔离的原文。

用 with Events(path, owner) 管理连接，append 返回带来源 ID 的 Message。history 按会话查看，source 可在同一用户的不同会话之间追溯。文件路径由应用指定，使用 :memory: 时关闭连接会丢失数据。SQL 只在 Runtime 中构造，单机明文库不适合存放真实敏感信息。

## Day 9 · ACN-009 事实与来源

[memory/journal.py](../../src/aconite/memory/journal.py) · 把提取结果关联到原文，幂等写入。

先由 Journal.append 保存消息，再用 Day 3 的 extract 获取候选，最后调用 project(message.id, facts)。同一条消息可产生多个事实，所以引用由消息 ID 和分句序号组成。原文提交与投影相互独立，提取失败不会擦掉源数据。

## Day 10 · ACN-010 事实更新与冲突

[memory/current.py](../../src/aconite/memory/current.py) · 按来源顺序投影偏好，独立保留风险。

将“我不喜欢香菜”“我对香菜过敏”“我现在喜欢香菜”依次写入。current(journal.records()) 中应同时保留最新喜好与过敏来源，旧偏好仍可追溯。这里只处理明确的当前陈述，历史回忆、别名和风险解除不能按新消息直接覆盖。

## Day 11 · ACN-011 文本向量

[memory/embedding.py](../../src/aconite/memory/embedding.py) · 学习概念向量、归一化及余弦相似度。

比较 concepts("喜欢香菜")、concepts("不喜欢芫荽") 的坐标。它们共享食物和喜好维度，否定仅多出一维。cosine 用于排序，不能决定事实是否冲突。可显式选择 ollama_encoder(model) 接入已部署的嵌入模型，课程不假设模型已安装。
