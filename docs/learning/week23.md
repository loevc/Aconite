# 第23周 · 分布式执行的协调机制

使用单机 SQLite 演示多个进程竞争同一任务的协调逻辑。需要 SQLite 3.35 及以上的 RETURNING。配额和时钟由可信调度器传入，连接由调用方关闭。模型网关、GPU 节点、队列服务和 Kubernetes 属于部署选择，这里未部署集群。

## Day 155 · ACN-155 任务队列

[runtime/queue.py](../../src/aconite/runtime/queue.py) · `queue`

同一个任务号可在不同租户下复用。任务、租约与代次放在同一行，消费方使用独立数据库连接而非共享游标。

## Day 156 · ACN-156 重复投递

[runtime/queue.py](../../src/aconite/runtime/queue.py) · `enqueue`

重发同一任务返回已有记录，使用同一键提交不同负载则明确报错。调用方负责确定稳定的业务键。

## Day 157 · ACN-157 租户配额

[runtime/queue.py](../../src/aconite/runtime/queue.py) · `Lease`、`claim`

在一条更新语句内计算活动额度并领取可容纳的任务。允许跳过大任务提高利用率，但长期满载时大任务可能饥饿。

## Day 158 · ACN-158 心跳续期

[runtime/queue.py](../../src/aconite/runtime/queue.py) · `renew`

租约到期后旧 Worker 即使恢复网络也不能再延期。统一由调度器提供时间，避免 Worker 各自使用有偏差的时钟。

## Day 159 · ACN-159 隔离陈旧写入

[runtime/queue.py](../../src/aconite/runtime/queue.py) · `finish`

完成写入同时检查租户、任务、Worker、代次和有效期。代次只保护本存储，外部写入方也要识别幂等键或隔离令牌。

## Day 160 · ACN-160 故障接管

[runtime/queue.py](../../src/aconite/runtime/queue.py) · `dispatch_mode`

首次领取允许正常开始，接管旧任务则必须先查第 10 周的检查点。需要处理结果未知的动作，不能从头无条件重跑。

## Day 161 · ACN-161 负载观察

[runtime/queue.py](../../src/aconite/runtime/queue.py) · `snapshot`

按租户统计等待、执行、超时待接管和已完成数量。观察接口只读，不用扫描结果代替原子领取。
