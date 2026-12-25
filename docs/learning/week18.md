# 第18周 · 推理性能与显存预算

16 GiB 是课程计算输入。FP32、FP16、BF16、INT8、INT4 对应的位宽只影响模型估算的一部分。比较性能时固定模型、上下文长度与采样配置，分开看排队、Prefill 和 Decode。

## Day 120 · ACN-120 权重空间

[models/inference.py](../../src/aconite/models/inference.py) · `weight_bytes`

参数位宽乘以数量只给出紧密存储的下界。量化分组需要附加尺度，低位宽并不意味着所有张量都同样压缩。
