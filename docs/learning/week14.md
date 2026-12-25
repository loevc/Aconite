# 第14周 · 混合检索与重排序

第 12 天直接合并两个分数，本周比较按排名融合的方式。以同一份文档的两个版本为线索，先授权，再召回，最后用字符区间把证据映射回原文。

## Day 92 · ACN-092 原文定位

[memory/hybrid.py](../../src/aconite/memory/hybrid.py) · `Chunk`、`split`

切分时保留文档版本和字符区间，重叠窗口减少跨边界的信息损失。检查步幅避免重叠量等于窗口造成死循环。

## Day 93 · ACN-093 关键词召回

[memory/hybrid.py](../../src/aconite/memory/hybrid.py) · `terms`、`lexical`

中文按字和相邻双字建立词项，英文保留完整标识符。短词命中可能误报，所以只用于构造候选。

## Day 94 · ACN-094 向量候选

[memory/hybrid.py](../../src/aconite/memory/hybrid.py) · `semantic`

复用第 11 天的编码器。查询与文档必须来自同一个向量空间，默认手写概念表只覆盖有限词汇。

## Day 95 · ACN-095 倒数排名融合

[memory/hybrid.py](../../src/aconite/memory/hybrid.py) · `fuse`

词项数量和余弦分数的量纲不同。使用倒数排名累加多路证据，每个通道对同一片段最多贡献一次。

## Day 96 · ACN-096 二次排序

[memory/hybrid.py](../../src/aconite/memory/hybrid.py) · `rerank`

只在前若干候选中比较连续短语和查询覆盖率。稳定排序保留融合顺序作为同分依据，此处不额外调用远程模型。

## Day 97 · ACN-097 重叠去重

[memory/hybrid.py](../../src/aconite/memory/hybrid.py) · `overlaps`

同一版本中高度重叠的片段会浪费上下文。按较短片段计算覆盖率，不同文档即使内容相似也保留独立来源。

## Day 98 · ACN-098 授权检索链

[memory/hybrid.py](../../src/aconite/memory/hybrid.py) · `retrieve`

先按应用提供的文档及版本白名单隔离，再调用编码器。最终附上精确引用，模型只能使用当前返回集合中的编号。
