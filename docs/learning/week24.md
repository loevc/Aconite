# 第24周 · 个人智能体综合项目

以用户授权的个人资料为范围，完成“找出相关原文，阅读证据，给出附来源的回答”。从 [第 5 周](week5.md) 的预算、[第 14 周](week14.md) 的召回与[第 21 周](week21.md) 的信息流边界一路读到研究入口。这里逐日推进一个任务，不要求部署集群。

## Day 162 · ACN-162 个人任务边界

[personal.py](../../src/aconite/personal.py) · `Research`

输入是一个已经认证的用户、一份问题与授权文档版本。用户身份、窗口和模型端点由调用应用配置，不能从自然语言任务中推导权限。

## Day 163 · ACN-163 资料装载

[personal.py](../../src/aconite/personal.py) · `Passage`、`index`

先按所有者、版本和目标数据等级过滤，再切分与召回。模型只接触短编号，应用保留原文的文档名、版本与字符偏移。

## Day 164 · ACN-164 最小工具面

[personal.py](../../src/aconite/personal.py) · `reader`

只读工具捕获当前任务的候选映射。调用者不能传入文件路径、SQL 或用户编号，猜测未分配的引用只会得到失败观察。

## Day 165 · ACN-165 推理与观察

[personal.py](../../src/aconite/personal.py) · `request`

先向模型展示摘要索引，再按工具观察补充完整片段。已读证据不允许悄悄裁剪，达到窗口极限时结束请求并报告原因。

## Day 166 · ACN-166 引用核验

[personal.py](../../src/aconite/personal.py) · `decision`

只接受本轮成功读取过的引用，空引用仅用于明确弃答。引用存在说明可追溯，语义是否得到支持仍需复核。

## Day 167 · ACN-167 有界研究循环

[personal.py](../../src/aconite/personal.py) · `investigate`

每轮调用复用第 6 天的循环与第 7 周的追踪。把输入超限与非法模型决策区分开，前者重试相同请求没有意义。
