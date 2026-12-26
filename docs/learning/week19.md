# 第19周 · 模型路由与费用

用第 8 周的评估口径构造任务画像，用第 1 周的服务端计数结算。对比分类、工具选择和规划任务时，候选必须在同一口径上比较。默认坚持本地处理，失败不能自动放宽隐私要求。

## Day 127 · ACN-127 候选模型

[models/router.py](../../src/aconite/models/router.py) · `Candidate`

按任务和模型版本保存质量、延迟与价格。路由使用目标任务上的评估数据，不能由参数量直接推断工具调用准确率。

## Day 128 · ACN-128 请求约束

[models/router.py](../../src/aconite/models/router.py) · `Demand`

把隐私、本次允许的价格和最小质量作为硬约束。输入应包含工具和模板，输出按允许的最大长度预留。

## Day 129 · ACN-129 费用预估

[models/router.py](../../src/aconite/models/router.py) · `price`

输入和输出可能独立计价。统一按每百万 Token 的同币种价格估算，真实费用还可能涉及缓存折扣和计费粒度。

## Day 130 · ACN-130 解释拒绝

[models/router.py](../../src/aconite/models/router.py) · `exclusion`

先过滤无权接收数据的后端，再考虑窗口、质量和成本。保留原因便于解释为什么没有可用模型。

[第 162 轮](reasoning/162-deadline-equality.md)调整了时间边界。预计延迟必须严格小于剩余时长，报价可以等于可用金额。

[第 172 轮](reasoning/172-admission-time.md)在单次报价调用中扣除本次复核、授权与准备消息的耗时，余量不足时停止发送。

## Day 131 · ACN-131 确定性排序

[models/router.py](../../src/aconite/models/router.py) · `rank`

合格集合内先比较预估费用，再比较延迟和质量。名称打破平局，减少配置遍历顺序带来的抖动。

[第 165 轮](reasoning/165-ambiguous-profile.md)在合格范围内合并相同画像，拒绝同名冲突画像，避免配置次序影响结算。

不同模型使用不同分词器时，按[第 166 轮](reasoning/166-model-inputs.md)提供各候选的输入计数，让窗口检查与费用排序使用一致的依据。

计量前先在 Agent 侧固定[文本消息快照](reasoning/167-message-snapshot.md)，避免调用方改写共享字典后继续使用旧计数。

需要把本轮结果交给后续步骤时，使用 [quote_request](reasoning/168-bound-quote.md) 将入选画像、对应计数与消息放在同一份报价中。

若调度过程中发生等待，参考 [review_quote](reasoning/169-quote-review.md) 重新核对当前消息、计量、目标和收紧后的时间与费用预算。

可选的 [complete_quoted](reasoning/170-quoted-call.md) 在 Agent 侧复核报价、请求当前授权并核对响应模型。它只执行一次推理，不改变第 24 周研究入口。

## Day 132 · ACN-132 有界回退

[models/router.py](../../src/aconite/models/router.py) · `fallback`

仅在明确可重试的推理失败后重选。时间和预算必须扣除已经发生的开销，无法确认费用时先停止。

[第 163 轮](reasoning/163-finite-routing.md)区分零费用、计数缺失和无效金额。使用有限非负的 Decimal 或整数表示金额。

连续回退时可用 [fallback_from_history](reasoning/164-retry-history.md) 从完整失败记录推导已试模型与累计费用。提供原始总预算、累计经过时间和下一次完整输入长度。

## Day 133 · ACN-133 实际费用

[models/router.py](../../src/aconite/models/router.py) · `settle`

使用服务端返回值结算，缺失统计不等同于免费。模型名称不匹配时不能沿用之前的价目表。

[第 171 轮](reasoning/171-quote-variance.md)用同一次调用的报价与响应分别核算输入偏差、输出预留差和金额差。

[第 173 轮](reasoning/173-late-usage.md)区分发送前停止、通信超时与已收到迟到响应。迟到时从 LateQuotedReply.usage 读取核算摘要。

[第 174 轮](reasoning/174-approved-budget.md)区分输出预留、报价金额与复核时获批的预算。三个比较可以给出不同结论。

[第 175 轮](reasoning/175-cost-floor.md)解释如何用已知费用下界证明超支。计数缺失时仍不能据此计算回退余额。

需要响应与费用时直接选择 [complete_quoted_with_usage](reasoning/176-quoted-result.md)。旧入口仍只返回响应，两者共用同一条实现路径。

[第 177 轮](reasoning/177-usage-verdict.md)用九种组合推导 limit_status。仅当输出和费用都明确未超限时，汇总结果才是 WITHIN。

[第 182 轮](reasoning/182-quoted-truncation.md)按身份核对、费用核算、时限和长度的顺序处理响应。迟到且截断时从同一次异常读取两项证据。
