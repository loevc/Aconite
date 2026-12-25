# 第11周 · 人工介入

第 18 天的一次性票据没有跨进程生命周期。本周沿用第 10 周的连接和任务快照，分别追踪申请、等待、授权变化和重复回复。审批只释放确定的动作，不能直接授予更多能力。

## Day 71 · ACN-071 暂停与范围

[runtime/human.py](../../src/aconite/runtime/human.py) · `Ticket`、`pause`

保存待执行内容与已暂停版本。审批人看到的资源和参数必须与恢复时一致，不能让模型在恢复后替换目标。

## Day 72 · ACN-072 人工决定

[runtime/human.py](../../src/aconite/runtime/human.py) · `Decision`、`decide`

由已认证入口提供身份和选择，模型文本中的同意不算授权。受信应用保存决定，数据类本身无法证明身份。

## Day 73 · ACN-073 防止陈旧确认

[runtime/human.py](../../src/aconite/runtime/human.py) · `require_waiting`

只允许待审批的同一任务版本被恢复。另一端已经取消、拒绝或处理后，旧审批必须失效。

## Day 74 · ACN-074 恢复前复权

[runtime/human.py](../../src/aconite/runtime/human.py) · `resume`

审批通过与当前有权执行是两个条件。恢复时再次读取实时授权，在最终执行入口仍需保留第三周的检查。

## Day 75 · ACN-075 持久化暂停

[runtime/human.py](../../src/aconite/runtime/human.py) · `request`

用户可能隔天回复。把待审批单放入单独的表，与暂停快照同一事务提交，避免只有状态没有审批材料。

## Day 76 · ACN-076 根据编号恢复

[runtime/human.py](../../src/aconite/runtime/human.py) · `fetch`

只从数据库恢复参数，外部回复只携带编号和选择。可追溯记录包含参数，实际部署需限制读取并控制保留期。

## Day 77 · ACN-077 一次性消费

[runtime/human.py](../../src/aconite/runtime/human.py) · `resolve`

保存新版本成功才交还动作。并发审批只能有一个版本写入成功，实际发送仍需按第 10 周流程先记录未决操作。
