# 第10周 · 持久化执行

设想第 37 步已经发出写请求，进程却在保存结果前退出。先保存 begin 返回的未决快照，再调用外部服务，最后保存 settle。外部效果和 SQLite 事务不能原子提交，本周通过回执缩小不确定区间。

## Day 64 · ACN-064 状态编码

[runtime/checkpoint.py](../../src/aconite/runtime/checkpoint.py) · `dump`、`load`

为落盘格式单独编号。旧版本字段含义改变时需要迁移，不能把代码版本、状态版本和序列化格式混用。

## Day 65 · ACN-065 检查点仓库

[runtime/checkpoint.py](../../src/aconite/runtime/checkpoint.py) · `open_store`

每个任务有一份最新快照和按版本排列的记录。调用者管理连接生命周期，写入使用独立的非自动提交连接。

## Day 66 · ACN-066 原子提交

[runtime/checkpoint.py](../../src/aconite/runtime/checkpoint.py) · `save`

写快照和记录事件必须同成同败。首版只允许插入，后续按预期版本更新，旧执行者不能覆盖已推进的任务。

## Day 67 · ACN-067 重启读取

[runtime/checkpoint.py](../../src/aconite/runtime/checkpoint.py) · `recover`

使用任务键恢复。读取结束即释放事务，不要持有数据库锁等待外部模型或人工确认。

## Day 68 · ACN-068 外部操作标识

[runtime/checkpoint.py](../../src/aconite/runtime/checkpoint.py) · `operation_id`

将任务、步骤序号与动作名称共同编码。重启后复用同一标识，只有外部接收方支持去重时才可据此安全重发。

## Day 69 · ACN-069 结果未知

[runtime/checkpoint.py](../../src/aconite/runtime/checkpoint.py) · `reconcile`

查询回执只读执行，不在未知时重试写入。已确认的零用量有效，None 则保留原状态交由人工核查。

## Day 70 · ACN-070 追溯版本

[runtime/checkpoint.py](../../src/aconite/runtime/checkpoint.py) · `timeline`

按版本读取历史以定位首次异常。这里保存每版完整快照换取简单恢复，存储成本高于差量事件，回放期间不调用工具。
