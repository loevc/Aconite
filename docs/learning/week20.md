# 第20周 · 经验与策略改进

区分记忆、经验、技能、策略与权重。课程从受信来源消费已有记录，评估指标只作为人工发布的前置条件。SFT、LoRA、QLoRA、DPO 和强化学习属于权重更新候选，本周不执行训练。

## Day 134 · ACN-134 失败样本

[learning.py](../../src/aconite/learning.py) · `Episode`

从可观察轨迹提取任务类型、策略版本和结果。保留受控引用而非完整对话，避免二次传播私密数据。

## Day 135 · ACN-135 失败归因

[learning.py](../../src/aconite/learning.py) · `breakdown`

只使用经过复核的归因标签。超时可能由服务、排队或重试引起，未知原因保留待查，不能自动归罪于提示词。

## Day 136 · ACN-136 经验候选

[learning.py](../../src/aconite/learning.py) · `Pattern`、`patterns`

按任务族、策略和动作序列归并。多次重复同一轨迹不增加置信度，失败反例与成功来源同时保存。

## Day 137 · ACN-137 提炼候选技能

[learning.py](../../src/aconite/learning.py) · `draft`

只对已知工具名和无冲突的重复模式生成草案。历史动作不能直接当成可执行脚本，最低样本量也不能证明因果。

## Day 138 · ACN-138 训练与评估隔离

[learning.py](../../src/aconite/learning.py) · `holdout`

同一任务的多次轨迹不能同时进入经验提炼与评估。按任务族内的原始任务标识排除重叠，不能只比较轨迹编号。

## Day 139 · ACN-139 改进门槛

[learning.py](../../src/aconite/learning.py) · `eligible`

[第 197 轮](reasoning/197-exact-eligibility.md)在等样本量前提下比较完整的 Token 总数，使用精确评分的改善结论。

复用第 8 周的批次比较。缺少成本证据、出现越权或质量没有改善时，候选仍留在草案区。逐次对应还需[共享试次标识](reasoning/158-trial-identity.md)。

## Day 140 · ACN-140 人工接纳与回退

[learning.py](../../src/aconite/learning.py) · `Promotion`、`promote`

记录候选版本、上一版本、来源与审核者。审批只影响策略发布记录，实际技能登记仍走第 16 周的独立授权流程。
