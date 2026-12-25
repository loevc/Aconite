# 第18周 · 推理性能与显存预算

16 GiB 是课程计算输入。FP32、FP16、BF16、INT8、INT4 对应的位宽只影响模型估算的一部分。比较性能时固定模型、上下文长度与采样配置，分开看排队、Prefill 和 Decode。

## Day 120 · ACN-120 权重空间

[models/inference.py](../../src/aconite/models/inference.py) · `weight_bytes`

参数位宽乘以数量只给出紧密存储的下界。量化分组需要附加尺度，低位宽并不意味着所有张量都同样压缩。

## Day 121 · ACN-121 KV 斜率

[models/inference.py](../../src/aconite/models/inference.py) · `Layout`

每层同时保存键和值。GQA 按 KV 头数计量，错用查询头数会高估显存，滑动窗口模型还需按层修改有效长度。

## Day 122 · ACN-122 页式缓存

[models/inference.py](../../src/aconite/models/inference.py) · `pages`

分页按块申请。先分别向上取整再求和，才能反映多条短请求的尾页浪费。这里暂不共享跨请求页面。

## Day 123 · ACN-123 显存准入

[models/inference.py](../../src/aconite/models/inference.py) · `capacity`

从总显存扣除驻留权重和工作区再计算容量。CPU 卸载节省空间但会引入搬运成本，超出总量时应拒绝。

## Day 124 · ACN-124 前缀共享

[models/inference.py](../../src/aconite/models/inference.py) · `prefix`

逐 Token 比较到首个不同位置，仅共享完整块。调用方必须先隔离用户、模型、适配器和位置配置，避免跨边界共享。

## Day 125 · ACN-125 持续批处理

[models/inference.py](../../src/aconite/models/inference.py) · `admit`

调度轮次之间移除已完成请求，再为等待队列预留整页。严格先进先出可能让大请求阻塞后面的小请求。

## Day 126 · ACN-126 性能口径

[models/inference.py](../../src/aconite/models/inference.py) · `metrics`、`Sampling`

并发吞吐使用统一墙钟区间，首 Token 延迟按请求记录。推测解码还要观察草稿接受率，接受率本身不能代表端到端加速。
