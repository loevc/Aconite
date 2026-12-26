# 第8周 · 智能体评估

用同一批已有轨迹比较版本。区分按任务等权汇总的质量和按运行次数汇总的成本。记录来自调用方，不生成测试用例，也不预设任何实测分数。

## Day 50 · ACN-050 评估对象

[evaluation.py](../../src/aconite/evaluation.py) · `Outcome`

用历史运行记录描述任务、模型策略版本、目标证据和实际行为。评分消费已有数据，未知成本不补零。

## Day 51 · ACN-051 证据质量

[evaluation.py](../../src/aconite/evaluation.py) · `evidence`

精确率关注多引，召回率关注漏引。无需证据的任务单独处理，引用编号正确也不能证明论断正确。

## Day 52 · ACN-052 轨迹成本

[evaluation.py](../../src/aconite/evaluation.py) · `repeats`

调用标识应包含规范化参数。重复数是诊断信号，轮询和重试也可能产生合理重复。

## Day 53 · ACN-053 成功口径

[evaluation.py](../../src/aconite/evaluation.py) · `success`

只有完成、获授权且证据符合要求的轨迹才计入本课程成功。单独保留越权次数，避免被总体均值掩盖。

## Day 54 · ACN-054 重复运行可靠性

[evaluation.py](../../src/aconite/evaluation.py) · `reliability`

同一任务多次尝试，至少一次成功与每次都成功衡量不同能力。不同尝试次数会影响这两个比例。

## Day 55 · ACN-055 成本报告

[evaluation.py](../../src/aconite/evaluation.py) · `summary`

同时展示延迟、重复调用和可计量的样本比例。只统计有记录的 Token 时，必须说明缺失情况。

## Day 56 · ACN-056 版本对照

[evaluation.py](../../src/aconite/evaluation.py) · `compare`

只比较任务与尝试次数相同的批次。遇到越权先阻断，其他变化留给人工结合成本审阅，不自动发布。

## 进阶阅读 · 同一任务的多次尝试如何对应

仅有任务名和尝试次数时，沿用上面的批次比较。若评估方在运行前分配了两版共享的试次标识，可进一步使用 [pair_trials](../../src/aconite/evaluation.py#L135) 与 [compare_trials](../../src/aconite/evaluation.py#L177)。

1. [先核对试次](reasoning/158-trial-identity.md)，确认每个任务下的标识唯一、两侧集合相同、目标证据一致。
2. [再解释改善与退化](reasoning/159-paired-delta.md)，区分每个任务一票和每次尝试一票。
3. [最后单独观察时限](reasoning/160-paired-deadline.md)，仅在计时范围一致且适用同一截止值时使用 deadline_ms。时限统计不会更改原有发布判断。
4. 若不同试次的时间余量不同，按任务与试次给出[逐次时限](reasoning/161-trial-budgets.md)，避免把平均时间套到每次决策。

[第 185 轮](reasoning/185-execution-report.md)使用 execution_report 对照同一批次的模型段正常退出比例与试次成功率。保留没有进入模型的试次。

[第 186 轮](reasoning/186-trial-breakdown.md)按模型段状态和评估结果交叉统计，识别有异常却最终通过的试次。

[第 187 轮](reasoning/187-length-exposure.md)分别计算报告长度限制的模型段数和试次数，区分已经观察到、证据不足、全部明确停止及零调用。

[第 188 轮](reasoning/188-length-bounds.md)为触及长度限制的试次数给出上下界，分别按全部试次和进入模型的试次计算比例。

[第 189 轮](reasoning/189-length-delta.md)在配对试次上计算候选减基线的长度限制变化范围。区间包含零时保留持平的可能。

[第 190 轮](reasoning/190-length-transitions.md)逐对计算新增、消失与改变的试次数范围。两种相反变化的上界未必能同时实现。

[第 191 轮](reasoning/191-shared-model-trials.md)分开观察全量和两版都进入过模型的试次，并按是否进入模型核对任务评估结果。

[第 192 轮](reasoning/192-regression-overlap.md)在评估退化的试次内核对新增长度限制。共同出现只能提供排查线索。

[第 193 轮](reasoning/193-task-length-weight.md)并列计算全量试次与任务等权的长度限制变化，保留每个任务的配对数和变化区间。

[第 194 轮](reasoning/194-task-coverage.md)为共同调用和退化子组保留任务覆盖率与任务内配对数，区分未入组和无变化。

[第 195 轮](reasoning/195-task-regressions.md)区分出现过退化的任务与净下降的任务。成功率对照显式传入 include_tasks=True 才返回任务明细。

[第 196 轮](reasoning/196-exact-score.md)用精确分数计算任务等权成功率变化，避免中间舍入让持平的版本通过严格改善条件。

[第 197 轮](reasoning/197-exact-eligibility.md)以精确分数判断质量改善。计数完整且试次数相等时，用整数总量比较平均用量。

[第 198 轮](reasoning/198-task-token-change.md)在配对试次中单列用量增加、下降、持平及缺少完整计数的任务数，保留失败调用的成本。

[第 199 轮](reasoning/199-tokens-by-transition.md)在同一批配对中按成功状态变化分别累计新增和节省的 Token，保留完整计数覆盖情况。

[第 200 轮](reasoning/200-partial-token-bounds.md)从计数非负的约束推导新增量和节省量的上下界，保留无法确定上界的情况。

[第 201 轮](reasoning/201-improvement-share.md)计算改善组占全部新增 Token 的比例范围。总新增量可能为零时不报告比例。

[第 202 轮](reasoning/202-timely-token-share.md)在提供时限时单列按时改善组的新增占比。两张表使用同一批消耗，不可相加。

[第 203 轮](reasoning/203-improvement-overlap.md)将课程改善和按时改善按试次对齐，核对共同改善与只在一个口径下改善的消耗。

[第 204 轮](reasoning/204-boolean-outcomes.md)在构造评估记录时核对完成与授权状态的类型，防止字符串被解释为已授权。
