# 第1周 · 推理与行动

## Day 1 · ACN-001 读取一次推理的成本

[llm/response.py](../../src/aconite/llm/response.py) · 分开服务端总耗时、生成速度与客户端等待时间。

沿用 ff7d0ae 的 chat(prompt)。客户端用单调时钟包住 HTTP 往返，服务端 total_duration 可能还包括加载和 Prefill。只有 eval_duration 才能配合输出 Token 算 Decode 速度。统计缺失保留 None，计时为零不做除法。单次非流式响应无法测出首个 Token 到达时间。

[第 178 轮](reasoning/178-generation-end.md)把最终响应、生成停止原因和输出计数分开。服务端报告长度限制时仍保留已发生的用量。

## Day 2 · ACN-002 会话与上下文

[conversation.py](../../src/aconite/conversation.py) · 按轮截取历史，保留系统指令，清空会话。

创建 Conversation(LLMClient(), system="简洁回答")，连续 ask 介绍姓名、职业并追问。clear 后查看 context 中的角色。历史与上下文分开，最近一轮 input_tokens 表示该请求的用量，不能把每轮用量相加当成窗口长度。长会话的完整历史仍会占用内存。

[第 181 轮](reasoning/181-truncated-history.md)区分终端展示与会话复用。明确截断的回答可带提示展示，不写入历史或用于下一轮推理。

## Day 3 · ACN-003 结构化输出

[facts.py](../../src/aconite/facts.py) · 从原文核对偏好与过敏事实，有限纠错。

以“我喜欢吃香菜，但是我对花生过敏”为例。先看 JSON 能否解析，再检查字段集合与类型，最后比较两个有序分句。手写校验相当于很小的 Schema 子集。这里的规则刻意限制语言范围，空结果不证明没有风险。

[第 180 轮](reasoning/180-truncated-data.md)将已知长度截断排除在事实提取的格式纠错之外。

## Day 4 · ACN-004 工具注册与执行

[tools/registry.py](../../src/aconite/tools/registry.py) · 用白名单、参数校验和权限边界包围处理函数。

阅读 basic_tools 的三次注册。新增工具时只添加描述和处理函数，调度器无需认识业务。比较 describe 与 call 两次过滤的目的。这里仅适用于可信、短时的本地函数，白名单无法隔离恶意处理函数。

## Day 5 · ACN-005 模型选择工具

[agents/decision.py](../../src/aconite/agents/decision.py) · 区分直接回答和调用，关联观察结果。

用 model_policy 构建决策函数，比较“现在几点”和“解释时区”。前者可提出 Call，后者可直接 Answer。act 产生 Observation，下一次决策带回结果。提示词只约束输出意图，不能授权。这里先不自动循环。

## Day 6 · ACN-006 Agent Loop

[agents/loop.py](../../src/aconite/agents/loop.py) · 累计调用、重复、重试和时间预算，支持取消。

把 model_policy 返回的决策函数传入 run，阅读每轮决策、行动、观察与终止分支。重试只统计失败，成功但重复的调用另行计数。总步数限制包括直接回答，调用额度用尽后仍可回答。历史不断增长，真实长任务还需要上下文预算。

[第 179 轮](reasoning/179-truncated-decision.md)在解析决策前检查长度截断。output_truncated 保留已发生的观察，不触发格式重试。

## Day 7 · ACN-007 模拟故障诊断

[agents/diagnosis.py](../../src/aconite/agents/diagnosis.py) · 用只读证据定位数据库停机，复盘循环。

从 investigate(SNAPSHOT) 看 WSL、MySQL、日志和磁盘四次观察。规则策略按返回值提前结束，也可将 run 的决策函数换为 Day 5 的 model_policy。工具只有读取能力。第一周复盘时区分两件事，循环正常退出不保证结论可靠，短期历史也不能跨进程保存。
