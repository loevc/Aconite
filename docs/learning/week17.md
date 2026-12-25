# 第17周 · Transformer 内部机制

用 Python 元组观察单个位置如何利用已生成的前缀。把同一个隐藏向量分别投影成 Q、K、V，跟踪旋转位置和缓存增长。本周展示核心算子，不加载模型权重或训练网络。

## Day 113 · ACN-113 向量与投影

[models/transformer.py](../../src/aconite/models/transformer.py) · `dot`、`project`

约定权重每行对应一个输出维度。维度不相同时拒绝计算，避免普通 zip 静默截断导致注意力分数看似合理。

## Day 114 · ACN-114 均方根归一化

[models/transformer.py](../../src/aconite/models/transformer.py) · `rms`

RMSNorm 按单个位置的隐藏维度计算尺度，不减均值。分母加入正数防止零向量导致除零。

## Day 115 · ACN-115 位置旋转

[models/transformer.py](../../src/aconite/models/transformer.py) · `rotate`

RoPE 对查询和键使用同一频率表。这里采用相邻成对的布局，与分半布局的权重不可直接混用。

## Day 116 · ACN-116 缩放点积注意力

[models/transformer.py](../../src/aconite/models/transformer.py) · `attention`

只接收截止当前位置的键值，未来位置不会出现在分母。先减去最大分数再求指数，降低数值溢出风险。

## Day 117 · ACN-117 增量缓存

[models/transformer.py](../../src/aconite/models/transformer.py) · `Cache`

每层每会话独立持有 KV。先计算本轮输出再写入，形状错误时不推进位置。教学实现复制元组，真实推理需要专门的缓存布局。

## Day 118 · ACN-118 分组查询

[models/transformer.py](../../src/aconite/models/transformer.py) · `grouped`

多头注意力每个查询头独占一组 KV，MQA 只有一组，GQA 在两者之间。共享缓存时同一步不能为每个查询头重复追加键值。

## Day 119 · ACN-119 门控前馈与残差

[models/transformer.py](../../src/aconite/models/transformer.py) · `swiglu`、`experts`

SwiGLU 用一支投影控制另一支的通过量。稀疏专家按门控分数选取部分前馈网络，激活量下降不等于驻留权重同步下降。
