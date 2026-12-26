# 第7周 · 执行可观测性

从第 19 天的工具审计扩展到完整请求。先确定哪些数据允许记录，再把上下文、推理和动作挂到同一条轨迹上。

## Day 43 · ACN-043 追踪标识

[telemetry.py](../../src/aconite/telemetry.py) · `Span`

一次任务共享 trace，每段工作单独拥有 span。父编号表示调用关系，不能用时间先后推断因果。

## Day 44 · ACN-044 耗时与异常

[telemetry.py](../../src/aconite/telemetry.py) · `Trace`

使用单调时钟计算耗时，异常只留类型并继续向上传递。父级时间含子调用，直接求和会重复统计。

## Day 45 · ACN-045 材料追踪

[telemetry.py](../../src/aconite/telemetry.py) · `context_tags`

只留由应用分配的来源编号、去留和模板版本。原始文档可能带有敏感信息，按权限回查而不直接复制。

## Day 46 · ACN-046 推理统计

[telemetry.py](../../src/aconite/telemetry.py) · `model_tags`

跨请求比较需注明模型名称。缺失用量保留空值，服务端总耗时与客户端等待分列。

[第 183 轮](reasoning/183-generation-tag.md)独立记录生成停止原因，区分模型段状态、已记录的未知原因和缺失的标签。

## Day 47 · ACN-047 工具关联

[telemetry.py](../../src/aconite/telemetry.py) · `traced_action`

调用边界只接收受控工具名称和审计编号，不展开工具参数。失败也会由上层 span 记录。

## Day 48 · ACN-048 资源汇总

[telemetry.py](../../src/aconite/telemetry.py) · `usage`

只要一段推理缺少统计，完整用量就是未知。错误次数按调用段统计，同一异常冒泡时可能影响多个段。

[第 184 轮](reasoning/184-generation-counts.md)按模型段统计结束原因，单列正常退出却报告长度限制的段数。

## Day 49 · ACN-049 受控导出

[telemetry.py](../../src/aconite/telemetry.py) · `export`

导出已结束的段并限制扩展字段。白名单约束键名，值仍须由受信应用填入，不能将私密内容拼进名称。
