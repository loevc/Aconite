# 第5周 · 上下文工程

从第 2 天的轮数、第 13 天的字符数和第 15 天的描述长度出发，把策略统一为可注入的计量函数。阅读主线是材料 → 候选 → 预算 → 消息 → 取舍记录。

## Day 29 · ACN-029 材料与来源

[context.py](../../src/aconite/context.py) · `Fragment`

把来源编号、内容和优先级放在一起。相同文字可能来自不同权限域，去重前必须保留出处。

## Day 30 · ACN-030 输出预留

[context.py](../../src/aconite/context.py) · `Budget`

先给生成和模板留空间，再讨论能放多少输入。估算值与服务端计数有偏差时应调整余量，不应静默削减输出。

## Day 31 · ACN-031 上下文隔离

[context.py](../../src/aconite/context.py) · `messages`

系统约束只由应用提供。工具文本作为带编号的数据装入用户消息，序列化可以保留边界，但执行授权仍依赖程序。

## Day 32 · ACN-032 稳定排序

[context.py](../../src/aconite/context.py) · `rank`

必读材料在前，同级材料按最近加入优先。不同内容复用同一编号会让引用失真，因此明确拒绝。

## Day 33 · ACN-033 有损压缩

[context.py](../../src/aconite/context.py) · `compact`

长记录只取完整首尾行并标明省略。中间可能含关键否定词，必读材料禁止这样裁剪，原件由调用方留存。

## Day 34 · ACN-034 预算装箱

[context.py](../../src/aconite/context.py) · `build`

按实际渲染后的完整消息计量，避免漏算转义和分隔符。贪心策略简单可解释，不能保证总信息价值最大。

## Day 35 · ACN-035 渐进披露

[context.py](../../src/aconite/context.py) · `restore`

将需要回看的材料按原编号提回下一轮。引用本身不授予读取权，授权范围必须来自当前任务，重新打包仍受窗口限制。
