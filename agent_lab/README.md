# 手写一个只读诊断 Agent

**已确认**　学习分支 learning/agent-lab。从这里按 LAB 编号学习，原有 ACN 课程保留作对照。每阶段导师提供可运行的基础设施、中文题卡和离线验收，你补全带编号的 TODO。可以积攒多题再做。

**导师设计**　用 Python 3.12 标准库模拟工单「数据库连不上，请查原因，禁止重启」。先用可替换的脚本决策器复现现场，所有观察都来自内存样本。模型只能提议动作。运行时掌握执行权限、次数和证据，最终报告必须说明结论依据。真实机器状态、模型接入及部署策略仍待确认。

## 每次有 20 分钟时

想按主题挑题，先看 [学习导航](GUIDE.md)。下面三个演示都无需补题，后两个配有[综合实验单](CAPSTONE.md)。

| 题号 | 运行命令 | 观察重点 |
| --- | --- | --- |
| 100 | `python -m agent_lab practice ticket-demo` | 对比两份故障工单 |
| 200 | `python -m agent_lab practice disk-agent-demo` | 回滚后的磁盘问答 |
| 250 | `python -m agent_lab practice answer-demo` | 撤销日志权限对最终答复的影响 |

隔一段时间回来，运行 `python -m agent_lab progress` 汇总全部单题，或用 `python -m agent_lab progress audit` 只看审计场景涉及的题目，含可选策略。命令逐题导入模块并执行公开验收，不运行演练或保存进度。统计反映当前代码，出现未通过时返回非零，只有待补全时仍可正常查看。单题与 next 的待补全退出码仍为 1。

1. 在仓库根目录运行 `python -m agent_lab`，看一次完整轨迹。再用 `python -m agent_lab next` 定位首道未通过题。
2. 打开对应编号的 Python 文件，先预测示例和边界，再写 TODO。每题的 check 函数是公开验收，用 `python -m agent_lab 01` 单独运行。尚未动笔会显示待补全并返回非零。
3. 补一个自己的反例，解释如果漏掉这条检查，下一步会出现什么错误。通过后用 `python -m agent_lab practice` 联调默认诊断，或在后面追加下表的场景名，再跑 next。单题通过只代表公开样例满足要求。
4. 希望审查时给出题号。导师先复现失败并给最小反例，再按需给提示，保留你的实现。无需切回历史提交。

## 出题顺序

| 阶段 | 你控制的判断 | 对照后端经验 |
| --- | --- | --- |
| 01 | [决策解码](lab01_decode.py) | DTO 与输入校验 |
| 02 | [只读授权](lab02_allow.py) | 请求拦截器 |
| 03 | [重复调用](lab03_repeat.py) | 限流与重试上限 |
| 04 | [证据归因](lab04_report.py) | 日志关联 |
| 05 | [上下文裁剪](lab05_window.py) | 分页与窗口 |
| 06 | [失败重试](lab06_retry.py) | 异常分类 |
| 07 | [恢复跨中断的步数预算](lab07_remaining.py) | 消息消费与重投 |
| 08 | [按用户和会话隔离记忆](lab08_visible.py) | 缓存键与数据权限 |
| 09 | [对候选记忆做 Top-K 排序](lab09_rank.py) | 倒排检索与稳定排序 |
| 10 | [核对摘录与原始来源](lab10_cite.py) | 外键与字段一致性 |
| 11 | [回放故障并查找轨迹差异](lab11_regressions.py) | 表驱动回归测试 |
| 12 | [调度就绪节点](lab12_ready.py) | 依赖图与任务队列 |
| 13 | [提前拒绝无效计划](lab13_validate.py) | 拓扑排序与配置校验 |
| 14 | [传播失败并隔离分支](lab14_blocked.py) | CI 流水线的跳过规则 |
| 15 | [优先采集高分证据](lab15_priority.py) | 优先队列与稳定排序 |
| 16 | [采集角色交接证据](lab16_share.py) | DTO 与可见性 |
| 17 | [分析角色检验假设](lab17_assess.py) | 三值逻辑与证据定位 |
| 18 | [复核角色独立回查](lab18_review.py) | 发布前的契约校验 |
| 19 | [复核后有界补查](lab19_followup.py) | 重试预算与任务去重 |
| 20 | [已复核报告的幂等投递](lab20_delivery.py) | 消息重投与版本冲突 |
| 21 | [从字节块恢复消息帧](lab21_frames.py) | Netty 半包与粘包 |
| 22 | [组装完整的模型回合](lab22_assemble.py) | 有限状态机与提交条件 |
| 23 | [限制传输成本并接入工具循环](lab23_bound.py) | 惰性迭代器与流量限制 |
| 24 | [区分截止、空闲和取消](lab24_deadline.py) | Go context 与读超时 |
| 25 | [在上下文预算内挑选工具](lab25_pack.py) | 0/1 背包与稳定选择 |
| 26 | [根据观察有界地扩展领域](lab26_expand.py) | 路由表与循环检测 |
| 27 | [执行前重新检查授权](lab27_permit.py) | 资源授权与有效期 |
| 28 | [核对执行审计轨迹](lab28_audit.py) | 按步骤关联事件 |
| 29 | [幂等写入观察日志](lab29_append.py) | SQLite 主键与事务 |
| 30 | [按预期版本推进工单](lab30_advance.py) | 乐观锁与受影响行数 |
| 31 | [将观察与版本原子提交](lab31_atomic.py) | 事务边界与异常传播 |
| 32 | [跨进程恢复运行时检查点](lab32_restore.py) | 事件重放与序号校验 |
| 33 | [恢复后增量写回](lab33_delta.py) | 日志前缀一致性 |
| 34 | [报告与投递意图一起提交](lab34_enqueue.py) | Transactional Outbox |
| 35 | [限时领取待发送报告](lab35_claim.py) | 租约与代次 |
| 36 | [拒绝过期发送者的确认](lab36_ack.py) | 条件更新与代次校验 |
| 37 | [关联重投回执](lab37_receipt.py) | 业务幂等键与请求代次 |
| 38 | [计算下一次重投时刻](lab38_backoff.py) | 指数退避与绝对截止时间 |
| 39 | [关联乱序工具响应](lab39_correlate.py) | RPC 调用 ID |
| 40 | [组装角色消息](lab40_messages.py) | 结构化 DTO 与不可信正文 |
| 41 | [保留完整工具回合](lab41_trim.py) | 上下文预算与连续后缀 |
| 42 | [判断模型响应是否可执行](lab42_accept.py) | 协议解析与业务验收 |
| 43 | [统计被拒绝回合的用量](lab43_usage.py) | 缺失值与对账 |
| 44 | [限制异步工具并发](lab44_batch.py) | Semaphore 与完成顺序 |
| 45 | [隔离单个工具超时](lab45_timeout.py) | 超时来源与资源释放 |
| 46 | [竞速读取并回收子任务](lab46_race.py) | 结构化并发与取消传播 |
| 47 | [共享只读调用并隔离取消](lab47_shared.py) | singleflight 与任务生命周期 |
| 48 | [把部分失败传回模型](lab48_envelope.py) | 结构化结果与错误语义 |
| 49 | [决定何时暂停等待人工复核](lab49_route.py) | 权限边界与风险分级 |
| 50 | [审批快照与恢复动作比对](lab50_match.py) | JSON 类型与值语义 |
| 51 | [解释人工决定并恢复工单](lab51_verdict.py) | 状态机守卫与实时授权 |
| 52 | [一次性消费批准并入队](lab52_consume.py) | 条件更新与事务发件箱 |
| 53 | [按独立身份汇总复核意见](lab53_quorum.py) | 去重计票与否决优先 |
| 54 | [计算笔记向量相似度](lab54_cosine.py) | 余弦相似度与数值边界 |
| 55 | [融合两份检索排名](lab55_fuse.py) | Reciprocal Rank Fusion |
| 56 | [用标注集评估检索](lab56_measure.py) | Precision、Recall、MRR |
| 57 | [合并重叠的证据片段](lab57_spans.py) | 区间合并与来源追踪 |
| 58 | [用检索结果调整诊断顺序](lab58_boost.py) | 加权排序与执行权限 |
| 59 | [还原当时可知的事实](lab59_asof.py) | 生效时间与入库时间 |
| 60 | [按记录撤回误报](lab60_retract.py) | 撤回时点与版本回退 |
| 61 | [投影同一时刻的冲突](lab61_project.py) | 保留相互矛盾的证据 |
| 62 | [判断是否需要现场复查](lab62_refresh.py) | 按生效时间计算缓存期限 |
| 63 | [核对历史状态与现场观察](lab63_reconcile.py) | 区分变化、消歧与缺证 |
| 64 | [检查轨迹的先后约束](lab64_violations.py) | 允许独立步骤换序 |
| 65 | [逐项核验诊断报告](lab65_grounding.py) | 必需字段与最新证据 |
| 66 | [估计重复运行的可靠性](lab66_reliability.py) | 无放回抽样与精确分数 |
| 67 | [比较两个版本的关键任务](lab67_gate.py) | 配对评测与发布条件 |
| 68 | [按工具计算熔断条件](lab68_trip.py) | 滑动窗口与最小样本量 |
| 69 | [控制半开探测名额](lab69_admit.py) | 冷却边界和探测租约 |
| 70 | [处理迟到的探测结果](lab70_settle.py) | 租约归属和过期回调 |
| 71 | [熔断后的降级诊断](lab71_fallback.py) | 按权限选工具并核验证据 |
| 72 | [保留所有符合意图的诊断方案](lab72_narrow.py) | 字段内并集与跨字段交集 |
| 73 | [选择最能缩小范围的追问](lab73_question.py) | 最坏情况与稳定决胜 |
| 74 | [处理改口、撤销条件和取消](lab74_revise.py) | 增量更新与终止语义 |
| 75 | [决定追问、执行或停止](lab75_clarify.py) | 对话预算与唯一目标校验 |
| 76 | [选择有能力完成请求的模型](lab76_eligible.py) | 上下文容量和输出限制 |
| 77 | [按成本和时限排列候选](lab77_shortlist.py) | 输入输出分别计价与稳定排序 |
| 78 | [核算超时请求占用的预算](lab78_balance.py) | 未结算预留与幂等回执 |
| 79 | [判断能否切换备用模型](lab79_reroute.py) | 已展示输出与重试边界 |
| 80 | [选择接管后的有效响应](lab80_winner.py) | 迟到响应、批内去重与冲突 |
| 81 | [跨批次处理重复动作](lab81_redelivery.py) | 调用前占位与结果未知 |
| 82 | [并发争取工具调用权](lab82_acquire.py) | SQLite 原子占位和同名重启 |
| 83 | [从分页回执恢复工具结果](lab83_recover.py) | 快照完整性与矛盾终态 |
| 84 | [验证分页快照和游标链](lab84_pagechain.py) | 区分合法前缀、末页与循环 |
| 85 | [按需拉取并逐页校验](lab85_paginate.py) | 惰性读取与调用预算 |
| 86 | [根据观察排除故障假设](lab86_possible.py) | 多个解释和目录外故障 |
| 87 | [选择最能区分原因的检查](lab87_distinguish.py) | 每点成本可区分的假设对数 |
| 88 | [找出成本最低的固定检查组合](lab88_panel.py) | 全局规划与可行性 |
| 89 | [核验模型提出的诊断结论](lab89_publish.py) | 事实依据、歧义和结论矛盾 |
| 90 | [用有噪声的探针更新判断](lab90_posterior.py) | 先验、误报与条件概率 |
| 91 | [比较误判与人工复核的代价](lab91_risk.py) | 非对称损失与暂缓判断 |
| 92 | [决定是否购买下一条观察](lab92_worth.py) | 信息价值与预期净收益 |
| 93 | [识别同一次采样的多次转发](lab93_origins.py) | 证据来源与重复计数 |
| 94 | [选择已结案工单的首次预测](lab94_cohort.py) | 标签延迟与样本选择 |
| 95 | [比较概率预测的平方误差](lab95_brier.py) | 二分类 Brier 分数与固定基线 |
| 96 | [按预测概率分组检查偏差](lab96_buckets.py) | 分组边界和实际发生率 |
| 97 | [核算复核后的实际损失](lab97_selective.py) | 自动覆盖率和条件错误率 |
| 98 | [判定结论能否被当前证据支持](lab98_evaluate.py) | 未知、矛盾与最新引用 |
| 99 | [选择可完成的诊断目标](lab99_target.py) | 规则优先级和整条路径的预算 |
| 100 | [接管诊断 Agent 主循环](lab100_orchestrate.py) | 规划、调用、失败重算与证据报告 |
| 101 | [严格解析日志工具参数](lab101_arguments.py) | 必填项、默认值和类型边界 |
| 102 | [限定工单可读时间范围](lab102_scope.py) | 半开区间与行数上限 |
| 103 | [读取稳定的日志分页](lab103_scanlogs.py) | SQLite 复合游标与入库上界 |
| 104 | [核验日志缺失的结论](lab104_absence.py) | 时间覆盖与翻页完整性 |
| 105 | [合并同一授权范围的查询](lab105_coalesce.py) | 区间连通与快照隔离 |
| 106 | [把共享日志分回各个请求](lab106_distribute.py) | 独立过滤和条数限制 |
| 107 | [判断何时可以停止共享读取](lab107_satisfied.py) | 倒序游标和提前结束 |
| 108 | [比较共享与逐单查询结果](lab108_discrepancies.py) | 差异定位与顺序回归 |
| 109 | [按需展示日志字段](lab109_expose.py) | 最小化投影与默认拒绝 |
| 110 | [为一张工单生成局部别名](lab110_aliases.py) | 请求作用域与关联性 |
| 111 | [核对同一别名的事件引用](lab111_evidence.py) | 多条证据的归属与顺序 |
| 112 | [提交输出前检查跨片段泄漏](lab112_leaks.py) | 缓冲区检查与最小化告警 |
| 113 | [计算父调用的自身耗时](lab113_exclusive.py) | 并行区间与重复计时 |
| 114 | [统计各并发度的持续时间](lab114_concurrency.py) | 扫描线与累计工作量 |
| 115 | [定位报告生成的关键路径](lab115_critical.py) | 依赖图、排队等待与并行汇合 |
| 116 | [在预算内选择优化组合](lab116_optimize.py) | 重新测量与瓶颈转移 |
| 117 | [找出每张工单的有效队首](lab117_heads.py) | 到达顺序和开始截止时间 |
| 118 | [分配执行机会](lab118_fair.py) | 按权重比较历史服务时间 |
| 119 | [推进工作线程时钟](lab119_tick.py) | 空闲跳时与超时计费 |
| 120 | [统计工单等待时间](lab120_queue_stats.py) | 区分过期与执行失败 |
| 121 | [撤销整张工单](lab121_prune_queue.py) | 排队过期与撤销的先后顺序 |
| 122 | [写入前复查工单状态](lab122_publish_result.py) | 工具完成与上下文写入的时间差 |
| 123 | [回放异步结果](lab123_replay_writes.py) | 调用顺序与上下文顺序 |
| 124 | [核对三类耗时](lab124_reconcile_cost.py) | 计划、调用和写入记录的一致性 |
| 125 | [检查诊断批次](lab125_batch_state.py) | 重启后修订号可能重复 |
| 126 | [预算内重读整批](lab126_retry_batch.py) | 失败扣费与终止条件 |
| 127 | [复用目标版本读数](lab127_reuse_reads.py) | 去重与同版本冲突 |
| 128 | [补齐缺项并复核版本](lab128_fill_reads.py) | 调用顺序与交付前检查 |
| 129 | [核对前后两次磁盘读数](lab129_disk_pair.py) | 引用行号、版本与百分数格式 |
| 130 | [计算两种变化量](lab130_measure_change.py) | 相对变化、零基准与舍入 |
| 131 | [审核结构化草稿](lab131_check_draft.py) | 单位、方向与因果边界 |
| 132 | [驱动模型按意见改稿](lab132_redraft.py) | 反馈传递、循环检测与交付 |
| 133 | [重排证据并更新引用](lab133_remap_refs.py) | 验证输入顺序变化时语义不变 |
| 134 | [生成单字段反例](lab134_mutants.py) | 隔离每个审核规则 |
| 135 | [定位每个样本的回归](lab135_transitions.py) | 按标注对齐新旧错误码 |
| 136 | [检查审核结果是否依赖排列](lab136_order_probe.py) | 完整遍历测试组合与定位差异 |
| 137 | [确定失败复现目标](lab137_fingerprint.py) | 首次失败的事件、期望值与实际值 |
| 138 | [逐项缩减失败轨迹](lab138_shrink_trace.py) | 保留事件顺序并反复尝试删除 |
| 139 | [搜索全局最短复现轨迹](lab139_shortest_trace.py) | 按长度枚举与确定性决胜 |
| 140 | [修复审核缓存键](lab140_review_key.py) | 同时验证错误隔离与正常复用 |
| 141 | [枚举并发执行顺序](lab141_interleave.py) | 每个角色保留内部步骤顺序 |
| 142 | [定位两种版本异常](lab142_stale_steps.py) | 区分缓存污染与实际误读 |
| 143 | [控制原子回写](lab143_admit_write.py) | 版本检查与重复写入 |
| 144 | [对比修复前后所有交错](lab144_race_summary.py) | 消除误读并保留正确命中 |
| 145 | [拼接交错调用片段](lab145_collect_slots.py) | 多槽状态机与独立字节预算 |
| 146 | [执行前检查整批调用](lab146_preflight_calls.py) | 主机授权、重复键和累计费用 |
| 147 | [折叠乱序工具回包](lab147_fold_packets.py) | 序号去重、完整性与部分失败 |
| 148 | [驱动一次多工具回合](lab148_multi_turn.py) | 协议错误、工具失败与后续模型调用 |
| 149 | [定位工具流缺包区间](lab149_packet_gaps.py) | 稀疏序号与按需补包 |
| 150 | [在预算内从档案补包](lab150_repair_packets.py) | 逐段校验与完整交付 |
| 151 | [分配多工具补包预算](lab151_repair_plan.py) | 先核算全批，再按调用分配 |
| 152 | [扣除迟到的数据包](lab152_revise_gaps.py) | 区间分裂、重复到达和预算重算 |
| 153 | [结算已发出的补包请求](lab153_settle_repair.py) | 跨来源去重、冲突检测和费用 |
| 154 | [只重取剩余缺包](lab154_retry_missing.py) | 累计结算、轮数上限和无进展停止 |
| 155 | [给恢复后的证据标记来源](lab155_packet_origins.py) | 区分渠道重叠和同源副本 |
| 156 | [定位日志引用覆盖的包](lab156_locate_quote.py) | UTF-8 字节偏移与跨包引用 |
| 157 | [选择获准的引用来源](lab157_quote_source.py) | 单渠道覆盖与混合引用 |
| 158 | [选择诊断报告条目](lab158_report_claims.py) | 区分可核验事实与待复核假设 |
| 159 | [证据更正后重算结论](lab159_derive_claims.py) | 多条依据、联合前提与循环依赖 |
| 160 | [列出所有最小支持集](lab160_minimal_supports.py) | 寻找替代证据并剪枝 |
| 161 | [生成追问更正记录](lab161_revise_claims.py) | 保留、更新引用、撤回与新增 |
| 162 | [重算补查缺项](lab162_residual_needs.py) | 可替代路径与冗余缺项 |
| 163 | [选择补查工具组合](lab163_cover_path.py) | 联合报价与整条路径的可行性 |
| 164 | [按实际返回重新规划](lab164_recheck_loop.py) | 部分成功、空结果与替代路径 |
| 165 | [重放补查日志](lab165_replay_probes.py) | 发起即扣费、空回执与在途状态 |
| 166 | [核对在途补查回执](lab166_reconcile_probe.py) | 乱序、重复与矛盾终态 |
| 167 | [刷新恢复后的工具目录](lab167_refresh_probes.py) | 历史扣款、当前价格与授权范围 |
| 168 | [让补查循环断点续跑](lab168_resume_probes.py) | 等待、对账、刷新目录与重新规划 |
| 169 | [压缩共享参数定义](lab169_schema_refs.py) | 传递引用、去重与可达性 |
| 170 | [评估单工具故障的影响](lab170_menu_score.py) | 按目标计分与能力重叠 |
| 171 | [选择满足故障保障的工具目录](lab171_select_menu.py) | 联合测量、双重约束与稳定决胜 |
| 172 | [定位工具定义变更](lab172_schema_drift.py) | 反向依赖、环与缺失定义 |
| 173 | [整批调用预检](lab173_screen_calls.py) | 展示范围、在线状态与实时授权 |
| 174 | [刷新后重新提案](lab174_refresh_turn.py) | 有限重试与旧批次隔离 |
| 175 | [授权与读取共用一条查询](lab175_guarded_read.py) | 预检后的撤权与重新授权 |
| 176 | [多次读取共用快照](lab176_read_snapshot.py) | WAL 并发读写、异常与回滚 |
| 177 | [原子投递工具快照](lab177_deliver_snapshot.py) | 重新核对授权与防止覆盖 |
| 178 | [换算采样时间](lab178_sample_window.py) | 从多次往返约束时钟偏移 |
| 179 | [找出可能最新的读数](lab179_latest_samples.py) | 乱序收件、并列与候选时间范围 |
| 180 | [判断最近观测能否引用](lab180_freshness_decision.py) | 时效边界、冲突与补查 |
| 181 | [计算补查启动窗口](lab181_launch_window.py) | 响应截止时间与读数最大年龄 |
| 182 | [安排备用工具](lab182_fallback_plan.py) | 成功概率、期望费用与最坏预算 |
| 183 | [按时生成观测报告](lab183_timed_report.py) | 初判、超时切换、合并证据与复判 |
| 184 | [超时后的成功率](lab184_after_timeout.py) | 联合观测与条件概率 |
| 185 | [评估备用调用链](lab185_chain_forecast.py) | 可达分支、成功概率与期望费用 |
| 186 | [跨故障分布选择计划](lab186_robust_choice.py) | 成功率下限、最坏期望费用和预算 |
| 187 | [从短路调用日志恢复可能状态](lab187_compatible_states.py) | 区分未调用、失败与日志截断 |
| 188 | [同一请求上的计划对比](lab188_paired_gain.py) | 净收益上下界与对应的在线集合 |
| 189 | [评估切换计划的收益](lab189_gain_review.py) | 按请求加权、严格门槛与证据不足 |
| 190 | [合并旁路监测记录](lab190_narrow_states.py) | 请求隔离、重复事实与整页冲突 |
| 191 | [预算内选取监测页](lab191_archive_pages.py) | 加权覆盖、去重与稳定决胜 |
| 192 | [证据足够即停止补查](lab192_inspect_history.py) | 逐页复评、按次扣费与冲突退出 |
| 193 | [按首次分配统计试运行结果](lab193_trial_counts.py) | 回退归属、晚到与缺失回执 |
| 194 | [按目标流量比较成功率](lab194_adjusted_lift.py) | 分层差值与样本构成偏差 |
| 195 | [逐批判断是否扩大灰度](lab195_rollout_gate.py) | 连续达标、分层退步与及时停止 |
| 196 | [处理乱序灰度建议](lab196_apply_advice.py) | 版本比对、重复投递与回滚记录 |
| 197 | [跨轮恢复会话绑定](lab197_bind_session.py) | 稳定分桶与离线期间的回滚 |
| 198 | [回滚后恢复工具调用](lab198_resume_call.py) | 在途等待、终态与避免重复发起 |
| 199 | [核验模型的磁盘读数](lab199_verify_disk.py) | 跨轮重号、回执冲突和来源核对 |
| 200 | [恢复并完成磁盘问答](lab200_disk_agent.py) | 灰度、调度、额度、证据与最终回答 |
| 201 | [找到用户所说的上次读数](lab201_prior_disk.py) | 对话范围、交付状态与挂载点复用 |
| 202 | [还原已用空间的范围](lab202_used_range.py) | 四舍五入边界与精确整数运算 |
| 203 | [回答已用空间变化](lab203_usage_change.py) | 有符号增量、方向与双轮来源 |
| 204 | [截取可比较的连续历史](lab204_stable_tail.py) | 扩容、换卷、清理和断采 |
| 205 | [求可行增长速度](lab205_growth_rates.py) | 全部采样点的共同约束 |
| 206 | [估算磁盘写满时间](lab206_full_horizon.py) | 末次用量与增速的关联、无界预测 |
| 207 | [判断磁盘风险等级](lab207_disk_risk.py) | 预测时效、绝对期限与不确定性 |
| 208 | [推进告警状态](lab208_advance_alarm.py) | 去重、迟到与连续恢复确认 |
| 209 | [安排下一次复查](lab209_next_review.py) | 风险变化、采样到期与定时器 |
| 210 | [合并到期的巡检任务](lab210_due_timers.py) | 定时器代次、去重与动作优先级 |
| 211 | [处理采集器连续失败](lab211_missed_sample.py) | 退避上限、告警隔离与恢复中断 |
| 212 | [执行一次磁盘巡检](lab212_patrol_step.py) | 复评、采样、失败与跨轮状态 |
| 213 | [按采集范围组批](lab213_collector_batches.py) | 租户隔离、批量上限与顺序 |
| 214 | [核对采集器的部分回包](lab214_match_samples.py) | 复合键、乱序与单卷冲突 |
| 215 | [编排一轮多卷巡检](lab215_fleet_tick.py) | 批次超时隔离与按原序回填 |
| 216 | [按授权范围整理风险清单](lab216_risk_inventory.py) | 缺失证据、可能风险与已排除项 |
| 217 | [回答至少、至多和恰好](lab217_count_claim.py) | 数量上下界与三值判断 |
| 218 | [核验数量结论的引用](lab218_audit_proof.py) | 隐藏证据、充分性与逐项必要性 |
| 219 | [推演共享额度下的一次复制](lab219_reserve_write.py) | 多卷预占、重复明细与整批失败 |
| 220 | [搜索可达的写满数量](lab220_reachable_counts.py) | 合并相同状态，保留可复现的路径 |
| 221 | [用路径解释数量判断](lab221_explain_counts.py) | 区分否定、不确定和无可行计划 |
| 222 | [直接定位候选计划](lab222_plan_at.py) | 按脚本顺序恢复搜索位置 |
| 223 | [分批搜索并保存进度](lab223_scan_batch.py) | 失败计费、断点续查与证据去重 |
| 224 | [决定何时发布结论](lab224_scan_decision.py) | 区分预算耗尽、提前停止和完整搜索 |
| 225 | [恢复 SQLite 搜索游标](lab225_restore_scan.py) | 绑定当前计划，检查证据结构 |
| 226 | [原子保存搜索进度](lab226_save_scan.py) | 双连接竞争，版本与游标一起更新 |
| 227 | [写入回执丢失后对账](lab227_reconcile_scan.py) | 共同前缀、证据冲突和续查位置 |
| 228 | [预扣探测预算](lab228_debit_scan.py) | 尝试去重、版本校验和任务总上限 |
| 229 | [编排一次搜索尝试](lab229_scan_attempt.py) | 预扣、探测、保存与异常传播 |
| 230 | [审计重启后的尝试账本](lab230_audit_attempts.py) | 检查历史与游标能否共存，决定是否续查 |
| 231 | [追踪连续授权的起点](lab231_grant_epochs.py) | 多轮范围变更、撤销与重新授权 |
| 232 | [追溯摘要依赖](lab232_usable_notes.py) | 间接引用、时间顺序与循环依赖 |
| 233 | [为下一次回答选择原始观察](lab233_reply_inputs.py) | 复用、补查、未授权与预算不足 |
| 234 | [处理在途诊断请求](lab234_flight_actions.py) | 按请求编号取消，隔离过期回包 |
| 235 | [拼接乱序工具回包](lab235_join_response.py) | 字节预算、重复片段和跨片字符 |
| 236 | [发出回答前复核授权](lab236_release_keys.py) | 同轮重试、最终权限和可发布结果 |
| 237 | [拆分模型事件块](lab237_event_blocks.py) | 字节分块、空行边界与多行数据 |
| 238 | [拼装交错的调用参数](lab238_assemble_calls.py) | 多请求状态机与回合结束条件 |
| 239 | [审核整批模型提案](lab239_admit_proposals.py) | 严格参数、授权交集与总价检查 |
| 240 | [按批次结算工具回执](lab240_settle_receipts.py) | 跨轮编号复用、超时与冲突 |
| 241 | [按字节预算组装工具消息](lab241_pack_receipts.py) | 保留全部调用状态，按顺序放入正文 |
| 242 | [核验下一轮模型引用](lab242_verify_digest.py) | 可见窗口、逐字定位和整批拒绝 |
| 243 | [生成引用纠错反馈](lab243_citation_issues.py) | 按可信编号报告错误，隔离未知内容 |
| 244 | [只替换被点名的引用](lab244_patch_citations.py) | 限定修订范围、原子合并与复核 |
| 245 | [控制引用纠错循环](lab245_repair_action.py) | 进展判断、次数上限和保底答复 |
| 246 | [配对两组纠错回放](lab246_pair_trials.py) | 复合主键、去重与输入一致性 |
| 247 | [按工单衡量纠错效果](lab247_replay_effect.py) | 等权平均、调用成本和精确分数 |
| 248 | [检查收益是否依赖个别工单](lab248_repair_sensitivity.py) | 留一分析、成本折算和并列最坏情况 |
| 249 | [为单次回答分配纠错额度](lab249_repair_allowance.py) | 离线建议、点数预算与响应时限 |
| 250 | [综合演练 · 交付最后一条回答](lab250_delivery_plan.py) | 权限收缩、覆盖率与引用降级 |
| 251 | [处理乱序的记忆与遗忘指令](lab251_memory_heads.py) | 用户隔离、版本冲突与遗忘标记 |
| 252 | [过滤失效的记忆摘要](lab252_memory_hits.py) | 逐项核对来源、整条淘汰与去重 |
| 253 | [在拼装上下文前核对版本](lab253_attach_memory.py) | 重新检索、有限重试与无记忆降级 |
| 254 | [推进 SQLite 记忆索引版本](lab254_advance_index.py) | 乱序投递、空来源与事务边界 |
| 255 | [清理索引里的失效摘要](lab255_prune_memory.py) | 反连接、级联删除与事务回滚 |
| 256 | [阻止旧摘要重新写入](lab256_install_summary.py) | 写回前复核、幂等处理与编号冲突 |
| 257 | [按相关性顺序装载候选来源](lab257_load_hits.py) | 批量查询、复合关联与顺序恢复 |
| 258 | [过滤失效摘要后按页补查](lab258_refill_hits.py) | 跨页去重、累计筛选与提前停止 |
| 259 | [固定分页检索的读快照](lab259_snapshot_lookup.py) | SQLite WAL、延迟读取与事务归属 |
| 260 | [跨版本重试共享检索预算](lab260_lookup_budget.py) | 快照释放、实际页数计费和最终提交 |
| 261 | [区分本轮、会话和长期偏好](lab261_resolve_preferences.py) | 逐字段覆盖、显式重置与来源追踪 |
| 262 | [修改当前会话偏好](lab262_edit_session_rules.py) | 显式默认值、恢复继承与批量校验 |
| 263 | [预览偏好修改的影响](lab263_preference_impact.py) | 同轮对照、来源变化与临时指令失效 |
| 264 | [撤销会话偏好编辑](lab264_preference_undo.py) | 比较三份快照、保护后续修改与整批撤销 |
| 265 | [追踪字段最后变更版本](lab265_preference_versions.py) | 快照回放、删除记录与改过又改回的 ABA 问题 |
| 266 | [检查撤销计划的版本](lab266_stale_undo_slots.py) | 待写字段、版本倒退与整批冲突 |
| 267 | [原子提交偏好撤销](lab267_commit_undo.py) | SQLite 条件更新、整批回滚与异常传播 |
| 268 | [响应丢失后核对撤销回执](lab268_undo_outcome.py) | 请求归属、重复尝试与结果不确定性 |
| 269 | [在事务内记录撤销回执](lab269_record_undo.py) | 保存点、局部回滚与事务所有权 |
| 270 | [生成单语诊断报告](lab270_localize_report.py) | 整篇语言回退、必要说明与原始引用 |
| 271 | [按消息上限选择诊断内容](lab271_fit_report.py) | UTF-8 字节计费、证据覆盖与稳定取舍 |
| 272 | [完整分页发送诊断报告](lab272_paginate_report.py) | 页码开销、连续分组与逐页保留结论边界 |
| 273 | [选择报告交付方式](lab273_plan_delivery.py) | 按需试算、删减许可与澄清时机 |
| 274 | [追问后恢复报告发送](lab274_resume_delivery.py) | 问题关联、报告版本与单次授权 |
| 275 | [整理改口与取消回复](lab275_reconcile_replies.py) | 乱序去重、缺号等待与取消终态 |
| 276 | [定位回复序列缺口](lab276_reply_gaps.py) | 结束标记、空批次与稀疏区间 |
| 277 | [规划回复补取请求](lab277_plan_refill.py) | 区间拆分与合并、调用预算和重读成本 |
| 278 | [核验补取回包](lab278_inspect_refill.py) | 区间完整性、缓存冲突与结束标记 |
| 279 | [整批交付补取结果](lab279_collect_refills.py) | 逐段核验、失败即停与完整交付 |
| 280 | [发送途中检查报告版本](lab280_deliver_pages.py) | 条件发送、已确认进度与未知结果 |
| 281 | [查询丢失的分页回执](lab281_locate_page.py) | 交付归属、查询预算与确定未发送 |
| 282 | [从原始页码续发报告](lab282_resume_pages.py) | 回调适配、相对页码与累计确认进度 |
| 283 | [并发接收续发页面](lab283_receive_page.py) | SQLite 写事务、页序与幂等接收 |
| 284 | [整份发布分页报告](lab284_publish_report.py) | 发布指针、完整性检查与旧版回退保护 |
| 285 | [跨轮续读同版报告](lab285_read_report.py) | 版本书签、重复读取与失效处理 |
| 286 | [判断“继续”指哪份报告](lab286_choose_bookmark.py) | 对话焦点、显式指代与已读完状态 |
| 287 | [区分同名续读选项](lab287_menu_fields.py) | 字段组合、展示成本与最少披露 |
| 288 | [解析重排前的菜单选择](lab288_resolve_menu_pick.py) | 选项快照、权限复核与阅读位置变化 |
| 289 | [解析中文续读回复](lab289_parse_menu_reply.py) | 整句匹配、明确改口与歧义澄清 |
| 290 | [控制多轮菜单追问](lab290_advance_menu.py) | 消息去重、作答预算与终态 |
| 291 | [从已提交日志恢复菜单](lab291_restore_menu.py) | 事件回放、事务可见性与状态校验 |
| 292 | [并发追加菜单回复](lab292_append_menu.py) | 预期版本、幂等重放与终态保护 |
| 293 | [冲突后重新决策](lab293_retry_menu.py) | 有限重试、丢弃旧提议与提交后再续读 |
| 294 | [把续读任务写入事务发件箱](lab294_enqueue_read.py) | 选择日志与书签快照共同提交或回滚 |
| 295 | [确认丢失后的补发](lab295_deliver_read.py) | 固定原页、接收端去重与确认后清理 |
| 296 | [读页与发送前复核授权](lab296_guard_read.py) | 核对收件人、书签、授权代次与到期边界 |
| 297 | [接收端授权与去重](lab297_accept_read.py) | 在接收事务内核对授权，再判断消息是否已收录 |
| 298 | [打开历史报告](lab298_open_read.py) | 按当前收件人与完整书签过滤，观察撤销前后的读取快照 |
| 299 | [核验模型引用的完整原文行](lab299_verify_lines.py) | 防止截断否定词，按实际来源复用本轮已授权正文 |
| 300 | [综合题：故障归因与证据选择](lab300_weigh_reports.py) | 关联同次请求、辨别独立采集源、优先处理矛盾证据 |
| 301 | [预算内补查证据](lab301_plan_evidence.py) | 复用已有记录，按来源和成本选择只读检查组合 |
| 302 | [逐项执行与重规划](lab302_run_evidence.py) | 先核验整份计划，执行一项后按实际回执重新归因 |
| 303 | [核对乱序工具回执](lab303_reconcile_evidence.py) | 按调用身份和接收窗口隔离回执，处理更正、撤回与冲突 |
| 304 | [受预算和时间约束的重试](lab304_retry_evidence.py) | 区分无响应与撤回，按完整窗口退避并逐次计费 |
| 305 | [为后续检查预留资源](lab305_reserve_evidence.py) | 给首项设置局部上限，按实际尝试结算全局余额与时刻 |
| 306 | [补查调度循环](lab306_schedule_evidence.py) | 根据实际结算区分未启动、换工具、暂停复核和最终归因 |
| 307 | [重启后回放补查日志](lab307_replay_evidence.py) | 按已提交的结算恢复费用、时刻、实际证据与工具目录 |
| 308 | [调用前登记](lab308_claim_evidence.py) | 区分首次登记、同号重投、参数冲突与并发占用 |
| 309 | [失联调用的原子结算](lab309_settle_evidence.py) | 查询原调用结果，事务内复核登记、追加结算并释放预留 |
| 310 | [限次核对失联调用](lab310_poll_evidence.py) | 遵循服务端建议时刻，识别其他恢复者的提交 |
| 311 | [持久化最早续查时刻](lab311_defer_evidence.py) | 重启后遵守等待期限，防止旧写入提前唤醒 |
| 312 | [并发领取到期任务](lab312_lease_wakeup.py) | 跳过有效租约，按到期顺序领取并递增接管代次 |
| 313 | [拦截过期执行者的写入](lab313_fence_wakeup.py) | 同一事务内复核登记、续查时间与租约代次 |
| 314 | [长查询的限时续租](lab314_renew_wakeup.py) | 复核心跳快照，处理并发续租、到期接管与持有上限 |
| 315 | [长查询等待与心跳](lab315_watch_wakeup.py) | 只发一次查询，处理回执、心跳和到期同时发生的情况 |
| 316 | [查询取消与订阅释放](lab316_scope_query.py) | 区分等待退出与任务完成，取消失败或断线时仍释放订阅 |
| 317 | [后台查询并发上限](lab317_admit_query.py) | 非阻塞申请名额，在查询真正结束时归还 |
| 318 | [补查队列与背压](lab318_dispatch_queries.py) | 名额不足时保留队首，恢复调度时重新检查租约 |
| 319 | [完成通知交接](lab319_collect_queries.py) | 按通知顺序接管已完成的查询，防止迟到通知误删新句柄 |
| 320 | [混合批次结算](lab320_finish_queries.py) | 区分查询失败与写入失败，回滚后用原回执继续结算 |
| 321 | [提交确认丢失](lab321_reconcile_commit.py) | 重连后核对调用凭据、结算与登记，决定是否重试 |
| 322 | [进程退出后的回执重建](lab322_recover_reply.py) | 从暂存或最终凭据重建回执，区分补查、重试和复核 |
| 323 | [恢复后的原子结算](lab323_promote_staged.py) | 写锁内重查暂存，保证结算、凭据与清理一起提交 |
| 324 | [首次暂存与冲突隔离](lab324_stage_reply.py) | 去重相同投递，保存矛盾证据，阻止未经复核的结算 |
| 325 | [记录人工裁决](lab325_record_ruling.py) | 核对证据快照，区分请求重放和并发改判 |
| 326 | [应用裁决与局部回滚](lab326_apply_ruling.py) | 结算失败时恢复冲突，保留外层事务中的其他工作 |
| 327 | [裁决后的诊断证据](lab327_project_ruling.py) | 核对目录权限与结算，向诊断流程只交付已采纳的观察 |
| 328 | [还原工单引用](lab328_remap_verdict.py) | 过滤撤权与跨请求记录，按原工单编号引用诊断证据 |
| 329 | [展示前重新核对证据](lab329_refresh_answer.py) | 发布时检查版本，遇到撤权或新增反证就重新归因 |
| 330 | [历史回答读取校验](lab330_display_answer.py) | 在只读快照中检查当前版本、引用格式和实际归因 |
| 331 | [按读者隔离回答缓存](lab331_audience_answer.py) | 联合核对租户、读者、工单、授权代次与证据版本 |
| 332 | [按授权快照填充回答缓存](lab332_fill_answer.py) | 写入前复核授权，区分重复内容和竞争冲突 |
| 333 | [并发领取回答生成权](lab333_claim_generation.py) | 合并同一读者的重复请求，处理租约到期与缓存就绪 |
| 334 | [生成完成后的写入复核](lab334_seal_generation.py) | 拒绝迟到草稿，在同一事务写入缓存并结束租约 |
| 335 | [综合练习：从请求到展示](lab335_serve_answer.py) | 串联领取、生成、提交和重新授权读取，防止直接返回草稿 |
| 336 | [等待回答与丢失唤醒](lab336_await_answer.py) | 记录变化序号，避免漏掉通知，在预算内重新查询 |
| 337 | [跨进程补查通知](lab337_durable_wait.py) | 读取持久序号，识别已提交但没有本地广播的变化 |
| 338 | [多工单订阅批量检查](lab338_poll_subscriptions.py) | 一条 SQL 检查多个窗口的授权与已见序号 |
| 339 | [订阅轮转调度](lab339_rotate_subscriptions.py) | 限制每轮查询次数，跨队尾保留窗口身份 |
| 340 | [重排后恢复游标](lab340_rebase_cursor.py) | 通过窗口身份和授权代次定位下一次查询 |
| 341 | [防止订阅饥饿](lab341_plan_sweep.py) | 按本轮的待查顺序和最新快照分批巡检 |
| 342 | [查询超时与巡检进度](lab342_sweep_step.py) | 首次超时保留整轮名单，查询成功后再确认进度 |
| 343 | [通知部分确认与重试](lab343_deliver_notices.py) | 回执丢失时保留原标识，避免重新唤醒已处理的窗口 |
| 344 | [接收端重启与持久化去重](lab344_accept_notice.py) | 提交后确认，重投时保留原任务和完成状态 |
| 345 | [唤醒成功后的确认恢复](lab345_execute_notice.py) | 下游提交后进程退出，重试时保留幂等键并处理并发确认 |
| 346 | [通知退避与失败隔离](lab346_tick_notices.py) | 限制每次执行数，优先处理更早到期的任务 |
| 347 | [重启后恢复调度](lab347_restore_notices.py) | 合并最新收件箱与旧调度记录，保留退避时间和失败次数 |
| 348 | [调度快照的事务保存](lab348_save_notices.py) | 合并新旧隔离名单，写入中断时回滚整份快照 |
| 349 | [多调度器的版本冲突](lab349_publish_schedule.py) | 拒绝过期计划，保存失败时连同版本一起回滚 |
| 350 | [调度综合练习](lab350_schedule_cycle.py) | 版本冲突后重读、重算并限制发布次数 |
| 351 | [选择模型输入前缀缓存](lab351_select_prefix.py) | 核对模型版本和授权范围，按完整块计算可复用 token 数 |
| 352 | [缓存命中后的输出预算](lab352_budget_prefill.py) | 独立核算上下文窗口和教学点数，保留最低输出空间 |
| 353 | [生成前复核缓存和授权](lab353_launch_prefill.py) | 处理缓存淘汰、授权撤回与生成异常，确保按时释放资源 |
| 354 | [按需消费模型输出流](lab354_drain_tokens.py) | 停止时不多读，关闭输出流后再释放缓存 |
| 355 | [流中断后的用量核对](lab355_meter_stream.py) | 区分已生成、已拉取和已确认，核对冻结和释放的点数 |
| 356 | [累计用量与本次划账](lab356_reconcile_usage.py) | 迟到预估不能撤销最终状态，重复回执不再划账 |
| 357 | [请求用量与账户同步入账](lab357_post_usage.py) | 核对同名请求的账户归属，让两张表一起提交或回滚 |
| 358 | [流式用量只读对账](lab358_audit_usage.py) | 检出被全库合计掩盖的账户差额与请求异常 |
| 359 | [共享对账摘要](lab359_disclose_usage.py) | 在发送给模型前按共同权限限制可见记录、点数和分页提示 |
| 360 | [共享摘要的交付复核](lab360_deliver_report.py) | 读者变化时丢弃旧稿，撤权或连续冲突时停止 |
| 361 | [发送超时后的回执裁决](lab361_resolve_delivery.py) | 检查投递范围和草稿绑定，合并多个副本的乱序回执 |
| 362 | [并行回执分页组装](lab362_assemble_receipts.py) | 发现缺口、越界与重叠冲突，完整后才交给裁决器 |
| 363 | [回执缺口补查计划](lab363_plan_receipt_gaps.py) | 跳过已收和在途范围，租约到期后重新安排 |
| 364 | [迟到分页与租约交接](lab364_accept_receipt_page.py) | 按位置核对重复证据，按请求编号结束在途状态 |
| 365 | [回执补查定时器](lab365_schedule_receipt_scan.py) | 多份租约重叠时找出最早可查时刻 |
| 366 | [补查总预算](lab366_reserve_receipt_batch.py) | 发起查询前登记整批租约，空页仍计费 |
| 367 | [并发争用最后一个名额](lab367_claim_receipt_batch.py) | 仅交出成功登记的批次，冲突后有界重试 |
| 368 | [登记超时后的回读](lab368_reconcile_receipt_commit.py) | 区分仍待确认、已失效、已登记和历史异常 |
| 369 | [发送前复核](lab369_select_receipt_dispatch.py) | 跳过已覆盖、已尝试或已过期的补查请求 |
| 370 | [补查中断与恢复](lab370_run_receipt_batch.py) | 保存尝试编号和查询结果，恢复后接收迟到页 |
| 371 | [数据库延迟直方图](lab371_normalize_latency.py) | 把乱序、混合单位的累计读数转换为互斥区间 |
| 372 | [P95 的取值范围](lab372_locate_percentile.py) | 只报告累计桶能证明的百分位边界 |
| 373 | [一次补查核验延迟目标](lab373_check_latency_target.py) | 按需查询阈值处的累计次数，拒绝跨窗口证据 |
| 374 | [多分片延迟汇总](lab374_merge_latency_shards.py) | 去重后按公共边界合并分片直方图 |
| 375 | [分片缺报时的 P95](lab375_bound_latency_target.py) | 保留缺报查询量，判断现有证据能否确定结论 |
| 376 | [分片补查预算](lab376_plan_latency_probes.py) | 用 0/1 背包选择补查组合，结论确定后停止 |
| 377 | [补查证据合并](lab377_refine_latency_window.py) | 保留原直方图的边界，核对多条累计计数是否相容 |
| 378 | [补查执行与计费](lab378_execute_latency_plan.py) | 单个工具超时后继续执行，保留其他分片的有效结果 |
| 379 | [延迟报告发布前审查](lab379_audit_latency_claim.py) | 核对达标范围、调用成本与证据标注，一次列出所有问题 |
| 380 | [延迟诊断与报告修订](lab380_revise_latency_claim.py) | 限制模型修订次数，识别循环并复用工具证据 |
| 381 | [连接池等待与持有](lab381_measure_checkout.py) | 核对调用时间线，避免把排队和持有时间全部归因于 SQL |
| 382 | [整池并发时间线](lab382_pool_timeline.py) | 用分段计数区分满池拥堵和未满池等待 |
| 383 | [连接池拥堵告警](lab383_pool_incidents.py) | 按累计拥堵时长告警，保留等待峰值和累计人时 |
| 384 | [拥堵期间的连接持有者](lab384_rank_pool_holders.py) | 核对持有和查询区间，决定优先排查哪些请求 |
| 385 | [非查询时段的外部调用](lab385_trace_holder_activity.py) | 隔离不同请求的追踪记录，避免并行调用重复计时 |
| 386 | [同步等待证据](lab386_verify_holder_waits.py) | 对照外部调用与线程等待记录，区分可确认、仅重叠、空白与冲突 |
| 387 | [全池等待证据覆盖率](lab387_bound_wait_coverage.py) | 处理重复与缺失回执，判断全池覆盖率能否达到目标 |
| 388 | [等待证据补查](lab388_investigate_waits.py) | 按单位成本选择请求，核对超时计费和停止条件 |
| 389 | [覆盖率结论的最少引用](lab389_cite_wait_verdict.py) | 保留完整分母，只用选中的证据复核结论 |
| 390 | [连接池诊断与报告交付](lab390_release_pool_report.py) | 交付前按最新引用权限重建证明 |
| 391 | [跨工具窗口对齐](lab391_bound_window_overlap.py) | 在时钟偏移不确定时核对告警与数据库采样是否重合 |
| 392 | [客户端与数据库调用关联](lab392_match_query_span.py) | 核对重试编号和同步调用的时间约束 |
| 393 | [多次调用的共同校正量](lab393_reconcile_query_shifts.py) | 检查批次一致性并定位冲突证据 |
| 394 | [保留互斥的匹配候选](lab394_merge_candidates.py) | 合并同一调用的备选偏移，保留空洞 |
| 395 | [跨调用筛选偏移](lab395_intersect_domains.py) | 求两次调用共同允许的离散范围 |
| 396 | [重建连接池拥堵窗口](lab396_find_congestion.py) | 从并发等待事件提取达到阈值的时段 |
| 397 | [计算拥堵重叠的上下界](lab397_bound_congestion.py) | 为最短和最长重叠各找一个可行偏移 |
| 398 | [区分必然与可能覆盖](lab398_classify_coverage.py) | 用精确比例判断重叠时长是否达标 |
| 399 | [独立复算相反样本](lab399_verify_contrast.py) | 验证模型提供的两条覆盖证据 |
| 400 | [用一次探测减少不确定性](lab400_choose_probe_cut.py) | 在预算内最小化最坏情况下剩余的偏移数 |
| 401 | [过滤过期探测回执](lab401_apply_probe_receipts.py) | 按版本和名称关联回执并收窄偏移范围 |
| 402 | [审查探测后的结论变化](lab402_audit_refinement.py) | 检查范围收窄是否违反极值与判定的单调性 |
| 403 | [编译可追溯的覆盖结论](lab403_compile_joint_claim.py) | 拒绝因果推断及缺失、重复或多余引用 |
| 404 | [联合诊断发布前复核](lab404_gate_release.py) | 按权限、快照版本和证据审核结果决定是否放行 |
| 405 | [校正慢请求采样偏差](lab405_estimate_slow_share.py) | 逆概率加权与重复投递 |
| 406 | [识别影响最大的轨迹](lab406_most_influential_call.py) | 逐个移除独立请求，比较加权占比的变化 |
| 407 | [比较有效样本量](lab407_effective_sample_size.py) | 用权重分布解释相同估计背后的差异 |
| 408 | [采样配置不确定时的占比范围](lab408_bound_slow_share.py) | 找到可达到的上下界 |
| 409 | [实例共享采样配置](lab409_classify_shared_sampling.py) | 判断共享约束下告警是否触发 |
| 410 | [翻转告警判断的最小变更](lab410_flip_sampling_alert.py) | 给出可复现的假设配置，比较触发与解除 |
| 411 | [独立核验告警翻转提案](lab411_audit_sampling_flip.py) | 检查配置是否合法、有效及是否有冗余 |
| 412 | [预算内核实采样配置](lab412_plan_sampling_reads.py) | 规划只读查询组合，最大化告警差额范围的缩减量 |
| 413 | [核验采样配置的副本回执](lab413_supported_sampling_ranges.py) | 按副本去重，保留不连续的概率范围 |
| 414 | [核验整份采样快照](lab414_witness_sampling_snapshot.py) | 跨实例核对同版本的共同支持者 |
| 415 | [核对副本的共同依赖](lab415_independent_witness_count.py) | 计算区域和采集器均不重复的最大引用数 |
| 416 | [核验最大独立引用数的证明](lab416_verify_witness_certificate.py) | 验证可行引用与覆盖全部候选的上界 |
| 417 | [撤销后的引用修复](lab417_repair_witness_path.py) | 寻找最短替换路径，保留尽可能多的现有引用 |
| 418 | [提交前复核引用修复方案](lab418_apply_witness_repair.py) | 模拟乐观锁与整批替换 |
| 419 | [修复提交超时后的对账](lab419_reconcile_repair_timeout.py) | 从版本窗口与请求身份核验历史提交 |
| 420 | [超时后的引用修复报告](lab420_summarize_witness_repair.py) | 核对历史提交、当前版本和引用可见性 |
| 421 | [并行会话的恢复边界](lab421_consistent_prefixes.py) | 处理跨流依赖与级联回退 |
| 422 | [按目标补读归档](lab422_plan_prefix_fetch.py) | 合并间接依赖，避免读取无关后缀 |
| 423 | [解释恢复失败的原因](lab423_explain_prefix_gap.py) | 用原始依赖下标给出最短阻断证据 |
| 424 | [批量恢复的共享预算](lab424_select_recovery_targets.py) | 合并重叠读取，选择价值最高的目标组合 |
| 425 | [分轮并行回放上下文](lab425_schedule_prefix_replay.py) | 按跨流依赖生成连续的回放区间 |
| 426 | [回放重试与整轮提交](lab426_seal_replay_round.py) | 核对尝试编号、回执覆盖与可见进度 |
| 427 | [租约到期后的回放补派](lab427_pending_replay_spans.py) | 区分已完成、处理中与待派发的位置 |
| 428 | [计算下一次回放唤醒时间](lab428_next_replay_wakeup.py) | 避免重叠租约导致无效唤醒 |
| 429 | [改期后的定时器回调](lab429_filter_replay_timers.py) | 区分同一时刻到期的不同代号，防止重复唤醒 |
| 430 | [唤醒后的回放决策](lab430_decide_replay_action.py) | 综合回执、租约和待派发区间，识别矛盾状态 |
| 431 | [组装同版本的调度快照](lab431_assemble_replay_snapshot.py) | 核对异步结果的版本、完整性和重复值 |
| 432 | [并发调度下的补派登记](lab432_reserve_replay_dispatch.py) | 核验请求身份与快照版本，避免重复登记 |
| 433 | [重启后恢复回放发件箱](lab433_recover_replay_outbox.py) | 核对分段确认，保持流内投递顺序 |
| 434 | [消费重投和重叠区间](lab434_apply_replay_delivery.py) | 同时核对消息标识与日志游标 |
| 435 | [并发提交消费计划](lab435_commit_replay_delivery.py) | 分辨游标推进和只新增回执的并发写入 |
| 436 | [恢复后隔离旧计划](lab436_fence_replay_restore.py) | 用恢复代号识别回到同一游标的旧请求 |
| 437 | [原子发布多流恢复快照](lab437_publish_replay_restore.py) | 避免暴露部分恢复的上下文或覆盖新回执 |
| 438 | [响应丢失后查询恢复回执](lab438_resolve_restore_receipt.py) | 区分等待同步、未发布和历史过期 |
| 439 | [推进副本可查上界](lab439_advance_restore_watermark.py) | 合并封账与写入通知，保留缺口之后的进度 |
| 440 | [限额补取副本缺口](lab440_plan_restore_refill.py) | 裁剪缓存窗口，用共享预算补齐最长连续前缀 |
| 441 | [跨轮积攒补取额度](lab441_schedule_restore_credit.py) | 用令牌桶计算最早唤醒时刻，避免无效重试 |
| 442 | [多个副本共享令牌桶](lab442_share_restore_credit.py) | 比较试算结果，保护被越过的队首 |
| 443 | [原子发放补取凭证](lab443_commit_restore_grant.py) | 区分写锁竞争和过期试算，避免重复扣费 |
| 444 | [读锁阻塞时重试提交](lab444_finish_restore_grant.py) | 处理提交阶段的锁竞争和重试耗尽 |
| 445 | [分页找回未交付凭证](lab445_scan_pending_grants.py) | 固定扫描上界，按版本续页并核对副本确认 |
| 446 | [原子领取待投凭证](lab446_claim_pending_grant.py) | 写入时复核确认记录和租约，接管时递增代号 |
| 447 | [核对凭证交付确认](lab447_acknowledge_grant.py) | 核对领取代号，原子保存确认及来源 |
| 448 | [审计凭证交付证据](lab448_audit_grant_evidence.py) | 按版本核对四张表，识别缺失与冲突 |
| 449 | [固定跨页审计快照](lab449_grant_audit_view.py) | 用上下文管理器控制读事务的生命周期 |
| 450 | [按 WAL 积压控制审计准入](lab450_gate_audit_pressure.py) | 用高低阈值避免频繁启停，处理采样缺失 |
| 451 | [释放快照后生成报告](lab451_detach_audit_report.py) | 限制读取量，避免交付截断的证据 |
| 452 | [为审计证据分配临时流](lab452_spool_audit_report.py) | 区分内存阈值和字节总上限，异常时释放资源 |
| 453 | [检查生成器是否读完证据](lab453_require_audit_consumption.py) | 区分提前返回与恰好读完最后一行 |
| 454 | [核对报告异常清单](lab454_compare_audit_findings.py) | 顺序比对两路数据，识别漏报、误报、错报和重复 |
| 455 | [校验模型输出的异常清单](lab455_parse_audit_findings.py) | 定位首个错误，完整保留合法清单供对账 |
| 456 | [限制异常清单的修订次数](lab456_repair_audit_findings.py) | 识别循环和退步，按错误位置反馈 |
| 457 | [审查异常清单修订稿](lab457_review_audit_revision.py) | 保护已核实的记录，按实际保留稿生成反馈 |
| 458 | [更新原稿的对账基准](lab458_rebase_audit_diffs.py) | 仅重算证据发生变化的版本，保留其他差异 |
| 459 | [合并并发修订的审计清单](lab459_merge_audit_drafts.py) | 以共同原稿识别冲突，保留独立修改 |
| 460 | [复核冲突裁决](lab460_revalidate_audit_choices.py) | 识别可复用、需作废和需重新审阅的版本 |
| 461 | [追溯裁决后的变更](lab461_trace_choice_history.py) | 核对修订区间，区分已变更、历史不足和可复用 |
| 462 | [翻页时日志被清理](lab462_read_history_suffix.py) | 保留缺口之后直至本轮上界的连续历史 |
| 463 | [按完整修订分页](lab463_read_revision_page.py) | 在 SQLite 快照内读取同一次修订的全部凭证变更 |
| 464 | [流式拆分大修订](lab464_chunk_revisions.py) | 限制预读行数，识别修订的最后一块 |
| 465 | [重新分块后按行恢复](lab465_resume_revision.py) | 核对已生效前缀，按行偏移恢复或补记完成 |
| 466 | [让复核记录和进度一起生效](lab466_install_revision_trigger.py) | 用 SQLite 触发器拒绝跳号，检查语句回滚范围 |
| 467 | [定位批次中第一条错误记录](lab467_probe_revision_batch.py) | 限制前缀试写次数，用保存点隔离每次尝试 |
| 468 | [规划试写预算](lab468_plan_revision_probes.py) | 根据前缀费用和剩余次数规划最坏情况下的开销 |
| 469 | [超时后重新规划试写](lab469_run_revision_probes.py) | 区分已付费用与已获证据，决定能否继续定位 |
| 470 | [批次编辑后复用试写证据](lab470_transfer_probe_evidence.py) | 判断首错范围还能保留多少，延续同一诊断的费用 |
| 471 | [合并并行试写报告](lab471_reconcile_probe_reports.py) | 追踪冲突边界的来源，按试写编号去重计费 |
| 472 | [撤回证据后复核报告](lab472_ground_probe_reports.py) | 识别失去独立依据的循环引用，保留原始账单 |
| 473 | [选择共享复核来源](lab473_select_review_sources.py) | 按总费用、来源数量和名称排序，验证组合能否支持全部目标 |
| 474 | [按需生成复核候选](lab474_rank_review_sources.py) | 用优先队列限制待查组合数量，按费用顺序逐项交付 |
| 475 | [并行复核时按优先级选结果](lab475_race_review_sources.py) | 等待更优候选，撤销不再可能胜出的任务 |
| 476 | [撤销后的复核费用结算](lab476_drain_review_cancellations.py) | 按累计回执核对实际消耗和额外预留 |
| 477 | [按轮次分发复核回执](lab477_route_review_receipts.py) | 隔离复用的任务编号，暂存满时保留队首消息 |
| 478 | [调度等待回执的轮次](lab478_schedule_receipt_waiters.py) | 处理队首阻塞，在预算耗尽时保留唤醒顺序 |
| 479 | [跨时间片暂停与恢复轮询](lab479_resume_receipt_poll.py) | 记录已尝试的等待者，队列没有变化时避免忙等 |
| 480 | [等待回执版本变化](lab480_await_receipt_signal.py) | 用条件变量避免丢失唤醒，按绝对截止时间处理虚假唤醒 |
| 481 | [读取环形回执缓冲区](lab481_read_receipt_ring.py) | 按消费者进度识别覆盖，跨槽位读取一致快照 |
| 482 | [从归档补齐回执缺口](lab482_bridge_receipt_gap.py) | 固定恢复上界，核对归档与内存交界处的版本和内容 |
| 483 | [校验回执归档块](lab483_decode_receipt_block.py) | 验证整块长度、校验值和记录格式，按版本取出请求区间 |
| 484 | [定位跨块回执请求](lab484_locate_receipt_blocks.py) | 在有序索引中定位归档块，区分整块范围与交付范围 |
| 485 | [固定读取中的归档代次](lab485_pin_receipt_archive.py) | 管理读者引用计数，避免索引和正文来自不同代次 |
| 486 | [流式读取并关闭归档](lab486_stream_receipt_archive.py) | 让代次引用覆盖整个遍历，每次只打开一个块 |
| 487 | [归并多路回执流](lab487_merge_receipt_streams.py) | 按版本合并重叠归档，发生冲突时关闭所有读取流 |
| 488 | [规划多轮归并顺序](lab488_plan_receipt_merges.py) | 在输入路数限制下减少中间归档的重复读取 |
| 489 | [按临时空间额度执行归并](lab489_execute_receipt_merges.py) | 区分峰值预留和实际大小，处理额度不足与写入失败 |
| 490 | [回收崩溃遗留的归并块](lab490_sweep_receipt_blocks.py) | 识别编号复用，区分回收候选和实际删除结果 |
| 491 | [原子删除空闲归并块](lab491_remove_idle_receipt.py) | 在删除时复核读者登记与代次，验证事务边界 |
| 492 | [整批登记归并块读者](lab492_pin_receipt_batch.py) | 检查全部目标代次，失败时仅撤销本批新增引用 |
| 493 | [规划共享引用的释放顺序](lab493_plan_receipt_unpins.py) | 区分首次登记者和最后使用者，保护外部登记 |
| 494 | [延迟注销读者登记](lab494_defer_receipt_unpins.py) | 区分逻辑释放与实际注销，处理截止时刻的重新申请 |
| 495 | [按历史成本选择宽限期](lab495_choose_receipt_grace.py) | 用复用间隔比较空闲费与注销费，处理同成本方案 |
| 496 | [滚动回测宽限期](lab496_backtest_receipt_grace.py) | 隔离历史窗口与评估批次，识别负载变化带来的额外成本 |
| 497 | [定位连续批次的最大超支](lab497_find_receipt_overrun.py) | 单遍处理回测记录，限制区间长度并识别缺批 |
| 498 | [按归并块解释超支](lab498_attribute_receipt_overrun.py) | 核对实际与基线账单，汇总跨批净额与榜外金额 |
| 499 | [检验超支榜首的稳定性](lab499_probe_receipt_leader.py) | 逐批排除，识别榜首更替与榜外块反超 |
| 500 | [编排同版账单诊断](lab500_diagnose_receipt_cost.py) | 处理版本变化、有限重试和一次性数据流的重放 |
| 501 | [核验诊断报告中的榜首断言](lab501_verify_receipt_claims.py) | 区分报告支持、报告反驳和缺乏证据的说法 |
| 502 | [批量补查榜首金额](lab502_refine_receipt_claims.py) | 复用同批证据，按响应版本和完成范围更新裁决 |
| 503 | [组装分片账单证据](lab503_assemble_receipt_shards.py) | 识别跨版、重投和冲突，仅汇总分片齐全的批次 |
| 504 | [验证账单分片路由](lab504_validate_receipt_routes.py) | 检查每个可能的键是否恰好归属一条前缀规则 |
| 505 | [比较两版账单路由](lab505_diff_receipt_routes.py) | 区分规则拆分与归属变化，生成精简的迁移计划 |
| 506 | [界定账单迁移量](lab506_bound_receipt_moves.py) | 结合键容量和嵌套统计，识别矛盾并收窄迁移量范围 |
| 507 | [核验迁移量的可行样例](lab507_verify_receipt_layout.py) | 从压缩区间核对账单分布，识别总量吻合但局部不符的样例 |
| 508 | [构造指定迁移量的账单分布](lab508_build_receipt_layout.py) | 在跨批约束下选择最小占用键序列，合并连续区间 |
| 509 | [统计各迁移量的可行分布数](lab509_count_receipt_layouts.py) | 对嵌套前缀精确计数，累加迁移总量相同的跨批方案 |
| 510 | [按风险上限选择迁移容量](lab510_size_receipt_capacity.py) | 在不同权重假设下精确计算超限概率，说明容量为何不能再减 |
| 511 | [用独立回放检验风险上界](lab511_test_receipt_risk.py) | 先核对固定样本，再计算超限次数的精确尾概率 |
| 512 | [核算多次检查的整体误报率](lab512_audit_receipt_stops.py) | 合并未告警路径，避免重复计算已经停止的回放 |
| 513 | [按累计误报预算校准告警门槛](lab513_calibrate_receipt_stops.py) | 逐点核算已用概率，保留前面未用完的额度 |
| 514 | [评估风险变化后的告警表现](lab514_evaluate_receipt_shift.py) | 比较检出概率、检出时的平均延迟和全部路径的回放成本 |
| 515 | [合并多个风险变化场景](lab515_mix_receipt_shifts.py) | 区分实验开始前的权重和检出后的场景占比 |
| 516 | [分解总体检出延迟变化](lab516_decompose_receipt_delay.py) | 按场景名对齐两轮评估，区分指标与权重的贡献 |
| 517 | [核对报告中的舍入尾差](lab517_round_receipt_effects.py) | 先核对精确总量，再按最小误差分配显示单位 |
| 518 | [选择保持阈值判断的报告精度](lab518_select_receipt_precision.py) | 比较舍入前后的规则结果，处理精度不足和非单调变化 |
| 519 | [用最少规则解释精度不足](lab519_explain_receipt_precision.py) | 从各档失真记录中选出最短解释，精度放宽后重新核验 |
| 520 | [记录缺失时复核精度解释](lab520_verify_receipt_explanation.py) | 用三值逻辑逐档复核引用，发现确定反例就停止查询 |
| 521 | [避免跨版本混读证据](lab521_read_stable_receipt.py) | 用乐观读校验复核期间的版本变化，限制重试次数 |
| 522 | [合并乱序复核结果](lab522_join_receipt_reviews.py) | 保留同版本冲突，让重复投递与批次分组不影响最终结论 |
| 523 | [追溯复核冲突的来源](lab523_trace_receipt_conflict.py) | 从乱序记录流中保留至多两条原始证据，供审查人重建摘要 |
| 524 | [定位复核轨迹的漏记区间](lab524_locate_receipt_omission.py) | 比较有序事件，保留重复事件造成的位置歧义 |
| 525 | [用独立计数核对执行步骤](lab525_audit_receipt_steps.py) | 从乱序前缀计数中排除不可能的跳步位置，识别证据矛盾 |
| 526 | [规划一批历史计数查询](lab526_plan_receipt_samples.py) | 在稀疏采样点中选出最少的并行查询，控制剩余解释数 |
| 527 | [核算归档节点离线的影响](lab527_bound_receipt_outages.py) | 同一节点上的查询一起丢失，求剩余解释数的最坏上界 |
| 528 | [复核归档故障记录](lab528_replay_receipt_outage.py) | 逐项核销在线查询，检查具体读数能否支持报告中的解释数 |
| 529 | [定位需要复查的归档节点](lab529_find_receipt_suspects.py) | 按节点汇总约束，逐组排除并保留所有可行假设 |
| 530 | [为冲突读数选择独立证据](lab530_choose_receipt_referee.py) | 排除共享来源，比较两组假设的全部可能读数和查询费用 |
| 531 | [核验取证时的实际来源](lab531_check_receipt_lineage.py) | 沿响应的依赖图核对批准范围，拒绝循环引用和缺失记录 |
| 532 | [按共享来源动态计票](lab532_track_receipt_groups.py) | 用并查集追踪来源的传递关联，撤销重复票并保留冲突 |
| 533 | [回放证据撤回历史](lab533_replay_receipt_withdrawals.py) | 用只支持新增的计票器处理关联组拆分和重复撤回 |
| 534 | [确定报告暂停展示的时段](lab534_receipt_lapses.py) | 合并同一时刻的更新，失去支持时立即暂停，持续达标后恢复 |
| 535 | [量化暂停期间的展示影响](lab535_measure_receipt_exposure.py) | 按读者合并重叠页面，计算累计人时与首次达到峰值的时刻 |
| 536 | [关闭事件缺失时估算影响范围](lab536_bound_receipt_exposure.py) | 核对同一页面的多份观察，分别统计最早和最晚关闭时的影响 |
| 537 | [找全可能的首次峰值时刻](lab537_possible_receipt_peaks.py) | 压缩等效的关闭时间，检查不同页面分别延长时的峰值变化 |
| 538 | [计算首次峰值时刻的概率](lab538_weight_receipt_peaks.py) | 在独立均匀假设下还原代表组合的权重，用分数汇总结果 |
| 539 | [找出整类漏报的峰值样本](lab539_find_receipt_gap.py) | 对照独立保存的代表时刻，定位字典序最小的缺失组合 |
| 540 | [补算期间报告峰值概率范围](lab540_bound_partial_peaks.py) | 按计划权重逐条收窄区间，区分无影响和未上报 |
| 541 | [安排峰值样本的补算顺序](lab541_rank_missing_peaks.py) | 从巨大组合空间中选出权重最高的未确认样本 |
| 542 | [提前停止峰值概率复核](lab542_stop_peak_review.py) | 利用组合权重不可拆分的性质，区分已确认、不可能与待核实 |
| 543 | [解释峰值概率为何待核实](lab543_witness_pending_peaks.py) | 从可达权重还原两种相反的假设，区分实测记录与假想结果 |
| 544 | [找出峰值报告成立的必要条件](lab544_required_peak_outcomes.py) | 逐项区分必须命中、必须未命中和仍未确定的结果 |
| 545 | [精简反驳峰值报告的证据](lab545_reduce_peak_conflict.py) | 按固定顺序试删引用，保留不可再删的矛盾集合 |
| 546 | [规划多组矛盾下的证据复查](lab546_plan_peak_rechecks.py) | 按总费用搜索候选计划，利用新发现的矛盾缩小搜索范围 |
| 547 | [核验最低复查费用的证明](lab547_verify_peak_cost.py) | 按编号累计分摊份额，区分证明无效、下界不足和已证最优 |
| 548 | [调价后增量核验费用证明](lab548_reprice_peak_proof.py) | 逐批更新计划费用和超额编号数，追踪证明失效与恢复 |
| 549 | [等比调整费用证明](lab549_rescale_peak_proof.py) | 保留各组份额比例，求调价后能证明的最大费用下界 |
| 550 | [重新分配矛盾对的证明份额](lab550_rebalance_peak_proof.py) | 在两侧费用额度内用最大流提高可证明的费用下界 |
| 551 | [从份额恢复复查计划](lab551_recover_peak_plan.py) | 用残量图识别下界缺口，从最小割恢复计划 |
| 552 | [区分必查与可选证据](lab552_classify_peak_reviews.py) | 从残量图两端分析所有最低费用计划的共同选择 |
| 553 | [同时满足多项复查与保留要求](lab553_constrain_peak_plan.py) | 沿残量图传播约束，保持原最低费用 |
| 554 | [解释预算内的约束冲突](lab554_explain_peak_conflict.py) | 用多源搜索还原最短冲突链，同长按字典序选择 |
| 555 | [提出单项撤回建议](lab555_suggest_peak_relief.py) | 利用冲突链缩小候选范围，最多试算五次 |
| 556 | [比较多项撤回建议](lab556_rank_peak_relief.py) | 保护不可撤回的要求，按影响分、条数和字典序选择组合 |
| 557 | [控制试算次数](lab557_meter_peak_trials.py) | 在单次搜索内缓存结果，区分找到建议、确认无解与额度耗尽 |
| 558 | [回放中断前的试算记录](lab558_replay_peak_trials.py) | 核对版本和查询顺序，只为后续试算消耗新额度 |
| 559 | [记录可回放的试算历史](lab559_record_peak_trials.py) | 先记录再交付，区分缓存命中与未完成的查询 |
| 560 | [连续恢复时接续试算日志](lab560_extend_peak_history.py) | 按位置核对完整记录，保留新位置上的重复查询 |
| 561 | [压缩重复试算记录](lab561_intern_peak_trials.py) | 保留逻辑位置，重复查询引用首次完整记录 |
| 562 | [逐条还原压缩试算日志](lab562_expand_peak_trials.py) | 验证连续位置与直接引用，遇到错误不预读 |
| 563 | [重定位试算日志片段](lab563_relocate_peak_trials.py) | 按需回查旧记录，让截取的片段可独立解码 |
| 564 | [拼接独立压缩的日志片段](lab564_splice_peak_trials.py) | 比对重叠区的实际记录，只追加重写引用后的新行 |
| 565 | [暂存并发布拼接结果](lab565_stage_peak_trials.py) | 核对清单与流结束信号，失败时同时保留主异常和清理异常 |
| 566 | [分析暂存失败的异常组](lab566_triage_peak_failure.py) | 区分主操作与清理失败，给出重试、拒绝或人工检查建议 |
| 567 | [限制跨分片重试比例](lab567_limit_peak_retries.py) | 分别计算窗口内的初始请求和获准重试，避免请求量被放大 |
| 568 | [预测重试可放行时段](lab568_forecast_peak_retries.py) | 在无新流量的假设下找出所有连续可放行区间 |
| 569 | [安排共享额度下的多批重试](lab569_plan_peak_bursts.py) | 按过期时刻尽早分批，计算未能安排的条数 |
| 570 | [按截止时间分配重试名额](lab570_assign_peak_bursts.py) | 从已就绪分片中优先选择即将过期的任务 |
| 571 | [定位重试名额缺口](lab571_peak_overload.py) | 单列无候选分片，找出缺口最大的连续批次区间 |
| 572 | [组合多段名额缺口证据](lab572_pack_peak_deficits.py) | 在缺口总和最大的前提下减少证据条数与覆盖范围 |
| 573 | [核验重试调度最优性](lab573_verify_peak_schedule.py) | 分别检查计划可行性、证据有效性与下界是否达到 |
| 574 | [评估单个新增名额的作用](lab574_marginal_peak_slots.py) | 保留已安排分片，计算各批次扩容后的最少换位数 |
| 575 | [规划多个批次同时扩容](lab575_joint_peak_slots.py) | 识别多个新增名额共享的换位条件，避免高估收益 |
| 576 | [预演扩容后的切换顺序](lab576_rollout_peak_slots.py) | 跟踪空位转移，判断能否逐条安全切换到目标计划 |
| 577 | [选择临时借用的名额](lab577_buffer_peak_slots.py) | 识别可共享空位的批次，最小化切换费用 |
| 578 | [计算临时名额归还时间](lab578_release_peak_slots.py) | 区分暂时空闲与永久空闲，按步骤归还不再需要的名额 |
| 579 | [为回滚保留临时名额](lab579_guard_peak_releases.py) | 根据已确认进度推迟归还，合并同一步同批次的数量 |
| 580 | [选择归还检查点](lab580_plan_release_marks.py) | 限制写入次数，用分段动态规划最小化名额额外占用 |
| 581 | [推演连续写入失败](lab581_stress_release_marks.py) | 用滑动窗口找出临时名额归还受影响最大的连续故障 |
| 582 | [计算连续写入失败的容忍上限](lab582_release_tolerance.py) | 用可变长度窗口找出最短超预算故障，给出最早反例 |
| 583 | [选择检查点加固位置](lab583_harden_release_marks.py) | 用贪心策略以最少的加固次数阻断超预算故障 |
| 584 | [规划最低费用的检查点加固方案](lab584_price_release_barriers.py) | 用单调队列优化动态规划，处理不同报价与无法加固的检查点 |
| 585 | [统计同价加固方案](lab585_count_release_plans.py) | 合并并列最优方案的计数，独立判断唯一性 |
| 586 | [识别必选加固点](lab586_classify_release_marks.py) | 结合双向最低费用和区间覆盖，区分必选、可选和未选点 |
| 587 | [评估报价撤回的代价](lab587_quote_withdrawals.py) | 复用前后缀费用，计算每份报价单独撤回后的最低费用增量 |
| 588 | [查询区间报价撤回成本](lab588_withdraw_quote_ranges.py) | 用可持久化线段树支持任意顺序的独立区间查询 |
| 589 | [定位极小风险区间](lab589_critical_quote_ranges.py) | 利用单调性和双指针，在有限次查询内保留所有极小风险区间 |
| 590 | [核验风险清单是否漏报](lab590_verify_quote_frontier.py) | 用至多 2K+1 次查询独立核验 K 条风险报告 |
| 591 | [为风险清单建立只读索引](lab591_index_quote_risks.py) | 结合二分查找和线段树，统计完整包含的风险区间并引用最强证据 |
| 592 | [费用上限变化后重估风险](lab592_reassess_quote_risk.py) | 对齐实际撤回范围，用精确值、上下界区分确定结论与证据不足 |
| 593 | [为嵌套撤回范围补充证据](lab593_probe_quote_chain.py) | 复用旧结论，按剩余预算二分补查并保留未知状态 |
| 594 | [从补查回执恢复进度](lab594_resume_quote_chain.py) | 幂等回放查询日志，拒绝顺序或读数冲突，恢复剩余预算 |
| 595 | [核对中断时的补查意图](lab595_reconcile_quote_intent.py) | 按受理状态决定等待、重试、补入回执或清理意图 |
| 596 | [并发恢复时提交补查建议](lab596_commit_quote_recovery.py) | 用比较并交换提交建议，区分版本冲突、意图替换和提交超时 |
| 597 | [查证超时提交的结果](lab597_resolve_quote_commit.py) | 核对尝试号与旧版本的唯一性，区分成功、未提交和证据不足 |
| 598 | [交叉核验多来源审计记录](lab598_corroborate_quote_audit.py) | 用跨版本冲突筛选可能出错的来源，提取共同证据 |
| 599 | [从不同审计解释推断提交结果](lab599_infer_quote_outcome.py) | 区分记录交集与结论一致性，统计成功、未提交和未知的解释数 |
| 600 | [为提交结论选择最少引用](lab600_explain_quote_outcome.py) | 先核验完整审计，再按最小披露原则选择能独立证明结论的行号 |
| 601 | [重排后重新定位审计引用](lab601_rebind_quote_citations.py) | 核对来源、内容和重复次数，保留原证据对应关系 |
| 602 | [规划审计引用的分页读取](lab602_plan_citation_pages.py) | 在请求次数和单次页数限制下尽量少读无关页 |
| 603 | [执行前核验分页计划](lab603_dispatch_citation_pages.py) | 在首批读取前检查所有请求，防止越权、超预算和漏读 |
| 604 | [核验分页回执并定位缺页](lab604_collect_citation_pages.py) | 处理乱序和重复投递，识别错票、过期快照与缺页区间 |
| 605 | [追踪缺页影响的审计引用](lab605_trace_citation_gaps.py) | 保留就绪引用的原始顺序，按缺失页汇总待补读的行号 |
| 606 | [按结论权重选择补读页](lab606_prioritize_citation_pages.py) | 用子集求和处理共享页面和多页依赖，在预算内凑齐核验材料 |
| 607 | [单票故障下的补读规划](lab607_hedge_citation_pages.py) | 按票号模拟关联故障，优先最大化可核验结论的保底分 |
| 608 | [逐条评估核验材料可用性](lab608_guarantee_citation_claims.py) | 检查多组备选证据的共同依赖，指出可阻断核验的票号 |
| 609 | [最少几张票同时失效会阻断核验](lab609_minimum_ticket_cut.py) | 用位掩码表示受影响的证据组，找出最小故障组合 |
| 610 | [追溯诊断结论的核验缺口](lab610_propagate_claim_cuts.py) | 沿依赖图传递故障组合及原始来源，拒绝循环论证 |
| 611 | [按容错要求裁剪诊断报告](lab611_scope_claim_report.py) | 保留合格目标的全部依赖，重排引用并记录拒绝来源 |
| 612 | [比较两版诊断报告的依据](lab612_diff_claim_reports.py) | 用原始编号区分行号移动和引用变更，追踪间接影响 |
| 613 | [分批复核修订后的诊断结论](lab613_plan_claim_waves.py) | 在批末确认结果，让新就绪任务与积压任务按编号竞争名额 |
| 614 | [执行复核计划并核对回执](lab614_run_claim_waves.py) | 区分复核未通过与回执异常，保留可继续执行的独立分支 |
| 615 | [解释诊断为何被跳过](lab615_explain_skipped_claims.py) | 沿前置关系追溯失败项，去重后保留两个最小编号 |
| 616 | [补审通过后恢复送审](lab616_resume_claim_reviews.py) | 去重通过回执，按完整前置关系更新待送审名单 |
| 617 | [回看报告当时的复核状态](lab617_query_claim_state.py) | 对齐回执和送审名单，按任意时点区分可送审与已通过 |
| 618 | [反查报告的共同可行时段](lab618_find_claim_window.py) | 限制历史查询次数，识别混用不同时点的报告 |
| 619 | [定位报告中的最小冲突](lab619_locate_claim_clash.py) | 区分从未成立的单行与无法同时成立的行对，按行号稳定选择 |
| 620 | [按来源计费安排报告复核](lab620_plan_claim_recheck.py) | 在候选时点间比较复核成本和待复核行数 |
| 621 | [复核前检查整页读取权限](lab621_screen_claim_pages.py) | 核对计划和预算，按来源及页号分组，拒绝越权读取 |
| 622 | [按锁定版本读取复核页](lab622_read_claim_pages.py) | 核对响应头和整页行号清单，拒绝混用不同版本 |
| 623 | [合并跨页复核状态](lab623_merge_claim_states.py) | 按行号替换后检查整份报告，拒绝重复结论冲突和失效的跳过原因 |
| 624 | [回放报告的提交历史](lab624_replay_claim_history.py) | 忽略批内中间状态，保留撤销和重新通过造成的区间间断 |
| 625 | [核对诊断证据的连续有效期](lab625_check_claim_freshness.py) | 结合历史匹配区间和多来源采样，区分过期、刚恢复和持续有效 |
| 626 | [收官题 · 给出带引用的只读诊断](lab626_decide_diagnosis.py) | 汇总独立来源，检查反证与披露范围，保留诊断的不确定性 |

## 故障演练

在根目录执行 `python -m agent_lab practice timeout`。将最后一个单词替换为下表场景。先看调用顺序，再看成功观察，两者的差值代表失败尝试。每个场景只导入相关题目。保留 TODO 的可选策略会跳过，已动笔但验收失败会显示文件名并停止。比如 LAB-01 写到一半也能运行 cycle，它只加载 LAB-13。

| 场景 | 关键题目 | 补全后的预期 |
| --- | --- | --- |
| normal | 04、05 | 模型最后只看到两条，报告仍能引用三条 |
| timeout | 06 | logs 首次超时，四次尝试得到三条观察 |
| denied | 06 | 日志权限失败后停止，共两次尝试 |
| repeat | 01、03 | 连续查状态，第三次被拦截 |
| write | 01、02 | 拒绝 restart，调用次数为零 |
| early | 01、04 | 立即结束，报告证据不足 |
| invalid | 01 | 数字 1 冒充布尔值，决策无效 |
| resume | 07 | 从一次日志超时后恢复，累计五步完成，四次工具尝试 |
| tight | 07 | 总上限降至四步，有三条证据但没机会提交报告 |
| memory | 08 | 只显示 lin 在 db 会话的 m1、m4、m5，当前观察仍从 status 开始 |
| search | 08、09 | 查询 disk logs，依次得到 m4、m1 |
| cite | 08–10 | 两段历史摘录分别指向 m4、m1 |
| mismatch | 08–10 | 第二段误引 m4，整组摘录被拒绝，现场观察仍保留 |
| replay | 11、06 | 并排比较正常、超时和拒绝三次运行的预期与实测轨迹 |
| plan | 12 | status → disk → logs，最后提交报告 |
| plan-timeout | 12、06 | disk 首次超时，成功重试后才继续 logs |
| cycle | 13 | logs 与 disk 相互依赖，零次调用 |
| missing | 13 | logs 依赖未声明的 network，零次调用 |
| leaf | 12、14 | disk 调用失败，仍读取独立的 logs |
| root | 12、14 | status 调用失败，跳过 disk 和 logs |
| fifo | 12 | 两步预算，按声明顺序获得 status、disk |
| priority | 12、15 | 同样两步，按分值获得 status、logs |
| handoff | 16 | 三条观察均可分享 |
| private | 16 | 第二条日志受限，交接编号为 1 和 3 |
| support | 16、17 | 三条证据均支持磁盘已满假设 |
| gap | 16、17 | 假设要求日志证据，实际交接缺失 logs |
| conflict | 16、17 | 假设为服务正在运行，观察 1 直接反驳它 |
| review | 16–18 | 复核完整证据，publish 后在终端展示假设 |
| hold | 16–18 | 草稿如实标注缺失的日志，暂缓发布 |
| forged | 16、18 | 注入声称已读到受限日志的草稿，拒绝发布 |
| refill | 16–19 | 初始仅查状态，补查两次后复核通过 |
| short | 16–19 | 只允许补查一次，缺少磁盘证据，仍暂缓 |
| sealed | 16–19 | 日志已采集但不可分享，保留两次额度并停止 |
| redelivery | 16–18、20 | 首次接收、忽略重投、阻止版本冲突，只保留一条 |
| chunks | 21 | 汉字和 CRLF 都跨块，恢复两行消息 |
| partial | 21 | 最后一行只有 JSON，没有结束换行，拒绝整次读取 |
| complete | 21、22 | 收到唯一的 stop，展示待解码的动作 |
| cutoff | 21、22 | length 表示截断，即使动作文本完整也拒绝 |
| disconnect | 21、22 | 每行都完整，但缺少最终确认 |
| double-stop | 21、22 | 重复的结束帧导致拒绝 |
| stream | 01、21–23 | 两次只读调用后收到 finish，未收集磁盘证据 |
| lost | 01、21–23 | 第二轮断流，只保留第一轮状态观察 |
| flood | 01、21–23 | 连续空块耗尽读取次数，不调用工具 |
| oversize | 01、21–23 | 空行占满字节额度，拒绝后续动作 |
| on-time | 01、21–24 | 8 毫秒完成两轮，执行一次 status |
| idle | 01、21–24 | 第一个结束帧恰好等了 5 毫秒，未调用工具 |
| deadline | 01、21–24 | 第二轮结束帧触及总截止时刻，保留 status |
| cancel | 01、21–24 | 取消与总截止同时发生，取消优先 |
| catalog | 25 | 预算 6，status 和 logs 合计 11 分 |
| narrow | 25 | 预算 5，只选 disk |
| db-only | 25 | 只开放数据库领域，restart 即使高分也不入选 |
| expand | 25、26 | 查日志后切到 host，再查 disk |
| no-credit | 25、26 | 无额外发现额度，只查 status 和 logs |
| scoped | 25、26 | 有额度但不允许访问 host，不查 disk |
| granted | 25–27 | 逐次检查后调用三个工具 |
| revoked | 25–27 | 第 2 步日志授权撤销，只执行 status |
| expired | 25–27 | 磁盘工具可见，授权在第 3 步到期，未调用 disk |
| audit | 25–28 | 日志被拒绝，记录完整，审计无异常 |
| audit-failure | 25–28 | 已发出日志调用但工具报错，审计仍完整 |
| audit-gap | 25–28 | 三次调用成功，导出时丢失第 2 步 dispatch，审计异常 |
| journal | 29 | 重连后重投同一条观察，数据库只保留一行 |
| collision | 29 | 同一序号收到不同的状态，保留旧值 stopped |
| stale | 30 | A、B 都读到 0，只有 A 推进成功，最终版本 1 |
| refresh | 30 | B 在 A 提交后重新读取版本，两次推进成功，最终版本 2 |
| commit-step | 29–31 | 写入序号 1，版本与日志条数都为 1 |
| rollback | 29–31 | 跳到序号 2，预期版本 1 不匹配，回滚日志 |
| write-fault | 29–31 | 在日志写入与版本更新之间抛异常，重连后两者均为 0 |
| restart-db | 07、32 | 子进程写入两条观察后退出，恢复后只新增 disk 调用 |
| damaged-db | 07、32 | 版本为 2 但缺少第一条记录，拒绝恢复 |
| writeback | 07、29–33 | 从版本 2 恢复，保存新增的 disk 观察，重连后无待写项 |
| outbox | 34 | 报告和待投递任务各一条 |
| abort-report | 34 | 提交前模拟故障，重连后两表均为空 |
| leased | 34、35 | A 在 10 领取，B 在 14 领取失败 |
| takeover | 34、35 | B 在 15 接管，获得第 2 代租约 |
| late-ack | 34–36 | B 接管后 A 的迟到确认无效，B 确认成功 |
| same-worker | 34–36 | 两次进程都叫 A，只有第 2 代可确认 |
| lost-ack | 20、34–37 | 接收方已写入，重投返回 duplicate，B 可以确认 |
| old-reply | 20、34–37 | A 的旧成功回执被送给 B，发送标记仍为 0 |
| body-conflict | 20、34–37 | 同一业务键内容被改写，冲突不能当成投递成功 |
| retry-window | 20、34–38 | B 收到过期回执，C 在 20 接管并确认 |
| retry-cutoff | 20、34–38 | 截止时刻为 20，不能再领取，发送标记仍为 0 |
| reorder | 39 | disk 先返回，仍按声明顺序交接 logs、disk |
| orphan | 39 | 多出未请求的 status 响应，拒绝整批 |
| swapped | 39 | 两个调用的工具名对调，拒绝整批 |
| messages | 39、40 | 依次显示系统、用户、助手提议与两条工具消息 |
| noisy-log | 39、40 | 日志含换行与伪造的角色字段，输出仍只有五条消息 |
| trim | 39–41 | 预算 17，丢弃旧状态回合，完整保留并行调用 |
| too-large | 39–41 | 预算 16，最新回合也放不下，停止推理 |
| model-loop | 01、39–42 | 打印四轮消息，依次读取 status、logs、disk |
| model-length | 01、39–42 | 第二轮动作完整但生成被截断，停在 status |
| model-unknown | 01、39–42 | 第二轮缺少停止原因，拒绝交付 |
| model-switch | 01、39–42 | 第二轮模型标识改变，拒绝交付 |
| usage | 01、39–43 | 四轮共 54 个输入、16 个输出 token |
| usage-cut | 01、39–43 | 第二轮截断，只执行一次工具，仍统计两轮 18 入、8 出 |
| usage-missing | 01、39–43 | 第二轮缺输入统计，已知 42 入、16 出，列出轮次 2 |
| serial | 44 | 四条调用，并发峰值 1 |
| parallel | 44 | 同一批调用，峰值 2，按完成顺序交接 |
| ordered | 39、44 | 并发执行后按原始调用顺序交接 |
| single-timeout | 45 | 调用 a 等待超时，无可用观察，活跃数归零 |
| slow-batch | 44、45 | a 超时后仍保留 b、c、d 三条观察 |
| replicas | 46 | mirror 返回状态，另两个阻塞副本被取消 |
| cancel-batch | 46 | 三个副本都在等待时取消父任务，三次调用全部释放 |
| shared | 47 | 两名等待者收到各自的响应，只读取一次磁盘 |
| leave | 47 | a 离开，b 仍收到响应，共享池最终为空 |
| partial-prompt | 39、40、44、45、48 | 同一批中 a 查日志超时，d 查日志成功但内容为空 |
| summary-only | 49 | 只引用状态和磁盘，允许生成本地摘要 |
| review-logs | 49 | 引用了受限日志，暂停等待复核 |
| outside | 49 | 请求外部投递，直接拒绝 |
| snapshot | 49、50 | 对象键重排，内容一致，任务仍暂停 |
| edited | 49、50 | 恢复时正文被替换，拒绝沿用审批 |
| retarget | 49、50 | 恢复时目标改变，拒绝沿用审批 |
| approve | 49–51 | 人工批准并恢复，进入 running 版本 3 |
| decline | 49–51 | 人工拒绝，进入 cancelled 版本 3 |
| wrong-reviewer | 49–51 | 身份不符，未进入恢复判断 |
| approval-expired | 49–51 | 在时刻 20 恢复，已到期，返回 renew |
| review-stale | 49–51 | 任务版本已改变，返回 stale |
| review-revoked | 49–51 | 暂停期间撤权，返回 denied |
| once | 34、49–52 | 连续两次消费同一批准，第二次被拒绝 |
| review-rollback | 34、49–52 | 入队后提交前中断，第二次成功，最终只保留一条任务 |
| two-person | 49–51、53 | 两名独立审核人同意，恢复运行 |
| self-vote | 49–51、53 | 一名审核人重复同意，加上申请人自己同意，继续等待 |
| veto | 49–51、53 | 两名审核人同意后，第三名拒绝，任务取消 |
| semantic | 08、54 | storage full 按相似度召回 m1、m4 |
| synonym | 08、09、54 | 同一查询下关键词无命中，向量召回两条 |
| fusion | 08、09、54、55 | storage logs 的向量首选 m1，融合后 m4 排第一 |
| fusion-one | 08、09、54、55 | 两路完整排名融合后，仅保留 m4 |
| eval-one | 08、09、54–56 | 比较四个查询的首条命中，向量路径在 logs 上误排 |
| eval-two | 08、09、54–56 | 查看第二个位置带来的召回增量与空位成本 |
| extract | 08–10、54、55、57 | 合并 m4 的重叠片段，依次引用 logs disk 与 quota |
| foreign-span | 08–10、54、55、57 | m5 虽然可见却未入选本轮结果，整批拒绝 |
| plan-storage | 08、09、12、15、54、55、58 | 存储查询优先 m1，先查状态再查磁盘 |
| plan-logs | 08、09、12、15、54、55、58 | 日志查询优先 m4，先查状态再查日志 |
| as-known | 59 | 第 10 分钟当时只知道 s1 |
| late-event | 59 | 第 14 分钟回看第 10 分钟，增加 s2 |
| before-retract | 59、60 | 第 14 分钟仍可引用 s2 |
| after-retract | 59、60 | 第 15 分钟撤回 s2，保留 s1 |
| split-status | 59、60、61 | s2 与 s4 冲突，不能断言服务状态 |
| settled-status | 59、60、61 | 撤回 s2 后，由 s4 支持 running |
| probe-fresh | 59–62 | 第 15 分钟状态一致，先查 logs |
| probe-expired | 59–62 | 第 16 分钟刚好过期，先查 status |
| probe-conflict | 59–62 | 第 14 分钟仍有冲突，先查 status |
| review-fresh | 59–63 | 只有日志，状态未经核验 |
| review-expired | 59–63 | 历史 running 与现场 stopped 不同 |
| review-conflict | 59–63 | 现场结果支持冲突中的一个值 |
| order-free | 64 | 状态之后先查磁盘也合规 |
| order-early | 64 | 提前查日志，之后重查也无法抹去违规 |
| grade-guess | 64、65 | 猜对磁盘占用，但缺少观察 |
| grade-early | 64、65 | 报告有证据，顺序违规 |
| grade-clean | 64、65 | 报告和过程均通过 |
| repeat-one | 64–66 | 三次中选一次，两项概率均为 2/3 |
| repeat-two | 64–66 | 三次中选两次，至少一次通过为 1，全部通过为 1/3 |
| gate-risk | 64–67 | 平均分上升，但关键任务退步 |
| gate-gain | 64–67 | 关键任务持平，普通任务改善 |
| trip-logs | 68 | 日志工具三次有效请求中两次超时 |
| trip-disk | 68 | 同一时间窗口内磁盘工具样本不足 |
| half-race | 68、69 | 第 13 秒只有 A 获得探测名额 |
| half-expiry | 68、69 | 第 15 秒 A 的租约到期，C 接替 |
| heal-ok | 68–70 | A 迟到失败，C 成功恢复 |
| heal-fail | 68–70 | A 迟到成功，C 失败后冷却到第 19 秒 |
| fallback-healed | 65、68–71 | 日志恢复，现场取得完整证据 |
| fallback-disk | 65、68–71 | 只补磁盘，报告仍缺日志证据 |
| fallback-none | 65、68–71 | 磁盘未授权，仅有状态观察 |
| intent-many | 72 | 仅知道要查 api，保留三种工具 |
| intent-empty | 72 | worker 没有磁盘探针，候选为空 |
| ask-first | 72、73 | 五个候选，先问工具 |
| ask-tie | 72、73 | 排除磁盘后两字段平局，先问服务 |
| edit-target | 72–74 | 改查 worker，保留日志选择 |
| edit-clear | 72–74 | 清除工具偏好后重新询问 |
| edit-stop | 72–74 | 用户取消，忽略随后到达的回答 |
| clarify-run | 72–75 | 先问工具再问服务，只调用一次 worker 日志 |
| clarify-limit | 72–75 | 只有一次追问机会，仍不明确时停止 |
| clarify-cancel | 72–75 | 第二次回答取消，零调用 |
| clarify-conflict | 72–75 | 用户指定不存在的组合，报告冲突 |
| model-short | 76 | swift 和 steady 可用，plain 不支持工具 |
| model-long | 76 | 长输入只剩 steady，不能省掉输出空间 |
| model-fast | 76、77 | 两者都可用，优先 swift |
| model-cheap | 76、77 | 预算只允许 steady |
| model-tight | 76、77 | 金额和时间无法同时满足 |
| bill-pending | 76–78 | swift 超时，300 点中只剩 80 点可用 |
| bill-late | 76–78 | 重复送达的 175 点账单只结算一次，可用 125 点 |
| switch-ok | 76–79 | 还剩 80 毫秒，切换 steady 后可用 25 点 |
| switch-held | 76–79 | 首次请求未结算，余额不足以切换 |
| switch-late | 76–79 | 剩余 79 毫秒，少一毫秒也停止 |
| switch-visible | 76–79 | 已展示部分输出，停止自动切换 |
| reply-duplicate | 01、42、76–80 | 原请求迟到，备用响应重复，只查一次日志 |
| reply-stale | 01、42、76–80 | 只有旧响应，不能执行磁盘检查 |
| reply-conflict | 01、42、76–80 | 同一请求返回两个不同动作，整批停止 |
| reply-cut | 01、42、76–80 | 内容看似完整，但截断响应不能执行 |
| again-done | 01、42、76–81 | 第二批复用已保存的日志观察 |
| again-unknown | 01、42、76–81 | 调用后丢失结果，第二批要求对账 |
| again-changed | 01、42、76–81 | 同一请求改查状态，拒绝冲突动作 |
| reserve-race | 82 | 两个执行器争取同一个请求，只有一方调用日志工具 |
| reserve-mismatch | 82 | B 请求未登记的磁盘工具，只能由 A 获胜 |
| reserve-restart | 82 | A 已占位，同名执行器重启也不能重发 |
| recover-done | 82、83 | 两页一致，恢复 no space |
| recover-partial | 82、83 | 第一页已有成功回执，未读完仍为 unknown |
| recover-clash | 82、83 | 第二页出现失败终态，标记 conflict |
| recover-missing | 82、83 | 只有其他任务成功，本任务仍为 unknown |
| pages-end | 82–84 | 末页为空，完整快照仍能恢复日志 |
| pages-pause | 82–84 | 只拿到首页，按不完整证据对账 |
| pages-drift | 82–84 | 第二页切换快照，停止对账 |
| pages-loop | 82–84 | 下一游标指回首页，拒绝循环 |
| fetch-full | 82–85 | 三次额度只用两次，末页后停止 |
| fetch-limit | 82–85 | 只允许读取首页，结果仍未知 |
| fetch-cycle | 82–85 | 第二页发现循环，不再请求首页 |
| fetch-zero | 82–85 | 零预算时不调用取页和校验回调 |
| cause-pair | 86 | 前两条观察仍兼容 storage 和 quota |
| cause-full | 86 | 查完磁盘只剩 storage |
| cause-open | 86 | 移除 storage 后没有匹配解释 |
| diagnosis-demo | 无 | 同样五点预算，直接观看两种方案的离线演示 |
| probe-six | 86、87 | 六点依次查状态、日志和磁盘 |
| probe-five | 86、87 | 五点查完日志后无法再查磁盘 |
| probe-discount | 86、87 | 磁盘降价后先查磁盘，再查日志 |
| panel-five | 86、88 | 用五点检查日志和磁盘，四种预测互异 |
| panel-four | 86、88 | 四点无法覆盖所有情况，不发起调用 |
| diagnose-ok | 01、42、65、86、89 | 检查日志和磁盘后允许给出 storage 结论 |
| diagnose-guess | 01、42、65、86、89 | 猜中磁盘读数也缺少本轮证据 |
| diagnose-early | 01、42、65、86、89 | 只报告已观察的日志，但原因仍有歧义 |
| diagnose-wrong | 01、42、65、86、89 | 字段均正确，结论 quota 与证据矛盾 |
| diagnose-cut | 01、42、65、86、89 | 响应截断，停止执行，不进入报告核验 |
| belief-full | 90 | 均匀先验下收到阳性，storage 升到 4/5 |
| belief-clear | 90 | 均匀先验下收到阴性，storage 降到 1/5 |
| belief-rare | 90 | 先验只有 1/10，阳性后也只有 4/13 |
| risk-normal | 90、91 | 误报代价 10，建议 storage |
| risk-cautious | 90、91 | 误报代价增至 20，建议复核 |
| risk-tie | 90、91 | 误报代价 15，平局优先复核 |
| worth-confirm | 90–92 | 花 1 点补查，阳性后仍建议 storage |
| worth-reverse | 90–92 | 同价补查，阴性后建议复核 |
| worth-skip | 90–92 | 探针收费 2 点，跳过补查 |
| signal-mirror | 90、91、93 | 同一采样转发两次，后验仍为 4/5 |
| signal-second | 90、91、93 | 两次独立阳性，后验升至 16/17 |
| signal-conflict | 90、91、93 | 同一采样出现相反读数，停止更新 |
| signal-opposite | 90、91、93 | 两次独立采样一正一负，后验回到 1/2 |
| cohort-early | 94 | 第 5 天只有 a、c 可以评测 |
| cohort-late | 94 | 第 10 天加入 b、d，仍排除 e、f |
| score-day2 | 94、95 | 无标签，双方都无法评分 |
| score-day5 | 94、95 | 两单的 Brier 分数为 1/25 |
| score-day10 | 94、95 | 四单的分数变为 19/100，固定基线为 1/4 |
| bins-one | 94、96 | 第 5 天合成一组，平均偏差为零 |
| bins-two | 94、96 | 同样两单分两组，加权绝对偏差为 1/5 |
| bins-late | 94、96 | 第 10 天高概率组实际发生率为 1/2 |
| review-standard | 91、94、97 | 四单全部自动判断，错一单 |
| review-careful | 91、94、97 | 两单复核，另两单自动判断正确 |
| review-all | 91、94、97 | 全部复核，自动判断错误率无定义 |
| rule-partial | 98 | 尚缺磁盘读数，可以补查 |
| rule-corrected | 98 | 新读数推翻旧结论，不能引用旧位置 |
| rule-supported | 98 | 三条证据齐全，引用顺序为 2、3、1 |
| target-full | 98、99 | 剩余五点，争取完整诊断 |
| target-limited | 98、99 | 剩余两点，只够补查日志 |
| target-private | 98、99 | 日志不可读，选择状态和磁盘结论 |
| target-none | 98、99 | 剩余一点，无可完成的结论 |
| ticket-full | 98–100 | 六点完成三项检查，报告引用 1、2、3 |
| ticket-timeout | 98–100 | 日志超时后查磁盘，只报告现象，引用 1、2 |
| ticket-private | 98–100 | 日志未授权，查完状态和磁盘还剩两点 |
| ticket-tight | 98–100 | 三点只能查状态和日志 |
| ticket-empty | 98–100 | 两点无法完成任何结论，零调用转复核 |
| ticket-demo | 无 | 对照两条固定调用路径，看到相同报告背后的不同成本 |
| args-default | 101 | 合法请求默认读取两条日志 |
| args-bool | 101 | 布尔值不能充当条数 |
| args-extra | 101 | 拒绝模型自行附带的用户身份 |
| scope-clipped | 101、102 | 最近五分钟只准读 [7,10) |
| scope-exact | 101、102 | 最近三分钟全部可读 |
| scope-service | 101、102 | 请求 worker，授权只覆盖 api |
| scope-empty | 101、102 | 两个区间相邻，没有交集 |
| scope-cap | 101、102 | 授权同时缩短结束时间并将行数限制为三 |
| scan-first | 101–103 | 第 9 分钟的日志先取 7、5 |
| scan-all | 101–103 | 同一分钟续读 3，再取第 7 分钟的 2 |
| scan-late | 101–103 | 翻页前插入第 8 条，仍返回 7、5、3、2 |
| find-hit | 101–104 | 首页面已命中 STOP，确认存在 |
| find-open | 101–104 | 只读两页且均为满页，ERROR 仍未知 |
| find-clipped | 101–104 | 已读完但时间被缩短，ERROR 仍未知 |
| find-absent | 101–104 | 完整区间且读到空页，快照内无 ERROR |
| group-overlap | 105 | 三个相交时间窗可以共享读取 |
| group-separate | 105 | 时间窗相同，授权或快照不同，分三组 |
| group-gap | 105 | 两个请求之间有未覆盖的时间，分两组 |
| share-range | 105、106 | 一次读取，new 得到 6、7，old 得到 2，last 得到 7 |
| share-snapshot | 105、106 | 相同窗口不同快照，分别读到 7 和 5 |
| rows-short | 105–107 | 读两条就能满足两个请求 |
| rows-deep | 105–107 | 增加早期窗口，读到第五条才够 |
| rows-boundary | 105–107 | 同一分钟不能提前退出，越过下界后可以停止 |
| compare-equal | 105–108 | 一次共享读取与三次逐单读取一致 |
| compare-drop | 105–108 | 模拟 old 漏掉唯一结果，暂停交付 |
| compare-order | 105–108 | 模拟 new 两条结果颠倒，暂停交付 |
| view-model | 109 | 模型只能看到服务名和事件码 |
| view-operator | 109 | 运维视图额外需要时间 |
| view-none | 109 | 全部字段都不允许展示，得到空对象 |
| alias-first | 109、110 | 同一工单三条日志分别显示 U1、U2、U1 |
| alias-next | 109、110 | 新工单重新编号，缺失账号不显示别名 |
| claim-local | 109–111 | 第 1、3 行都属于 U1，支持两条事件 |
| claim-mixed | 109–111 | 事件码正确，但第 2 行属于 U2 |
| claim-repeat | 109–111 | 不能重复引用同一行来证明两次事件 |
| output-clean | 109–112 | 核验通过，显示本地报告 |
| output-split | 109–112 | 账号拆散在三个片段中，拦截并只返回字段名 |
| output-two | 109–112 | 同时拦截调试字段和备注 |
| time-agent | 113 | 整体 30 毫秒，未被子调用覆盖的时间为 3 毫秒 |
| time-tools | 113 | 工具阶段 16 毫秒，扣除并行部分后剩 2 毫秒 |
| time-leaf | 113 | 磁盘检查没有子调用，自身耗时为 10 毫秒 |
| load-agent | 113、114 | 根节点有 27 毫秒恰好一个直接子调用 |
| load-tools | 113、114 | 并发度 0、1、2 分别持续 2、7、7 毫秒 |
| load-leaf | 113、114 | 磁盘检查全程没有子调用 |
| path-disk | 115 | 磁盘排队 6 毫秒，报告在第 27 毫秒完成 |
| path-tie | 115 | 磁盘排队 3 毫秒，两条路径均为 24 毫秒 |
| path-logs | 115 | 磁盘排队 1 毫秒，日志成为瓶颈 |
| tune-two | 115、116 | 两点缩短磁盘等待，报告用时 24 毫秒 |
| tune-four | 115、116 | 四点同时优化日志和磁盘等待，用时 22 毫秒 |
| tune-five | 115、116 | 两种组合都能达到 22 毫秒，优先花四点 |
| queue-start | 117 | 时刻 0 只有 A 可参与调度 |
| queue-wait | 117 | 时刻 3 的队首是 a1、b1 |
| queue-expire | 117 | 时刻 4 的 b1 过期，b2 接替 |
| fair-even | 117–118 | 等权时选 b1 |
| fair-weight | 117–118 | A 权重为 3 时选 a1 |
| fair-tie | 117–118 | A 权重为 2 时平局，按队首顺序选 a1 |
| worker-even | 117–119 | a1 结束时 b1 过期，最后 a3 在时刻 11 结束 |
| worker-timeout | 117–119 | b2 超时仍占用 2 毫秒，b3 在时刻 6 开始 |
| worker-idle | 117–119 | 跳到时刻 5，执行 b3 到时刻 7 |
| queue-report | 120 | 独立快照中 B 没有发起调用，仍等待 3 毫秒 |
| worker-report | 117–120 | 重跑超时场景，A 累计等待 16 毫秒，B 等待 6 毫秒 |
| stop-before | 121 | 时刻 1 尚无撤销 |
| stop-arrival | 121 | 时刻 2 撤销 A 的三个作业 |
| stop-deadline | 121 | 时刻 4 撤销全部六项，包括同时到期的 b1 |
| write-during | 122 | a1 在执行期间收到撤销，丢弃结果 |
| write-gap | 122 | 工具完成后、写入前撤销，丢弃结果 |
| write-tie | 122 | 写入与撤销同时发生，丢弃结果 |
| write-after | 122 | 写入后才撤销，先前的 status 仍可见 |
| write-open | 121–123 | 四次调用，写入顺序 b2、a2、a1、b3 |
| write-stop | 121–123 | 跳过 a2，丢弃 a1 和 b3，只写入 b2 |
| cost-snapshot | 124 | 独立日志中仅调用 a1、b2，仅写入 a1，三类耗时为 4、2、4 |
| cost-withdrawn | 121–124 | 回放 write-stop，节省 2 毫秒，丢弃 6 毫秒，写入对应 2 毫秒 |
| read-demo | 无 | 比较两轮诊断的启动标识和修订号 |
| read-steady | 125 | 三次读数来自同一版本，accept |
| read-change | 125 | 运行期间修订号递增，retry |
| read-reboot | 125 | 重启后修订号仍为 7，retry |
| read-retry | 125、126 | 6 点预算够读两批，只提交 boot2 的结果 |
| read-tight | 125、126 | 5 点预算剩余 2 点，无法重读整批 |
| read-unstable | 125、126 | 两轮都发生变化，耗尽预算仍无法判断 |
| reuse-boot | 127 | 仅 disk 来自目标启动版本 |
| reuse-duplicate | 127 | 相同副本合并，三项均可复用 |
| reuse-conflict | 127 | 同版本出现两种磁盘读数，仅复用 status 和 logs |
| fill-tight | 125、127、128 | 剩余两点补读 status、logs，复用 disk |
| fill-short | 125、127、128 | 剩余一点不够补齐，零次补读 |
| fill-moved | 125、127、128 | 补读完成后修订号又变，放弃提交 |
| pair-demo | 无 | 两份草稿引用同一组磁盘读数，判断单位是否正确 |
| pair-valid | 129 | 第 3 和第 6 行分别为 20% 和 35% |
| pair-swapped | 129 | 两个版本引用顺序颠倒 |
| pair-logs | 129 | 前一次引用误指日志 |
| delta-up | 130 | 20% 到 35%，上升 15 个百分点，相对上升 75.0% |
| delta-down | 130 | 16% 到 15%，相对下降 6.3% |
| delta-zero | 130 | 0% 到 7%，相对变化未定义 |
| draft-points | 129–131 | 上升 15 个百分点，审核通过 |
| draft-relative | 129–131 | 相对上升 15%，返回 amount |
| draft-cause | 129–131 | 断言是重启导致的变化，返回 cause |
| draft-reversed | 129–131 | 颠倒引用，返回 refs |
| rewrite-first | 129–132 | 首稿通过，提交百分点变化 |
| rewrite-fixed | 129–132 | 先去除因果断言，再纠正相对变化，第三稿通过 |
| rewrite-cycle | 129–132 | 第三稿与第一稿相同，停止并转人工 |
| rewrite-limit | 129–132 | 两次提议都未通过，转人工 |
| permute-reverse | 133 | 倒序后第 4、1 行仍为 20% 和 35% |
| permute-mix | 133 | 混排后第 1、3 行仍为 20% 和 35% |
| mutate-points | 134 | 百分点草稿的数值反例为 16 |
| mutate-relative | 134 | 相对变化草稿的数值反例为 751，即 75.1% |
| trial-clean | 135 | 新版修好 reason 和 offset |
| trial-trade | 135 | 两版均答对三例，修好 reason 却漏掉 swap |
| trial-code | 135 | offset 仍报错理由不对，标为 miss |
| probe-live | 129–131、133–136 | 实际运行两种排列各五例，预期结果一致 |
| probe-fault | 129–131、133–136 | 仅混排时放过颠倒引用的草稿，报告 unstable=swap |
| trace-demo | 无 | 观察同一份草稿在三种缓存状态下的审核结果 |
| trace-warm | 137 | 缓存已有结果，e 错误通过 |
| trace-cold | 137 | 单独执行 e，正确拒绝 |
| trace-delayed | 137 | 延迟写入同样使 e 错误通过 |
| shrink-warm | 137、138 | 从左到右删除，保留 b、c、e |
| shrink-direct | 137、138 | 没有延迟写入，保留 a、e |
| shrink-cold | 137、138 | 原轨迹通过，不启动缩减 |
| shortest-warm | 137、139 | 保留 a、e 即可复现 |
| shortest-delayed | 137、139 | 没有 a 时至少需要 b、c、e |
| shortest-compare | 137–139 | 相同起点下逐项删除保留三步，全局搜索保留两步 |
| cache-direct | 140 | 直接写入后，颠倒引用的草稿不能命中 |
| cache-delayed | 140 | 延迟写入后，颠倒引用的草稿不能命中 |
| cache-repeat | 140 | 完全相同的草稿命中一次 |
| cache-version | 140 | 改变证据快照或规则版本均不命中 |
| cache-verify | 137、139、140 | 先缩减旧故障，再验证最短、完整和延迟写入三条轨迹 |
| weave-demo | 无 | 比较先回写后失效与先失效后回写 |
| weave-two | 141 | 两次 R 和一次 U 共三种顺序 |
| weave-query | 141 | 加入一次 Q，共十二种顺序 |
| stale-hidden | 142 | RUQR 第四步缓存污染，查询发生在污染前 |
| stale-seen | 142 | RURQ 第三步写入旧版，第四步读到旧版 |
| stale-clean | 142 | RRQU 在失效前命中版本 0，结果正确 |
| stale-scan | 141、142 | 十二种顺序中四种出现缓存污染，仅一种发生误读 |
| guard-late | 143 | R 在失效后尝试回写旧结果，被拒绝 |
| guard-first | 143 | 首次写入版本 0，查询命中 |
| guard-peer | 143 | S 写入版本 1，R 的旧结果不能覆盖它 |
| guard-repeat | 143 | 两个线程读取同一版本，只写一次 |
| race-one | 141–144 | 十二种顺序，修复 1 次误读，保留全部正确命中 |
| race-two | 141–144 | 180 种顺序，修复 22 次误读，保留原有 46 次正确命中 |
| race-block | 141、142、144 | 禁用所有回写，误读消失但损失 2 次正确命中 |
| slots-demo | 无 | 看两个调用的八个交错片段 |
| slots-full | 145 | disk 先关闭，最终按槽号输出 logs、disk |
| slots-cut | 145 | 缺少最后一个 close，拒绝整轮 |
| slots-late | 145 | 已关闭槽还有尾帧，拒绝整轮 |
| slots-ready | 145、146 | 两条提议恰好用完 3 点预算 |
| slots-budget | 145、146 | 只有 2 点预算，拒绝整批 |
| slots-foreign | 145、146 | 第二条提议访问 db-b，拒绝整批 |
| packets-ok | 147 | 重复片段只拼一次，依次返回 no space、100% |
| packets-timeout | 147 | 日志超时，丢弃半截内容，保留磁盘结果 |
| packets-gap | 147 | 日志缺少序号 1，拒绝整轮 |
| packets-conflict | 147 | 相同序号出现不同内容，拒绝整轮 |
| multi-ok | 145–148 | 两项成功，模型引用日志和磁盘结果 |
| multi-partial | 145–148 | 日志超时，模型仍能报告磁盘使用率 |
| multi-cut | 145–148 | 模型流被截断，工具零调用 |
| multi-denied | 145–148 | 目标主机越权，工具零调用 |
| multi-gap | 145–148 | 工具执行两次，缺包后不再请求模型 |
| multi-conflict | 145–148 | 重投内容冲突，停止交付 |
| gaps-one | 149 | 缺少日志包 1，返回 [1,2) |
| gaps-full | 149 | 完整重投不产生缺口 |
| gaps-open | 149 | 尚无末包，继续等待 |
| gaps-sparse | 149 | 十亿个预期位置中只有第 3 号数据包到达 |
| gaps-replay | 147、149 | 从内存档案补回一个包，不重新调用工具 |
| repair-both | 147、149、150 | 两个日志包都丢失，读一次档案，去重后恢复 |
| repair-tight | 147、149、150 | 只够补一个包，不读档案 |
| repair-empty | 147、149、150 | 档案为空，停止交付 |
| repair-foreign | 147、149、150 | 档案混入磁盘包，停止交付 |
| repair-all | 147、149–151 | 日志缺两包、磁盘缺一包，读两次档案后交付 |
| repair-over | 147、149–151 | 全批预算只有两包，零次档案读取 |
| repair-wait | 147、149–151 | 磁盘末包未到，暂缓全批补包 |
| late-middle | 152 | 缺口 [1,6) 收到 2、4、2，剩下三个单包缺口 |
| late-complete | 152 | 缺失的五个位置全部补齐 |
| late-edges | 152 | 收到 0、1、5、6，剩下 [2,5) |
| repair-late | 147、149–152 | 日志包 0 迟到两次，实际只节省一个配额，两点预算正好够用 |
| settle-overlap | 153 | 档案计费两包，其中一包与迟到原包重叠 |
| settle-late | 153 | 仅原包到齐，档案未返回数据，费用为零 |
| settle-missing | 153 | 已计费一包，仍缺序号 1，停止交付 |
| settle-conflict | 153 | 两来源的序号 0 内容不一致，拒绝结算 |
| retry-tail | 153、154 | 第二轮只取序号 1，两轮共计费两包 |
| retry-arrival | 153、154 | 第二轮由原包补齐，两轮共计费一包 |
| retry-limit | 153、154 | 只有一轮，保留费用和剩余缺口 |
| retry-stall | 153、154 | 初次请求无进展，提前停止 |
| origin-split | 155 | 第 0 包来自原始通道，第 1 包来自档案 |
| origin-overlap | 155 | 第 0 包两个渠道均有，第 1 包仅在档案中 |
| origin-repeat | 155 | 同源重投仍为一个连续的 live 区间 |
| origin-replay | 153、155 | 完成归并结算后，记录两个来源区间 |
| excerpt-demo | 无 | 查看三段日志的原始文本和字节数 |
| excerpt-full | 156 | no space 横跨第 0 和第 1 包 |
| excerpt-word | 156 | space 只来自第 1 包 |
| excerpt-cut | 156 | 起点落在汉字内部，拒绝 |
| excerpt-fake | 156 | 引用内容被替换，拒绝 |
| source-live | 155–157 | 实时流单独覆盖整句 |
| source-archive | 155–157 | 档案单独覆盖整句 |
| source-mixed | 155–157 | 两条渠道合用才能覆盖 |
| source-denied | 155–157 | 仅允许实时来源，第二个包不可引用 |
| report-restored | 153–158 | 两轮恢复，混合渠道覆盖引文，允许提出待复核假设 |
| report-private | 153–158 | 恢复成功但档案不可引用，只保留磁盘事实 |
| report-stall | 153–158 | 第二轮没有进展，已计费一包，不能引用日志 |
| report-edited | 153–158 | 恢复成功但引文被改写，不能提出假设 |
| derive-demo | 无 | 阅读首次报告和随后收到的更正 |
| derive-full | 159 | 原始磁盘读数和日志共同支持疑似原因 |
| derive-log | 159 | 撤回日志后只剩磁盘事实 |
| derive-unbound | 159 | 撤回磁盘读数，备用探针尚未确认主机，仅保留日志事实 |
| derive-backup | 159 | 备用探针已确认主机，三条结论都有依据 |
| proof-disk | 159、160 | 磁盘事实有两组依据，一组单条，另一组两条 |
| proof-suspect | 159、160 | 两组依据都需要 logs-1 |
| proof-missing | 159、160 | 撤回原始磁盘读数且备用探针未绑定，假设无依据 |
| follow-keep | 159–161 | 新增备用证据，仍保留有效的旧引用 |
| follow-recite | 159–161 | 原磁盘证据失效，磁盘事实和假设改用备用证据 |
| follow-withdraw | 159–161 | 备用主机未确认，撤回两条判断并保留日志事实 |
| follow-restore | 159–161 | 之后确认备用主机，重新加入磁盘事实和假设 |
| needs-demo | 无 | 查看撤回后的两条候选路径 |
| needs-both | 162 | 取得 disk-4 或 host-match 任一项即可 |
| needs-only | 162 | 无法确认主机，只能重新读取磁盘 |
| needs-none | 162 | 两条路径均不可用 |
| needs-met | 162 | 已有主机绑定，无需补查 |
| cover-bind | 162、163 | 保留告警与探针读数，优先花 1 点核实主机 |
| cover-snapshot | 162、163 | 仅有探针读数，联合快照和分开检查同价，选择一次调用 |
| cover-tight | 162、163 | 仅有探针读数，2 点不够完成任何路径 |
| recheck-bound | 162–164 | 核实备用主机成功，剩 3 点 |
| recheck-switch | 162–164 | 核实失败，剩 3 点改查磁盘，引用 disk-4 |
| recheck-short | 162–164 | 核实失败，剩 2 点，证据不足 |
| recheck-partial | 162–164 | 联合快照只返回日志，再花 1 点确认备用主机 |
| cursor-demo | 无 | 对比两次中断时留下的记录 |
| cursor-open | 165 | 剩余 3 点，r1 在途 |
| cursor-empty | 165 | 剩余 3 点，r1 已完成但无新证据 |
| cursor-partial | 165 | 联合快照只返回日志，剩余 1 点 |
| cursor-bad | 165 | 回执编号与发起记录不符，拒绝恢复 |
| mail-wait | 165、166 | 只有其他请求的回执，继续等待 r1 |
| mail-bound | 165、166 | 收到两份相同的主机确认，只追加一次 |
| mail-empty | 165、166 | 空结果重投两次，结束等待，不再扣款 |
| mail-conflict | 165、166 | 同一请求既返回空结果又确认主机，拒绝恢复 |
| catalog-price | 165、167 | disk 涨至 4 点，只有 3 点的 snapshot 可用 |
| catalog-narrow | 165、167 | 只允许新采集 disk-4，旧价下 disk 可用 |
| catalog-closed | 165、167 | 同样的权限，涨价后无可用工具 |
| resume-waiting | 162–168 | 未收到 r1 回执，等待期间不启动工具 |
| resume-confirmed | 162–168 | 主机已确认，无需再花费 |
| resume-snapshot | 162–168 | 空回执后用剩余 3 点执行联合快照 |
| resume-expensive | 162–168 | 价格与权限使补查不可行，报告依据不足 |
| resume-disputed | 162–168 | 两份回执冲突，停止并以状态码 1 退出 |
| schema-demo | 无 | 查看工具和参数定义之间的引用 |
| schema-status | 169 | status 只需要 host 和 scope |
| schema-pair | 169 | 日志和磁盘共用主机与工单范围 |
| schema-snapshot | 169 | 联合快照需要同样四项定义，工具入口只有一个 |
| loss-single | 170 | 仅用联合快照，正常 12 分，最差 0 分 |
| loss-pair | 170 | 分开调用日志和磁盘，正常 12 分，最差 3 分 |
| loss-backup | 170 | 三个入口互为补充，最差仍有 12 分 |
| menu-compact | 169–171 | 203 字节，无最低要求，选择 snapshot、status |
| menu-steady | 169–171 | 203 字节，最差至少 4 分，选择 disk、snapshot |
| menu-tight | 169–171 | 201 字节，最差至少 4 分，无可行目录 |
| menu-redundant | 169–171 | 220 字节，最差至少 12 分，选择 disk、logs、snapshot |
| menu-full | 169–171 | 239 字节可放入全部工具，正常 14 分，最差 12 分 |
| drift-demo | 无 | 对照模型看过的定义和当前定义 |
| drift-window | 172 | 时间窗单位变化影响 logs、snapshot |
| drift-host | 172 | 主机标识变化影响四个工具 |
| drift-unused | 172 | 新增无引用的备注不影响调用 |
| drift-missing | 172 | 删除磁盘卷定义影响 disk、snapshot |
| screen-stable | 172–173 | 未触及时间窗的请求可执行 |
| screen-drift | 172–173 | 日志过期，整批刷新 |
| screen-revoked | 172–173 | 日志过期且状态权限撤销，整批拒绝 |
| screen-removed | 172–173 | 磁盘工具下架，授权仍在，刷新 |
| refresh-ok | 172–174 | 第二轮只执行 c disk=100% |
| refresh-denied | 172–174 | 第一轮拒绝后停止 |
| refresh-busy | 172–174 | 连续两次变更，耗尽提案预算 |
| gate-demo | 无 | 查看工单从第 3 代到第 5 代的授权记录 |
| gate-live | 175 | 初始授权读到 logs=no space |
| gate-off | 175 | 预检后撤权，读取被拦截 |
| gate-return | 175 | 恢复授权后旧提案仍被拦截 |
| pair-repair | 175–176 | 管理端清理磁盘后，事务内仍读到 100% |
| pair-revoke | 175–176 | 读取间撤权，旧快照仍能读完 |
| pair-restore | 175–176 | 读取间撤权再恢复，旧快照仍为第 3 代 |
| inbox-repair | 175–177 | 只改磁盘用量，旧快照可投递 |
| inbox-revoke | 175–177 | 撤权后 withheld，无读数输出 |
| inbox-restore | 175–177 | 恢复权限后仍拒绝第 3 代快照 |
| clock-demo | 无 | 查看两次校时和磁盘采样原始时间 |
| clock-wide | 178 | 一次校时得到 [90,100] |
| clock-tight | 178 | 两次校时缩小到 [92,96] |
| clock-cap | 178 | 本地收件时间将上界压到 94 |
| clock-jump | 178 | 两轮偏移矛盾，无法换算 |
| newest-late | 178–179 | 缓存最后到达，只有现场 40% 可能最新 |
| newest-tie | 178–179 | 缓存只在 96 可并列最新，现场范围为 [96,99] |
| newest-agree | 178–179 | 两台都报 100%，仍保留两个来源 |
| newest-invalid | 178–179 | 任一来源无法校时，整组停止排序 |
| age-ok | 178–180 | 最近 7–10 毫秒前观测到 40%，满足 10 毫秒要求 |
| age-border | 178–180 | 上限改成 9 毫秒，时效不确定 |
| age-expired | 178–180 | 上限改成 6 毫秒，肯定过期 |
| age-conflict | 178–180 | 两条都够新，但并列时值冲突 |
| age-agree | 178–180 | 两条都报 100%，年龄范围为 11–14 毫秒 |
| age-invalid | 178–180 | 无法校时，停止生成观测结论 |
| launch-demo | 无 | 查看三个磁盘工具的耗时、缓存年龄、费用与成功率 |
| launch-normal | 181 | 允许 10 毫秒，direct 可在 116 到 123 启动 |
| launch-strict | 181 | 只允许 3 毫秒，只有 direct 在 123 启动可行 |
| launch-late | 181 | 当前已是 127，只剩 mirror 可选 |
| fallback-full | 181–182 | 6 点预算，direct@116 → mirror@124 → relay@126 |
| fallback-save | 181–182 | 3 点预算，mirror@124 → relay@126 |
| fallback-late | 181–182 | 到 127 时只剩 mirror@127 |
| fallback-unaffordable | 181–182 | 只允许 3 毫秒，2 点买不起 direct |
| timed-cache | 178–183 | 允许 30 毫秒，缓存足够新，零调用 |
| timed-first | 178–183 | direct 成功后停止，剩 3 点，读数年龄 8 毫秒 |
| timed-last | 178–183 | 两次超时，relay 在 130 返回，剩 0 点，年龄 2 毫秒 |
| timed-miss | 178–183 | 3 点预算全部用完，仍为 expired |
| timed-poor | 178–183 | 预算不足以发起可用补查，保持初判 |
| outage-demo | 无 | 对比两组各十次请求的工具可用记录 |
| outage-split | 184 | direct 超时后，mirror 必成功 |
| outage-shared | 184 | direct 超时后，mirror 必失败 |
| outage-reverse | 184 | shared 中 mirror 超时后 relay 成功率为 3/5 |
| outage-impossible | 184 | split 中 direct 和 mirror 不可能同时超时 |
| chain-split | 184–185 | direct → mirror → relay，必成功，期望费用 31/10 |
| chain-shared | 184–185 | 同一顺序，成功率 9/10，期望费用 33/10 |
| chain-cheap | 184–185 | shared 中 mirror → relay，成功率 4/5，期望费用 2 |
| chain-reverse | 184–185 | shared 中 relay → mirror，成功率 4/5，期望费用 11/5 |
| robust-split | 181、184–186 | 仅看 split，3 点预算要求 90%，选择 mirror → relay |
| robust-both | 181、184–186 | 同样要求覆盖两组，选择 direct |
| robust-cheap | 181、184–186 | 两组均要求 80%，选择 relay |
| robust-perfect | 181、184–186 | 两组均要求 100%，6 点也无解 |
| robust-tight | 181、184–186 | 两组均要求 90%，2 点无解 |
| partial-demo | 无 | 查看十次请求实际留下的三种日志 |
| partial-hit | 187 | 首选成功，mirror 和 relay 都未知，共四种状态 |
| partial-rescue | 187 | 备用成功，只有 relay 未知 |
| partial-miss | 187 | 两次超时，relay 仍可能在线 |
| partial-cut | 187 | 首选超时却缺少备用记录，日志不完整 |
| gain-hit | 187–188 | direct 成功，交换顺序后的增益为 [-1,2] |
| gain-rescue | 187–188 | 仅 mirror 救场，换序节省 3 点 |
| gain-miss | 187–188 | 两次都超时，换序增益为 0 |
| gain-common | 187–188 | 都先查 relay，再分别查 direct 或 mirror，增益为 [0,2] |
| gain-swap | 187–189 | 交换顺序，平均增益 [-1/2,19/10]，建议 inspect |
| gain-add | 187–189 | 从只用 direct 改为增加 mirror 备用，平均增益 3/10，建议 switch |
| gain-remove | 187–189 | 删除 mirror 备用，平均增益 -3/10，建议 keep |
| gain-equal | 187–189 | 增加备用但门槛为 3/10，刚好相等，建议 keep |
| archive-demo | 无 | 展开十条请求，查看另存的同期监测记录 |
| archive-one | 187、190 | r1 剩两种状态，r2 和 r3 各四种 |
| archive-copy | 187、190 | 重复记录无额外影响，前三条分别剩 2、2、4 种 |
| archive-clash | 187、190 | r9 的旁路记录与实际调用冲突，拒绝整页 |
| pages-single | 191 | 1 点买 d，覆盖 2 条请求 |
| pages-tie | 191 | 2 点买 a，同价同覆盖时按页名决胜 |
| pages-mixed | 191 | 3 点买 c、d，覆盖 6 条请求 |
| pages-complete | 191 | 4 点买 b、c，覆盖全部 8 条未知请求 |
| inspect-early | 187–192 | b 页确认两次在线，建议 switch，余额 2 |
| inspect-all | 187–192 | b、c 均确认离线，建议 keep，余额 0 |
| inspect-short | 187–192 | c、d 只覆盖六条，仍需 inspect，余额 0 |
| inspect-clash | 187–192 | c 页自相矛盾，返回 conflict，余额 0 |
| trial-demo | 无 | 查看分配名单与实际服务记录 |
| trial-open | 193 | 截止 9，简单工单新组为 0/2 |
| trial-close | 193 | 截止 10，回退成功计入新组，变为 1/2 |
| trial-later | 193 | 截止 11，新组变为 2/2，困难工单旧组仍为 0/1 |
| mix-demo | 无 | 旧组总计 4/10，新组总计 7/10，两个难度均退步 |
| mix-even | 193–194 | 两种难度等权，调整后差值为 -3/16 |
| mix-hard | 193–194 | 困难工单占目标流量四分之三，差值为 -7/32 |
| mix-good | 193–194 | 简单工单改善，困难工单持平，等权差值为 1/8 |
| mix-thin | 193–194 | 困难工单新组只有一条，样本不足 |
| rollout-expand | 193–195 | 前两批连续达标，建议 expand，不读第三批 |
| rollout-harm | 193–195 | 第二批总体提升 3/8，困难组下降 1/4，建议 rollback |
| rollout-break | 193–195 | 中间批样本不足，连续计数中断，建议 hold |
| rollout-recover | 193–195 | 中断后重新连续达标，第四批建议 expand |
| rollout-skew | 193–195 | 第一批出现 mix-demo 中的反转，立即建议 rollback |
| release-demo | 无 | 查看回滚、迟到扩量和再次扩量的到达顺序 |
| release-copy | 196 | 重复扩量只接受一次，版本 8 占比 45% |
| release-stale | 196 | 回滚后忽略旧建议，占比 0%，floor 为 8 |
| release-reopen | 196 | 新建议重新扩到 25%，floor 仍为 8 |
| release-hold | 196 | hold 也消费版本，迟到扩量无效，占比 20% |
| pin-existing | 196–197 | 30 号桶的旧会话保留 old@7 |
| pin-fresh | 196–197 | 扩量后同桶新会话绑定 new@8 |
| pin-missed | 196–197 | 离线错过回滚，恢复时改绑 old@9 |
| pin-reopened | 196–197 | 重新扩量后同桶新会话绑定 new@9 |
| pin-edge | 196–197 | 占比 25% 时，25 号桶绑定 old@9 |
| handover-wait | 193–198 | 回滚时 mirror 在途，等待结算 |
| handover-success | 193–198 | mirror 已成功，直接 finish |
| handover-retry | 193–198 | mirror 已确认超时，下一步 direct |
| handover-done | 193–198 | 两个工具均已超时，返回 exhausted |
| handover-sticky | 193–198 | 扩量后原有 old 会话仍先查 direct |
| handover-start | 193–198 | 同桶新会话先查 mirror |
| disk-draft-demo | 无 | 查看复用调用号的两轮读数与过期草稿 |
| disk-grounded | 199 | 当前回合读到 42%，引用 direct 的 req-2 |
| disk-stale | 199 | 模型误用上一轮的 100%，拒绝 |
| disk-mixed | 199 | 数值正确但来源写成 mirror，拒绝 |
| disk-ambiguous | 199 | 同轮同号对应不同读数，拒绝 |
| disk-agent-demo | 无 | 固定回放回滚后用最后一次额度完成问答 |
| disk-resume | 198–200 | 恢复 mirror 超时记录，direct 返回 42% |
| disk-wait | 198–200 | mirror 在途，即使零额度也等待 |
| disk-budget | 198–200 | direct 超时后无额度尝试 mirror |
| disk-exhaust | 198–200 | 两次都超时，工具耗尽 |
| disk-last | 198–200 | 第二次调用成功，引用 mirror 的 req-2 |
| disk-reject | 198–200 | direct 成功但模型照抄旧值，拒绝草稿 |
| disk-rollback | 193–200 | 回滚后跳过已超时的 mirror，使用 direct |
| disk-expand | 193–200 | 扩量后新会话先调用 mirror，一次成功 |
| prior-demo | 无 | 查看同一挂载点先后使用的三个卷记录 |
| prior-normal | 201 | 排除其他会话、当前轮与重复记录，选择第 2 轮 |
| prior-draft | 201 | 第 2 轮未交付，选择第 1 轮 |
| prior-remount | 201 | 第 2 轮是另一卷，不能退回第 1 轮 |
| prior-conflict | 201 | 同一轮容量记录冲突，无法比较 |
| meter-current | 202 | 1000 MiB 显示 42%，可能已用 415–424 MiB |
| meter-full | 202 | 1000 MiB 显示 100%，可能已用 995–1000 MiB |
| meter-empty | 202 | 1000 MiB 显示 0%，可能已用 0–4 MiB |
| meter-small | 202 | 3 MiB 的卷不可能显示 42% |
| meter-exact | 202 | 100 MiB 显示 42%，唯一可能是 42 MiB |
| usage-demo | 无 | 两轮显示均为 100% 到 42%，只改变本轮容量 |
| usage-drop | 201–203 | 容量不变，已用空间减少 571–585 MiB |
| usage-overlap | 201–203 | 扩至 2400 MiB，增量 [-4,24] MiB，方向不确定 |
| usage-grow | 201–203 | 扩至 3000 MiB，已用空间增加 245–279 MiB |
| usage-replaced | 201–203 | 挂载点换卷，不输出增量 |
| usage-invalid | 201–203 | 读数与容量矛盾，提示复查 |
| usage-flat | 201–203 | 两轮都能精确还原为 42 MiB，确认不变 |
| tail-demo | 无 | 查看采样前的清理标记 |
| tail-normal | 204 | 10、11、12 分钟的记录全部保留 |
| tail-resize | 204 | 扩容后保留 11、12 |
| tail-remount | 204 | 临时换卷再挂回，仅保留 12 |
| tail-clean | 204 | 清理后第一次读数是 11，从这里开始 |
| tail-gap | 204 | 断采三分钟，保留 11、12 |
| rate-steady | 202、204–205 | 40%、41%、42% 允许每分钟增长 6–14 MiB |
| rate-level | 202、204–205 | 连续三次显示 42%，增速仍可能在 0–4 MiB/分钟 |
| rate-exact | 202、204–205 | 100 MiB 卷的增速唯一，为 1 MiB/分钟 |
| rate-spike | 202、204–205 | 中间升到 60%，恒定增长模型不成立 |
| rate-short | 202、204–205 | 清理后只有两次记录，不拟合 |
| rate-invalid | 202、204–205 | 用量无法还原，停止拟合 |
| full-demo | 无 | 比较两个不同容量的卷，三次读数均为 42% |
| full-steady | 202、204–206 | 末次采样起 42–98 分钟内写满 |
| full-level | 202、204–206 | 最早第 144 分钟，最晚时间无有限上界 |
| full-static | 202、204–206 | 100 MiB 卷连续显示 42%，按假设不会写满 |
| full-exact | 202、204–206 | 增速固定为 1 MiB/分钟，第 58 分钟写满 |
| full-rounded | 202、204–206 | 三次显示 100%，可能已满，也可能一直未满 |
| full-now | 202、204–206 | 确认末次采样时已满 |
| full-spike | 202、204–206 | 模型不成立，拒绝给出时间 |
| risk-demo | 无 | 同一份预测，比较三个评估时刻 |
| risk-buffer | 207 | 采样时最早还有 42 分钟，buffer |
| risk-possible | 207 | 两分钟后可能在 40 分钟内写满，watch |
| risk-certain | 207 | 最晚 35 分钟内写满，urgent |
| risk-stale | 207 | 预测已过期，unknown |
| risk-static | 207 | 按假设不会写满，clear |
| risk-missing | 207 | 未能取得预测，unknown |
| alarm-repeat | 207–208 | 两次复评同一条安全记录，仍只确认一次 |
| alarm-close | 207–208 | 两条新的安全记录解除告警 |
| alarm-gap | 207–208 | 预测缺失打断连续确认，告警保持激活 |
| alarm-late | 207–208 | 迟到的旧记录不打断确认，最终解除 |
| alarm-escalate | 207–208 | 同一份预测两分钟后从 watch 升至 urgent |
| wake-crossing | 202、204–209 | t=12 为 buffer，t=14 用旧预测复评 |
| wake-watch | 202、204–209 | t=14 为 watch，t=16 重新采样 |
| wake-stale | 202、204–209 | t=18 预测过期，立即采样 |
| wake-confirm | 202、204–209 | 首次确认恢复，t=13 重新采样 |
| wake-clear | 202、204–209 | 第二次确认后解除，t=18 重新采样 |
| wake-urgent | 202、204–209 | 已满，立即打开告警，t=14 重新采样 |
| wake-spike | 202、204–209 | 无法拟合，t=12 立即采样 |
| timer-demo | 无 | 两个卷，五条定时记录，含重复与失效回调 |
| timer-early | 210 | t=12 只有旧代次到期，保持空闲 |
| timer-pair | 210 | t=14 先采样 b，再复评 a |
| timer-merge | 210 | t=15 两个卷各采样一次 |
| miss-first | 211 | 首次失败，清零恢复确认，保留已激活告警，t=16 重采 |
| miss-second | 211 | 第二次失败，t=17 重采 |
| miss-third | 211 | 第三次失败，记录 degraded，t=19 重采 |
| miss-long | 211 | 第 51 次失败，不再重复提醒，t=23 重采 |
| patrol-demo | 无 | 读取脚本中首次失败，随后两次返回安全预测 |
| patrol-open | 207–212 | t=14 复评，t=16 采样并开启告警 |
| patrol-recover | 207–212 | t=15 失败，t=16、17 两次确认，最终解除 |
| patrol-down | 207–212 | t=18 第三次失败出现 degraded，t=22 不重复提醒 |
| patrol-late | 207–212 | t=18 旧预测过期，同一分钟重新采样 |
| fleet-demo | 无 | 查看五个卷的原始回调、租户和采集器 |
| fleet-review | 210、213 | t=14，a 只复评，采样分为 b、c、d 三批 |
| fleet-pair | 210、213 | t=15，首批 b 和 a 共用 east |
| fleet-split | 210、213 | t=16，上限 2，e 另起第四批 |
| fleet-wide | 210、213 | t=16，上限 3，首批 b、a、e |
| sample-reverse | 214 | 先收到 a，仍按 b、a 返回，两者均成功 |
| sample-partial | 214 | b 成功，a 只有旧批次与旧代次回包 |
| sample-clash | 214 | b 的成功与失败冲突，a 保留有效预测 |
| sample-foreign | 214 | 租户不符或卷未请求，两条都忽略 |
| fleet-conflict | 207–215 | b 冲突触发 degraded，a 成功解除告警 |
| fleet-missing | 207–215 | b 开启告警，a 缺失并在 t=16 重试 |
| fleet-timeout | 207–215 | 首批超时，c、d 仍收到有效读数 |
| fleet-cached | 207–215 | t=14 的 a 只复评缓存，不消费采样回包 |
| inventory-demo | 无 | 只展示 ops 的四个卷和采样时间 |
| inventory-mixed | 207、214、216 | b 确定，d 可能，a 和 e 已排除 |
| inventory-gap | 207、214、216 | a 缺数据，b 确定，d 可能，e 已排除 |
| inventory-clash | 207、214、216 | b 回包冲突，列入缺数据 |
| inventory-empty | 207、214、216 | q1 无回包，d 与 e 仍有独立读数 |
| count-any | 207、214、216–217 | 至少一个，是 |
| count-all | 207、214、216–217 | 四个全部写满，否 |
| count-one | 207、214、216–217 | 恰好一个，无法确定 |
| count-limit | 207、214、216–217 | 至多三个，是 |
| count-none | 207、214、216–217 | 一个都不会写满，否 |
| proof-demo | 无 | 同一问题的三份肯定草稿，引用各不相同 |
| proof-any | 207、214、216–218 | b 足以证明至少一个 |
| proof-wrong | 207、214、216–218 | 结论正确但 a 缺数据，退回 |
| proof-extra | 207、214、216–218 | b、e 中 e 多余，退回 |
| proof-all | 207、214、216–218 | 仅凭 e 即可否定全部写满 |
| proof-foreign | 207、214、216–218 | 引用越界，退回且不展示卷名 |
| proof-unsure | 207、214、216–218 | 恰好一个无法确定，允许无引用的保留回答 |
| proof-overclaim | 207、214、216–218 | b 不能证明恰好一个，退回 |
| quota-demo | 无 | 四个卷共用 4 MiB 写入额度，可选择复制或跳过 |
| quota-copy | 219 | a 和 b 同时写满，额度归零 |
| quota-split | 219 | a 的两条明细合计 2 MiB，d 消耗 1 MiB，余额 1 |
| quota-short | 219 | 两个卷空间足够，共享额度只有 3 MiB，整批不可行 |
| quota-overlap | 219 | 同卷两条明细合计超过剩余空间 |
| reach-gap | 219–220 | 只能写满 0 或 2 个卷 |
| reach-required | 219–220 | 必须复制，不能自行跳过 |
| reach-blocked | 219–220 | 第一轮用尽额度，第二轮无法执行 |
| reach-mixed | 219–220 | 两轮后写满 0、1、2 个卷，各保留一条路径 |
| sparse-one | 219–221 | 恰好写满一个卷？检查中间的空档 |
| sparse-any | 219–221 | 至少写满一个卷？同时展示支持与反驳路径 |
| sparse-limit | 219–221 | 至多写满两个卷？检查上界是否包含等号 |
| sparse-required | 219–221 | 强制复制后恰好写满两个卷 |
| sparse-blocked | 219–221 | 没有能执行到底的计划，无法给出实例 |
| rank-demo | 无 | 打印两轮选项与候选总数 |
| rank-first | 222 | 从序号 0 开始 |
| rank-carry | 222 | 第二轮回到开头，第一轮进位 |
| rank-last | 222 | 取序号 5 的候选 |
| rank-end | 222 | 序号 6 已越过末尾 |
| batch-zero | 219、222–223 | 零预算不调用探测 |
| batch-short | 219、222–223 | 只探测两个候选，均未写满任何卷 |
| batch-resume | 219、222–223 | 分三批探测，第二批只有一个不可行候选 |
| batch-all | 219、222–223 | 对照一次跑完的结果，预算有剩余 |
| scan-pause | 219、221–224 | 只查两条，不能断言没有计划能写满卷 |
| scan-split | 219、221–224 | 第三条出现相反证据，提前停止 |
| scan-last | 219、221–224 | 完整检查后确认至多写满两个卷 |
| scan-none | 219、221–224 | 唯一候选不可行 |
| scan-gap | 219、221–224 | 查完两个候选，排除恰好写满一个卷 |
| scan-store-demo | 无 | 关闭数据库后重连，读取已存序号和证据 |
| cursor-ok | 225 | 从第 2 号候选继续 |
| cursor-drift | 225 | 两轮顺序互换，总数相同，计划已变化 |
| cursor-future | 225 | 引用了尚未探测的序号 |
| cursor-broken | 225 | 证据 JSON 被截断 |
| save-short | 226 | 保存到序号 3，重连检查版本与证据 |
| save-race | 226 | 短批先提交，长批持有旧版本 |
| save-reverse | 226 | 交换提交顺序，观察谁赢得写入权 |
| restart-scan-demo | 无 | 新 Python 进程只读打开同一临时数据库 |
| restart-ack | 225–227 | 写入已提交，回执丢失 |
| restart-before | 225–227 | 在发起写入之前中断 |
| restart-further | 225–227 | 另一执行器已经覆盖本次目标 |
| restart-behind | 225–227 | 另一执行器只完成了较短的前缀 |
| debit-demo | 无 | 预扣一次后重连，位置未动，费用已记 |
| debit-repeat | 228 | 同一尝试重复投递，再换新编号 |
| debit-empty | 228 | 零预算不能放行 |
| debit-retry | 228 | 同一位置换编号仍受总上限约束 |
| attempt-ok | 219、222–223、225–226、228–229 | 保存后由新进程读回位置 |
| attempt-debit | 同上 | 预扣刚完成就中断 |
| attempt-probe | 同上 | 已探测，尚未保存 |
| attempt-save | 同上 | 已保存，回执丢失 |
| ledger-demo | 无 | 两条各消耗四次额度的预录轨迹 |
| ledger-jump | 230 | 序号从 2 直接跳到 4 |
| ledger-repeat | 230 | 同一位置两笔不同尝试 |
| ledger-gap | 230 | 进度超前于最后一笔预扣 |
| budget-finish | 219、222–223、225–226、228–230 | 保存后中断，四次额度恰好够用 |
| budget-pause | 同上 | 探测后中断，第四次费用耗尽时还差一个候选 |
| budget-replay | 同上 | 连续三种中断，六次额度完成四个候选 |
| grant-demo | 无 | 阅读三轮用户指令 |
| grant-stable | 231 | 连续三轮允许状态与日志 |
| grant-narrow | 231 | 只保留 API 状态 |
| grant-back | 231 | 撤销后重新允许日志 |
| grant-switch | 231 | 同为日志，但服务发生变化 |
| grant-stop | 231 | 撤销所有诊断项 |
| lineage-back | 231–232 | 重新授权后比较新旧两条摘要链 |
| lineage-stable | 231–232 | 相同记录，日志权限一直有效 |
| lineage-cycle | 231–232 | 两份摘要互相引用，独立观察仍可使用 |
| lineage-orphan | 231–232 | 引用了不存在的父记录 |
| reply-refreshed | 231–233 | 已有重新授权后的原始日志 |
| reply-recollect | 231–233 | 旧日志失效，有一次补查额度 |
| reply-postpone | 231–233 | 预算为零，仍可回答状态 |
| reply-restricted | 231–233 | 日志权限已撤销，余额不能代替授权 |
| reply-stopped | 231–233 | 所有请求均未获授权 |
| flight-demo | 无 | 观察三轮指令与迟到响应的相对顺序 |
| flight-stable | 231、234 | 两项权限一直有效 |
| flight-narrow | 231、234 | 首次撤销日志权限 |
| flight-repeat | 231、234 | 已发出取消请求，仍未确认 |
| flight-back | 231、234 | 日志重新获准，新旧请求并存 |
| flight-missed | 231、234 | 错过第二轮通知，第三轮才检查旧请求 |
| parts-late | 231、234–235 | 旧日志先到，新日志乱序且带重复片段 |
| parts-gap | 231、234–235 | 缺首片，旧请求的首片不能补位 |
| parts-clash | 231、234–235 | 末片后收到冲突副本 |
| parts-limit | 231、234–235 | 比十二字节上限多一个字节 |
| parts-foreign | 231、234–235 | 只有过期和未知编号的响应 |
| publish-both | 231、234–236 | 两项均有完整回包，授权保持 |
| publish-narrow | 231、234–236 | 解码后撤销日志权限 |
| publish-back | 231、234–236 | 发布前撤销又恢复，旧结果仍失效 |
| publish-retry | 231、234–236 | 同轮较新的日志请求还在等待 |
| publish-newest | 231、234–236 | 同轮较新的日志请求也已完成 |
| publish-stop | 231、234–236 | 发布前撤销所有权限 |
| block-demo | 无 | 查看四次读取的原始字节 |
| block-split | 237 | 行尾和汉字都跨块，还有一次空读取 |
| block-many | 237 | 一次读取包含两个事件 |
| block-cut | 237 | 尾部缺空行，整批拒绝 |
| block-repeat | 237 | 同一块重复声明事件名，整批拒绝 |
| calls-demo | 无 | 查看两次调用的原始事件顺序 |
| calls-interleave | 237–238 | r2 先打开，r1 先结束 |
| calls-no-end | 237–238 | 所有调用已封口但没有 done |
| calls-unsealed | 237–238 | 有调用尚未封口就收到 done |
| calls-after | 237–238 | 回合结束后又收到片段 |
| calls-reuse | 237–238 | 封口后重用编号 |
| proposals-ok | 237–239 | 两项合计 3 点，按打开顺序读取样本 |
| proposals-tight | 237–239 | 预算仅 2 点，整批拒绝 |
| proposals-denied | 237–239 | 第二项请求目录里有但未授权的 worker |
| proposals-extra | 237–239 | 模型夹带租户字段 |
| proposals-duplicate | 237–239 | 同一参数出现两次 |
| proposals-cut | 237–239 | 缺回合结束事件，不能进入参数审核 |
| receipt-demo | 无 | 查看两轮共用 r2 的时间线 |
| receipt-order | 240 | r1 先返回，r2 恰好在截止时间返回 |
| receipt-repeat | 240 | 重复副本与超时后到达的不同正文 |
| receipt-late | 240 | 同编号的旧日志和迟到日志均不可用 |
| receipt-conflict | 240 | 两份有效日志内容不一致 |
| receipt-empty | 240 | 没有收到任何回执 |
| window-demo | 无 | 对比两种工具消息的 JSON 字节数 |
| window-full | 240–241 | 两份正文均可进入下一轮 |
| window-small | 240–241 | 跳过较长的日志，保留状态正文 |
| window-floor | 240–241 | 只能容纳两个占位 |
| window-short | 240–241 | 比占位版少一字节，预期拒绝 |
| window-clash | 240–241 | 冲突不能被改写为省略 |
| digest-demo | 无 | 检查模型声称引用的内容是否可见 |
| digest-ok | 237–242 | 按调用顺序发布两条引用 |
| digest-small | 237–242 | 保留日志省略状态与运行状态引用 |
| digest-guess | 237–242 | 猜中被省略的日志也要拒绝 |
| digest-offset | 237–242 | 混用字节偏移与字符位置 |
| digest-clash | 237–242 | 报告冲突，不引用冲突正文 |
| digest-missing | 237–242 | 缺少一个编号，整批拒绝 |
| critique-demo | 无 | 先预测缺失、重复和未知编号如何报告 |
| critique-good | 242–243 | 无需纠错 |
| critique-guess | 242–243 | 引用了已省略的日志 |
| critique-offset | 242–243 | 状态正确但引用位置错误 |
| critique-mixed | 242–243 | 同时出现缺失、重复和陌生编号 |
| critique-empty | 242–243 | 一条引用也没有 |
| cite-fix | 242–244 | 修正被省略日志的状态 |
| cite-overwrite | 242–244 | 顺带重发已核验的状态引用，拒绝修订 |
| cite-partial | 242–244 | 缺两个编号，只补了一个 |
| cite-untrusted | 242–244 | 仅需移除陌生编号 |
| cite-wrong | 242–244 | 编号正确，内容仍有问题 |
| cite-double | 242–244 | 同时补缺项和替换重复项 |
| revise-demo | 无 | 查看预算用完时的保底答复 |
| revise-clean | 242–245 | 零预算也能发布已通过的草稿 |
| revise-local | 242–245 | 本地删除陌生项，不请求模型 |
| revise-twice | 242–245 | 两次修订后核验通过 |
| revise-exhaust | 242–245 | 相同的首次修订，只给一次机会 |
| revise-stuck | 242–245 | 错误编号集合没有缩小 |
| revise-reject | 242–245 | 修订越界，丢弃草稿并回到可见消息 |
| trials-demo | 无 | 查看两组乱序评测记录 |
| trials-shuffled | 246 | 按基线顺序关联候选结果 |
| trials-repeat | 246 | 重复投递相同记录 |
| trials-clash | 246 | 同键记录的请求数冲突，预期拒绝 |
| trials-missing | 246 | 候选缺一条回放，预期拒绝 |
| trials-drift | 246 | 同一编号的输入已变，预期拒绝 |
| effect-mixed | 246–247 | 同一批记录的两种平均值 |
| effect-regress | 246–247 | 工单 c 退化，按回放平均仍有改善 |
| effect-reverse | 246–247 | 交换基线和候选，检查差值符号 |
| effect-equal | 246–247 | 策略相同，两项变化均为零 |
| sensitivity-demo | 无 | 手算去掉任意一张工单的影响 |
| sensitivity-thin | 246–248 | 提升集中在工单 a |
| sensitivity-wide | 246–248 | 工单 a 和 b 都有改善 |
| sensitivity-tie | 246–248 | 平均收益刚好抵消请求成本 |
| sensitivity-cost | 246–248 | 每次额外请求成本升为 1 点 |
| sensitivity-loop | 242–248 | 用自己的纠错策略各跑五次，对比一次与两次修订预算 |
| allowance-demo | 无 | 先估算一次请求最多能修订几次 |
| allowance-wide | 246–249 | 两次修订恰好用完两项预算 |
| allowance-thin | 246–249 | 额度充足，但收益依赖单张工单 |
| allowance-short | 246–249 | 少一毫秒，无法完成第二次修订 |
| allowance-low | 246–249 | 点数不足，只能本地作答 |
| allowance-stop | 246–249 | 连最终答复都来不及 |
| answer-demo | 无 | 对比两份预录的交付计划 |
| answer-complete | 237–250 | 两次纠错后交付两条引用 |
| answer-fallback | 237–250 | 只修订一次，改用可见原文 |
| answer-revoke | 237–250 | 引用已通过，但交付前撤销日志 |
| answer-local | 237–250 | 无修订额度，且日志权限被撤销 |
| answer-small | 237–250 | 窗口不足，保留日志省略状态 |
| answer-conflict | 237–250 | 冲突记录只显示状态 |
| answer-none | 237–250 | 交付前撤销所有权限 |
| answer-deadline | 237–250 | 最终答复时间不足，不再请求修订 |
| forget-demo | 无 | 用户撤销表格偏好后，旧副本才到达 |
| forget-before | 251 | 初始两项偏好，忽略其他租户 |
| forget-late | 251 | 保留遗忘版本，拒绝旧值复活 |
| forget-again | 251 | 重新记住新偏好，迟到的旧指令不覆盖它 |
| forget-clash | 251 | 同版本来源冲突，预期拒绝 |
| forget-foreign | 251 | 仅有同名异租户记录 |
| recall-original | 251–252 | 最初的混合摘要仍有效 |
| recall-forgotten | 251–252 | 跳过旧摘要，回到单独的语言偏好 |
| recall-replaced | 251–252 | 新版本摘要已可用 |
| recall-overlap | 251–252 | 语言偏好排在混合摘要之前 |
| recall-empty | 251–252 | 检索名额为零 |
| attach-demo | 无 | 回放两份预选结果，旧摘要未进入上下文 |
| attach-stable | 251–253 | 没有变更，一次提交成功 |
| attach-forget | 251–253 | 检索后用户撤销表格偏好 |
| attach-again | 251–253 | 用户连续改口两次，允许重试两次 |
| attach-exhaust | 251–253 | 同样两次变更，只允许重试一次 |
| attach-once | 251–253 | 首次版本冲突后不再重试 |
| index-demo | 无 | 查看初始索引和待投递事件 |
| index-lag | 254 | 遗忘后收到旧副本 |
| index-restore | 254 | 先收到第三版，再收到第二版遗忘任务 |
| index-repeat | 254 | 相同遗忘请求投递两次 |
| index-foreign | 254 | 同名异租户记忆与本租户语言偏好 |
| index-clash | 254 | 同版本出现不同来源，预期拒绝 |
| prune-forget | 254–255 | 移除旧表格偏好和混合摘要 |
| prune-update | 254–255 | 新偏好先到，后续旧遗忘不能改变当前版本 |
| prune-idempotent | 254–255 | 重放遗忘任务，第二次应删除零份 |
| prune-unchanged | 254–255 | 语言偏好没有变化，不清理有效记录 |
| install-demo | 无 | 先预测新旧摘要交错完成的结果 |
| install-late | 254–256 | 已遗忘后，旧摘要才生成完毕 |
| install-fresh | 254–256 | 先推进第三版偏好，再安装新摘要 |
| install-replay | 254–256 | 旧遗忘重放、新摘要重复提交、旧摘要迟到 |
| install-early | 254–256 | 新摘要比版本事件先到，再次提交时已同步 |
| install-clash | 254–256 | 新产物占用了现有语言文档的编号，预期拒绝 |
| lookup-demo | 无 | 对比相关性顺序和数据库文档名顺序 |
| lookup-order | 257 | 一次装载三个候选的完整来源 |
| lookup-missing | 257 | 忽略索引尚未收录或已删除的编号 |
| lookup-repeat | 257 | 相同编号只返回第一次 |
| lookup-blank | 257 | 空页无需查询数据库 |
| refill-late | 251–252、257–258 | 第三页才找到有效的中文偏好 |
| refill-short | 251–252、257–258 | 第二页全是重复项，仍消耗最后一页预算 |
| refill-early | 251–252、257–258 | 尚未遗忘，第一页的摘要就满足目标 |
| refill-sparse | 251–252、257–258 | 混合摘要已覆盖两个偏好，读完仍只选一项 |
| refill-zero | 251–252、257–258 | 不需要记忆时跳过所有查询 |
| lookup-wal-demo | 无 | 未固定快照，另一连接淘汰 lang 后读不到它 |
| lookup-pinned | 259 | 进入回调前固定快照，操作结束后看到新版本 |
| lookup-outer | 259 | 外层已持有快照，交还给调用方释放 |
| lookup-refill | 251–252、257–259 | 在同一快照中翻页，旧表格偏好仍被用户指令过滤 |
| lookup-budget-demo | 无 | 对比三页和四页总预算 |
| lookup-retry | 251–252、257–260 | 首轮失效，再读三页找到语言偏好 |
| lookup-tight | 251–252、257–260 | 只剩两页，提交空选择 |
| lookup-churn | 251–252、257–260 | 两次改口，用第三份快照重新检索 |
| lookup-steady | 251–252、257–260 | 无版本变化，一页即完成 |
| lookup-skip | 251–252、257–260 | 零预算，无需打开检索快照 |
| pref-demo | 无 | 阅读长期偏好和两次临时指令 |
| pref-once | 261 | 本轮指定短段落并重置语言 |
| pref-next | 261 | 同会话下一轮恢复列表和英文 |
| pref-elsewhere | 261 | 另一会话即使轮次相同也只使用长期偏好 |
| pref-neighbor | 261 | 不同租户下的同名用户只使用默认配置 |
| pref-edit-demo | 无 | 对比恢复默认和取消覆盖两种指令 |
| pref-reset | 261–262 | 会话显式选择默认段落 |
| pref-inherit | 261–262 | 删除会话覆盖后恢复长期的表格偏好 |
| pref-shadow | 261–262 | 取消会话覆盖，但本轮仍有临时格式 |
| pref-batch | 261–262 | 一次调整语言和格式 |
| pref-invalid | 261–262 | 第二项非法，整批拒绝，预期退出码 1 |
| pref-impact-demo | 无 | 预测本轮和下轮的格式差异 |
| pref-impact-now | 261–263 | 无临时覆盖时取消会话设置 |
| pref-impact-later | 261–263 | 本轮仍用短段落，下轮才能观察到差异 |
| pref-impact-origin | 261–263 | 语言仍为英文，但从长期偏好改为会话指定 |
| pref-impact-same | 261–263 | 会话再次设置为列表 |
| pref-impact-batch | 261–263 | 同时修改两项，按用户指令顺序报告 |
| pref-undo-demo | 无 | 预测后续修改对整批撤销的影响 |
| pref-undo-clean | 264 | 两个字段仍处于编辑后的状态 |
| pref-undo-conflict | 264 | 用户后来单独改了格式 |
| pref-undo-repeat | 264 | 同一次撤销再次到达 |
| pref-version-demo | 无 | 首尾相同的两版配置能说明什么？ |
| pref-version-base | 265 | 只回放到原编辑完成 |
| pref-version-aba | 265 | 格式改为表格后再次重置 |
| pref-version-delete | 265 | 删除语言设置后又收到相同快照 |
| pref-guard-demo | 无 | 判断哪些变化会影响待写操作 |
| pref-guard-clean | 264–266 | 原编辑后直接请求撤销 |
| pref-guard-aba | 264–266 | 格式改过又改回，比较两种撤销预览 |
| pref-guard-restored | 264–266 | 语言已恢复，仍需撤销格式 |
| pref-guard-conflict | 264–266 | 当前值已冲突，跳过版本检查 |
| pref-commit-demo | 无 | 观察预览后发生的第二项变更 |
| pref-commit-clean | 267 | 两个字段一同提交 |
| pref-commit-race | 267 | 第二项版本过期，检查第一项是否回滚 |
| pref-commit-aba | 267 | 提交前格式改过又改回 |
| pref-commit-retry | 267 | 使用相同预览重复提交两次 |
| pref-receipt-demo | 无 | 区分当前状态和成功证据 |
| pref-receipt-lost | 268 | 没有回执 |
| pref-receipt-found | 268 | 找到原请求成功记录 |
| pref-receipt-other | 268 | 同计划由其他请求提交 |
| pref-receipt-reused | 268 | 同号关联另一份计划 |
| pref-receipt-stale | 268 | 只查到版本冲突 |
| pref-receipt-late | 268 | 成功之后又收到冲突回执 |
| pref-savepoint-demo | 无 | 分辨业务冲突与回执存储失败 |
| pref-savepoint-ok | 269 | 偏好与成功回执一起提交 |
| pref-savepoint-race | 269 | 撤回部分写入并保留冲突回执 |
| pref-savepoint-lost | 268–269 | 丢弃直接响应，根据提交后的回执回答用户 |
| pref-savepoint-stale | 268–269 | 检查冲突回执能否支持重新预览的建议 |
| local-demo | 无 | 英文短答遇到必要说明缺译 |
| local-list | 270 | 英文列表保留可选细节 |
| local-short | 270 | 缩短回答时保留不确定性 |
| local-fallback | 270 | 英文限制说明缺失 |
| local-turn | 261、270 | 本轮临时指定中文短段落 |
| local-next | 261、270 | 下一轮恢复英文列表 |
| local-web | 261、270 | 另一会话使用长期偏好的英文表格 |
| local-fit-demo | 无 | 对比列表和表格的最低发送成本 |
| local-fit-exact | 271 | 刚好容纳中文列表的必要内容 |
| local-fit-small | 271 | 必要内容差一个字节 |
| local-fit-table | 271 | 预算不变，改为带表头的表格 |
| local-fit-cover | 271 | 完整报告超出一个字节，选择证据覆盖最多的组合 |
| local-fit-en | 270、271 | 先选择英文译文，再按实际消息长度裁减 |
| local-pages-demo | 无 | 手算一条消息能容纳哪些细节 |
| local-pages-one | 272 | 完整列表加页码刚好装下 |
| local-pages-two | 272 | 后两项能放在同一页 |
| local-pages-three | 272 | 每页预算少一个字节 |
| local-pages-stop | 272 | 有一项无法完整发送 |
| local-pages-table | 272 | 每页都要重复表头 |
| local-route-demo | 无 | 同一通道下，两位用户的删减许可不同 |
| local-route-direct | 273 | 全文恰好能直接发送 |
| local-route-pages | 272、273 | 两页可发，优先保留全文 |
| local-route-summary | 271–273 | 三页超过上限，允许改发摘要 |
| local-route-ask | 272、273 | 同样的预算，未获得删减许可 |
| local-route-single | 271、273 | 仅允许一条且可以删减 |
| local-route-stop | 273 | 必要说明也超限 |
| local-reply-demo | 无 | 旧版回复和模糊答复能否恢复发送？ |
| local-reply-summary | 271–274 | 允许本次删减，保留原条数上限 |
| local-reply-full | 272–274 | 只允许增加到三条，保留全文 |
| local-reply-cancel | 274 | 用户取消发送 |
| local-reply-vague | 274 | 回复含糊，等待明确选择 |
| local-reply-old | 274 | 同一报告的其他问题收到回复 |
| local-reply-changed | 274 | 用户回复时报告已经更新 |
| local-batch-demo | 无 | 中间缺失的回复能否改变最终决定？ |
| local-batch-gap | 275 | 第 2 条未到，不能只看第 3 条 |
| local-batch-change | 275 | 用户改为全文，最早的授权重复到达 |
| local-batch-cancel | 275 | 用户取消后又在原问题下选择全文 |
| local-batch-vague | 275 | 最新回复模糊，不能沿用旧授权 |
| local-batch-scoped | 275 | 旧版回复碰巧使用相同序号 |
| local-batch-resume | 272–275 | 整理回复后恢复全文分页 |
| local-batch-stop | 274–275 | 取消后不进入交付规划 |
| local-seal-demo | 无 | 收到相同的连续前缀，结束标记不同 |
| local-seal-open | 276 | 总数尚未确定 |
| local-seal-empty | 276 | 已封存但没有回复 |
| local-seal-tail | 276 | 只缺尾部一段 |
| local-seal-sparse | 276 | 乱序与重复投递下定位多段缺口 |
| local-seal-ready | 276 | 序号齐全，仍须核对内容 |
| local-seal-review | 275–276 | 封存后把完整事件交给 275 判断取消 |
| local-refill-demo | 无 | 比较两种首段划分的重读成本 |
| local-refill-merge | 276–277 | 一次请求跨越两个缺口 |
| local-refill-split | 276–277 | 连续缺口长于单次读取上限 |
| local-refill-cost | 276–277 | 同样请求两次，减少重复读取 |
| local-refill-stop | 276–277 | 请求不足，不做部分读取 |
| local-refill-review | 275–277 | 补取后保留重复记录，检查是否漏掉取消 |
| local-check-demo | 无 | 缓存能否替回包证明完整性？ |
| local-check-complete | 278 | 完整回包乱序且含相同重复项 |
| local-check-short | 278 | 回包尚未封存 |
| local-check-hole | 278 | 声称完整却缺少缓存中的一条 |
| local-check-drift | 278 | 重读内容与缓存冲突 |
| local-check-stale | 278 | 收到旧报告版本的回复 |
| local-check-review | 275、278 | 通过核验后保留原始记录，检查取消 |
| local-collect-demo | 无 | 第一段已读到取消，第二段却有冲突 |
| local-collect-ok | 276–279 | 两段都通过才交付 |
| local-collect-early | 276–279 | 首段未封存，观察是否继续读取 |
| local-collect-late | 276–279 | 末段冲突，检查暂存数据是否泄漏 |
| local-collect-hole | 276–279 | 末段声称完整却缺失记录 |
| local-collect-review | 275–279 | 从定位缺口到整批核对取消 |
| local-send-demo | 无 | 第二页回执丢失后报告更新 |
| local-send-ok | 280 | 三页全部确认 |
| local-send-before | 280 | 第一页发送前报告已更新 |
| local-send-change | 280 | 第一页确认后报告更新 |
| local-send-lost | 280 | 第二页是否送达尚不确定 |
| local-send-cancel | 280 | 第三页尝试时授权已撤销 |
| local-send-flow | 272–280 | 补齐回复后按用户选择发送三页全文 |
| local-send-race | 272–280 | 同一流程在第二页遇到版本变化 |
| local-locate-demo | 无 | 查不到回执能否证明未发送？ |
| local-locate-late | 281 | 回执延迟可见，最后一次查到成功 |
| local-locate-missing | 281 | 三次查询均无记录 |
| local-locate-unsent | 281 | 通道明确确认未发送 |
| local-locate-other | 281 | 同版本同页码，交付编号不同 |
| local-locate-flow | 280–281 | 从第二页发送超时到核对原请求 |
| local-resume-demo | 无 | 剩余批次第一页对应原报告哪一页？ |
| local-resume-found | 280–282 | 查到第二页已送达，只发送第三页 |
| local-resume-unsent | 280–282 | 确定第二页未发送，从第二页继续 |
| local-resume-race | 280–282 | 第二页补发成功后版本更新 |
| local-resume-lost | 280–282 | 续发第三页再次丢失回执 |
| local-resume-wait | 281–282 | 查不到回执时保留原进度 |
| local-resume-other | 281–282 | 查到其他交付的回执，停止续发 |
| inbox-demo | 无 | 两个执行者都认为同一页可以补发 |
| inbox-race | 283 | 两条连接同时投递同一页相同正文 |
| inbox-conflict | 283 | 同页正文不同，核对最终保留的记录 |
| inbox-gap | 283 | 第三页先到，第二页到达后重投第三页 |
| inbox-repeat | 283 | 第三页已接收后又收到第二页 |
| inbox-publish-demo | 无 | 新版缺页时，读者应看到什么？ |
| inbox-publish-partial | 284 | 新版只收到前两页 |
| inbox-publish-ready | 284 | 三页齐备，切换可见版本 |
| inbox-publish-old | 284 | 旧版发布请求迟到 |
| inbox-publish-hole | 284 | 页数正确但第 3 页被第 4 页替代 |
| inbox-publish-flow | 283–284 | 最后一页入库前后分别读取报告 |
| inbox-read-demo | 无 | 用户说继续时报告已经更新 |
| inbox-read-next | 285 | 继续阅读旧版第二页 |
| inbox-read-restart | 285 | 从最新发布的第一页重新开始 |
| inbox-read-expired | 285 | 两轮之间旧页已经清理 |
| inbox-read-replay | 285 | 重复使用同一书签 |
| inbox-read-flow | 284–285 | 两次独立读取之间执行发布 |
| inbox-focus-demo | 无 | 上一份已读完，能否自动跳到另一份？ |
| inbox-focus-next | 286 | 未点名，紧接上轮阅读 |
| inbox-focus-named | 286 | 明确要求回到磁盘报告 |
| inbox-focus-break | 286 | 中间隔了一轮其他话题 |
| inbox-focus-done | 286 | 上轮报告已读完 |
| inbox-focus-unknown | 286 | 指定的报告没有阅读记录 |
| inbox-focus-flow | 285–286 | 选择书签并读取对应报告的正文 |
| inbox-menu-demo | 无 | 两份同名报告需要展示哪些信息？ |
| inbox-menu-distinct | 287 | 标题已经不同 |
| inbox-menu-same | 287 | 同名同日，服务不同 |
| inbox-menu-grid | 287 | 两个服务分别有两天的报告 |
| inbox-menu-expired | 287 | 最新书签失效，不能退回旧记录 |
| inbox-menu-finished | 287 | 已读完的报告退出候选 |
| inbox-menu-flow | 286–287 | 隔轮追问时生成可区分的选项 |
| inbox-pick-demo | 无 | 用户回复前候选顺序发生变化 |
| inbox-pick-reorder | 288 | 顺序颠倒，原选项仍可读 |
| inbox-pick-revoked | 288 | 原选项已不在可读清单 |
| inbox-pick-changed | 288 | 同一报告的书签已更新 |
| inbox-pick-stale | 288 | 收到其他菜单的回复 |
| inbox-pick-range | 288 | 新增候选不能扩展旧菜单的有效编号 |
| inbox-pick-flow | 285、287、288 | 从生成选项到按原编号读取正文 |
| inbox-text-demo | 无 | 对比改口、并列与否定 |
| inbox-text-number | 289 | 全角数字与首尾空白 |
| inbox-text-change | 289 | 同一句话中明确改选 |
| inbox-text-either | 289 | 两个候选未确定 |
| inbox-text-negate | 289 | 否定句中含有合法编号 |
| inbox-text-cancel | 289 | 用户取消本次续读 |
| inbox-text-range | 288–289 | 语法有效但原菜单没有第三项 |
| inbox-text-flow | 285、288、289 | 中文改口后按原菜单读取第二项 |
| inbox-chat-demo | 无 | 含糊回复重复到达会消耗几次机会？ |
| inbox-chat-repeat | 289–290 | 含糊回复和明确回复各重放一次 |
| inbox-chat-limit | 289–290 | 机会用尽后收到有效选择 |
| inbox-chat-old | 289–290 | 旧菜单的取消消息先到 |
| inbox-chat-cancel | 289–290 | 取消后又选第二项 |
| inbox-chat-flow | 285、287–290 | 展示菜单、追问、去重并读取一次正文 |
| inbox-restore-demo | 无 | 两次作答中只有一次提交成功 |
| inbox-restore-open | 291 | 恢复剩余机会和已处理消息 |
| inbox-restore-done | 291 | 恢复已选定的终态 |
| inbox-restore-rollback | 291 | 第二次作答回滚，重新打开数据库 |
| inbox-restore-flow | 289–291 | 恢复后先重投旧回复，再使用最后一次机会 |
| inbox-append-demo | 无 | 两条消息争用最后一次机会 |
| inbox-append-race | 292 | 两个连接基于相同日志长度追加 |
| inbox-append-repeat | 292 | 成功提交后重投相同消息 |
| inbox-append-conflict | 292 | 同一消息编号改成取消 |
| inbox-append-stale | 292 | 根据过时的日志长度尝试追加 |
| inbox-append-flow | 291–292 | 竞争结束后重新打开数据库，核对胜出的终态 |
| inbox-retry-demo | 无 | 预测另一条回复先提交时是否还该追问 |
| inbox-retry-limit | 289–293 | 两条含糊回复相遇，追问变成停止 |
| inbox-retry-cancel | 289–293 | 取消先提交，丢弃选页提议 |
| inbox-retry-busy | 289–293 | 重试额度为零，返回忙碌 |
| inbox-retry-replay | 289–293 | 另一连接已写入同一选择，不重复读页 |
| inbox-retry-flow | 285、288–293 | 重新决策成功提交后，按原菜单续读 |
| outbox-demo | 无 | 菜单已经关闭，尚未读页就退出 |
| outbox-restart | 292、294 | 重新打开数据库，核对待办中的原始书签 |
| outbox-abort | 292、294 | 触发器拒绝待办，核对菜单日志也回滚 |
| outbox-replay | 292、294 | 提交后重投同一选择，仍只有一条待办 |
| outbox-stale | 292、294 | 过期提议不能留下待办 |
| outbox-send-demo | 无 | 模拟接收后丢失确认，再次发送相同内容 |
| outbox-send-ok | 285、295 | 首次投递收到确认，清理待办并保留日志 |
| outbox-send-lost | 285、295 | 重启后重投旧版原页，收到重复回执再清理 |
| outbox-send-missing | 285、295 | 旧页缺失时保留待办，不能用新版替代 |
| outbox-send-conflict | 285、295 | 同键不同正文时保留接收端原文和发送端待办 |
| outbox-send-flow | 285、292、294、295 | 从提交菜单选择到重启补发和清理 |
| outbox-guard-demo | 无 | 两次都看到有效授权，能否沿用之前读取的正文 |
| outbox-guard-owner | 285、295、296 | 收件人不匹配，在读页前阻止 |
| outbox-guard-revoke | 285、295、296 | 读页后撤销，不发送也不清理待办 |
| outbox-guard-expire | 285、295、296 | 第 11 刻恰好到期 |
| outbox-guard-regrant | 285、295、296 | 撤销再授权，旧正文不得沿用 |
| outbox-guard-renew | 285、295、296 | 连续续期，允许投递并清理待办 |
| receive-demo | 无 | 预测消息在途时撤销授权的结果 |
| receive-revoke | 297 | 撤销先提交，拒绝首次收录 |
| receive-repeat | 297 | 首次收录、重复、冲突，再撤销并重投 |
| receive-race | 297 | 两个 SQLite 连接同时接收同一条消息 |
| receive-flow | 296、297 | 发送前连续续期，在途期间撤销并重新授权 |
| receive-open-demo | 无 | 用两个 SQLite 连接观察撤销前后的授权数量 |
| receive-open-owner | 298 | 同一链接换人打开 |
| receive-open-expire | 298 | 恰在授权到期时再次打开 |
| receive-open-retarget | 298 | 授权改指新版，旧版仍保存在库中 |
| receive-open-snapshot | 298 | 对比旧事务与新事务看到的正文 |
| receive-open-flow | 297、298 | 收录、打开、撤销、重新授予同一页 |
| receive-quote-demo | 无 | 观察一个通过子串检查却颠倒原意的摘录 |
| receive-quote-negation | 298、299 | 漏掉行首的否定词，停止后续读取 |
| receive-quote-unknown | 298、299 | 预检发现未知别名，不读取任何报告 |
| receive-quote-revoke | 298、299 | 第二份报告已撤权，整组引用不展示 |
| receive-quote-flow | 298、299 | 三条摘录来自两页，按提议顺序展示原文和行号 |
| trace-proof-demo | 无 | 两份报告能否作为两份独立证据 |
| trace-proof-symptom | 297–300 | 只有超时记录，不能直接断言策略拦截 |
| trace-proof-copy | 297–300 | 两份报告来自同一网关 |
| trace-proof-old | 297–300 | 拒绝规则来自另一次请求 |
| trace-proof-conflict | 297–300 | 最后一份报告提供反证 |
| trace-proof-revoked | 297–300 | 收录后撤销权限，停止归因 |
| trace-proof-flow | 297–300 | 从 SQLite 收录、复核到生成带行号的答复 |
| trace-plan-demo | 无 | 两份最便宜的日志来自同一网关 |
| trace-plan-pair | 301 | 用 3 个预算单位补齐独立来源 |
| trace-plan-tight | 301 | 预算降到 2 时避免半套检查 |
| trace-plan-reuse | 301 | 复用已核验的同源记录，补查另一来源 |
| trace-plan-restrict | 301 | 排除旧请求、受限日志和重启操作 |
| trace-plan-stop | 301 | 已有反证时保留矛盾结论 |
| trace-plan-flow | 300、301 | 计划查丢包，实际收到通过记录，重新归因 |
| trace-run-demo | 无 | 第一项超时后，对比两档预算 |
| trace-run-confirm | 300–302 | 两次检查各得到一份独立证据 |
| trace-run-pass | 300–302 | 实际返回通过记录，停止后续补查 |
| trace-run-timeout | 300–302 | 总预算 3，超时计费后无法补齐证据 |
| trace-run-fallback | 300–302 | 总预算 7，超时后改用审计日志和网关日志 |
| trace-reply-demo | 无 | 更正比原始回执更早到达 |
| trace-reply-reorder | 303 | 乱序和重复投递下采用有效更正 |
| trace-reply-deadline | 303 | 更正恰好到达截止时刻 |
| trace-reply-foreign | 303 | 过滤其他调用和其他工具的消息 |
| trace-reply-withdraw | 303 | 新版撤回，禁止恢复旧结论 |
| trace-reply-conflict | 303 | 同版本同时出现正文与撤回 |
| trace-reply-flow | 300–303 | 更正迟到，第二次调用收到前一次的残留消息 |
| trace-reply-stop | 300–303 | 更正及时到达，重新归因后停止补查 |
| trace-retry-demo | 无 | 比较无响应和明确撤回的核验结果 |
| trace-retry-recover | 303–304 | 重试时隔离前一次调用的高版本迟到回执 |
| trace-retry-budget | 303–304 | 余额不足，不发起第二次调用 |
| trace-retry-deadline | 303–304 | 退避后剩余时间容不下完整接收窗口 |
| trace-retry-withdraw | 303–304 | 收到明确撤回，保留余额 |
| trace-retry-conflict | 303–304 | 最高版本冲突，停止重试 |
| trace-retry-exhaust | 303–304 | 三轮无响应，区分次数耗尽与余额不足 |
| trace-reserve-demo | 无 | 网关重试会挤掉探针的接收窗口吗 |
| trace-reserve-budget | 304–305 | 全局仍有余额，首项却不能再付一次费用 |
| trace-reserve-time | 304–305 | 退避后重试会占用探针的时间 |
| trace-reserve-short | 304–305 | 整份计划的最短时间都不够，拒绝启动 |
| trace-reserve-retry | 304–305 | 时间恰好容纳首项重试和尾项窗口 |
| trace-reserve-flow | 300、301、303–305 | 共享时间和费用，重试成功后重新规划并归因 |
| trace-schedule-demo | 无 | 相同的 deadline 状态，是否都应停止调度 |
| trace-schedule-short | 300、301、303–306 | 时间不足，保留全部预算和原始证据 |
| trace-schedule-tight | 300、301、303–306 | 局部预算耗尽后重新规划，剩余资金无法补齐证据 |
| trace-schedule-clash | 300、301、303–306 | 同一版本回执冲突，暂停并请求复核 |
| trace-schedule-switch | 300、301、303–306 | 网关撤回后改查审计记录，再补查网关丢包日志 |
| trace-schedule-flow | 300、301、303–306 | 首项内部重试，第二项耗尽余额后仍做最终归因 |
| trace-resume-demo | 无 | 观察关闭连接后哪些结算仍然可见 |
| trace-resume-rollback | 307 | 读取已提交的网关结算，忽略未提交的探针结算 |
| trace-resume-review | 307 | 恢复冲突标记，暂停自动调度 |
| trace-resume-gap | 307 | 序号从 2 开始，拒绝恢复 |
| trace-resume-flow | 300、301、306、307 | 重启后仅补查独立探针，结合历史记录重新归因 |
| trace-claim-demo | 无 | 登记已提交后失联，能否直接重发 |
| trace-claim-repeat | 308 | 重开连接后重投相同登记 |
| trace-claim-conflict | 308 | 调用编号相同但启动时刻不同 |
| trace-claim-stale | 308 | 旧计划仍引用已结算的序号 |
| trace-claim-race | 308 | 两个执行者争用同一运行的下一次调用 |
| trace-claim-flow | 307–308 | 联合读取在途登记和已结算余额 |
| trace-settle-demo | 无 | 两个恢复者都拿到原调用结果 |
| trace-settle-missing | 309 | 暂时查不到结果，保留登记 |
| trace-settle-wrong | 309 | 收到其他调用的回执，拒绝结算 |
| trace-settle-repeat | 309 | 提交后再次核对相同回执 |
| trace-settle-fault | 309 | 清除登记失败时回滚结算 |
| trace-settle-race | 309 | 两个连接竞争同一份结算 |
| trace-settle-flow | 307–309 | 登记、未知、确认、重复核对，再回放余额与事实 |
| trace-poll-demo | 无 | 对方先提交与查询期间提交有什么区别 |
| trace-poll-later | 309–310 | 第三次查询才拿到回执，只结算一次 |
| trace-poll-limit | 309–310 | 次数耗尽时记录最早继续时刻 |
| trace-poll-deadline | 309–310 | 计划查询恰好落在截止时刻 |
| trace-poll-peer | 309–310 | 另一位恢复者提前提交，省去第二次查询 |
| trace-poll-race | 309–310 | 查询中另一位恢复者先结算 |
| trace-poll-wrong | 309–310 | 回执错配时停止并保留登记 |
| trace-wake-demo | 无 | 两条续查建议乱序提交 |
| trace-wake-restart | 311 | 重开数据库，验证相同或更早的建议不会提前唤醒 |
| trace-wake-race | 311 | 两个连接竞争写入最早续查时刻 |
| trace-wake-stale | 311 | 迟到的旧调用不能安排新登记 |
| trace-wake-flow | 309–311 | 暂停后重开数据库，到期查询并随结算清除安排 |
| trace-lease-demo | 无 | 两位执行者同时看到到期任务 |
| trace-lease-race | 312 | 两个独立连接抢领同一任务 |
| trace-lease-expire | 312 | 租约到期时由另一位执行者接管 |
| trace-lease-next | 312 | 跳过已领取任务，处理同一时刻到期的另一项 |
| trace-lease-flow | 311–312 | 续查推迟后，租约到期仍要等待 |
| trace-fence-demo | 无 | 同名进程接管后，旧执行者带回真实结果 |
| trace-fence-expire | 313 | 到期时刻拒绝写入 |
| trace-fence-generation | 313 | 单独改变租约代次，验证旧代次失效 |
| trace-fence-delay | 313 | 租约仍有效，但续查时间已经推迟 |
| trace-fence-flow | 309、312–313 | 拒绝旧执行者，允许新执行者结算一次并清理租约 |
| trace-renew-demo | 无 | 两条心跳都持有原到期时间 |
| trace-renew-cap | 313–314 | 不越过持有上限，短心跳不缩短已有租期 |
| trace-renew-race | 313–314 | 两个连接使用同一快照续租 |
| trace-renew-takeover | 312–314 | 原租约到期时，旧心跳与新执行者同时竞争 |
| trace-renew-flow | 309、313–314 | 续租后旧快照失效，新快照可以完成结算 |
| trace-watch-demo | 无 | 预测第 35 和 41 刻谁先执行 |
| trace-watch-tie | 309、313–315 | 回执与心跳同时到达 |
| trace-watch-flow | 309、313–315 | 续租后用最新快照结算 |
| trace-watch-long | 309、313–315 | 连续两次心跳后收到回执 |
| trace-watch-expired | 309、313–315 | 到期、心跳和回执同刻发生 |
| trace-watch-lost | 309、313–315 | 等待期间续查被推迟，心跳遭拒 |
| trace-scope-demo | 无 | 比较排队中与执行中的 Future 能否取消 |
| trace-scope-queued | 315–316 | 续租遭拒，取消排队中的补查 |
| trace-scope-running | 315–316 | 取消失败后不再消费迟到回执 |
| trace-scope-expired | 315–316 | 到期时已收到回执，只释放订阅 |
| trace-scope-error | 315–316 | 断线后释放资源，保留原始异常 |
| trace-scope-flow | 315–316 | 正常结算后释放订阅 |
| trace-admit-demo | 无 | 订阅退出后，后台查询仍运行了多久？ |
| trace-admit-race | 317 | 两个线程争抢一个名额，获准的查询异常结束 |
| trace-admit-queued | 316–317 | 排队中的查询取消成功，名额立即可用 |
| trace-admit-running | 316–317 | 取消失败时拒绝新请求，迟到回执到达后恢复容量 |
| trace-dispatch-demo | 无 | 预测名额在两个不同时刻恢复时，哪条查询会启动 |
| trace-dispatch-budget | 318 | 过期项也消耗检查预算，避免长队列占满一轮 |
| trace-dispatch-resume | 317–318 | 名额恢复后从曾被拒绝的队首继续 |
| trace-dispatch-expire | 317–318 | 等待期间队首到期，保留后续有效项 |
| trace-collect-demo | 无 | 对比启动顺序、完成顺序和当前登记数 |
| trace-collect-stale | 319 | 同一租约替换句柄后收到旧通知 |
| trace-collect-budget | 319 | 重复通知占用一次预算，下一轮再接管剩余查询 |
| trace-collect-flow | 318–319 | 先启动 A，再启动 B，后台线程按相反顺序完成 |
| trace-finish-demo | 无 | 三项都已结束，哪项能复用原回执？ |
| trace-finish-mixed | 320 | 区分取消、查询失败与失去写权限 |
| trace-finish-flow | 309、313、319–320 | 交接三个句柄，只有成功回执进入事务 |
| trace-finish-rollback | 309、313、319–320 | 写入后注入异常，重新打开 SQLite 验证回滚，再复用原回执 |
| trace-ack-demo | 无 | 提交前后出现相同的断线异常，怎样区分？ |
| trace-ack-legacy | 321 | 旧日志缺少调用凭据，判断证据是否充分 |
| trace-ack-lost | 309、313、319–321 | 事务已提交但确认丢失，重连后避免再次写入 |
| trace-ack-retry | 309、313、319–321 | 事务未提交，重连后复用回执并重新验证租约 |
| trace-restart-demo | 无 | 三个独立写入进程在不同提交点退出，比较磁盘状态 |
| trace-restart-missing | 322 | 暂存尚未提交，检查是否仍有可补查的原登记 |
| trace-restart-staged | 321–322 | 结算事务被中断，从已提交的暂存重建回执 |
| trace-restart-saved | 321–322 | 结算已提交，核对最终凭据后停止重试 |
| trace-promote-demo | 无 | 两名恢复者都读到 retry，哪次判断需要重做？ |
| trace-promote-changed | 323 | 原暂存已被修改，保留现场 |
| trace-promote-rollback | 309、323 | 凭据写入后清理失败，检查事务回滚 |
| trace-promote-race | 309、313、321–323 | 两个独立连接先读取同一暂存，再争夺写锁 |
| trace-stage-demo | 无 | 同一调用收到两份相同回执和一份矛盾回执 |
| trace-stage-repeat | 324 | 双线程投递同一回执，验证仅写入一次 |
| trace-stage-conflict | 324 | 两份不同结果竞争，重连后重放原回执 |
| trace-stage-flow | 309、313、321–324 | 暂存、重连、恢复、重新核对租约并完成结算 |
| trace-ruling-demo | 无 | 两人同时裁决，先提交者遇到页面超时 |
| trace-ruling-stale | 325 | 页面打开后证据发生变化，拒绝旧决定 |
| trace-ruling-race | 325 | 两个线程做出相反决定，重放先提交的请求 |
| trace-ruling-flow | 324–325 | 从矛盾投递到保存裁决，验证原证据与结算限制 |
| trace-verdict-demo | 无 | 清除冲突后遇到结算拒绝，哪些写入应该保留？ |
| trace-verdict-stale | 326 | 审核后证据发生变化，不再应用旧决定 |
| trace-verdict-rollback | 326 | 结算返回 stale，恢复两份证据并提交外层记录 |
| trace-verdict-flow | 309、313、323、325–326 | 应用第二份证据并结算，保留审核记录，拒绝重复写入 |
| trace-project-demo | 无 | 探针目标为丢包，实际采纳通过记录时还能归因吗？ |
| trace-project-pending | 327 | 只有审核决定，暂存尚未结算 |
| trace-project-drift | 327 | 最终凭据和结算结果不一致 |
| trace-project-pass | 300、327 | 采纳通过记录，只能引用超时症状 |
| trace-project-drop | 300、327 | 采纳丢包记录，与独立规则记录交叉验证 |
| trace-remap-demo | 无 | 比较工单编号与归因器看到的位置 |
| trace-remap-gaps | 328 | 跳过撤权和其他请求，保留原始展示顺序 |
| trace-remap-invalid | 328 | 拒绝含序号 0 的引用，避免误取末项 |
| trace-remap-flow | 300、327–328 | 从多份 SQLite 裁决还原丢包与规则记录的工单编号 |
| trace-remap-conflict | 300、327–328 | 新增通过回执后改用冲突结论和对应引用 |
| trace-refresh-demo | 无 | 草稿完成后撤权，旧版本能否发布？ |
| trace-refresh-revoke | 329 | 丢包记录撤权，改为仅报告超时症状 |
| trace-refresh-churn | 329 | 两轮都遇到变化，耗尽预算后暂缓发布 |
| trace-refresh-flow | 300、328–329 | 原引用仍可见，新增反证后改为冲突结论 |
| trace-display-demo | 无 | 旧回答尚在，当前证据版本已经改变 |
| trace-display-revoke | 330 | 撤权后没有当前回答，禁止回退 |
| trace-display-invalid | 330 | 拒绝用浮点数冒充工单编号 |
| trace-display-drift | 330 | 引用格式合法，结论与当前证据不符 |
| trace-display-flow | 300、328–330 | 撤权、重新发布、读取和恢复授权后再次检查 |
| trace-audience-demo | 无 | 两人读取同一工单，版本号相同，证据范围不同 |
| trace-audience-split | 331 | 隔离不同租户、读者和工单的同版本条目 |
| trace-audience-regrant | 331 | 重新授权后旧会话与旧缓存都不能复用 |
| trace-audience-flow | 300、328、331 | 同一工单分别归因，比较两人的可见证据 |
| trace-fill-demo | 无 | 草稿生成期间撤权又恢复，是否还能写入？ |
| trace-fill-regrant | 332 | 版本相同，旧授权代次不能写缓存 |
| trace-fill-race | 332 | 双线程提交不同回答，首份写入保留，重放不重复写入 |
| trace-fill-rollback | 332 | 内容写入时注入故障，检查索引与内容是否一起回滚 |
| trace-fill-flow | 331–332 | 写入后重新连接，用当前身份打开自己的条目 |
| trace-leader-demo | 无 | 同一工单三个请求，哪些可以共享回答生成？ |
| trace-leader-race | 333 | 同一读者两个窗口争抢生成权 |
| trace-leader-split | 333 | 相同版本下不同读者各自领取 |
| trace-leader-expiry | 333 | 同名执行者到期后换代接管 |
| trace-leader-flow | 332–333 | 生成期间缓存就绪，随后撤权，核对状态优先级 |
| trace-seal-demo | 无 | 同名执行者接管后，两份草稿同时到达 |
| trace-seal-stale | 334 | 租约还没到期，读者授权已经换代 |
| trace-seal-replay | 334 | 模拟相同缓存内容，结束租约后拒绝重放 |
| trace-seal-race | 332–334 | 两个线程提交不同草稿，仅新一代可以写入 |
| trace-seal-rollback | 332、334 | 写入正文后结束租约失败，验证整笔事务回滚 |
| trace-serve-demo | 无 | 回答提交成功后、打开前撤权 |
| trace-serve-wait | 335 | 已有生成者时交还调度权 |
| trace-serve-conflict | 335 | 内容冲突时停止展示并请求复核 |
| trace-serve-revoke | 331–335 | 提交后独立连接撤权，禁止读取缓存正文 |
| trace-serve-flow | 331–335 | 同一请求两次打开，一次生成、两次复核 |
| trace-notify-demo | 无 | 比较查询前后记录的变化序号 |
| trace-notify-gap | 336 | 后台在查询结束与开始等待之间完成 |
| trace-notify-noise | 336 | 收到通知后仍未就绪，次数耗尽后返回 |
| trace-notify-revoke | 335–336 | 唤醒后重新读取，发现权限已撤销 |
| trace-notify-flow | 335–336 | 等待者重新查询后取得回答，全程不触发生成 |
| trace-signal-demo | 无 | 写入进程提交后退出，比较本地与持久序号 |
| trace-signal-rollback | 337 | 未提交就退出，正文和变化序号一同回滚 |
| trace-signal-other | 337 | 其他读者写入不触发当前请求重查 |
| trace-signal-revoke | 336–337 | 无广播的撤权仍会被下一轮查询发现 |
| trace-signal-flow | 331、336–337 | 写入进程退出后，等待者用新连接核对授权并打开正文 |
| trace-fanout-demo | 无 | 同一工单的两个窗口已见序号不同 |
| trace-fanout-tabs | 338 | 同一批次按窗口分别通知，保留原始下标 |
| trace-fanout-regrant | 338 | 同一读者旧会话失效，新会话收到变化 |
| trace-fanout-reset | 338 | 持久序号缺失或倒退，要求重建进度 |
| trace-fanout-flow | 331、338 | 通知后、读取前撤权，两个窗口均重新核对授权 |
| trace-rotate-demo | 无 | 预测 70 个窗口中最后一个何时被检查 |
| trace-rotate-wrap | 339 | 两批跨队尾，按扫描顺序返回原始下标 |
| trace-rotate-fair | 339 | 连续两轮无变化，第三轮仍能查到队尾 |
| trace-rotate-flow | 338、339 | 同一 SQLite 快照中只查两批，保留预算外的通知到下一轮 |
| trace-rebase-demo | 无 | 比较按旧下标和按窗口身份恢复的差别 |
| trace-rebase-reorder | 340 | 跳过已关闭窗口，保留阅读进度发生变化的窗口 |
| trace-rebase-reopen | 340 | 旧标识重新授权后，沿旧队列绕回寻找下一位 |
| trace-rebase-flow | 339、340 | 两轮之间更换队列，按新下标发送通知 |
| trace-sweep-demo | 无 | 交替重排，让一个持续在线的窗口一直排在查询范围外 |
| trace-sweep-fair | 341 | 每次查两个，重排后仍能覆盖四个窗口 |
| trace-sweep-churn | 341 | 保留最新阅读进度，新增和重新授权的窗口等待下一轮 |
| trace-sweep-flow | 339、340、341 | 对比两种调度策略发现 33 号窗口变化的时间 |
| trace-step-demo | 无 | 首次查询超时，重试前有新窗口加入 |
| trace-step-timeout | 342 | 保留全部待查窗口，等待下一次调度 |
| trace-step-quiet | 342 | 检查成功且没有变化，继续处理余下窗口 |
| trace-step-flow | 341、342 | 超时后重排并重新授权，按最新进度检查原名单 |
| trace-redeliver-demo | 无 | 对比发送方和接收方各自知道的投递结果 |
| trace-redeliver-partial | 343 | 逐条确认，模拟接收端按批次和窗口去重 |
| trace-redeliver-reopen | 343 | 重试前更换授权代次，跳过旧通知 |
| trace-redeliver-flow | 342、343 | 将查询事件绑定到原窗口，分开记录查询进度与通知回执 |
| trace-receipt-demo | 无 | 预测提交前后接收端退出对重投的影响 |
| trace-receipt-before | 344 | 子进程未提交即退出，重投后首次入队 |
| trace-receipt-after | 344 | 子进程提交后退出，重投时识别已有记录 |
| trace-receipt-flow | 343、344 | 发送方因丢失回执重试，接收方确认重复通知 |
| trace-effect-demo | 无 | 预测进程退出后下游调用次数和实际新增记录数 |
| trace-effect-crash | 345 | 子进程提交下游记录后退出，本地仍待确认 |
| trace-effect-race | 345 | 两个连接交错执行，后返回者发现任务已完成 |
| trace-effect-flow | 344、345 | 入队、崩溃、恢复确认后再重投原通知 |
| trace-backoff-demo | 无 | 预测单个名额下三条通知的执行顺序 |
| trace-backoff-fair | 346 | A 超时后，B 和 C 先获得执行机会 |
| trace-backoff-park | 346 | 连续失败四次，将原键交给人工核对 |
| trace-backoff-flow | 345、346 | 下游已写入但回执丢失，延迟重试后确认三条通知 |
| trace-restore-demo | 无 | 对比单独读取旧队列或收件箱的遗漏 |
| trace-restore-order | 347 | 恢复同一时刻的先后顺序，纳入新增通知 |
| trace-restore-corrupt | 347 | 发现隔离记录损坏时中止恢复 |
| trace-restore-flow | 346、347 | 重启后继续退避，累计第四次失败时隔离 |
| trace-save-demo | 无 | 判断只保存本轮结果会遗漏哪个隔离窗口 |
| trace-save-merge | 348 | 合并待查、旧隔离和新增隔离三段记录 |
| trace-save-rollback | 348 | 第三行写入失败，用新连接核对旧快照 |
| trace-save-flow | 346、347、348 | 恢复、执行、保存，再次恢复并核对两条隔离记录 |
| trace-cas-demo | 无 | 两个调度器从同一版本出发，后拿到写锁的计划是否仍然有效 |
| trace-cas-stale | 349 | 甲提交后，乙的过期计划不能进入保存回调 |
| trace-cas-rollback | 349 | 保存过程中抛出异常，版本和旧名单同时恢复 |
| trace-cas-flow | 348、349 | 用版本检查保护整份快照，阻止旧计划撤销隔离 |
| trace-cycle-demo | 无 | 判断重交旧计划会撤销谁的隔离 |
| trace-cycle-refresh | 350 | 第一次冲突后重新读取，空队列仍发布 |
| trace-cycle-busy | 350 | 连续冲突耗尽预算后退出 |
| trace-cycle-flow | 345–350 | 唤醒、确认、竞争写入、重算，再检查持久化隔离名单 |
| trace-prefix-demo | 无 | 观察第 6 个 token 改动对后续块的影响 |
| trace-prefix-edit | 351 | 对比改动靠前和靠后时需要重新计算的输入长度 |
| trace-prefix-scope | 351 | 排除其他读者、旧授权和不同适配器的缓存 |
| trace-prefix-expiry | 351 | 最长前缀到期后使用较短条目，全部到期后从头计算 |
| trace-prefill-demo | 无 | 同一请求分别受窗口、教学点数和期望输出长度约束 |
| trace-prefill-window | 352 | 即使输入全部命中，窗口仍要容纳完整输入 |
| trace-prefill-points | 352 | 点数少于最低要求时拒绝请求，不预留点数 |
| trace-prefill-flow | 351、352 | 缓存到期后重新估算，排除其他读者的缓存 |
| trace-pin-demo | 无 | 预测排队期间缓存过期和授权撤回各有什么后果 |
| trace-pin-evict | 353 | 未命中时按完整输入核算，点数不足则停止 |
| trace-pin-revoke | 353 | 已撤权的请求不能继续估价或生成 |
| trace-pin-error | 353 | 生成超时后释放缓存，向上层传播异常 |
| trace-pin-flow | 351–353 | 长前缀过期，改用短前缀重新核算并模拟生成 |
| trace-drain-demo | 无 | 预测读者停止后的拉取次数与资源释放顺序 |
| trace-drain-stop | 354 | 读者收到第二个 token 后停止，第三个不再拉取 |
| trace-drain-limit | 354 | 达到输出上限，不再额外探测流的结束标记 |
| trace-drain-error | 354 | 第三次拉取超时，关闭流并传播原异常 |
| trace-drain-flow | 353、354 | 在持有缓存期间消费模型流，按顺序释放两个资源 |
| trace-meter-demo | 无 | 预测第二次交付断线后的用量范围 |
| trace-meter-cancel | 355 | 读者主动停止后仍有在途输出，按最终回执释放余量 |
| trace-meter-late | 355 | 拒绝用其他请求的迟到回执结算 |
| trace-meter-flow | 354、355 | 第二次交付断线，关闭流后对照回执核算 |
| trace-ledger-delta-demo | 无 | 判断同一最终回执到达两次时的新增计入和释放点数 |
| trace-ledger-delta-replay | 356 | 先接收重复回执，再收到旧预估 |
| trace-ledger-delta-conflict | 356 | 同一请求的两份最终回执数值矛盾 |
| trace-ledger-delta-flow | 355、356 | 从流中断和最终生成量推算两次划账的增量 |
| trace-post-demo | 无 | 同一账户有两笔预留，另一账户有同名请求 |
| trace-post-replay | 357 | 最终回执重投后再收到迟到预估，账户余额不变 |
| trace-post-rollback | 357 | 账户写入成功后用量写入失败，验证外层事务回滚 |
| trace-post-flow | 356、357 | 每次在事务中重读记录并计算增量，只划账一次 |
| trace-balance-demo | 无 | 思考全库冻结总额相同是否足以证明各账户正确 |
| trace-balance-offset | 358 | 甲乙差额方向相反，合计为零仍须分别报告 |
| trace-balance-orphan | 358 | 同一个请求同时缺少账户且终态仍有冻结额 |
| trace-balance-flow | 357、358 | 比较入账前、正常入账后和模拟数据损坏后的对账结果 |
| trace-disclose-demo | 无 | 判断隐藏行能否影响共享报告的分页提示 |
| trace-disclose-group | 359 | 对比负责人独看和协作者加入后的可见字段 |
| trace-disclose-hidden | 359 | 只增加隐藏行时，共享摘要应保持不变 |
| trace-disclose-flow | 358、359 | 从临时库对账结果生成共同可读的摘要 |
| trace-share-check-demo | 无 | 预测模型生成途中新增读者对旧稿的影响 |
| trace-share-check-join | 360 | 协作者加入后丢弃含点数的旧稿 |
| trace-share-check-revoke | 360 | 第二次加载时已撤权，不再生成或交付 |
| trace-share-check-busy | 360 | 连续版本变化耗尽生成次数 |
| trace-share-check-flow | 358–360 | 重新对账并按当前读者权限筛选，交付脱敏摘要 |
| trace-ackcheck-demo | 无 | 发送超时且副本暂时查不到消息，能否重发 |
| trace-ackcheck-gap | 361 | 区分暂无记录与明确拒绝 |
| trace-ackcheck-conflict | 361 | 送达与拒绝并存，或出现不同的送达编号 |
| trace-ackcheck-flow | 360、361 | 网关接收后超时，等待副本同步再确认送达 |
| trace-ackpage-demo | 无 | 两页共四条，为什么仍有位置缺失 |
| trace-ackpage-gap | 362 | 旧快照中的末页不能补齐新快照 |
| trace-ackpage-overlap | 362 | 区分同位置冲突和不同位置内容相同 |
| trace-ackpage-flow | 361、362 | 补齐后才发现末页的拒绝回执与送达记录冲突 |
| trace-ackgap-demo | 无 | 在途请求尚未返回，本轮能查哪些位置 |
| trace-ackgap-budget | 363 | 受单次宽度和查询次数限制，保留未查尾段 |
| trace-ackgap-expire | 363 | 到期前后对比同一批已收页的补查计划 |
| trace-ackgap-flow | 361–363 | 末页先到，等待中间页补齐后确认送达 |
| trace-acklease-demo | 无 | 旧请求返回短页，新请求仍在途 |
| trace-acklease-late | 364 | 旧响应补入证据，接手者返回相同短页后结束 |
| trace-acklease-conflict | 364 | 同一快照的同一位置内容冲突，阻止覆盖 |
| trace-acklease-flow | 363、364 | 对比接手者返回前后需要补查的区间 |
| trace-acktimer-demo | 无 | 预测两份租约先后到期时的唤醒时间 |
| trace-acktimer-overlap | 365 | 用固定探针排除无效唤醒 |
| trace-acktimer-flow | 363、364、365 | 短页提前到达，重新决定是否立即补查 |
| trace-ackcap-demo | 无 | 预测连续空页后的剩余额度 |
| trace-ackcap-empty | 366 | 使用固定计划检查总预算 |
| trace-ackcap-flow | 363、364、365、366 | 串起缺口规划、调度、登记和空页接收 |
| trace-ackrace-demo | 无 | 预测两个线程读取相同版本后的结果 |
| trace-ackrace-lost | 367 | 固定乙先登记，甲重读后放弃旧批次 |
| trace-ackrace-flow | 366、367 | 让预算策略在版本冲突后重新计费 |
| trace-ackwrite-demo | 无 | 预测回读版本推进前后的结论 |
| trace-ackwrite-fence | 368 | 其他请求推进版本，旧登记失效 |
| trace-ackwrite-flow | 367、368 | 写入成功但确认丢失，回读核对已登记的批次 |
| trace-ackdispatch-demo | 无 | 根据迟到页和发送记录预测候选请求 |
| trace-ackdispatch-late | 369 | 对比租期内和到期时的筛选结果 |
| trace-ackdispatch-flow | 364、368、369 | 接收旧页、核对登记、筛选待发请求 |
| trace-ackrun-demo | 无 | 预测第二页超时前需要保存哪些信息 |
| trace-ackrun-timeout | 370 | 检查查询和保存的先后顺序 |
| trace-ackrun-flow | 361–370 | 从规划两页到恢复后核对消息编号 |
| metrics-bucket-demo | 无 | 查看模型对一次查询延迟采样的解释 |
| metrics-bucket-mixed | 371 | 核对区间内的查询次数与超过一秒的尾部 |
| metrics-bucket-conflict | 371 | 拒绝同一边界上的冲突计数 |
| metrics-rank-demo | 无 | 对照两组直方图相同的查询，比较真实 P95 |
| metrics-rank-tail | 372 | 判断 P99 落入无穷桶时还能给出什么结论 |
| metrics-rank-flow | 371、372 | 从混合单位的工具读数定位 P95 和 P96 |
| metrics-target-demo | 无 | 预测哪一次补查可以判断 P95 是否达标 |
| metrics-target-stale | 373 | 计数恰好达到目标名次，但来自另一窗口 |
| metrics-target-flow | 371、372、373 | 比较三个不同的延迟目标，检查实际调用次数 |
| metrics-shard-demo | 无 | 比较分片 P95 的平均值与全库 P95 |
| metrics-shard-replay | 374 | 检查慢分片重复返回对尾桶的影响 |
| metrics-shard-flow | 371、372、374 | 统一单位、去重合并，再定位全库 P95 |
| metrics-missing-demo | 无 | 预测缺失的四次查询怎样影响 P95 |
| metrics-missing-edge | 375 | 对照必定达标、必定超标和证据不足三种情况 |
| metrics-missing-flow | 371、375 | 对比分片回报前后达标次数的范围 |
| metrics-plan-demo | 无 | 比较单位收益优先与组合选择 |
| metrics-plan-budget | 376 | 在 6 点预算内挑选查询分片 |
| metrics-plan-flow | 375、376 | 收到两份计数后重新判断是否值得补查 |
| metrics-refine-demo | 无 | 检查两条补查结果能否同时成立 |
| metrics-refine-conflict | 377 | 拒绝彼此矛盾的累计次数 |
| metrics-refine-flow | 375、376、377 | 规划补查、处理重复回执、重新判断全库 P95 |
| metrics-run-demo | 无 | 预测乙超时、丙成功后的全库结论与实际成本 |
| metrics-run-timeout | 378 | 核对调用顺序、超时计费和证据保留 |
| metrics-run-flow | 375–378 | 联调范围判断、规划、执行和回执合并 |
| metrics-audit-demo | 无 | 识别正确结论中夹杂的错误细节 |
| metrics-audit-overclaim | 379 | 对照原稿和修订稿，核对计数与超时标注 |
| metrics-audit-flow | 375、379 | 根据实际分片范围审查模型草稿 |
| metrics-report-demo | 无 | 预测模型在两份错误草稿间循环时的停止点 |
| metrics-report-loop | 380 | 保留重复稿的问题代码，拒绝交出未通过稿 |
| metrics-report-flow | 371–380 | 从原始分片观测到补查、交叉核验和报告修订 |
| pool-time-demo | 无 | 查看发生重复上报的单次连接申请 |
| pool-time-replay | 381 | 比较成功取得连接和申请超时两种轨迹 |
| pool-time-invalid | 381 | 拒绝串行连接上相互重叠的查询调用 |
| pool-load-demo | 无 | 根据五次申请画出连接池占用情况 |
| pool-load-overlap | 382 | 核对同时交接、超时和未满池等待 |
| pool-load-flow | 381、382 | 比较等待人数曲线下的面积和逐请求统计 |
| pool-alert-demo | 无 | 预测短暂恢复后再次排队的触发时刻 |
| pool-alert-gap | 383 | 在同一时间线上比较两种宽限值 |
| pool-alert-flow | 382、383 | 从原始申请记录重建时间线并生成拥堵事件 |
| pool-holder-demo | 无 | 画出拥堵时段内的连接交接与查询区间 |
| pool-holder-gap | 384 | 排除恢复间隔和重复上报，比较非查询持有时长 |
| pool-holder-flow | 382、383、384 | 从原始记录重建告警并排列持有者 |
| pool-activity-demo | 无 | 预测并行外部调用能覆盖多少非查询时间 |
| pool-activity-overlap | 385 | 排除其他请求的记录，标注并行与空白时段 |
| pool-activity-flow | 384、385 | 从持有者排名追踪到具体外部调用 |
| pool-wait-demo | 无 | 判断外部调用活跃时持有线程是否在等待 |
| pool-wait-conflict | 386 | 核对同一时段出现两个等待目标的情况 |
| pool-wait-flow | 385、386 | 从外部调用时间片核对同步等待证据 |
| pool-coverage-demo | 无 | 检查模型是否把已追踪请求当成了全池 |
| pool-coverage-partial | 387 | 回执重复且另一请求缺报时保留上下界 |
| pool-coverage-flow | 386、387 | 用新返回的等待记录核对恰好达到一半的情形 |
| pool-probe-demo | 无 | 预测五点预算的调用顺序和停止时机 |
| pool-probe-timeout | 388 | 首次查询超时，下一份证据足以判断达标 |
| pool-probe-flow | 387、388 | 每次成功后重新评估覆盖率，保留未用额度 |
| pool-cite-demo | 无 | 判断两份回执可以支撑哪些报告陈述 |
| pool-cite-below | 389 | 检查未引用请求带来的计数不确定性 |
| pool-cite-flow | 387、389 | 用精简后的回执重算范围，再逐条删除引用验证必要性 |
| pool-report-demo | 无 | 预测撤回关键回执引用权后的交付决定 |
| pool-report-revoke | 390 | 比较同一份报告在两次授权快照下的可交付性 |
| pool-report-flow | 381–390 | 从原始申请、告警、补查到交付前的证据重选 |
| joint-time-demo | 无 | 预测两个本地时钟的偏移如何改变观测重叠 |
| joint-time-shared | 391 | 同一个时钟下的两份记录一起平移 |
| joint-time-independent | 391 | 两个时钟独立偏移，核对可能的重叠范围 |
| joint-match-demo | 无 | 判断数据库记录是否可能属于第二次调用 |
| joint-match-retry | 392 | 排除旧尝试，核对当前尝试所需的相对校正量 |
| joint-match-flow | 391、392 | 对比窗口重叠与执行区间完整包含 |
| joint-shift-demo | 无 | 判断三次查询能否共用同一校正量 |
| joint-shift-edge | 393 | 区分仅在端点相交和无解 |
| joint-shift-flow | 392、393 | 从原始调用记录追溯偏移冲突 |
| joint-candidates-demo | 无 | 同一次调用有三个候选，偏移 0 ms 可能吗？ |
| joint-candidates | 394 | 合并同一调用的备选偏移，保留空洞 |
| joint-domains-demo | 无 | 第二次调用只允许 -3 到 3 ms，第一次留下的空洞能填上吗？ |
| joint-domains | 395 | 求两次调用共同允许的离散范围 |
| joint-congestion-demo | 无 | 两个请求恰好在 2 ms 交接，拥堵会中断吗？ |
| joint-congestion | 396 | 从并发等待事件提取达到阈值的时段 |
| joint-overlap-bounds-demo | 无 | 只检查允许偏移的端点，会漏掉最长重叠吗？ |
| joint-overlap-bounds | 397 | 为最短和最长重叠各找一个可行偏移 |
| joint-coverage-demo | 无 | 执行 4 ms，要求至少 75% 落在拥堵期，能否断言达标？ |
| joint-coverage | 398 | 用精确比例判断重叠时长是否达标 |
| joint-contrast-demo | 无 | 模型给出的正反样本都能在原始窗口上复现吗？ |
| joint-contrast | 399 | 验证模型提供的两条覆盖证据 |
| joint-probe-cut-demo | 无 | 一次二值探测最多能把五个偏移缩小到几个？ |
| joint-probe-cut | 400 | 在预算内最小化最坏情况下剩余的偏移数 |
| joint-probe-receipts-demo | 无 | 版本 6 与版本 7 的回答相反，哪些偏移还可信？ |
| joint-probe-receipts | 401 | 按版本和名称关联回执并收窄偏移范围 |
| joint-refinement-demo | 无 | 收窄偏移后，最短重叠增加但见证偏移变小，合理吗？ |
| joint-refinement | 402 | 检查范围收窄是否违反极值与判定的单调性 |
| joint-claim-demo | 无 | 探测后覆盖达标，哪些证据必须跟随结论？ |
| joint-claim | 403 | 拒绝因果推断及缺失、重复或多余引用 |
| joint-release-demo | 无 | 工单已更新且数据库引用权限撤销，应优先处理什么？ |
| joint-release | 404 | 按权限、快照版本和证据审核结果决定是否放行 |
| joint-review-demo | 无 | 预览订单查询联合诊断工单 |
| joint-review-flow | 394–404 | 按同一工单回放探测、证据复核和发布决策 |
| sampling-demo | 无 | 讨论优先保留慢请求带来的偏差 |
| sampling-tail | 405 | 比较样本占比和加权估计 |
| sampling-replay | 405 | 验证重复投递不改变估计 |
| sampling-impact-demo | 无 | 预测缺失一条轨迹会怎样影响估计 |
| sampling-impact-single | 406 | 同一请求的副本需要一起移除 |
| sampling-impact-flow | 405、406 | 复算移除前后的占比，交叉检查敏感性分析 |
| sampling-size-demo | 无 | 预测两批订单中哪批权重更集中 |
| sampling-size-compare | 407 | 去重后比较两批请求的有效样本量 |
| sampling-size-flow | 405、407 | 复核相同加权占比下的权重差异 |
| sampling-range-demo | 无 | 入样概率只剩范围时能否确认触发告警 |
| sampling-range-alert | 408 | 检查加权慢请求占比的范围是否跨过阈值 |
| sampling-range-flow | 405、408 | 用两组具体配置复算上下界 |
| sampling-shared-demo | 无 | 识别同一实例上无法同时生效的配置 |
| sampling-shared-alert | 409 | 区分必然、可能和无法触发的告警 |
| sampling-shared-flow | 408、409 | 固定轨迹，对比独立与共享配置的判断 |
| sampling-flip-demo | 无 | 预测两个方向所需的最少实例数 |
| sampling-flip-edge | 410 | 在内存中回放变更，复核阈值等号 |
| sampling-flip-flow | 409、410 | 先确认判断可变，再构造具体配置 |
| sampling-audit-demo | 无 | 比较两个不同长度的翻转方案 |
| sampling-audit-drop | 411 | 单独撤销每项变更，检查是否仍然翻转 |
| sampling-audit-flow | 410、411 | 用最少实例方案检验不可删减的含义 |
| sampling-budget-demo | 无 | 检查按单位成本收益排序会不会错过更好的组合 |
| sampling-budget-plan | 412 | 选择预算内最有价值的实例组合 |
| sampling-budget-flow | 409、412 | 仅收窄已查询实例的概率范围，再次判断告警 |
| sampling-support-demo | 无 | 重发的回执能否提供额外支持 |
| sampling-support-gap | 413 | 识别孤立端点与证据不足的空档 |
| sampling-support-flow | 409、413 | 分别回放每段候选概率下的告警判断 |
| sampling-snapshot-demo | 无 | 每项都有两票，整份配置有几票 |
| sampling-snapshot-split | 414 | 区分旧版回执与当前版本的共同证据 |
| sampling-snapshot-flow | 413、414 | 比较单项支持与整份快照支持 |
| sampling-domain-demo | 无 | 先选第一个副本会排除哪些候选 |
| sampling-domain-rematch | 415 | 重新匹配区域与采集器，避免低估可用证据 |
| sampling-domain-flow | 414、415 | 确认快照支持者后检查共同依赖 |
| sampling-proof-demo | 无 | 两条引用可行，第三条为什么不可行 |
| sampling-proof-gap | 416 | 排查只覆盖已选引用的错误证明 |
| sampling-proof-flow | 415、416 | 对照最大匹配结果与独立验证的证明 |
| sampling-repair-demo | 无 | 没有直接替补时能否恢复引用数量 |
| sampling-repair-chain | 417 | 比较补到新证据前后的可行路径 |
| sampling-repair-flow | 416、417 | 整体应用替换路径后重新核验证明 |
| sampling-commit-demo | 无 | 引用编号相同，版本变化后还能否提交 |
| sampling-commit-race | 418 | 对比版本变化、授权撤销和成功替换 |
| sampling-commit-flow | 417、418 | 对同一条规划路径回放三种提交条件 |
| sampling-timeout-demo | 无 | 响应超时且日志落后时，能否重试 |
| sampling-timeout-lag | 419 | 对比日志延迟、追平、过期和其他请求抢先提交 |
| sampling-timeout-flow | 418、419 | 模拟提交成功但响应丢失，再对照不同日志快照 |
| sampling-report-demo | 无 | 历史提交成功时还能否展示旧引用 |
| sampling-report-redact | 420 | 独立回放版本变化与权限撤销 |
| sampling-report-flow | 416–420 | 串联路径规划、原子替换、对账、证明与报告 |
| checkpoint-demo | 无 | 预测重启时哪些分析与报告可以恢复 |
| checkpoint-cascade | 421 | 检查上游缺失引起的多级回退 |
| checkpoint-catchup | 421 | 工具日志补齐后从原始落盘位置重新恢复 |
| checkpoint-fetch-demo | 无 | 预测只恢复报告前两条需要补读哪些事件 |
| checkpoint-fetch-limit | 422 | 区分无法恢复与无需补读 |
| checkpoint-fetch-flow | 421、422 | 应用补读计划后复核恢复边界 |
| checkpoint-gap-demo | 无 | 区分目标内与目标外的缺失证据 |
| checkpoint-gap-chain | 423 | 比较扩大目标和补齐归档对最短依赖链的影响 |
| checkpoint-gap-flow | 422、423 | 沿失败计划的原始依赖追溯归档缺口 |
| checkpoint-batch-demo | 无 | 预测一次补读能满足哪些目标 |
| checkpoint-batch-budget | 424 | 区分共享成本、免费预览和无法恢复的目标 |
| checkpoint-batch-flow | 422、424 | 先按目标规划，再比较两档预算的选择 |
| checkpoint-replay-demo | 无 | 预测首轮哪些流可以同时前进 |
| checkpoint-replay-rounds | 425 | 检查同流连续执行与跨流轮末同步 |
| checkpoint-replay-flow | 421、425 | 先隔离不完整的后缀，再安排回放轮次 |
| checkpoint-seal-demo | 无 | 判断旧尝试的迟到回执能否推进进度 |
| checkpoint-seal-retry | 426 | 对比当前尝试完成前后的可见位置 |
| checkpoint-seal-flow | 425、426 | 用首轮计划复核重试回执并整体推进 |
| checkpoint-lease-demo | 无 | 暂无可派发任务时，整轮能否提交 |
| checkpoint-lease-expiry | 427 | 比较租约到期前后的补派范围 |
| checkpoint-lease-flow | 426、427 | 补派后等待当前尝试的成功回执，再提交进度 |
| checkpoint-wake-demo | 无 | 最早到期的租约会释放任务吗 |
| checkpoint-wake-overlap | 428 | 比较收到新回执前后的唤醒时刻 |
| checkpoint-wake-flow | 427、428 | 复核定时器触发前一刻和触发时的补派范围 |
| checkpoint-timer-demo | 无 | 到期时刻改回原值后，旧回调是否有效 |
| checkpoint-timer-race | 429 | 模拟迟到、重复回调和恢复后的重复设置 |
| checkpoint-timer-flow | 428、429 | 先计算改期时间，再核验回调代号与消费状态 |
| checkpoint-action-demo | 无 | 回调已入队，成功回执随后到达 |
| checkpoint-action-race | 430 | 对比全部完成、部分完成和状态矛盾 |
| checkpoint-action-flow | 426–430 | 从租约到期到重新核验回执，决定是否补派 |
| checkpoint-snapshot-demo | 无 | 调度结果看似相容，版本是否相同 |
| checkpoint-snapshot-mix | 431 | 拒绝用旧版本补缺，等待当前版本齐全 |
| checkpoint-snapshot-flow | 430、431 | 只将完整且无冲突的快照交给决策器 |
| checkpoint-reserve-demo | 无 | 响应丢失后怎样辨认重试与竞争请求 |
| checkpoint-reserve-race | 432 | 依次回放首次登记、竞争、原样重试和编号冲突 |
| checkpoint-reserve-flow | 430–432 | 从同版本快照得到补派决策，再模拟原子登记 |
| checkpoint-outbox-demo | 无 | 判断重启后哪些流可以独立补投 |
| checkpoint-outbox-restart | 433 | 保留原始消息标识，等待同流前一段确认 |
| checkpoint-outbox-flow | 432、433 | 从成功登记恢复发件箱，模拟两批补投 |
| checkpoint-delivery-demo | 无 | 找出只按消息标识去重时重复计入的位置 |
| checkpoint-delivery-retry | 434 | 模拟消费者提交后丢失确认，再消费重叠区间 |
| checkpoint-delivery-flow | 433、434 | 串联两批投递与三次消费 |
| checkpoint-commit-demo | 无 | 比较两种提交顺序对后缀的影响 |
| checkpoint-commit-race | 435 | 用固定计划模拟游标竞争和回执合并 |
| checkpoint-commit-flow | 434、435 | 消费者提交失败后重新读取游标并计算后缀 |
| checkpoint-fence-demo | 无 | 观察游标从 6 到 10 再回到 6 的 ABA 问题 |
| checkpoint-fence-aba | 436 | 核对恢复代号和跨越恢复点的回执 |
| checkpoint-fence-flow | 435、436 | 拒绝旧计划后提交新代计划 |
| checkpoint-publish-demo | 无 | 追踪工具记录回退对报告依据的影响 |
| checkpoint-publish-race | 437 | 对比依赖断裂、回执竞争和整体发布 |
| checkpoint-publish-flow | 421、436、437 | 从一致前缀生成各流候选并统一发布 |
| checkpoint-receipt-demo | 无 | 对比三个查不到回执的请求 |
| checkpoint-receipt-lag | 438 | 追踪同一序号在同步前、同步后和清理后的查询结果 |
| checkpoint-receipt-flow | 437、438 | 模拟发布响应丢失，从副本确认原始恢复代号 |
| checkpoint-watermark-demo | 无 | 判断已看到回执时能否确认结果 |
| checkpoint-watermark-gap | 439 | 分三批补齐封账和副本写入缺口 |
| checkpoint-watermark-flow | 438、439 | 每批更新后查询同一条恢复回执 |
| checkpoint-refill-demo | 无 | 比较两档预算对双路缺口的影响 |
| checkpoint-refill-budget | 440 | 检查窗口内保留的进度和补取请求 |
| checkpoint-refill-flow | 439、440 | 模拟补取完成后重新计算可查上界 |
| checkpoint-credit-demo | 无 | 判断提前唤醒和容量限制对双路补取的影响 |
| checkpoint-credit-wake | 441 | 跟踪余额、累计时长和下次唤醒时刻 |
| checkpoint-credit-flow | 439、440、441 | 攒够额度后补齐双路缺口并推进查询 |
| checkpoint-share-demo | 无 | 推演小请求连续插队对双路请求的影响 |
| checkpoint-share-queue | 442 | 用固定试算结果检查队首保护 |
| checkpoint-share-flow | 441、442 | 连续三轮传递队列、保护对象和令牌桶状态 |
| checkpoint-grant-demo | 无 | 判断何时需要丢弃旧试算 |
| checkpoint-grant-race | 443 | 用两个 SQLite 连接复现写锁和版本冲突 |
| checkpoint-grant-flow | 442、443 | 将队列、保护对象和桶状态与发放凭证一同提交 |
| checkpoint-finish-demo | 无 | 比较读锁释放与持续阻塞两种情况 |
| checkpoint-finish-lock | 444 | 保持旧快照，观察提交遇忙时的事务状态 |
| checkpoint-finish-flow | 443、444 | 先发放 B 的凭证，再处理 A 提交时的读锁 |
| checkpoint-scan-demo | 无 | 推演两页之间新增确认和凭证的影响 |
| checkpoint-scan-pages | 445 | 对比本轮续页和下轮重扫 |
| checkpoint-scan-flow | 444、445 | 模拟读锁释放后凭证已提交、交付前进程退出 |
| checkpoint-claim-demo | 无 | 预测租约到期前后两次领取的结果 |
| checkpoint-claim-expiry | 446 | 演练到期接管与确认后拒绝重领 |
| checkpoint-claim-flow | 445、446 | 两个连接先扫到同一凭证，再依次竞争领取 |
| checkpoint-ack-demo | 无 | 比较旧实例迟到和新实例重试 |
| checkpoint-ack-late | 447 | 同名接管后核对首次确认及历史回执 |
| checkpoint-ack-flow | 445、446、447 | 每次确认后从另一个连接扫描待投凭证 |
| checkpoint-audit-demo | 无 | 找出只查主凭证表时遗漏的记录 |
| checkpoint-audit-gaps | 448 | 比较正常确认与额外错配确认对审计结果的影响 |
| checkpoint-audit-flow | 447、448 | 在交付确认前后用只读连接核对证据 |
| checkpoint-view-demo | 无 | 比较固定版本上界和固定读快照 |
| checkpoint-view-pages | 449 | 在两页之间提交新确认，再开启下一轮读取 |
| checkpoint-view-flow | 448、449 | 用同一份读快照完成两页四表审计 |
| checkpoint-pressure-demo | 无 | 实测快照释放前后的 WAL 回写进度 |
| checkpoint-pressure-band | 450 | 比较相同积压在暂停前后的准入动作 |
| checkpoint-pressure-flow | 449、450 | 从真实读快照采样并回放三次准入决策 |
| checkpoint-detach-demo | 无 | 比较报告所需的证据量和缓存上限 |
| checkpoint-detach-limit | 451 | 对比超限与刚好满额时的生成行为 |
| checkpoint-detach-flow | 448、449、451 | 释放 SQLite 快照后生成报告，再与最新确认对照 |
| checkpoint-spool-demo | 无 | 比较两档总字节上限 |
| checkpoint-spool-limit | 452 | 在转存后验证完整读取和临时流关闭 |
| checkpoint-spool-flow | 448、449、452 | 将两页审计证据逐行写入同一临时流 |
| checkpoint-consume-demo | 无 | 比较同一生成器面对两行和三行证据时的风险 |
| checkpoint-consume-short | 453 | 检查临时流中是否还有未读的错配记录 |
| checkpoint-consume-flow | 452、453 | 验证转存后的提前返回与正常交付 |
| checkpoint-findings-demo | 无 | 判断清单长度能否证明披露完整 |
| checkpoint-findings-diff | 454 | 对同一份证据核对三版异常清单 |
| checkpoint-findings-flow | 453、454 | 生成器读完输入后，继续核对报告列出的异常 |
| checkpoint-parse-demo | 无 | 区分布尔版本号和重复版本号 |
| checkpoint-parse-errors | 455 | 拦截乱序、缺字段及类型错误的清单 |
| checkpoint-parse-flow | 454、455 | 校验通过后交给归并对账识别重复披露 |
| checkpoint-repair-demo | 无 | 判断交替出现的错误是否值得继续重试 |
| checkpoint-repair-cycle | 456 | 识别原文不同但错误码与位置重复的修订 |
| checkpoint-repair-flow | 454、455、456 | 限次修订后用原始证据检查状态错报 |
| checkpoint-review-demo | 无 | 判断错误数下降时是否能接受修订稿 |
| checkpoint-review-regression | 457 | 用固定差异演练拒绝、部分修复和全部通过 |
| checkpoint-review-flow | 454、457 | 在同一证据快照上连续对账，跟踪每轮保留稿 |
| checkpoint-rebase-demo | 无 | 判断新证据暴露的漏报是否来自修订 |
| checkpoint-rebase-refresh | 458 | 仅刷新状态变化的版本 |
| checkpoint-rebase-flow | 454、457、458 | 更新原稿基准后在同一快照上审查修订稿 |
| checkpoint-merge-demo | 无 | 判断删除和修改能否同时生效 |
| checkpoint-merge-conflict | 459 | 对比冲突稿和仅补充新版本的修订稿 |
| checkpoint-merge-flow | 454、459 | 合并成功后用最新证据识别过期异常 |
| checkpoint-choice-demo | 无 | 预测未选中一方的修改如何影响裁决 |
| checkpoint-choice-stale | 460 | 比较冲突内容变化和冲突消失 |
| checkpoint-choice-flow | 459、460 | 重新计算冲突后核对同一批旧裁决 |
| checkpoint-history-demo | 无 | 比较删除后恢复与历史已清理的情况 |
| checkpoint-history-trim | 461 | 在保留区间内核对乱序变更 |
| checkpoint-history-flow | 460、461 | 先按三方内容筛选，再按修订日志决定能否沿用 |
| checkpoint-suffix-demo | 无 | 对比清理位置越过游标和恰好追上游标 |
| checkpoint-suffix-gap | 462 | 跨过清理缺口，核对空页的覆盖范围 |
| checkpoint-suffix-flow | 461、462 | 用连续历史重新判断三项裁决 |
| checkpoint-revision-demo | 无 | 找出按行截断遗漏的凭证 |
| checkpoint-revision-group | 463 | 一个修订的预算读回三行变更 |
| checkpoint-revision-flow | 462、463 | 页间推进清理边界，再合并两个快照中的日志 |
| checkpoint-chunk-demo | 无 | 推演块满时提前保存进度的后果 |
| checkpoint-chunk-stop | 464 | 首块后暂停并检查 SQLite 游标的预读量 |
| checkpoint-chunk-flow | 461、464 | 按需读取后续块并复核凭证裁决 |
| checkpoint-rechunk-demo | 无 | 推演按旧块数跳过新块会遗漏的行 |
| checkpoint-rechunk-seal | 465 | 所有行已生效时只补完成标记 |
| checkpoint-rechunk-flow | 464、465 | 在新块中间恢复，保留下一修订 |
| checkpoint-trigger-demo | 无 | 推演批量追加时第二行跳号的影响 |
| checkpoint-trigger-abort | 466 | 撤销整条语句并保留外层事务中的原记录 |
| checkpoint-trigger-flow | 465、466 | 按恢复偏移写入剩余行，核对复核次数 |
| checkpoint-probe-demo | 无 | 推演失败批次残留的成功写入如何干扰重试 |
| checkpoint-probe-duplicate | 467 | 在五行批次中定位重复键并保留原记录 |
| checkpoint-probe-flow | 466、467 | 定位触发器拒绝的跳号行，同时恢复进度和计数 |
| checkpoint-minimax-demo | 无 | 七行批次的三次试写为什么可能花费 17 |
| checkpoint-minimax-plan | 468 | 比较三次和四次上限下的最优首轮选择 |
| checkpoint-minimax-flow | 467、468 | 记录原策略的 SQLite 试写开销，与新方案的预算比较 |
| checkpoint-replan-demo | 无 | 整批试写超时后还能确认什么 |
| checkpoint-replan-timeout | 469 | 预算不足时保留首错与全部成功两种可能 |
| checkpoint-replan-flow | 468、469 | 预算充足时按剩余候选范围重新规划并确认首错 |
| checkpoint-transfer-demo | 无 | 替换第二行会怎样影响后续未改动的行 |
| checkpoint-transfer-edit | 470 | 对比原快照和新快照下可沿用的试写结论 |
| checkpoint-transfer-flow | 469、470 | 将超时后的首错范围和费用带入批次编辑场景 |
| checkpoint-reconcile-demo | 无 | 两个分支继承同一张账单后如何计算总费用 |
| checkpoint-reconcile-conflict | 471 | 找出无法同时成立的两份报告，保留费用 |
| checkpoint-reconcile-flow | 470、471 | 先把旧证据转换到新批次，再合并并行报告 |
| checkpoint-ground-demo | 无 | 原始报告被撤销后，互相引用的分支还能证明什么 |
| checkpoint-ground-cycle | 472 | 放宽失去依据的候选区间，保留独立报告 |
| checkpoint-ground-flow | 471、472 | 复核后合并报告，检查共享试写和撤回分支的费用 |
| checkpoint-sources-demo | 无 | 比较逐份复核与共用快照的费用 |
| checkpoint-sources-share | 473 | 找到支持两份报告的最低费用组合后停止 |
| checkpoint-sources-flow | 472、473 | 通过报告依赖验证备选来源组合 |
| checkpoint-rank-demo | 无 | 检查三个组合后能否排除其他方案 |
| checkpoint-rank-limit | 474 | 名额用尽时区分尚未检查和无解 |
| checkpoint-rank-flow | 473、474 | 对照候选生成与复核顺序，首次满足目标即停止 |
| checkpoint-race-demo | 无 | 共享快照先通过，是否应该立即采用 |
| checkpoint-race-early | 475 | 更优结果到达后撤销排在后面的任务 |
| checkpoint-race-flow | 474、475 | 从有序候选流按窗口派发，按优先级收尾 |
| checkpoint-drain-demo | 无 | 发出撤销请求后能释放多少额度 |
| checkpoint-drain-pending | 476 | 达到读取上限时保留未退出任务的额度 |
| checkpoint-drain-flow | 475、476 | 只结算收到撤销请求的任务，迟到完成不改变选择 |
| checkpoint-route-demo | 无 | 两轮共用任务编号，暂存一个回执后该怎样继续 |
| checkpoint-route-full | 477 | 暂存满时暂停读取，优先交付已暂存的进度 |
| checkpoint-route-flow | 476、477 | 从同一个队列分别结算两轮的任务 2 |
| checkpoint-waiters-demo | 无 | 队首所属轮次未登记时谁能释放暂存空间 |
| checkpoint-waiters-yield | 478 | 最后一次尝试受阻后保存新的等待顺序 |
| checkpoint-waiters-flow | 477、478 | 让其他等待者先取走暂存消息，再重试原请求 |
| checkpoint-park-demo | 无 | 两个等待者分别读空后是否需要继续轮询 |
| checkpoint-park-idle | 479 | 跳过无变化的时间片，收到新版本后恢复 |
| checkpoint-park-flow | 478、479 | 每次只给调度器一次读取机会，观察跨时间片的交付 |
| checkpoint-signal-demo | 无 | 广播先于等待，生产者已关闭时还要检查什么 |
| checkpoint-signal-close | 480 | 先识别未读版本，再确认关闭 |
| checkpoint-signal-flow | 479、480 | 唤醒暂停的轮询，交付关闭前到达的最后一条回执 |
| checkpoint-ring-demo | 无 | 广播后又写入一条，哪位消费者需要补缺 |
| checkpoint-ring-wrap | 481 | 检查覆盖边界，关闭后分批读取剩余回执 |
| checkpoint-ring-flow | 480、481 | 区分唤醒时的版本和读取时的最新版本 |
| checkpoint-bridge-demo | 无 | 归档读取期间发生覆盖时先保留哪段回执 |
| checkpoint-bridge-conflict | 482 | 重叠版本的回执内容不一致时停止交付 |
| checkpoint-bridge-flow | 481、482 | 归档回调触发新写入后仍按原定上界恢复 |
| checkpoint-block-demo | 无 | 重叠点相同时能否发现其他位置的损坏 |
| checkpoint-block-corrupt | 483 | 对照完整块和请求范围外单字节损坏的块 |
| checkpoint-block-flow | 482、483 | 将校验后的归档切片交给回执恢复流程 |
| checkpoint-index-demo | 无 | 跨块请求中哪些记录需要校验和交付 |
| checkpoint-index-gap | 484 | 发现块间缺口后停止解码 |
| checkpoint-index-flow | 483、484 | 按计划校验两个完整块，连续交付三个版本 |
| checkpoint-pin-demo | 无 | 旧索引定位后发布同名新块会发生什么 |
| checkpoint-pin-switch | 485 | 读者退出前保留旧块，退出后回收 |
| checkpoint-pin-flow | 484、485 | 在索引定位与正文读取之间切换归档代次 |
| checkpoint-stream-demo | 无 | 生成器暂停期间发布新代次会影响哪些资源 |
| checkpoint-stream-stop | 486 | 提前停止时关闭当前块并释放读者引用 |
| checkpoint-stream-flow | 485、486 | 跨块读取期间发布新归档，继续使用原代次 |
| checkpoint-multi-demo | 无 | 三份归档在同一版本出现分歧时可以交付到哪里 |
| checkpoint-multi-conflict | 487 | 两份一致、一份冲突时停止交付 |
| checkpoint-multi-flow | 486、487 | 按需归并三份归档并释放打开的块 |
| checkpoint-fanin-demo | 无 | 四路输入、每次最多合并三路，首轮应选几路 |
| checkpoint-fanin-plan | 488 | 比较不同首轮路数的累计费用 |
| checkpoint-fanin-flow | 487、488 | 将首轮去重结果交给下轮，核对实际输入条数 |
| checkpoint-quota-demo | 无 | 新旧临时块同时存在时需要多少空间 |
| checkpoint-quota-tight | 489 | 空间不足时停止写入并清理临时块 |
| checkpoint-quota-flow | 488、489 | 执行计划，检查刚好达到峰值时的回收顺序 |
| checkpoint-sweep-demo | 无 | 两次空闲记录能否证明现在可以删除 |
| checkpoint-sweep-race | 490 | 跳过换代块，处理扫描后出现的读者 |
| checkpoint-sweep-flow | 489、490 | 模拟回收队列丢失，保留已发布结果 |
| checkpoint-delete-demo | 无 | 预测扫描后换代和新增引用对删除的影响 |
| checkpoint-delete-rollback | 491 | 检查删除结果和调用方回滚后的块清单 |
| checkpoint-delete-flow | 490、491 | 将两次扫描的回收候选交给 SQLite 复核 |
| checkpoint-batchpin-demo | 无 | 旧代登记能否证明读者需要的块仍存在 |
| checkpoint-batchpin-stale | 492 | 检查整批申请失败后是否残留部分引用 |
| checkpoint-batchpin-flow | 491、492 | 对比先回收和先登记时的块与引用清单 |
| checkpoint-unpin-demo | 无 | 两个任务共用一个读者时，谁能释放引用 |
| checkpoint-unpin-overlap | 493 | 检查先开始的任务先退出时仍在使用的块 |
| checkpoint-unpin-flow | 492、493 | 从两次实际登记生成释放计划并逐步核对引用 |
| checkpoint-grace-demo | 无 | 重新申请恰好碰上定时器到期时如何处理 |
| checkpoint-grace-boundary | 494 | 对比两种宽限期内的注销次数和顺序 |
| checkpoint-grace-flow | 493、494 | 将共享引用的逻辑释放计划转换为实际注销时间表 |
| checkpoint-tune-demo | 无 | 估算三种宽限期下的总成本 |
| checkpoint-tune-cost | 495 | 比较注销单价变化前后的最优宽限期 |
| checkpoint-tune-flow | 494、495 | 按所选宽限期回放事件并核对实际注销时刻 |
| checkpoint-backtest-demo | 无 | 预测复用间隔突然变长时的成本 |
| checkpoint-backtest-shift | 496 | 核对历史窗口和每批的零宽限期基线 |
| checkpoint-backtest-flow | 495、496 | 用上一批选出的宽限期评估下一批 |
| checkpoint-overrun-demo | 无 | 总体节省时哪段连续批次超支最多 |
| checkpoint-overrun-gap | 497 | 缺失批次如何改变有效区间 |
| checkpoint-overrun-flow | 496、497 | 用固定宽限期回测，再从结果流定位局部超支 |
| checkpoint-attribution-demo | 无 | 榜首金额为何超过区间净超支 |
| checkpoint-attribution-offset | 498 | 识别实际和基线同时多记的明细，再核对修正结果 |
| checkpoint-attribution-flow | 497、498 | 定位超支区间后按块核算榜首、其余超支和节省额 |
| checkpoint-leaveout-demo | 无 | 分别去掉一批，预测榜首变化 |
| checkpoint-leaveout-flip | 499 | 区分榜首换人和同一块的金额变化 |
| checkpoint-leaveout-flow | 498、499 | 从已核对的榜首和完整明细检查排名稳定性 |
| checkpoint-diagnose-demo | 无 | 总额不变时能否沿用旧版超支区间 |
| checkpoint-diagnose-revision | 500 | 汇总与明细版本不同时从头重试 |
| checkpoint-diagnose-flow | 497、498、499、500 | 在同一版账单上定位超支、核对归因并检验榜首 |
| checkpoint-verdict-demo | 无 | 榜首身份不变能否证明金额不变 |
| checkpoint-verdict-amount | 501 | 分别核验身份、金额和版本 |
| checkpoint-verdict-flow | 500、501 | 使用修订后的诊断结果审核模型断言 |
| checkpoint-refine-demo | 无 | 两个批次都没有明细，哪一个能按零贡献处理 |
| checkpoint-refine-partial | 502 | 一次查询部分完成，保留剩余断言的未知状态 |
| checkpoint-refine-flow | 501、502 | 先根据报告核验，再合并同版金额补查 |
| checkpoint-shards-demo | 无 | 收包数相同的两批能否都确认零贡献 |
| checkpoint-shards-repeat | 503 | 检查重投和旧版分片能否填补缺口 |
| checkpoint-shards-flow | 502、503 | 用完整分片的汇总结果核验榜首金额 |
| checkpoint-routes-demo | 无 | 覆盖总数正确时为何仍会重复和遗漏 |
| checkpoint-routes-overlap | 504 | 拦截同一分片内的前缀重叠，再验证修正后的清单 |
| checkpoint-routes-flow | 503、504 | 按验证通过的路由清单组装分片账单 |
| checkpoint-route-diff-demo | 无 | 分片集合不变时哪些键会换归属 |
| checkpoint-route-diff-split | 505 | 跳过纯拆分，再检查双向迁移的前缀与键数 |
| checkpoint-route-diff-flow | 504、505 | 分别验证两版清单，再比较相同键的分片归属 |
| checkpoint-volume-demo | 无 | 已知账单总数和迁移键数时，至少要移动多少张账单 |
| checkpoint-volume-tighten | 506 | 逐步加入前缀统计，检查迁移量上下界 |
| checkpoint-volume-flow | 505、506 | 用两版路由的差异和实际占用统计核算迁移量 |
| checkpoint-layout-demo | 无 | 总量正确时如何检查局部占用 |
| checkpoint-layout-forged | 507 | 拒绝违反嵌套统计的分布，再核验两份有效样例 |
| checkpoint-layout-flow | 506、507 | 分别验证达到迁移量下界和上界的候选分布 |
| checkpoint-construct-demo | 无 | 两批共享迁移目标时如何优先选择较小的键 |
| checkpoint-construct-order | 508 | 检查跨批分配与字典序 |
| checkpoint-construct-flow | 507、508 | 为上下界之间的迁移量生成样例并核验 |
| checkpoint-count-demo | 无 | 两批账单恰好迁移一张时有哪些组合 |
| checkpoint-count-batches | 509 | 核对跨批分配的方案数和总数 |
| checkpoint-count-flow | 508、509 | 找到方案最多的迁移量，再构造一份代表样例 |
| checkpoint-capacity-demo | 无 | 权重变化后容量 9 是否仍够用 |
| checkpoint-capacity-skew | 510 | 比较等权和权重比可达 3 时的最小容量 |
| checkpoint-capacity-flow | 509、510 | 从前缀统计得到方案数，再核验容量与风险上限 |
| checkpoint-binomial-demo | 无 | 五条回放记录是否覆盖五个预定编号 |
| checkpoint-binomial-late | 511 | 等待缺报补齐，避免重投导致提前裁决 |
| checkpoint-binomial-flow | 510、511 | 用独立回放检验等权模型给出的风险上界 |
| checkpoint-stops-demo | 无 | 两次检查共用历史时哪些告警会重叠 |
| checkpoint-stops-overlap | 512 | 比较首次告警概率与整体误报预算 |
| checkpoint-stops-flow | 511、512 | 从固定样本检验推导门槛，再核算多次检查的误报率 |
| checkpoint-calibrate-demo | 无 | 首个检查点预算太小时能否告警 |
| checkpoint-calibrate-carry | 513 | 累计预算不变时还能否使用先前的剩余额度 |
| checkpoint-calibrate-flow | 512、513 | 逐点复核已选门槛和降低一档后的误报率 |
| checkpoint-shift-demo | 无 | 哪些回放路径应计入延迟和成本 |
| checkpoint-shift-delay | 514 | 比较风险在检查当次和下一次升高的结果 |
| checkpoint-shift-flow | 513、514 | 固定校准后的门槛，再评估两种风险变化时点 |
| checkpoint-mixture-demo | 无 | 原本等权的场景在成功检出中是否仍等权 |
| checkpoint-mixture-delay | 515 | 区分检出延迟和平均回放成本的分母 |
| checkpoint-mixture-flow | 514、515 | 分别评估两个变化时点，再汇总场景指标 |
| checkpoint-decompose-demo | 无 | 各场景都更快时总体平均延迟为何仍可能增加 |
| checkpoint-decompose-reversal | 516 | 对比先换权重与先换指标的两条路径 |
| checkpoint-decompose-flow | 515、516 | 重新混合四组数据并核对两项贡献 |
| checkpoint-round-demo | 无 | 各项独立舍入后为什么与总量相差 0.01 |
| checkpoint-round-tie | 517 | 三项误差相同时按输入顺序分配尾差 |
| checkpoint-round-flow | 516、517 | 将含负贡献的精确分解转换为合计一致的报告 |
| checkpoint-precision-demo | 无 | 显示值等于阈值时，精确值是否可能已经越界 |
| checkpoint-precision-limit | 518 | 两位小数仍有歧义时暂缓展示 |
| checkpoint-precision-flow | 517、518 | 逐档平衡舍入并复核总量与贡献项上的判断 |
| checkpoint-explain-demo | 无 | 两条规则如何共同排除三档显示精度 |
| checkpoint-explain-greedy | 519 | 验证优先选择覆盖最多档位的规则可能多引证据 |
| checkpoint-explain-flow | 518、519 | 从渲染结果收集失真档位，允许三位后撤回失败解释 |
| checkpoint-proof-demo | 无 | 判断同档的其他证据能否弥补缺失记录 |
| checkpoint-proof-gap | 520 | 在未知档位之后找到确定反例 |
| checkpoint-proof-flow | 519、520 | 生成最短解释后逐次移除记录，复核原引用是否仍成立 |
| checkpoint-stamp-demo | 无 | 观察两份都有缺口的证据如何拼出通过结论 |
| checkpoint-stamp-busy | 521 | 写入期间跳过核验，预算耗尽后停止 |
| checkpoint-stamp-flow | 520、521 | 在两次取证之间切换版本，丢弃混读结论并重新核验 |
| checkpoint-join-demo | 无 | 预测重投通过记录后是否可以解除冲突 |
| checkpoint-join-replay | 522 | 比较两种分组方式下的冲突摘要 |
| checkpoint-join-flow | 521、522 | 旧版通过结果迟到时保留新版的证据不足结论 |
| checkpoint-origin-demo | 无 | 检查编号最小的两条记录能否证明冲突 |
| checkpoint-origin-split | 523 | 分片重投后找出跨分片的最小冲突对 |
| checkpoint-origin-flow | 522、523 | 只用保留的原始记录重建冲突及更新后的复核摘要 |
| checkpoint-omit-demo | 无 | 判断连续两次读取能否区分 |
| checkpoint-omit-repeat | 524 | 保留所有可行位置，排除一次漏记无法解释的差异 |
| checkpoint-omit-flow | 523、524 | 按冲突记录编号查轨迹，区分日志缺失与实际跳步 |
| checkpoint-tally-demo | 无 | 判断前两步计数能排除哪些解释 |
| checkpoint-tally-clash | 525 | 识别单次跳步或漏记都无法解释的计数 |
| checkpoint-tally-flow | 524、525 | 对齐重复读取事件，再用两次采样缩小跳步范围 |
| checkpoint-batchcut-demo | 无 | 比较跳步和仅漏记在同一采样点的读数 |
| checkpoint-batchcut-sparse | 526 | 判断历史采样点是否足以拆分候选区间 |
| checkpoint-batchcut-flow | 525、526 | 根据首次核验结果安排查询，再用查到的计数复核 |
| checkpoint-dropcut-demo | 无 | 比较两次查询共用节点和分开存放的风险 |
| checkpoint-dropcut-tail | 527 | 检查等效查询在不同节点上能否互为备份 |
| checkpoint-dropcut-flow | 526、527 | 用同一批查询评估两种归档布局的单节点故障影响 |
| checkpoint-outage-demo | 无 | 判断响应条数是否足以证明记录完整 |
| checkpoint-outage-duplicate | 528 | 拒绝用重复响应补齐缺失读数 |
| checkpoint-outage-flow | 527、528 | 对比同一节点离线时两组读数能否达到最坏上界 |
| checkpoint-suspect-demo | 无 | 两个节点的读数冲突时能否判定故障归属 |
| checkpoint-suspect-group | 529 | 观察读数相同但所属节点变化时的候选差异 |
| checkpoint-suspect-flow | 528、529 | 分别模拟候选节点离线，复核剩余证据与解释数 |
| checkpoint-dispute-demo | 无 | 比较两个前缀能否区分所有候选解释 |
| checkpoint-dispute-source | 530 | 拒绝依赖原归档的镜像和无法保证区分的查询 |
| checkpoint-dispute-flow | 529、530 | 从候选节点规划独立查询，给出每种读数对应的复查对象 |
| checkpoint-lineage-demo | 无 | 比较两条路径汇合和上游回指的区别 |
| checkpoint-lineage-cycle | 531 | 共享来源改为循环引用后拒绝采信 |
| checkpoint-lineage-flow | 530、531 | 规划独立查询后检查镜像是否转向原归档节点 |
| checkpoint-cluster-demo | 无 | 新增一条支持意见，支持票为什么反而减少 |
| checkpoint-cluster-bridge | 532 | 合并两个支持组，随后处理组内反对意见 |
| checkpoint-cluster-flow | 531、532 | 仅用通过来源核验的响应建立关联 |
| checkpoint-unlink-demo | 无 | 预测撤回共同来源后冲突组如何拆分 |
| checkpoint-unlink-repeat | 533 | 重复撤回同一记录，检查逆序补回顺序和统计点 |
| checkpoint-unlink-flow | 532、533 | 逐条撤回内容相同的两份响应，观察冲突何时消失 |
| checkpoint-lapse-demo | 无 | 恢复期限与新冲突同时到达，报告能展示多久 |
| checkpoint-lapse-boundary | 534 | 合并相接的暂停区间，避免同批中间状态重置等待 |
| checkpoint-lapse-flow | 532–534 | 从撤回历史还原计票变化，计算报告可展示的时间 |
| checkpoint-exposure-demo | 无 | 检查同一读者的多个页面会多算多少时长 |
| checkpoint-exposure-tabs | 535 | 去重重叠页面，处理同一时刻的读者进出 |
| checkpoint-exposure-flow | 534、535 | 以暂停区间筛选展示记录，找出首次人数峰值 |
| checkpoint-censor-demo | 无 | 判断两份关闭记录共同允许的时刻 |
| checkpoint-censor-clash | 536 | 关闭窗口冲突时阻止统计 |
| checkpoint-censor-flow | 535、536 | 按页面收窄时间范围，再按读者去重计算上下界 |
| checkpoint-peakset-demo | 无 | 比较两对页面分别重叠时的首次峰值 |
| checkpoint-peakset-gap | 537 | 用两次统计覆盖跨度极大的关闭窗口 |
| checkpoint-peakset-flow | 535–537 | 对比峰值人数上下界和首次峰值时刻集合 |
| checkpoint-peakmass-demo | 无 | 代表时刻数量与原始取值数量有何区别 |
| checkpoint-peakmass-hole | 538 | 识别样本总数正确但有重复和缺失的组合 |
| checkpoint-peakmass-flow | 535、537、538 | 收集实际统计器的输入和输出，计算各首次峰值时刻的概率 |
| checkpoint-peakgrid-demo | 无 | 从已收样本反推计划会漏掉什么 |
| checkpoint-peakgrid-axis | 539 | 定位整类缺失时最先需要补算的组合 |
| checkpoint-peakgrid-flow | 538、539 | 从内存归档逐次补齐样本，确认完整后重新加权 |
| checkpoint-peakrange-demo | 无 | 尚无命中时能否断言概率为零 |
| checkpoint-peakrange-none | 540 | 将无影响作为已确认的目标结果 |
| checkpoint-peakrange-flow | 539、540 | 定位遗漏组合，观察每次补算后的概率范围 |
| checkpoint-peakrank-demo | 无 | 未命中的样本能否缩小概率区间 |
| checkpoint-peakrank-tie | 541 | 跳过已确认组合，按代表时刻打破权重平局 |
| checkpoint-peakrank-flow | 540、541 | 按预算补算两组样本，核对区间宽度的变化 |
| checkpoint-peakstop-demo | 无 | 概率区间内的分数是否都能达到 |
| checkpoint-peakstop-hole | 542 | 不读取样本就排除无法凑出的权重 |
| checkpoint-peakstop-flow | 541、542 | 按权重排序后逐项复核，结论确定就停止 |
| checkpoint-peakproof-demo | 无 | 一条实测命中能否证明最终概率 |
| checkpoint-peakproof-tie | 543 | 多种组合都能支持报告时按计划顺序决定取舍 |
| checkpoint-peakproof-flow | 542、543 | 预算耗尽后只补全未查部分，说明判断为何仍会改变 |
| checkpoint-peakmust-demo | 无 | 同权重组合可以互换时，示例能证明什么 |
| checkpoint-peakmust-pair | 544 | 区分无解和每一项都能替换 |
| checkpoint-peakmust-flow | 543、544 | 比较一个支持示例与所有支持假设共有的条件 |
| checkpoint-peakcore-demo | 无 | 单条证据可行时为何仍需联合复核 |
| checkpoint-peakcore-order | 545 | 比较不可再删与条数最少的区别 |
| checkpoint-peakcore-flow | 544、545 | 每次试删后重新计算剩余权重的可行性 |
| checkpoint-peakplan-demo | 无 | 逐次挑最便宜的证据能否节省总费用 |
| checkpoint-peakplan-tie | 546 | 总费用相同时优先复查更少的证据 |
| checkpoint-peakplan-flow | 545、546 | 重新提取剩余证据中的矛盾，比较覆盖多组矛盾的计划 |
| checkpoint-peakcost-demo | 无 | 多组矛盾共享证据时能否直接相加各组最低费用 |
| checkpoint-peakcost-overlap | 547 | 拒绝重复计算同一条证据费用的证明 |
| checkpoint-peakcost-flow | 546、547 | 对同一计划比较两份费用下界证明 |
| checkpoint-reprice-demo | 无 | 未选证据降价是否影响计划的最优性证明 |
| checkpoint-reprice-recover | 548 | 两个编号同时超额后分批修复 |
| checkpoint-reprice-flow | 547、548 | 逐批对照完整核验和增量判断 |
| checkpoint-rescale-demo | 无 | 共享编号的新报价能允许份额放大多少 |
| checkpoint-rescale-tight | 549 | 识别限制缩放的编号，比较等比调整与重新分配 |
| checkpoint-rescale-flow | 547–549 | 发现旧下界不足，调整份额后重新核验最优性 |
| checkpoint-rebalance-demo | 无 | 把第一对分满后会挡住哪些分配 |
| checkpoint-rebalance-reroute | 550 | 撤回部分份额，让两侧额度都得到利用 |
| checkpoint-rebalance-flow | 547、549、550 | 比较等比缩放和重新分配，再核验新证明 |
| checkpoint-cut-demo | 无 | 两侧同价时如何选择复查对象 |
| checkpoint-cut-gap | 551 | 沿增广路径发现当前下界无法达到 |
| checkpoint-cut-flow | 547、550、551 | 从最优份额恢复计划并独立核验 |
| checkpoint-roles-demo | 无 | 同价时本次选中的证据是否必查 |
| checkpoint-roles-chain | 552 | 追踪零份额矛盾对如何影响其他证据 |
| checkpoint-roles-flow | 551、552 | 对照本次计划与所有最低费用计划的共同选择 |
| checkpoint-pins-demo | 无 | 跳过便宜的证据会怎样影响预算 |
| checkpoint-pins-budget | 553 | 拒绝超支并检查调整后的要求 |
| checkpoint-pins-flow | 552、553 | 判断可单独跳过的证据能否一起跳过 |
| checkpoint-chain-demo | 无 | 识别由预算强制跳过的证据 |
| checkpoint-chain-tie | 554 | 从两条同长冲突链中选出稳定的解释 |
| checkpoint-chain-flow | 553、554 | 核对计划与解释，要求变更后重新判断 |
| checkpoint-relief-demo | 无 | 消除第一条冲突后还可能剩下什么 |
| checkpoint-relief-overlap | 555 | 区分同一编号上的复查和保留要求 |
| checkpoint-relief-flow | 554、555 | 逐项试算并只向用户提出可行建议 |
| checkpoint-penalty-demo | 无 | 比较撤回一项与两项的影响 |
| checkpoint-penalty-locked | 556 | 保护指定要求并识别限制内无解 |
| checkpoint-penalty-flow | 554、556 | 使用同一份证明比较不同条数限制下的建议 |
| checkpoint-meter-demo | 无 | 余额为零时哪些查询仍可继续 |
| checkpoint-meter-cache | 557 | 缓存可行结果，正确保留空建议 |
| checkpoint-meter-flow | 556、557 | 比较一次与两次试算能支持的结论 |
| checkpoint-prefix-demo | 无 | 记录里有答案时为何还要核对顺序 |
| checkpoint-prefix-drift | 558 | 拒绝偏离历史的查询，保留新额度 |
| checkpoint-prefix-flow | 557、558 | 回放已有冲突后只计量新增试算 |
| checkpoint-record-demo | 无 | 识别中断前需要回放的逻辑查询 |
| checkpoint-record-failure | 559 | 追加失败时阻止结果交付 |
| checkpoint-record-flow | 557、558、559 | 记录缓存命中，耗尽额度后回放并继续试算 |
| checkpoint-extend-demo | 无 | 相同内容出现在新位置时是否追加 |
| checkpoint-extend-conflict | 560 | 参数一致但结果变化时拒绝追加 |
| checkpoint-extend-flow | 558、559、560 | 连续两次恢复，复用中断前已提交的新记录 |
| checkpoint-intern-demo | 无 | 比较首次位置与最近一次位置 |
| checkpoint-intern-drift | 561 | 拒绝同版结果变化并保留待写位置 |
| checkpoint-intern-flow | 560、561 | 接续旧日志并引用跨轮次的完整记录 |
| checkpoint-expand-demo | 无 | 区分完整记录的序号与逻辑位置 |
| checkpoint-expand-indirect | 562 | 拒绝间接引用并保留未读尾部 |
| checkpoint-expand-flow | 561、562 | 比较压缩前后每次查询的顺序与结果 |
| checkpoint-relocate-demo | 无 | 判断哪些引用需要改写成完整记录 |
| checkpoint-relocate-collision | 563 | 识别新旧位置相同却指向不同记录的情况 |
| checkpoint-relocate-flow | 562、563 | 独立展开重定位后的片段并核对回查次数 |
| checkpoint-splice-demo | 无 | 相同的引用数字是否表示同一次查询 |
| checkpoint-splice-conflict | 564 | 在重叠区定位首处内容冲突 |
| checkpoint-splice-flow | 562、563、564 | 截取并重新拼接日志，解码核对原始顺序 |
| checkpoint-stage-demo | 无 | 收齐预期行数后还需确认什么 |
| checkpoint-stage-late | 565 | 尾部读取失败时丢弃暂存内容 |
| checkpoint-stage-flow | 564、565 | 拼接冲突后保留旧日志，修正后再发布 |
| checkpoint-triage-demo | 无 | 两个超时为何可能需要不同处理 |
| checkpoint-triage-pair | 566 | 用清理状态区分结构相同的异常组 |
| checkpoint-triage-flow | 565、566 | 从暂存失败中定位嵌套异常并检查重试建议 |
| checkpoint-amplify-demo | 无 | 两个分片同时超时能否都重试 |
| checkpoint-amplify-expiry | 567 | 观察初始请求与重试独立过期 |
| checkpoint-amplify-flow | 566、567 | 将异常处理建议交给共享窗口判断 |
| checkpoint-forecast-demo | 无 | 观察可放行时段为何会中断又恢复 |
| checkpoint-forecast-tie | 568 | 同时处理两类事件的过期，避免拆分连续区间 |
| checkpoint-forecast-flow | 567、568 | 从同一份历史独立试算多个时刻并核对预测 |
| checkpoint-burst-demo | 无 | 判断一次放行会影响哪些后续时段 |
| checkpoint-burst-batch | 569 | 将同一毫秒释放的多个名额合并使用 |
| checkpoint-burst-flow | 567、568、569 | 对比独立预测与同一时间线上的实际放行决定 |
| checkpoint-deadline-demo | 无 | 比较输入顺序和截止顺序对按时重试数的影响 |
| checkpoint-deadline-tie | 570 | 排除已过期分片，同一截止时刻按编号选择 |
| checkpoint-deadline-flow | 569、570 | 将共享窗口提供的四个名额分配给五个分片 |
| checkpoint-overload-demo | 无 | 为何总名额充足仍有分片赶不上 |
| checkpoint-overload-split | 571 | 比较两个分离的拥挤区间与整体缺口 |
| checkpoint-overload-flow | 570、571 | 用名额缺口核对当前计划能否再改进 |
| checkpoint-deficit-demo | 无 | 比较首尾分别计算与合并计算的缺口 |
| checkpoint-deficit-merge | 572 | 中间批次满载时合并等效证据 |
| checkpoint-deficit-flow | 570、571、572 | 用多段证据解释单区间未能覆盖的缺口 |
| checkpoint-certify-demo | 无 | 为什么缺口总和相等仍可能无法证明最优 |
| checkpoint-certify-duplicate | 573 | 拒绝重复计算同一区间的证明 |
| checkpoint-certify-flow | 570、572、573 | 对同一份计划分别核验部分证据和完整证据 |
| checkpoint-marginal-demo | 无 | 等待者无法直接使用新名额时能否受益 |
| checkpoint-marginal-backward | 574 | 提前两个分片，为末批腾出名额 |
| checkpoint-marginal-flow | 573、574 | 先核验原计划最优，再比较不同批次扩容效果 |
| checkpoint-joint-demo | 无 | 两个扩容方案都需要同一分片让位 |
| checkpoint-joint-reroute | 575 | 调整先前选择，给受限分片留出名额 |
| checkpoint-joint-flow | 574、575 | 对比单独扩容与联合扩容的实际收益 |
| checkpoint-rollout-demo | 无 | 两个满员批次能否逐条互换分片 |
| checkpoint-rollout-cycle | 576 | 先让空位经过交换环，再接纳等待者 |
| checkpoint-rollout-flow | 575、576 | 将联合扩容计划转化为逐步可行的换位顺序 |
| checkpoint-buffer-demo | 无 | 两个交换环能否共用一个空位 |
| checkpoint-buffer-isolated | 577 | 识别无法传递给满员批次的空位 |
| checkpoint-buffer-flow | 576、577 | 比较借用前后的切换顺序并核对归还位置 |
| checkpoint-return-demo | 无 | 两轮交换之间的空位能否归还 |
| checkpoint-return-reuse | 578 | 识别从未用到和后续仍需复用的名额 |
| checkpoint-return-flow | 576、577、578 | 从借用方案和切换顺序推导最早归还步骤 |
| checkpoint-rollback-demo | 无 | 提前归还会阻碍哪一步撤销 |
| checkpoint-rollback-merge | 579 | 合并一次确认覆盖的多条归还记录 |
| checkpoint-rollback-flow | 578、579 | 比较只考虑正向执行与保留回滚能力的归还计划 |
| checkpoint-rent-demo | 无 | 比较早写一次和等两批一起写的等待成本 |
| checkpoint-rent-tie | 580 | 两个方案同价时确定写入顺序 |
| checkpoint-rent-flow | 579、580 | 用选出的检查点生成可回滚的归还计划 |
| checkpoint-blackout-demo | 无 | 推算连续失败后第一批名额的归还时间 |
| checkpoint-blackout-pair | 581 | 比较连续两次失败对各批次的影响 |
| checkpoint-blackout-flow | 580、581 | 在正常最优计划上推演单次故障，区分原有成本与新增成本 |
| checkpoint-tolerance-demo | 无 | 根据等待预算判断可承诺的连续失败次数 |
| checkpoint-tolerance-boundary | 582 | 区分恰好用完预算与超预算 |
| checkpoint-tolerance-flow | 581、582 | 复核容忍上限，比较最早反例和最坏损失 |
| checkpoint-harden-demo | 无 | 找出两段超预算故障的共同写入点 |
| checkpoint-harden-empty | 583 | 判断平时无名额归还的检查点是否值得加固 |
| checkpoint-harden-flow | 582、583 | 找出最早反例，再用一次加固阻断多个故障区间 |
| checkpoint-tariff-demo | 无 | 比较加固中间一步和两端各一步的报价 |
| checkpoint-tariff-unavailable | 584 | 识别无法靠加固满足的等待预算 |
| checkpoint-tariff-flow | 583、584 | 对比最少次数与最低费用两种加固方案 |
| checkpoint-options-demo | 无 | 判断默认展示的方案是否有同价替代 |
| checkpoint-options-residue | 585 | 检查余数为 1 时是否仍有多种方案 |
| checkpoint-options-flow | 584、585 | 对照默认方案与全部最低费用方案的计数 |
| checkpoint-essential-demo | 无 | 找出两套最优方案的共同依赖 |
| checkpoint-essential-free | 586 | 区分免费可选、无法加固和费用过高的检查点 |
| checkpoint-essential-flow | 585、586 | 当方案数取余为 0 时识别必选点 |
| checkpoint-withdraw-demo | 无 | 区分替代方案总费用与增量 |
| checkpoint-withdraw-split | 587 | 用两个加固点共同替代撤回的报价 |
| checkpoint-withdraw-flow | 586、587 | 区分涨价后可替代和完全不可替代的必选点 |
| checkpoint-bundle-demo | 无 | 判断两份同价报价一起撤回的影响 |
| checkpoint-bundle-repeat | 588 | 穿插无解查询，检查重复查询的结果是否一致 |
| checkpoint-bundle-flow | 587、588 | 核对单点结果，再比较联合撤回与逐份撤回的代价 |
| checkpoint-frontier-demo | 无 | 判断合并风险区间会丢失哪些信息 |
| checkpoint-frontier-overlap | 589 | 保留共享端点的两个极小风险区间 |
| checkpoint-frontier-flow | 588、589 | 用报价索引找出撤回后无解的极小区间 |
| checkpoint-omission-demo | 无 | 寻找两段已报风险之间可能遗漏的组合 |
| checkpoint-omission-middle | 590 | 拒绝每条增量正确但遗漏中间区间的报告 |
| checkpoint-omission-flow | 589、590 | 对比完整扫描结果与删除首条后的核验结论 |
| checkpoint-witness-demo | 无 | 判断部分重叠的风险记录能否作为证据 |
| checkpoint-witness-overlap | 591 | 筛选完整包含的证据并处理同价记录 |
| checkpoint-witness-flow | 590、591 | 核验清单后建立索引，区分无解证据与费用下界 |
| checkpoint-recap-demo | 无 | 判断放宽费用上限后能否保证安全 |
| checkpoint-recap-gap | 592 | 处理报价间隙和恰好达到上限的精确增量 |
| checkpoint-recap-flow | 591、592 | 复用同一索引，区分有风险、待确认和无解 |
| checkpoint-bisect-demo | 无 | 判断中间范围的结果可以推及哪些范围 |
| checkpoint-bisect-partial | 593 | 一次补查后保留无法判断的区间 |
| checkpoint-bisect-flow | 592、593 | 先用旧证据确定首尾，再补查中间的未知范围 |
| checkpoint-reprobe-demo | 无 | 计算重复投递后的剩余预算 |
| checkpoint-reprobe-conflict | 594 | 拒绝结论相同但精确增量矛盾的回执 |
| checkpoint-reprobe-flow | 593、594 | 回放中断前的查询和重复回执，定位下一次补查 |
| checkpoint-inflight-demo | 无 | 判断状态查询超时后能否释放预留预算 |
| checkpoint-inflight-unknown | 595 | 受理状态未知时保留预算并等待 |
| checkpoint-inflight-flow | 594、595 | 模拟补入无解回执后再次中断，核对预算和对账次数 |
| checkpoint-cas-demo | 无 | 判断旧建议能否套用新版本号 |
| checkpoint-cas-replaced | 596 | 下标相同但幂等键变化时退出旧任务 |
| checkpoint-cas-flow | 595、596 | 版本冲突后重读日志，将追加回执改为清理意图 |
| checkpoint-ambiguous-demo | 无 | 判断后续版本能否证明本次写入成功 |
| checkpoint-ambiguous-peer | 597 | 识别其他执行者提交的相同业务动作 |
| checkpoint-ambiguous-flow | 596、597 | 模拟提交后响应丢失，审计补齐后确认结果 |
| checkpoint-corroborate-demo | 无 | 寻找能同时解释两处冲突的来源 |
| checkpoint-corroborate-duplicate | 598 | 识别同一来源的重复投递 |
| checkpoint-corroborate-flow | 597、598 | 用另一版本的冲突缩小范围，重新查证超时提交 |
| checkpoint-consensus-demo | 无 | 提交者身份有争议时能否排除目标尝试 |
| checkpoint-consensus-minority | 599 | 多数解释支持成功时检查其余解释 |
| checkpoint-consensus-flow | 598、599 | 共同记录为空时用原始报告判断目标尝试的结果 |
| checkpoint-brief-demo | 无 | 判断逐行删除能否保证引用最少 |
| checkpoint-brief-unknown | 600 | 全量结论未知时停止挑选证据 |
| checkpoint-brief-flow | 599、600 | 比较两行和三行证明，保留最短引用 |
| checkpoint-rebind-demo | 无 | 区分同一来源的重复投递与其他来源的相同载荷 |
| checkpoint-rebind-drift | 601 | 拒绝复用来源投递次数发生变化的报告 |
| checkpoint-rebind-flow | 600、601 | 将最短证明中的原始引用映射到重排后的行号 |
| checkpoint-pages-demo | 无 | 比较读满一批和按引用分批的页数 |
| checkpoint-pages-blocked | 602 | 避免请求跨过禁读页 |
| checkpoint-pages-flow | 601、602 | 根据重排后的行号规划分页请求 |
| checkpoint-preflight-demo | 无 | 第二批违规时能否先发出第一批 |
| checkpoint-preflight-denied | 603 | 拒绝跨过禁读页的整份计划，确认读取次数为零 |
| checkpoint-preflight-flow | 602、603 | 按当前权限核验计划，再依次模拟读取并取得票号 |
| checkpoint-pagegap-demo | 无 | 回执数量与请求页数相同时判断是否收齐 |
| checkpoint-pagegap-stale | 604 | 拒绝收齐后到达的旧快照回执 |
| checkpoint-pagegap-flow | 603、604 | 按实际票号归集乱序回执，定位重复投递掩盖的缺页 |
| checkpoint-impact-demo | 无 | 从缺页区间判断哪些页含有引用 |
| checkpoint-impact-shared | 605 | 合并同页补读需求，区分共用缓存引用的不同页 |
| checkpoint-impact-flow | 604、605 | 将整批缺页与引用映射关联，跳过无关缺页 |
| checkpoint-unlock-demo | 无 | 比较单页收益与两页组合的收益 |
| checkpoint-unlock-pair | 606 | 找出单独补读都不得分的最优组合 |
| checkpoint-unlock-flow | 605、606 | 结合待补页和已就绪引用计算可核验结论的总权重 |
| checkpoint-resilient-demo | 无 | 判断同票号故障影响的页数 |
| checkpoint-resilient-shared | 607 | 在单页收益相同时分散票号风险 |
| checkpoint-resilient-flow | 606、607 | 比较两种选页计划的全成功分和保底分 |
| checkpoint-guarantee-demo | 无 | 总分有保障时能否承诺某条结论始终可核验 |
| checkpoint-guarantee-alternatives | 608 | 检查备用证据组能否绕开故障票号 |
| checkpoint-guarantee-flow | 607、608 | 按保底方案选页后逐条检查材料可用性 |
| checkpoint-faultset-demo | 无 | 推演三套材料两两共享票号的情况 |
| checkpoint-faultset-greedy | 609 | 检查优先选影响范围最大的票号会不会多选 |
| checkpoint-faultset-flow | 608、609 | 用同一条结论对比单票保障与多票故障 |
| checkpoint-claimdeps-demo | 无 | 区分超时日志、网络探测和综合诊断的依据 |
| checkpoint-claimdeps-cycle | 610 | 拒绝两条材料齐备却互为依据的结论 |
| checkpoint-claimdeps-flow | 609、610 | 追溯探测票号故障对综合诊断的影响 |
| checkpoint-claimscope-demo | 无 | 区分综合诊断和单独请求的日志 |
| checkpoint-claimscope-remap | 611 | 核对报告新编号和拒绝记录旧编号 |
| checkpoint-claimscope-flow | 610、611 | 暂缓综合诊断，保留日志及其时间依据 |
| checkpoint-claimdiff-demo | 无 | 判断相同行号是否指向同一份探测记录 |
| checkpoint-claimdiff-replace | 612 | 追踪探测替换后需要复核的结论 |
| checkpoint-claimdiff-flow | 611、612 | 比较两次裁剪结果，排除行号移动造成的误报 |
| checkpoint-claimwaves-demo | 无 | 判断空闲名额能否用于尚未就绪的诊断 |
| checkpoint-claimwaves-barrier | 613 | 在批次之间更新依赖并重新排序 |
| checkpoint-claimwaves-flow | 612、613 | 从报告差异生成复核批次，沿用未变日志 |
| checkpoint-claimrun-demo | 无 | 比较探测未通过与探测回执缺失 |
| checkpoint-claimrun-duplicate | 614 | 拒绝重复回执并停止后续送审 |
| checkpoint-claimrun-flow | 613、614 | 按计划分批执行，跳过受阻诊断并继续复核独立观察 |
| checkpoint-claimwhy-demo | 无 | 判断被跳过的观察是否各有独立的失败来源 |
| checkpoint-claimwhy-merge | 615 | 合并两个分支的失败样本，避免重复计数 |
| checkpoint-claimwhy-flow | 614、615 | 从复核结果追溯三个跳过项的共同来源 |
| checkpoint-claimresume-demo | 无 | 判断重复回执能否补齐两条观察 |
| checkpoint-claimresume-replay | 616 | 避免重复投递导致诊断提前送审 |
| checkpoint-claimresume-flow | 615、616 | 核对报告未展示的第三个失败点是否已通过补审 |
| checkpoint-claimstate-demo | 无 | 判断旧报告能否采用后来的通过结果 |
| checkpoint-claimstate-skew | 617 | 拒绝缺少末条送审名单的记录 |
| checkpoint-claimstate-flow | 616、617 | 在重复回执前后乱序查询观察和诊断的状态 |
| checkpoint-claimwindow-demo | 无 | 判断两行状态能否同时成立 |
| checkpoint-claimwindow-mixed | 618 | 识别各行单独有效但没有共同历史时点的报告 |
| checkpoint-claimwindow-flow | 617、618 | 从历史查询中保留所有符合报告的相邻时点 |
| checkpoint-claimclash-demo | 无 | 判断最少引用几行可以证明报告存在矛盾 |
| checkpoint-claimclash-order | 619 | 比较冲突发现顺序和行号字典序 |
| checkpoint-claimclash-flow | 618、619 | 逐行反查状态区间，定位从未成立的观察 |
| checkpoint-claimrepair-demo | 无 | 比较一条探测与两条同源日志的费用 |
| checkpoint-claimrepair-shared | 620 | 合并同源费用并保留每个待复核行号 |
| checkpoint-claimrepair-flow | 619、620 | 从最小冲突回到完整报告，确定复核范围 |
| checkpoint-claimgate-demo | 无 | 区分允许展示的行与实际读取的页面 |
| checkpoint-claimgate-neighbor | 621 | 同页有未授权行时拒绝整份计划 |
| checkpoint-claimgate-flow | 620、621 | 将同一来源的复核计划拆成两页只读请求 |
| checkpoint-claimread-demo | 无 | 判断版本不同的页面能否合并 |
| checkpoint-claimread-drift | 622 | 第二页版本变化时拒绝整批结果 |
| checkpoint-claimread-flow | 621、622 | 从授权请求读取完整页面，只交付待复核行 |
| checkpoint-claimmerge-demo | 无 | 判断探测更新后哪些旧状态仍需核对 |
| checkpoint-claimmerge-stale | 623 | 拒绝沿用已失效的跳过原因 |
| checkpoint-claimmerge-flow | 622、623 | 将按页返回的三行归并为两条结论 |
| checkpoint-claimproof-demo | 无 | 判断批内短暂匹配能否作为报告依据 |
| checkpoint-claimproof-atomic | 624 | 排除从未提交的中间状态 |
| checkpoint-claimproof-flow | 623、624 | 合并复核结果后定位全部历史匹配区间 |
| checkpoint-claimfresh-demo | 无 | 找出报告匹配期间的采样缺口 |
| checkpoint-claimfresh-gap | 625 | 采样中断后重新计算连续覆盖时长 |
| checkpoint-claimfresh-flow | 624、625 | 综合历史回放和两路证据，核对连续时长门槛 |
| checkpoint-claimfinal-demo | 无 | 判断同源超时日志能否独立支持诊断 |
| checkpoint-claimfinal-restricted | 626 | 遇到不可披露的反证时暂缓报告 |
| checkpoint-claimfinal-flow | 623、624、625、626 | 合并复核结果、回放历史、检查时效并给出带引用的只读诊断 |

### 让诊断报告遵循回答偏好

运行 `python -m agent_lab practice local-demo`。270 使用固定的双语模板和 LAB-04 的示例引用，
无需接入翻译服务。用 `python -m agent_lab 270` 独立验收，再对比 `local-list` 与 `local-short`。
补全 261 后，依次运行 `local-turn`、`local-next`、`local-web`，检查格式变化时
“疑似”和原始证据编号是否仍在。整篇切换语言是本练习的教学选择。

运行 `python -m agent_lab practice local-fit-demo`，再用 `python -m agent_lab 271` 单练。
对比 `local-fit-exact` 和 `local-fit-table`，预算仅计算正文，终端的字节统计行不计入。
在 `local-fit-cover` 里，先圈出结论已经引用的编号，再判断哪些细节能增加证据覆盖。
这里模拟消息通道的字节上限，模型的 token 预算需要单独计算。

运行 `python -m agent_lab practice local-pages-demo`，再用 `python -m agent_lab 272` 独立验收。
这次用户要求保留全部已选内容，允许分条发送。对比 `local-pages-two` 和 `local-pages-three`，
检查每页能否独立说明结论与限制。运行时先校验整批消息，再在终端展示，不连接外部通道。

运行 `python -m agent_lab practice local-route-demo`，再用 `python -m agent_lab 273` 独立验收。
单练用脚本模拟规划器，联调时调用 271 和 272。比较 `local-route-pages` 与 `local-route-summary`，
再对照 `local-route-ask`。试算的中间页面不会展示给用户，最终只输出选定方案或澄清提示。

运行 `python -m agent_lab practice local-reply-demo`，用 `python -m agent_lab 274` 独立验收。
场景从已发出的追问开始，使用预先标注的选项，不解析自然语言。假设每条 101 字节是通道硬限制，
最多两条是用户原先的偏好。对比 `local-reply-summary` 与 `local-reply-full`，观察本次临时授权
如何改变 273 的规划结果。再试 `local-reply-changed`，检查旧版回复是否会触发新报告发送。

运行 `python -m agent_lab practice local-batch-demo`，再用 `python -m agent_lab 275` 单练。
把用户提交顺序和消息到达顺序分成两列，比较 `local-batch-gap` 与 `local-batch-cancel`。
练习假设发送前已知本批回复总数，取消后需要重新发起问题。联调时用 `local-batch-resume`
和 `local-batch-stop` 对比哪些回复能进入报告规划。这里不处理发送后的撤回。

运行 `python -m agent_lab practice local-seal-demo`，再用 `python -m agent_lab 276` 单练。
比较 `local-seal-open`、`local-seal-empty` 和 `local-seal-ready`，说明为什么三者都没有
待补取区间，却只有最后一种能进入内容核对。结束标记由模拟消息源提供，运行时只打印补取计划。

运行 `python -m agent_lab practice local-refill-demo`，再用 `python -m agent_lab 277` 单练。
本题把单批缺号限制在 20 个以内。先按请求次数比较方案，再按重读条数比较。
联调 `local-refill-review` 时，运行时先验证整批计划，再从内存档案读取回复。
观察为什么第 3 条可能出现两次，以及只看补取前的消息会遗漏哪项用户选择。

运行 `python -m agent_lab practice local-check-demo`，用 `python -m agent_lab 278` 独立验收。
本题固定使用 277 中的补取区间 [2,4]。分别画出缓存与回包的序号，比较 `local-check-hole`
和 `local-check-drift`。前者需要判断消息源是否履行完整性承诺，后者需要检查重读内容。
联调 `local-check-review` 时，275 只接收通过核验的回包与原缓存。

运行 `python -m agent_lab practice local-collect-demo`，再用 `python -m agent_lab 279` 单练。
联调时每次只能读取一条，最多两次。对比 `local-collect-early` 与 `local-collect-late`
的读取次数。两种情况都暂停交付，已发生的读取仍然计费。最后运行 `local-collect-review`，
观察补回的取消回复如何影响最终判断。全部数据来自内存脚本。

运行 `python -m agent_lab practice local-send-demo`，再用 `python -m agent_lab 280` 单练。
单练使用三条样例正文。联调 `local-send-flow` 与 `local-send-race` 时，第 2 条补回的回复
改为同意全文，随后按第 4 版报告分页。比较确认页数与尝试次数。终端仅展示已确认的正文。
这里假设模拟通道能在发送时原子核对版本和授权，不连接外部服务，也无法撤回已送达页面。

运行 `python -m agent_lab practice local-locate-demo`，用 `python -m agent_lab 281` 单练。
比较 `local-locate-missing` 和 `local-locate-unsent` 的确认页数与结论。两者都不能推进页码，
但只有一种证明原页没有发送。联调 `local-locate-flow` 时沿用原交付编号，仅查询，不补发或续发。

运行 `python -m agent_lab practice local-resume-demo`，再用 `python -m agent_lab 282` 独立验收。
对比 `local-resume-found` 和 `local-resume-unsent` 的首个续发页码。用 `local-resume-race`
检查途中停止时的累计进度。练习假设单个执行者使用固定报告快照，原发送已确定未生效时才可补发该页。

运行 `python -m agent_lab practice inbox-demo`，再用 `python -m agent_lab 283` 单练。
接收端沿用 281 的 PageKey。每个场景新建临时 SQLite 文件，预置第 1 页。
在 `inbox-race` 和 `inbox-conflict` 中，两个线程从屏障同时出发，各自开启写事务。
先拿到写锁的执行者可能不同，验收只要求恰好新增一页且保留胜者正文。
这里模拟接收端入库，不能据此推断外部通知只展示一次。

运行 `python -m agent_lab practice inbox-publish-demo`，再用 `python -m agent_lab 284` 单练。
对比 `inbox-publish-ready` 和 `inbox-publish-hole`，两者都有三行新版数据。
联调 `inbox-publish-flow` 时，独立读连接通过一条 JOIN 读取已发布页面。
练习假设发布请求给出的总页数可信，已发布页不可变，旧版数据暂不清理。

运行 `python -m agent_lab practice inbox-read-demo`，再用 `python -m agent_lab 285` 单练。
每轮读取都使用新连接，运行时保留可信书签。对比 `inbox-read-next` 与 `inbox-read-restart`，
记录每次返回的版本和页码。只有 `inbox-read-expired` 会模拟清理旧页，观察为何需要提示重新阅读。

运行 `python -m agent_lab practice inbox-focus-demo`，再用 `python -m agent_lab 286` 独立验收。
练习用结构化编号表达点名，假设历史已按用户和会话过滤。比较 `inbox-focus-next`、
`inbox-focus-break` 和 `inbox-focus-done`。本题只让紧邻的阅读轮次延续对话焦点，
不依据存储顺序猜测。联调 `inbox-focus-flow` 时检查 285 收到的交付编号和版本。

运行 `python -m agent_lab practice inbox-menu-demo`，再用 `python -m agent_lab 287` 单练。
比较 `inbox-menu-same` 和 `inbox-menu-grid`，找出能区分全部候选且披露成本最低的字段。
本题用模拟的可读书签清单过滤候选。成本是教学设定，阅读轮次比服务和日期更敏感。
联调 `inbox-menu-flow` 只展示选项，等待用户选择，不读取报告正文。

运行 `python -m agent_lab practice inbox-pick-demo`，再用 `python -m agent_lab 288` 独立验收。
把原菜单和当前可读清单并排写下，比较 `inbox-pick-reorder` 与 `inbox-pick-changed`。
联调 `inbox-pick-flow` 时，订单服务的磁盘报告从第二项变成第一项，用户仍在回答原菜单。
本题用结构化序号和模拟权限清单，假设本次读取期间权限不再变化。

运行 `python -m agent_lab practice inbox-text-demo`，再用 `python -m agent_lab 289` 单练。
本题只接受题卡列出的表达，其他说法需要追问。联调 `inbox-text-range` 和 `inbox-text-flow`
时，运行时提供原菜单编号，解析器只处理回复文本。比较识别出编号、选项仍然有效和实际读取这三个步骤。

运行 `python -m agent_lab practice inbox-chat-demo`，再用 `python -m agent_lab 290` 独立验收。
本组假设按顺序处理消息，每份菜单允许两次作答。对比 `inbox-chat-repeat` 和 `inbox-chat-limit`，
逐条记录消息编号、剩余机会和状态。联调 `inbox-chat-flow` 时检查重复选择是否导致再次读取正文。
去重记录仅保留在本次内存会话中。

运行 `python -m agent_lab practice inbox-restore-demo`，再用 `python -m agent_lab 291` 单练。
比较 `inbox-restore-done` 和 `inbox-restore-rollback` 的可见日志。场景关闭写连接再打开
只读连接模拟重启，日志来自临时 SQLite 样本。联调 `inbox-restore-flow` 时，恢复后的新动作
只在内存中执行，观察哪条消息真正调用了解析器。

运行 `python -m agent_lab practice inbox-append-demo`，再用 `python -m agent_lab 292` 单练。
比较 `inbox-append-repeat` 与 `inbox-append-stale`，区分已提交消息重放和基于旧状态的新决策。
联调 `inbox-append-flow` 时，两个线程各自打开 SQLite 写事务，先提交者胜出。
练习假设状态已由上游校验，提交顺序不代表用户发言顺序，也不赋予取消请求更高优先级。

运行 `python -m agent_lab practice inbox-retry-demo`，先预测两条回复最终会消耗几次机会。
用 `python -m agent_lab 293` 独立验收，再运行 `python -m agent_lab practice inbox-retry-limit`。
观察第一次提议、抢先提交和第二次提议。这里固定让另一个连接在首次写入前提交，便于反复调试。
最后跑 `inbox-retry-flow`，确认当前列表顺序反转后仍读到原第二项。提交与读页分开执行，
本题没有实现提交成功后进程崩溃时的补发。

### 把续读任务留给重启后的 Agent

运行 `python -m agent_lab practice outbox-demo`。试着只看 menu_log 里的“选第二项”，
能确定当时的报告版本和页码吗？LAB-294 假设上游已核对原菜单，交给你一个具体书签。
把它和选择日志写在同一笔事务里。先用 `python -m agent_lab 294` 单练，再联调 LAB-292。

用 `python -m agent_lab practice outbox-abort` 观察 SQLite 拒绝第二次写入时的结果。
触发器只中止当前语句，异常传回调用方后，事务上下文才会回滚前面的日志。
对比 `outbox-restart` 和 `outbox-replay`。练习通过关闭并重开连接模拟重启，
只验证待办持久化，尚未执行投递。每次练习结束会清理临时数据库。

运行 `python -m agent_lab practice outbox-send-demo`，观察接收端保存了几份正文。
用 `python -m agent_lab 295` 单练，再跑 `python -m agent_lab practice outbox-send-lost`。
画两列分别记录发送端待办数和接收端记录数。第一次超时后两边都是 1，为什么仍能再次投递？
最后跑 `outbox-send-flow`，核对菜单日志保留、待办清空、原页只收录一次。

本题用内存接收端模拟跨发送方重启保留的去重记录，两个回合分别打开 SQLite 连接。
假设访问权限仍有效，读页和删除待办各自使用短事务，发送时没有持有数据库写锁。
同一请求可能发出多次。练习没有模拟接收端丢失记录，也没有自动处理长期缺页或冲突。

### 读完正文到投递之间，谁还可以接收？

运行 `python -m agent_lab practice outbox-guard-demo`，再用 `python -m agent_lab 296` 单练。
联练时对比 `python -m agent_lab practice outbox-guard-renew` 和
`python -m agent_lab practice outbox-guard-regrant`。第 10 刻读取同一页，第 11 刻两份新快照都
到第 20 刻才过期。观察它们的授权代次，解释为何只有一个场景删除了待办。

本题假设运行时从可信上下文获得收件人，授权服务能区分连续续期和撤销再授权。
检查失败时运行时通过 DeliveryDenied 结束本轮，LAB-295 应原样传播异常。
拒绝后保留待办供后续处理。模拟只覆盖发送前的复核，无法消除复核到接收之间的时间差。

### 接收方保存前再检查一次

先跑 `python -m agent_lab practice receive-demo`，再补全 `python -m agent_lab 297`。
单题会用 SQLite 授权回调禁止拒绝路径访问 received。若遇到表访问错误，检查查询顺序。
用 `python -m agent_lab practice receive-repeat` 对比撤销前后的重投结果，再跑
`receive-race` 看两个写者各自收到什么。最后用 `receive-flow` 串联 LAB-296。

这里假设接收端持有权威授权表，撤销和收录争用同一个数据库的写锁。撤销先提交时，
后来的收录必须被拒绝。已经提交的历史记录不会自动删除。练习只限制接收端入库和回执，
无法收回已发送的字节，也没有模拟跨服务授权同步或用户打开已保存报告时的权限检查。

### 打开历史报告时再查询当前权限

运行 `python -m agent_lab practice receive-open-demo`。撤销已经提交，为什么原事务仍能看到
一条授权？SQLite 的 WAL 模式允许写入者在读者保留旧快照时提交。这里用两次读取模拟
错误复用事务，再开始新事务模拟下一次点击。每次真实点击都应单独建立读取快照。

用 `python -m agent_lab 298` 单练，再跑 `python -m agent_lab practice receive-open-snapshot`。
对比 `receive-open-retarget` 与 `receive-open-flow`。本题允许同一收件人重新获准后阅读
原页，但改授权到新版不会自动开放旧版。不可用时统一返回 None，空正文仍是一次成功读取。
验收检查查询次数和返回结果，还会在撤销后监测 SQLite 返回的文本，捕捉先取回原正文再过滤的错误。

### Agent 在回答前核对引用

先跑 `python -m agent_lab practice receive-quote-demo`，看一字之差如何改变诊断结论。
用 `python -m agent_lab 299` 独立验收，再跑 `python -m agent_lab practice receive-quote-flow`。
本轮 A、C 是同一页的两个别名，B 是另一页。三条引用只查两次，行号从 1 开始，空行占位。
模型只能提议别名和摘录。运行时以当前用户身份重新读取报告，核对行号后从原文组装输出。

对比 `receive-quote-unknown` 和 `receive-quote-revoke`。前者在预检时停止，后者读到第二页才
发现权限变化。两种情况返回相同提示，已读的第一条也不展示。这是本练习选择的整组拒绝规则。
全文逐行核对只能验证摘录出处，不能保证跨行上下文完整，也不能证明模型的归因正确。

### LAB-300 综合练习 · 数据库连不上，是策略拦截吗？

用户仍然禁止重启。先运行 `python -m agent_lab practice trace-proof-demo`，再补全
`python -m agent_lab 300`。用 `python -m agent_lab progress trace-proof-flow` 检查联练依赖。
从仓库根目录执行 `python -m agent_lab practice trace-proof-flow`，查看结论引用了哪些报告和行号。

| 阶段 | 你需要保证的行为 |
| --- | --- |
| 297 收录 | 由接收端核对授权，保存原始报告 |
| 298 打开 | 在新的只读事务里重新检查收件人和书签 |
| 299 核对 | 验证整批摘录，任何来源不可用时停止 |
| 300 归因 | 根据可信采集记录选择结论标签和最少引用，由运行时输出固定答复 |

建议把 `trace-proof-copy`、`trace-proof-flow`、`trace-proof-conflict` 的答案并排比较。先记录每条证据的
请求编号与原始采集器，再解释为什么增加一份报告可能改变结论。最后试 `trace-proof-revoked`，
确认没有输出部分证据。候选集及其采集元数据由练习固定，模型无权删除反证或自行标记来源。
这是用于练习证据选择的简化规则。真实诊断还要核对采集点、时间窗口和实际网络配置。

### 证据不足时，下一次工具调用值得做吗？

运行 `python -m agent_lab practice trace-plan-demo`。先写出每个候选的采集源和成本，
再试 `python -m agent_lab 301`。对比 `trace-plan-pair`、`trace-plan-tight` 和
`trace-plan-reuse`，解释为什么同样的预算在已有一份报告时可能足够。

最后运行 `python -m agent_lab practice trace-plan-flow`。第一次归因只看已有记录，
规划阶段用 target 表示检查可能补齐的证据。第二次归因只追加实际模拟回执。
这里假设工具目录可信，预算是一次规划的上限，练习没有连接真实工具或扣减持久化额度。

### 工具超时后，还要继续原计划吗？

先运行 `python -m agent_lab practice trace-run-demo`，再用 `python -m agent_lab 302` 单练。
联练前运行 `python -m agent_lab progress trace-run-fallback` 核对依赖。比较
`python -m agent_lab practice trace-run-timeout` 和 `python -m agent_lab practice trace-run-fallback`。
每轮记下已尝试的工具、收到的证据、剩余预算和下一份计划。

注意区分工具调用超时和报告中的连接超时。前者消耗一次检查额度，后者才是诊断证据。
再对比 `trace-run-confirm` 与 `trace-run-pass`。即使预算充足，第一项的实际回执也可能
让第二项失去意义。本题模拟串行执行，工具回执已由运行时核验，额度只在本次运行内有效。

### 一次工具调用收到多份结果

运行 `python -m agent_lab practice trace-reply-demo`，把调用编号、接收时刻、修订号分别列出。
用 `python -m agent_lab 303` 单练，再对比 `trace-reply-reorder` 与 `trace-reply-deadline`。
网关最初回复规则命中，随后更正为通过。第一个窗口从 10 开始，到 15 之前结束。

运行 `python -m agent_lab practice trace-reply-flow` 和 `python -m agent_lab practice trace-reply-stop`。
比较进入 LAB-302 的实际记录、尝试次数和剩余预算。两次演练都使用固定回执批次，
不等待真实时钟。单练中的撤回和冲突分别表示无可用记录与需要复核，尚未接入自动重试。

### 同一个 None，是否值得重试？

先跑 `python -m agent_lab practice trace-retry-demo`，再用 `python -m agent_lab 304` 单练。
LAB-303 负责决定哪一条回执可用。运行时额外记录接收窗口内是否匹配到本次调用，
让 LAB-304 区分没有响应和明确撤回。工具报告的连接超时仍是一条有效的诊断证据。

比较 `python -m agent_lab practice trace-retry-recover` 和 `trace-retry-deadline`。
把窗口画在时间轴上，先标结束点，再加退避间隔。接收窗口不包含右端点，
但窗口可以恰好在总截止时刻结束。再跑 `trace-retry-exhaust`，解释最终的停止原因。
本题只演练单项只读调用，使用独立预算和逻辑时钟，未与 LAB-302 的规划预算合并。

### 给后续检查留出时间和费用

运行 `python -m agent_lab practice trace-reserve-demo`，在时间轴上先画出探针最晚可以占用的
五个时间单位。用 `python -m agent_lab 305` 单练，再对比 `trace-reserve-time` 和
`trace-reserve-retry`。总截止时刻仅相差一刻，观察哪一次重试可以完整执行。

运行 `python -m agent_lab practice trace-reserve-flow`。网关重试后交回全局余额和时刻，
规划器拿到真实证据再决定是否调用探针。预留只限制首项，不能算成已经发生的开销。
这里单独演练两轮调度。LAB-302 原有回调按一项一次计费，仍保留供对照。

### 把补查接成循环

运行 `python -m agent_lab practice trace-schedule-demo`。先看余额和时刻是否改变，
再判断首项有没有真正启动。用 `python -m agent_lab 306` 单练，回调由题卡提供。
联练用 `python -m agent_lab progress trace-schedule-switch` 检查依赖。

运行 `python -m agent_lab practice trace-schedule-switch`，跟踪网关撤回后目录里的探针。
它仍可选，但旧计划已失效。再跑 `trace-schedule-flow`，比较工具启动次数和实际扣费次数。
每次继续时至少移除一个已启动工具，因此不会在原地反复规划。这里沿用 LAB-302 的逐项调度思路，
由 LAB-305 结算内部重试。场景固定了模拟回执，未启动真实工具，也不跨进程保存运行状态。

### 重启后从哪里继续？

运行 `python -m agent_lab practice trace-resume-demo`，计算一次工具结算与两次实际尝试
分别怎样影响目录和余额。用 `python -m agent_lab 307` 单练，再对比
`trace-resume-rollback`、`trace-resume-gap` 和 `trace-resume-review`。

运行 `python -m agent_lab practice trace-resume-flow`。LAB-307 恢复已结算的前缀，
LAB-306 从剩余目录继续，调度结果中的 attempted 只记录续跑阶段。练习假设工具目录、
单价和授权未变，用关闭后重新打开 SQLite 连接模拟重启，续跑回执由脚本提供。
没有提交的结算无法说明外部工具是否执行过。此处未处理在途调用，也不把续跑结果写回日志。

### 先登记，再允许调用工具

运行 `python -m agent_lab practice trace-claim-demo`，在纸上标出登记提交、请求发出、
收到回执和结算提交四个时刻。用 `python -m agent_lab 308` 单练，再跑
`python -m agent_lab practice trace-claim-race`。两个连接的获胜顺序可以不同，
但只有一个执行者能在提交成功后取得启动资格。

对比 `trace-claim-repeat` 和 `trace-claim-conflict`。最后跑 `trace-claim-flow`，
区分已结算余额和在途预留金额。预留的 2 个单位不能再分配给新调用，也不能计作第二次扣费。
本题固定每次运行最多一个在途调用，只登记并暂停派发，不自动接管或重发。
登记本身不能证明外部工具是否执行过，后续还需要凭原调用编号核对结果。

### 原调用已结束，怎样安全地补记结果？

先运行 `python -m agent_lab practice trace-settle-demo`，再用 `python -m agent_lab 309` 单练。
工具结果查询在写事务外进行。对比 `trace-settle-race` 和 `trace-settle-fault`，
观察为什么拿到回执后还要核对登记，以及两次写入中途失败时应保留什么。

运行 `python -m agent_lab practice trace-settle-flow`。网关两次尝试花掉 2 个单位，
探针预留 2 个单位。第一次核对没有查到结果，第二次查到通过记录，第三次发现登记已释放。
检查结算表里探针的尝试次数和回放后的余额。外部结果来自本地模拟，假设工具能按原调用编号
查询可靠的最终回执。未确认时不释放预留，也不自动重发。本题仅结算单次调用。

### 何时再次查询原调用？

运行 `python -m agent_lab practice trace-poll-demo`，再用 `python -m agent_lab 310` 单练。
对比 `python -m agent_lab practice trace-poll-peer` 和 `trace-poll-race`。两次都要重新加载
本地进度，但查询次数不同。前者在查询前看到登记已消失，后者在查询返回后才发现登记已失效。

再比较 `trace-poll-limit` 与 `trace-poll-deadline`。保留原登记和最早可继续的时刻，
不能为了赶在截止前完成而提前查询。这里用逻辑时钟与本地回执模拟服务端，查询本身
不计入工具执行次数。resume_at 只作为返回值提供，尚未持久化或接入后台调度。

### 重启后遵守原来的等待期限

运行 `python -m agent_lab practice trace-wake-demo`。把两条建议写成对下一次查询时间的
不等式，再用 `python -m agent_lab 311` 单练。对比 `trace-wake-restart` 和
`trace-wake-race`，两位恢复者的提交顺序可能不同，最终允许查询的时刻应当一致。

运行 `python -m agent_lab practice trace-wake-flow`。LAB-310 暂停后保存绝对时刻，
新连接在第 31 刻查不到到期任务，第 32 刻可以查询。LAB-309 删除登记时，SQLite 触发器
在同一事务中清理续查安排。模拟假设各进程共享逻辑时钟，读取到期任务不加独占锁，
尚未实现后台执行者之间的领取协调。

### 多个执行者怎样领取到期任务？

运行 `python -m agent_lab practice trace-lease-demo`，画出续查时刻和租约截止时刻。
用 `python -m agent_lab 312` 单练，再比较 `trace-lease-race` 和 `trace-lease-next`。
第一个场景只有一条可领取记录，第二个场景有两条。相同的调用编号可以出现在不同运行中。

联练 `python -m agent_lab practice trace-lease-flow` 将最早续查时间从第 32 刻推迟到第 40 刻。
甲的租约在第 37 刻失效。检查乙何时才能接管，以及接管后代次是否递增。
本题只演练领取。短事务提交后才可以查询外部结果，旧执行者恢复后的写入保护留待后续练习。

### 接管之后，谁还能写入？

运行 `python -m agent_lab practice trace-fence-demo`，先把查询发出、租约到期、同名执行者
接管和旧回执到达标在时间轴上。用 `python -m agent_lab 313` 单练。比较
`trace-fence-expire`、`trace-fence-generation` 和 `trace-fence-delay`，找出各自失效的条件。

联练 `python -m agent_lab practice trace-fence-flow` 把 LAB-309 作为事务内的写入回调。
验证租约和执行回调共用同一连接，写入失败时登记、续查安排和租约都随事务回滚。
本题使用已经取得的模拟回执，只保护本地写入，无法取消旧进程已经发出的远程请求。

### 查询还没结束，如何续租？

运行 `python -m agent_lab practice trace-renew-demo`，标出当前时刻、原到期时刻和持有上限。
用 `python -m agent_lab 314` 单练。对比 `trace-renew-race` 与 `trace-renew-takeover`，
分别观察两个相同快照竞争续租和到期时新旧执行者竞争的结果。

运行 `python -m agent_lab practice trace-renew-flow`。在第 36 刻，原快照上的到期时刻
尚未到来，为什么写入仍被拒绝？回顾 LAB-313 检查的全部字段。本题由运行时提供本次
持有的固定上限，使用逻辑时刻模拟心跳，未启动真实定时器或远程调用。

先运行 `python -m agent_lab practice trace-watch-demo`。画出第 32 到 41 刻的时间线，
分别标出工具完成、回执到达和租约到期。像写 Go 的 select 一样思考多个事件同时就绪时
谁有权写入。补完 `python -m agent_lab 315` 对应的函数后，对比 `trace-watch-long`
和 `trace-watch-expired`，解释为什么晚一刻收到同一份回执会改变结果。

运行 `python -m agent_lab practice trace-scope-demo`，观察两次取消的返回值。
单练 `python -m agent_lab 316` 时，把订阅看作由当前函数持有的资源。
再比较 `trace-scope-queued` 和 `trace-scope-running`。两者都失去了租约，
但只有一个查询能被取消。这里手动推进标准库 Future 的状态，未启动线程或网络请求。

先运行 `python -m agent_lab practice trace-admit-demo`，画两条时间线，分别表示
本地订阅和后台查询。补完 [LAB-317](lab317_admit_query.py) 后执行
`python -m agent_lab 317`，再运行 `python -m agent_lab practice trace-admit-race`。
竞争场景使用两个真实线程和一个进程内信号量，查询结果由测试控制，不访问外部服务。
联练时想一想，多个 Agent 进程各自持有一个信号量，能否限制整个集群的并发量？

运行 `python -m agent_lab practice trace-dispatch-demo`，先在纸上画出每轮结束时的
等待队列和已启动句柄表。用 `python -m agent_lab 318` 单练，再对照
`trace-dispatch-resume` 和 `trace-dispatch-expire`。调度器只丢弃本地过期快照，
持久化登记仍由租约与结算流程管理。这里的单线程队列不提供崩溃恢复。

运行 `python -m agent_lab practice trace-collect-demo`，观察后台完成通知到达后，
谁仍持有查询句柄。单练 `python -m agent_lab 319` 时，分别画出通知队列和 active 表。
再运行 `python -m agent_lab practice trace-collect-flow`，观察后台线程投递、调度线程
接管的顺序。接管只移交句柄，结果写入仍需检查租约。

运行 `python -m agent_lab practice trace-finish-demo`，给三条通知标注失败发生在哪一步。
用 `python -m agent_lab 320` 单练。联练 `trace-finish-rollback` 时，在第一次写入和
第二次写入之间，分别检查队首、报告、订阅和数据库。这里模拟的是已确认回滚且进程仍在运行
的情况。提交结果未知时，恢复前还要核对持久化结算记录。

运行 `python -m agent_lab practice trace-ack-demo`，再用 `python -m agent_lab 321` 单练。
先尝试 `trace-ack-legacy`，再对比 `trace-ack-lost` 和 `trace-ack-retry` 的写入次数。
两条联练路径在 SQLite 提交前后分别抛出同一种异常，使用新连接读取快照。新增的
receipts 表从本题开始使用，不会替旧记录补造凭据。这里假定进程仍保留原回执。

运行 `python -m agent_lab practice trace-restart-demo`。每次演示使用临时 SQLite 库，
让独立 Python 写入进程在指定时刻直接退出。父进程重新打开库，读取登记、暂存和凭据。
试着画出两次提交之间的时间线，再用 `python -m agent_lab 322` 单练。
联练时由框架提供原任务的 ticket，恢复函数只能从数据库重建回执。实验覆盖进程退出，
没有模拟机器断电、磁盘损坏或工具服务丢失原始结果。

先运行 `python -m agent_lab practice trace-promote-demo`，把读取、获取写锁、复核租约、
结算和删除暂存分别画到时间线上。用 `python -m agent_lab 323` 单练，再运行
`python -m agent_lab practice trace-promote-race`。两个线程都在只读事务结束后抵达
同一屏障，随后用独立连接竞争 SQLite 写锁。对比 `trace-promote-rollback`，检查
最后一步失败时下一次恢复仍能拿到哪些证据。

运行 `python -m agent_lab practice trace-stage-demo`，列出三次投递各自允许的写入。
用 `python -m agent_lab 324` 单练，再对比 `trace-stage-repeat` 和 `trace-stage-conflict`。
两个线程的先后顺序不固定，先写入的暂存必须保留。冲突表只保存首份矛盾证据，
SQLite 触发器阻止该序号插入结算。人工裁决不在本题范围内。最后跑
`python -m agent_lab practice trace-stage-flow`，串起从接收回执到恢复结算的流程。

运行 `python -m agent_lab practice trace-ruling-demo`，分别预测页面重试和另一位审核人
提交时的返回值。用 `python -m agent_lab 325` 单练，再用
`python -m agent_lab practice trace-ruling-race` 验证不同提交顺序。实验用固定身份模拟
已认证的审核人，SQLite 触发器禁止直接修改、删除或替换决定。记录决定后仍保留冲突，
应用裁决并恢复结算是独立步骤。

运行 `python -m agent_lab practice trace-verdict-demo`。在纸上标出外层事务开始、
保存点、结算回调和最终提交。用 `python -m agent_lab 326` 单练，再对比
`trace-verdict-rollback` 与 `trace-verdict-flow`。检查失败后原始证据仍在哪里，
成功后又能从哪份记录还原审核人看到的两个结果。

运行 `python -m agent_lab practice trace-project-demo`，再用 `python -m agent_lab 327` 单练。
对比 `trace-project-pass` 与 `trace-project-drop`。相同的客户端超时和规则记录，
配上不同的探针结果，结论和引用都会变化。场景使用预置的裁决快照和 LAB-300 的
离线归因规则，审核备注只保存在数据库中。尝试解释为什么这里不应将整行裁决拼入提示词。

执行 `python -m agent_lab practice trace-remap-demo`，画出工单编号、可见位置和引用顺序。
用 `python -m agent_lab 328` 单练，再运行 `python -m agent_lab practice trace-remap-gaps`。
联练 `trace-remap-flow` 和 `trace-remap-conflict` 使用同一个只读快照中的多份裁决。
对比回答引用了哪些原始条目。结论只覆盖当前可见证据，无法据此推断撤权内容。

运行 `python -m agent_lab practice trace-refresh-demo`，再用 `python -m agent_lab 329`
单练。对照 `trace-refresh-revoke` 和 `trace-refresh-flow`，确认两次归因分别看到了哪些记录。
本题用独立 SQLite 连接切换可见性，版本检查与写入同一条 SQL 完成。发布仅指写入
本地临时回答表，未发送消息。若发布后权限再次变化，后续读取还需单独核验。

运行 `python -m agent_lab practice trace-display-demo`，再用 `python -m agent_lab 330`
单练。对比 `trace-display-invalid` 与 `trace-display-drift`，说明哪一种需要调用归因器。
联练 `trace-display-flow` 会保留历史记录并在每次打开工单时建立新的 SQLite 只读快照。
此处的可见性以快照建立时为准，已经展示给用户的内容不会被事后撤回。

运行 `python -m agent_lab practice trace-audience-demo`，预测甲、乙各自可以打开哪一条缓存。
用 `python -m agent_lab 331` 单练，再运行 `python -m agent_lab practice trace-audience-regrant`。
记录四次读取时的会话代次、授权代次和证据版本。身份由实验预置，读取回调模拟载入内容。
联练同时打印两个模拟视图供学习者比较，实际用户接口只能返回当前读者的结果。

用 `python -m agent_lab practice trace-fill-demo` 预测生成与写入之间的权限变化，
再运行 `python -m agent_lab 332` 单练。对比 `trace-fill-race` 和 `trace-fill-rollback`，
检查竞争失败和数据库异常各自留下几条记录。这里用预置草稿模拟生成结果，
将索引和正文保存在同一临时 SQLite 库中，提交后再由 LAB-331 按读者打开。

运行 `python -m agent_lab practice trace-leader-demo`，再单练 `python -m agent_lab 333`。
对比 `trace-leader-race` 与 `trace-leader-split`。LAB-47 在一个事件循环里共享任务，
本题用两个线程和独立 SQLite 连接竞争生成权，不调用真实模型。领取只约束启动时刻，
旧执行者是否仍能提交回答，需要在写入时另行核对租约。

用 `python -m agent_lab practice trace-seal-demo` 预测两个同名执行者竞争时的结果。
单练 `python -m agent_lab 334` 后，运行 `python -m agent_lab practice trace-seal-race`。
再对比 `trace-seal-rollback`。写入时用逻辑时刻复核租约，数据库触发器模拟最后一步
失败。重新连接后，检查回答索引、正文和租约是否保持一致。

用 `python -m agent_lab practice trace-serve-demo` 预测写入成功后还能否展示回答。
执行 `python -m agent_lab 335` 可单练编排，不依赖前四题。完成 LAB-331 至 LAB-335 后，
对比 `trace-serve-flow` 和 `trace-serve-revoke` 的事件顺序。实验使用固定模型草稿，
每次领取、提交和读取各用独立的 SQLite 连接。两个请求都要重新授权，只有首次需要生成。

运行 `python -m agent_lab practice trace-notify-demo`，对比两次检查为何得到不同结果。
用 `python -m agent_lab 336` 单练，再运行 `python -m agent_lab practice trace-notify-gap`。
场景使用 Python 条件变量和独立线程，让通知先于等待到达。等待超时设为零以便稳定复现。
联练用脚本模拟缓存与授权变化。通知只在进程内有效，不跨机器传递。

运行 `python -m agent_lab practice trace-signal-demo` 后单练 `python -m agent_lab 337`。
实验在临时 SQLite 库上启动独立 Python 写入进程，触发器在正文插入或授权更新的事务内
推进对应读者的序号。子进程直接退出，父进程用零超时模拟等待结束。对照
`trace-signal-flow` 与 `trace-signal-rollback`，检查为何必须在新的读事务中查询。
这里只模拟同机进程与预设授权行，不包含跨机器消息服务。

执行 `python -m agent_lab practice trace-fanout-demo`，画一张按窗口编号排列的表，
记录每个窗口的授权代次和已见序号。用 `python -m agent_lab 338` 单练，
再对照 `trace-fanout-tabs` 和 `trace-fanout-regrant`。框架用 SQLite 跟踪回调
统计查询次数。内部调度事件不含正文，不能直接充当读取凭据。

### 每轮只能查一批，队尾要等多久？

运行 `python -m agent_lab practice trace-rotate-demo`，画出三轮各自覆盖的窗口。
把“下一轮从哪查”和“每个窗口见过哪条通知”分开记录。前者属于调度器，
后者由窗口确认。用 `python -m agent_lab 339` 单练，再跑
`python -m agent_lab practice trace-rotate-fair`。完成 338 后可联练
`trace-rotate-flow`。本题假设队列顺序固定，思考插入新窗口后旧下标还能否复用。

### 原定下一个检查的窗口关闭了

运行 `python -m agent_lab practice trace-rebase-demo`，在两行队列之间画线，
连接变更前后仍属于同一次订阅的窗口。先看旧队列决定轮次，再看新队列确认位置。
用 `python -m agent_lab 340` 独立验收。完成 339 后运行
`python -m agent_lab practice trace-rebase-flow`，追踪 34 号窗口的通知。
联练用内存快照模拟两轮之间的变更，每轮查询期间队列保持固定。

### 每次都找回了下一位，为什么还有窗口一直等？

运行 `python -m agent_lab practice trace-sweep-demo`，在纸上交替写出两种排列，
圈出每次查到的窗口。再给每个窗口画一个复选框，看看记录本轮剩余名单能改变什么。
用 `python -m agent_lab 341` 独立验收。完成 339、340 后运行
`python -m agent_lab practice trace-sweep-flow`。联练在内存中模拟 34 个窗口，
每次最多查询 32 个。只在查询成功后采用新名单，失败时保留旧名单供重试。
思考为了让队尾窗口得到检查，新加入的窗口最多需要等多久。

### 查询超时与没有变化，都没有事件，进度该怎么记？

运行 `python -m agent_lab practice trace-step-demo`。分别写出首次查询超时、
成功但无变化时的待查名单。再用 `python -m agent_lab 342` 单练。
完成 341 后运行 `python -m agent_lab practice trace-step-flow`，检查第二次调度
使用了哪些窗口的阅读进度。这里用内存回调模拟超时，调用方负责保存返回的名单
并安排下次调用。练习只确认查询进度，通知投递需要单独确认。

### 接收方已经处理了通知，发送方却等不到回执

运行 `python -m agent_lab practice trace-redeliver-demo`，画两列，分别记下发送方
看见的回执和接收方实际执行的唤醒。用 `python -m agent_lab 343` 独立验收，
再运行 `python -m agent_lab practice trace-redeliver-partial` 比较尝试次数和唤醒次数。
完成 342 后可联练 `trace-redeliver-flow`。接收端在内存中按批次和窗口记录
已处理的通知，模拟回执丢失。进程重启会清空这份记录，跨重启去重仍需持久化。

### 接收端重启后，谁还记得这条通知？

运行 `python -m agent_lab practice trace-receipt-demo`，把写入、提交、发送回执
画成时间线。用 `python -m agent_lab 344` 单练，再分别跑 `trace-receipt-before`
和 `trace-receipt-after`。子进程在临时 SQLite 数据库里写入固定样例，在指定
断点直接退出。父进程用新连接调用你的接收函数处理重投。完成 343 后运行
`python -m agent_lab practice trace-receipt-flow`，观察何时可以停止重试。
本题只保证同一通知在收件箱中保留一行，外部操作的执行与确认需要另行设计。

### 下游已经执行，本地还没来得及确认

运行 `python -m agent_lab practice trace-effect-demo`，分别记录收件箱的 done 和
下游新增的唤醒记录。用 `python -m agent_lab 345` 单练，再跑 `trace-effect-crash`
和 `trace-effect-race`。前者用子进程向另一个 SQLite 文件提交固定样例后退出，
后者在第一次回调返回前用第二个连接完成确认。完成 344 后可联练
`python -m agent_lab practice trace-effect-flow`。下游模拟服务依靠唯一键持久化去重，
只登记内部信号。若换成没有幂等保证的外部接口，需要重新评估重试的后果。

### 每次只能执行一条，超时任务什么时候再试？

运行 `python -m agent_lab practice trace-backoff-demo`，为每条通知分别记下到期时间、
实际执行时间和连续失败次数。用 `python -m agent_lab 346` 单练，再运行
`python -m agent_lab practice trace-backoff-park` 观察隔离时机。完成 345 后可联练
`trace-backoff-flow`。本题用虚拟秒推进时间，重试名单和隔离名单保存在内存中。
退避间隔与次数上限是本题的练习参数。隔离仅表示停止自动重试，下游可能已执行。

### 重启后，哪些通知可以立即重试？

运行 `python -m agent_lab practice trace-restore-demo`，对照收件箱与调度表，
标出已完成、等待中、隔离和新增四类通知。用 `python -m agent_lab 347` 单练。
完成 346 后运行 `python -m agent_lab practice trace-restore-flow`，观察重启前后
失败次数如何衔接。练习用临时 SQLite 文件预置上次调度结果，再用新连接恢复。
347 返回全部隔离键，346 只报告本次新增的隔离键，保存时要区分两者。

### 保存到一半出错，下一次启动会读到什么？

运行 `python -m agent_lab practice trace-save-demo`，把 347 的原隔离名单
和 346 本轮新增的隔离名单分开写。用 `python -m agent_lab 348` 单练，再运行
`python -m agent_lab practice trace-save-rollback`。SQLite 临时触发器会在第三行
插入时中断语句，外层事务负责回滚前两行及清空操作。完成 346、347 后可联练
`trace-save-flow`。这里假定只有一个调度器写入快照，多个写入者仍需要检查版本。

### 已经拿到写锁，为什么还要核对版本？

运行 `python -m agent_lab practice trace-cas-demo`，给甲、乙分别标出读取版本、
计算计划和拿到写锁的时刻。用 `python -m agent_lab 349` 单练，再跑
`python -m agent_lab practice trace-cas-stale`。框架用两个 SQLite 连接固定交错顺序，
让两个调度器都基于第 7 版决策。完成 348 后可联练 `trace-cas-flow`。
版本冲突时应重新读取调度状态并重新计算。这个版本号只保护调度表，
已经发出的下游请求仍需依靠幂等键处理。

### 综合练习：冲突之后，还要再执行一次吗？

运行 `python -m agent_lab practice trace-cycle-demo`，在时间线上分别标出 E 的
完成确认、乙隔离 B、甲发布冲突三个时刻。用 `python -m agent_lab 350` 单练，
再用 `python -m agent_lab practice trace-cycle-busy` 检查尝试次数。
完成 345 至 350 后运行 `python -m agent_lab practice trace-cycle-flow`。
框架用临时 SQLite 文件保存调度状态和模拟下游记录，在第一次发布前插入竞争写入。
观察为什么发布尝试两次，而 E 只唤醒一次。每次尝试都有独立的执行预算，
故障时下游仍须按原键去重。

### 只改了一个 token，为什么后面还要重算？

先运行 `python -m agent_lab practice trace-prefix-demo`。在因果模型中，后续位置
的内部状态依赖前面的输入。即使最后一块的文字相同，之前的状态也可能已经改变。
本题把模型处理输入、准备生成的阶段称为预填充。缓存命中可以省去部分预填充计算。

用 `python -m agent_lab 351` 独立验收。块大小为 4 时，连续相同的 8 个和 11 个
token 都只能复用两块。打平后先看有效期，再按条目名选。运行
`python -m agent_lab practice trace-prefix-expiry`，观察第 20 秒和第 30 秒的变化。
再对比 `trace-prefix-edit` 与 `trace-prefix-scope`。这里使用离线 token ID 和自定义
隔离规则，没有调用模型。复用数不等于上下文容量增加，也不代表实际计费折扣。

### 命中缓存后，输出还能写多长？

运行 `python -m agent_lab practice trace-prefill-demo`，在纸上画两列。左列按完整
输入长度检查上下文窗口，右列按复用输入、新输入和输出三项核算点数。
用 `python -m agent_lab 352` 单练，再对比 `trace-prefill-window` 和
`trace-prefill-points`。完成 351 后运行 `python -m agent_lab practice trace-prefill-flow`，
观察第 19 秒和第 20 秒的请求能否预留相同长度的输出。点数是离线练习参数，
预留值表示允许使用的上限，实际生成长度可能更短。

### 从排队到执行，缓存还能用吗？

运行 `python -m agent_lab practice trace-pin-demo`，区分授权撤回和缓存被淘汰。
用 `python -m agent_lab 353` 单练，再运行 `python -m agent_lab practice trace-pin-error`。
把上下文管理器的进入和退出标在时间线上，检查异常发生时谁负责释放资源。
完成 351、352 后运行 `python -m agent_lab practice trace-pin-flow`。联练提供 43 点，
排队后只能复用较短的前缀。环境用同步回调模拟缓存锁定和模型生成，未连接外部服务。

### 用户只想读到第二个 token

运行 `python -m agent_lab practice trace-drain-demo`，分别记录模型拉取和读者接收的时刻。
用 `python -m agent_lab 354` 单练，再比较 `trace-drain-stop` 和 `trace-drain-limit`。
两种情况都只交付两个 token，但停止原因不同。完成 353 后运行
`python -m agent_lab practice trace-drain-flow`，检查关闭流和释放缓存的顺序。
本题用同步迭代器模拟逐个 token 拉取。真实网络传输可能已有缓冲，停止本地读取
并不能证明远端同时停止生成。

### 读者只看到一个 token，为什么不能按一个结算？

运行 `python -m agent_lab practice trace-meter-demo`，分别给模型、客户端、读者画一列，
把各自能确认的数量填进去。用 `python -m agent_lab 355` 单练，再对比
`trace-meter-cancel` 和 `trace-meter-late`。完成 354 后运行
`python -m agent_lab practice trace-meter-flow`，检查回执到达前后，已计、冻结和
释放三项之和是否始终等于预留总额。这里使用离线回执和教学点数，未接真实计费系统。

### 回执写着总共 35 点，本次要扣多少？

运行 `python -m agent_lab practice trace-ledger-delta-demo`。给每条消息写下处理前、
处理后的完整快照，再单独记录本次增量。用 `python -m agent_lab 356` 独立验收。
观察 `trace-ledger-delta-replay` 和 `trace-ledger-delta-conflict` 中最后一条消息的区别。
完成 355 后运行 `python -m agent_lab practice trace-ledger-delta-flow`。本题只计算
内存中的状态变化，真正保存账目还需保证状态和增量一起生效。

### 账户余额和请求记录如何保持一致？

运行 `python -m agent_lab practice trace-post-demo`，分别列出甲的两笔冻结额和乙的
同名请求。用 `python -m agent_lab 357` 单练，再运行
`python -m agent_lab practice trace-post-rollback`。临时 SQLite 触发器会在更新账户后
中断用量写入，新连接检查两张表是否都已回滚。完成 356 后联练 `trace-post-flow`，
观察回执重投时读取的是哪一版记录。练习使用本地点数，不连接支付服务。

### 两笔差额刚好抵消，Agent 还能发现吗？

运行 `python -m agent_lab practice trace-balance-demo`，按账户分别列出冻结额和
已计点数，再与各自的请求明细核对。用 `python -m agent_lab 358` 单练，
完成 357 后运行 `python -m agent_lab practice trace-balance-flow`。框架在临时库中
模拟一笔已计点数被改动的情况。对账函数只能读取一致快照，输出异常供复核。
缺少原始凭据时，即使找到了差额，也无法确定应该修改哪一张表。

### 对账工具查到的内容，哪些能发给模型？

运行 `python -m agent_lab practice trace-disclose-demo`，把账户级异常、请求号和点数
分别列为三列，标出每位读者能看到什么。用 `python -m agent_lab 359` 单练，再跑
`python -m agent_lab practice trace-disclose-hidden`。如果新增的记录没有一条可见，
连“还有更多”的提示也应保持原样。完成 358 后可联练 `trace-disclose-flow`。
题目使用固定授权快照，实际交付前还需核对读者名单和授权是否变化。

### 草稿生成期间加入了新读者

运行 `python -m agent_lab practice trace-share-check-demo`，标出读取权限、生成草稿、
新读者加入和实际交付四个时刻。用 `python -m agent_lab 360` 独立验收，
再对照 `trace-share-check-revoke` 和 `trace-share-check-busy`。完成 358、359 后运行
`python -m agent_lab practice trace-share-check-flow`。临时 SQLite 库提供异常明细，
内存回调模拟生成和交付。练习假定网关能原子核对版本并交付，不会发送真实消息。

### 网关超时后，副本暂时查不到消息

运行 `python -m agent_lab practice trace-ackcheck-demo`，分别记录网关、只读副本和
Agent 各自知道的事实。用 `python -m agent_lab 361` 独立验收，再比较
`trace-ackcheck-gap` 和 `trace-ackcheck-conflict`。完成 360 后运行
`python -m agent_lab practice trace-ackcheck-flow`。离线网关先登记消息再模拟超时，
副本稍后才显示送达记录。只有网关明确保证未发送且不会再执行时，才允许重新生成。

### 两页各有两条回执，能拼出四条吗？

运行 `python -m agent_lab practice trace-ackpage-demo`，画出编号 0 到 3 的四个格子，
按每页起点填入回执。用 `python -m agent_lab 362` 单练，再比较
`trace-ackpage-gap` 和 `trace-ackpage-overlap`。完成 361 后运行
`python -m agent_lab practice trace-ackpage-flow`。本题用离线样本模拟并行读取。
先核对同一位置的内容是否一致，集齐后再检查不同位置的业务结论是否矛盾。

### 没有补查计划，是否意味着回执已齐？

运行 `python -m agent_lab practice trace-ackgap-demo`，给已收到、仍在途和可补查
的位置分别做标记。用 `python -m agent_lab 363` 单练，再运行
`python -m agent_lab practice trace-ackgap-expire`。观察租约刚好到期时，哪些位置
从在途变为可补查。完成 361、362 后可联练 `trace-ackgap-flow`。这里用虚拟秒
和离线分页模拟网络返回顺序，只有真正收到的页才能作为送达证据。

### 旧请求迟到，能否结束接手者的租约？

运行 `python -m agent_lab practice trace-acklease-demo`，画两行时间线，一行记录
已收位置，一行记录在途请求编号。用 `python -m agent_lab 364` 单练，再比较
`trace-acklease-late` 和 `trace-acklease-conflict`。完成 363 后运行
`python -m agent_lab practice trace-acklease-flow`。两次短页的内容相同，但它们
来自不同的请求。观察为什么第二次接收后还要重新计算缺口。本题只回放内存事件。

### 最早到期的租约值得设闹钟吗

运行 `python -m agent_lab practice trace-acktimer-demo`。分别画出位置 1、2、3
的覆盖时间线，先假设没有响应，再把 B 的结束时间提前到第 9 秒。用
`python -m agent_lab 365` 单练，再运行 `python -m agent_lab practice trace-acktimer-flow`
联调。这里用虚拟秒计算下一步，不启动真实定时器。即使分页已经完整，也要交给
LAB-362 核对投递结果，不能直接把报告标为已送达。

### 为什么每轮只查一次也可能超支

先运行 `python -m agent_lab practice trace-ackcap-demo`，画出每轮结束时
issued 和 active 的长度。再用 `python -m agent_lab 366` 单练。完成前面三题后，
运行 `python -m agent_lab practice trace-ackcap-flow`，观察两次空页之后的决定。
本题用内存状态模拟登记，未接入持久化存储或真实网关。

### 两个线程同时看到最后一个名额

运行 `python -m agent_lab practice trace-ackrace-demo`，按时间写下两次读取、
乙的登记和甲的尝试。甲查 [0, 1)，乙查 [1, 2)，两者共用一次查询额度。
读 [ReceiptStore](receipt_store.py) 后用 `python -m agent_lab 367` 单练。
完成 366 后运行 `python -m agent_lab practice trace-ackrace-flow`。演练固定交错顺序，
存储只在单进程内生效。登记后崩溃、网关是否实际收到请求仍需单独处理。

### 写入超时后能否重新申请额度

运行 `python -m agent_lab practice trace-ackwrite-demo`，分别画出写入晚于回读、
写入成功但响应丢失的时间线。用 `python -m agent_lab 368` 单练，完成 367 后
运行 `python -m agent_lab practice trace-ackwrite-flow`。内存存储在更新后主动
抛出超时异常，模拟确认丢失。核对时假设任务的登记历史一直保留，编号不复用。

### 确认登记后，还要把整批请求发出去吗

运行 `python -m agent_lab practice trace-ackdispatch-demo`，给每个请求标出缺失位置、
租约和发送记录。用 `python -m agent_lab 369` 单练，再运行
`python -m agent_lab practice trace-ackdispatch-flow` 联调。本题假设只有一个发送者，
只返回候选请求。真实网关调用和多发送者之间的互斥均未模拟。

### 综合演练 · 第二页查询超时

运行 `python -m agent_lab practice trace-ackrun-demo`。画三列，分别记录已登记、
已尝试和已返回的请求。每次保存时写下一行，比较 B 超时前后哪些列发生变化。
用 `python -m agent_lab 370` 单练，完成后运行 `python -m agent_lab practice trace-ackrun-timeout`。

用 `python -m agent_lab progress trace-ackrun-flow` 检查十题进度，完成后运行
`python -m agent_lab practice trace-ackrun-flow`。观察 B 的迟到回执如何改变结论。
演练只用内存检查点模拟重启，未验证磁盘持久性。发送前记录编号能避免盲目重发，
也可能让尚未真正发出的请求等到租约到期。

### 模型把累计次数读成了区间次数

运行 `python -m agent_lab practice metrics-bucket-demo`。用户问的是“有多少次查询
超过 100 毫秒且不超过 500 毫秒”。先圈出描述同一上界的行，再用纸笔检验
模型的回答。工具样本来自 [latency_metrics.py](latency_metrics.py)，不连接数据库。

用 `python -m agent_lab 371` 单练。补全后依次运行
`python -m agent_lab practice metrics-bucket-mixed` 和
`python -m agent_lab practice metrics-bucket-conflict`。第二次只改一个累计值，
观察为什么不能再把这份样本作为回答依据。

### 用户问 P95 到底是多少

运行 `python -m agent_lab practice metrics-rank-demo`，先分别找出两组从小到大
排列的第 95 个值，再把原始数值遮住，只看累计桶。试着写一句对两组都成立的回答。
用 `python -m agent_lab 372` 单练，再运行 `python -m agent_lab practice metrics-rank-tail`。
完成 371 后运行 `python -m agent_lab practice metrics-rank-flow`，观察为什么
第 96 个值仍在原来的桶中。本题约定使用最近秩法，不假设桶内样本均匀分布。

### P95 有没有超过 300 毫秒

运行 `python -m agent_lab practice metrics-target-demo`。把目标分别改成 100、
300 和 500 毫秒，先预测哪些问题只靠上题的区间就能回答。用
`python -m agent_lab 373` 单练，再运行 `python -m agent_lab practice metrics-target-stale`，
检查工具返回另一个窗口的数据时会发生什么。

完成 371–373 后运行 `python -m agent_lab practice metrics-target-flow`。
只读工具用固定数据模拟同一窗口的累计计数查询。即使能确认超标，
仍要区分“超过阈值”和“知道精确耗时”。

### 可以直接平均两个分片的 P95 吗

运行 `python -m agent_lab practice metrics-shard-demo`，先按原始耗时找出全库第 95 个值。
再用 `python -m agent_lab 374` 单练，尝试合并上界不同的直方图。分片查询量
相差很大时，多算一次慢分片可能让第 95 个值落进另一个桶。

完成 371、372、374 后运行 `python -m agent_lab practice metrics-shard-flow`。
这里工具只提供分桶数据。对照演示中的原始耗时，解释为什么 Agent 只能报告范围。
本题假定采样窗口已经对齐，每次查询只归属于一个分片。

### 少了一份直方图，还能回答吗

运行 `python -m agent_lab practice metrics-missing-demo`。本题假设独立计数器
已经给出每个分片的查询量。试着让缺失的四次查询全部超过阈值，再让它们
全部达标，比较两次结论。用 `python -m agent_lab 375` 单练。

完成 371 和 375 后运行 `python -m agent_lab practice metrics-missing-flow`。
留意甲分片从 100 到 500 毫秒的区间跨过目标阈值。即使乙已返回，仍要在
回答中区分能够确认的全库结论和无法精确计算的查询次数。

### 预算只够查部分分片

运行 `python -m agent_lab practice metrics-plan-demo`，列出所有不超预算的组合，
比较每种组合能让达标次数的上下界之差缩小多少。用 `python -m agent_lab 376`
单练，注意同一分片只能计入一次。

完成 375 和 376 后运行 `python -m agent_lab practice metrics-plan-flow`。
演练假设选中的工具都能返回可信计数。试着把丙的结果从 0 次改成 1 次，
在纸上推演第二轮是否还要继续。这一处变化为什么会影响调用决策？

### 补查后还能回答原区间的问题吗

运行 `python -m agent_lab practice metrics-refine-demo`。先画出旧桶，
再分别标出两条回执对应的累计次数，检查两条证据能否共存。用
`python -m agent_lab 377` 单练，再试 `python -m agent_lab practice metrics-refine-conflict`。

完成 375–377 后运行 `python -m agent_lab practice metrics-refine-flow`。
本次只查甲分片，模拟同一回执到达两次。用户还可能追问甲分片有多少次查询
超过 300 毫秒且不超过 500 毫秒。想想只保存最新阈值会丢掉什么信息。

### 预算花完，有一个工具超时了

运行 `python -m agent_lab practice metrics-run-demo`，分别记下每次调用的费用
和确认达标的查询次数。用 `python -m agent_lab 378` 单练，再运行
`python -m agent_lab practice metrics-run-timeout` 检查超时后能否保留其他结果。

完成 375–378 后运行 `python -m agent_lab practice metrics-run-flow`。
本题约定发出查询即计费。工具用固定异常模拟超时，不访问实际数据库。
比较计划预测能消除的不确定性和最后仍缺失的查询次数。

### 结论正确的报告也可能需要退回

运行 `python -m agent_lab practice metrics-audit-demo`，把草稿拆成独立陈述，
逐句标出能证明它的工具记录。用 `python -m agent_lab 379` 单练，再试
`python -m agent_lab practice metrics-audit-overclaim`，比较两次审查结果。

完成 375 和 379 后运行 `python -m agent_lab practice metrics-audit-flow`。
这里用固定的结构化草稿模拟模型输出。审查只返回问题代码，便于上层决定
是否请求修订。本题不解析自由文本，也不向外发布报告。

### 综合演练 · 一次补查后如何修订报告

运行 `python -m agent_lab practice metrics-report-demo`，分别记录每份草稿的错误、
模型调用次数和剩余修订次数。用 `python -m agent_lab 380` 单练，再运行
`python -m agent_lab practice metrics-report-loop`。检查停止时是否还暴露了错误草稿。

用 `python -m agent_lab progress metrics-report-flow` 查看十题进度。全部补齐后运行
`python -m agent_lab practice metrics-report-flow`。这张工单只允许花 3 点补查乙分片，
再从分片计数和合并直方图两个角度核对 P95。模型漏记费用时只能复用原证据修订。
[离线工单](latency_report.py) 使用固定工具响应和草稿，不连接数据库或模型服务。

### 一秒钟都花在执行 SQL 上了吗

运行 `python -m agent_lab practice pool-time-demo`，先画一条连接申请时间线，
再在下方标注每次查询调用。类比 Java 连接池里的 `getConnection()` 和
`Connection.close()`，留意取得连接后、第一条查询前发生的等待。

用 `python -m agent_lab 381` 单练，完成后分别运行
`python -m agent_lab practice pool-time-replay` 与
`python -m agent_lab practice pool-time-invalid`。本组使用[离线轨迹](pool_trace.py)，
只观测客户端调用。要区分网络等待与数据库内部执行时间，还需要其他证据。

### 排队累计时长等于连接池拥堵时长吗

运行 `python -m agent_lab practice pool-load-demo`，画出持有数和等待数两条阶梯线。
在第 8 毫秒同时标出归还与取得事件，再看第 11 毫秒发生了什么。用
`python -m agent_lab 382` 单练，再运行 `python -m agent_lab practice pool-load-overlap`。

完成 381 和 382 后运行 `python -m agent_lab practice pool-load-flow`。逐请求求和
时同一毫秒可能被多次计入。只有回放覆盖完整请求周期时，才能直接和整段等待人数
曲线下的面积比较。轨迹能显示未满池时有人等待，具体原因还要另查。

### 短暂恢复后又开始排队，何时告警

运行 `python -m agent_lab practice pool-alert-demo`，画出每段拥堵，分别记录
事件跨度、实际拥堵时长和累计等待人时。把宽限值从 1 毫秒改成 0 毫秒，
预测哪些事件仍能达到触发阈值。用 `python -m agent_lab 383` 单练。

完成 382 和 383 后运行 `python -m agent_lab practice pool-alert-flow`。
演练只回放已结束的观察窗口，触发时刻按窗口内证据推算，不发送真实告警。

### 告警后先排查哪个请求

运行 `python -m agent_lab practice pool-holder-demo`，给每个请求画一条持有时间线，
再标出查询调用。把告警中的恢复间隔划掉，观察横跨间隔的查询还剩多长时间。
用 `python -m agent_lab 384` 单练，再运行 `python -m agent_lab practice pool-holder-gap`。

完成 382–384 后运行 `python -m agent_lab practice pool-holder-flow`。比较连接占用
总量与等待人时。前者按并发持有数计算，后者按等待人数计算。非查询时段可能
涉及业务处理或外部调用，仍需追踪证据才能解释连接为何没有归还。

### 外部调用是否占用了全部非查询时间

运行 `python -m agent_lab practice pool-activity-demo`，分别画出连接持有、查询和
两条外部调用的时间线。先遮住查询区间，再标出每段还剩哪些调用。用
`python -m agent_lab 385` 单练，完成后运行 `python -m agent_lab practice pool-activity-overlap`。

完成 384 和 385 后运行 `python -m agent_lab practice pool-activity-flow`。
本题使用同一进程的离线时钟。多条调用同时活跃时，保留每条记录的编号，
计算覆盖时长时只计一次。要证实请求在等待调用完成，还需要同步等待的证据。

### 外部调用还在运行，持有线程也在等吗

运行 `python -m agent_lab practice pool-wait-demo`，分别画出外部调用和线程等待的
区间。在两条等待记录重叠的地方，检查当前活跃的调用能否唯一确定等待目标。
用 `python -m agent_lab 386` 单练，再运行 `python -m agent_lab practice pool-wait-conflict`。

完成 385 和 386 后运行 `python -m agent_lab practice pool-wait-flow`。
样本假设一条线程同一时刻只同步等待一个目标。将四类时长相加，与上一题
非查询时间片的总长度比较。缺少等待记录时，仍不能断定线程一定在做其他工作。

### 已追踪请求的等待比例能代表全池吗

运行 `python -m agent_lab practice pool-coverage-demo`，分别假设 B 的非查询时段
全部有同步等待证据、全部没有证据。比较两种情况下的分子和分母，再用
`python -m agent_lab 387` 单练。

完成 386、387 后运行 `python -m agent_lab practice pool-coverage-flow`。
这里固定已返回的分类，只考虑缺失回执带来的变化。比例按连接占用时长计算，
两条连接同时被持有一毫秒会贡献两连接·毫秒。

### 还有一点预算，是否继续补查

运行 `python -m agent_lab practice pool-probe-demo`。列出每个请求的非查询时长、
报价和每点预算能核对的时长。每次调用后分别更新余额、缺报列表与已尝试列表。
用 `python -m agent_lab 388` 单练，再运行 `python -m agent_lab practice pool-probe-timeout`。

完成 387 和 388 后运行 `python -m agent_lab practice pool-probe-flow`。
本题用固定响应模拟逐次只读查询。对比 LAB-376 的整批选择，想想为什么
逐次查询可以提前停止，又为什么按单位成本排序未必能找到最省钱的组合。

### 删掉一份引用后，还能保留原来的数字吗

运行 `python -m agent_lab practice pool-cite-demo`。把第三份回执遮住，
只根据完整持有者清单与可见的两份回执，写出可确认时长的范围。
用 `python -m agent_lab 389` 单练，再运行 `python -m agent_lab practice pool-cite-below`。

完成 387 和 389 后运行 `python -m agent_lab practice pool-cite-flow`。
场景逐一删除选中的回执进行复核。删除后结论改变能证明这条引用在当前组合里
不可缺少。要证明引用数量最少，还要说明任何更小的组合都不足以支撑该结论。

### 综合演练 · 即将交付时撤回引用权限

运行 `python -m agent_lab practice pool-report-demo`。分别写出调查人员、可引用 A
的读者和只能引用 B 的读者能核验的范围。用 `python -m agent_lab 390` 单练，
再运行 `python -m agent_lab practice pool-report-revoke`。

用 `python -m agent_lab progress pool-report-flow` 查看十题进度。全部完成后运行
`python -m agent_lab practice pool-report-flow`，沿着[工单回放](pool_report.py)
追踪 B 和 A 的查询顺序、每次调用的价格与最终引用。演练仅模拟权限快照，
完整排名供内部核验，交付函数只返回证明或空值，不对外发送。

### 联合工单 · 数据库采样覆盖了告警吗

运行 `python -m agent_lab practice joint-time-demo`，画出订单服务的连接池告警和
数据库采样窗口。先让两个窗口一起移动，再固定一个窗口、移动另一个窗口。
LAB-178 关注怎样从往返记录估算偏移，本题直接使用给定的偏移范围。

用 `python -m agent_lab 391` 单练，完成后对比
`python -m agent_lab practice joint-time-shared` 和
`python -m agent_lab practice joint-time-independent`。
[离线样本](joint_diagnosis.py) 假定观察期内时钟偏移恒定。时间重叠只能支持
进一步核查，还需要请求标识等证据才能关联具体调用。

### 同一查询重试两次，哪次对应这条执行记录

运行 `python -m agent_lab practice joint-match-demo`。把客户端调用固定，移动数据库
执行窗口，找出最早和最晚能放入的位置。用 `python -m agent_lab 392` 单练，再运行
`python -m agent_lab practice joint-match-retry` 比较两次尝试。

完成 391 和 392 后运行 `python -m agent_lab practice joint-match-flow`。本题只分析
成功同步返回的调用。对客户端已超时、服务端仍在执行的记录，需要重新定义时间约束。

运行 `python -m agent_lab practice joint-shift-demo`。假设整个批次中两台机器的
时钟偏移不变，在同一条数轴上画出三次查询允许的校正范围。前两次只有一个
共同取值。加入第三次后，哪两条记录给出的限制最紧？

补完 393 后运行 `python -m agent_lab 393` 和 `python -m agent_lab practice joint-shift-edge`。
再用 `python -m agent_lab practice joint-shift-flow` 串联 392，检查返回的证据编号
能否定位原始调用。复盘时分别考虑时钟漂移和调用关联错误。

### LAB-394 至 LAB-404 联合验收

运行 `python -m agent_lab practice joint-review-demo` 预览工单。每题的演示命令见
[学习导航](GUIDE.md)。可以直接选题，单练会提供所需的上游输入。

1. 394–397 先画出偏移集合，再叠加连接池拥堵时段。注意整数闭区间和时间半开区间的区别。
2. 398–401 判断 75% 覆盖要求是否成立。若答案随偏移变化，先核对反例，再花预算探测一次。
3. 402–404 复算、审核引用并决定是否放行。把版本变化与权限撤销分开分析。

用 `python -m agent_lab progress joint-review-flow` 找到未完成的题。
全部补完后运行 `python -m agent_lab practice joint-review-flow`。同一份工单会经过
三种模拟发布条件。复盘时解释为什么证据足以证明覆盖比例，却不足以证明故障原因。

### LAB-405 从单条查询转向整批订单

运行 `python -m agent_lab practice sampling-demo`。上一题核验了一次执行，
现在值班同事想知道整批请求中慢请求占多少。先列出每条轨迹的入样概率，
想想哪些请求在日志中出现得更频繁。补完后运行 `python -m agent_lab 405`，
再对比 `python -m agent_lab practice sampling-tail` 和
`python -m agent_lab practice sampling-replay`。两次收到的消息条数不同，
独立请求相同。即便校正了采样偏差，小样本仍会带来不确定性。

运行 `python -m agent_lab practice sampling-impact-demo`，先预测哪条轨迹失效
会让结论变化最大。补完后运行 `python -m agent_lab 406`，再用
`python -m agent_lab practice sampling-impact-single` 检查重复投递。
完成 405 后可运行 `python -m agent_lab practice sampling-impact-flow` 复算。
这里仅在内存中模拟缺失，影响大的记录值得核验，不能据此剔除。

运行 `python -m agent_lab practice sampling-size-demo`，给两批请求各画三根
代表权重的柱子。哪一批更依赖单个请求？补完后运行 `python -m agent_lab 407`
和 `python -m agent_lab practice sampling-size-compare`。若已完成 405，
再用 `python -m agent_lab practice sampling-size-flow` 对照加权占比与有效样本量。
有效样本量描述权重集中程度，不能单凭这个数判断估计误差。

运行 `python -m agent_lab practice sampling-range-demo`。假设订单轨迹都在，
但配置快照只保留了每条轨迹入样概率的上下限。先手画两组可能的配置，
再补完 `python -m agent_lab 408` 对应的题目。运行
`python -m agent_lab practice sampling-range-alert` 看告警能否确定。
完成 405 后，用 `python -m agent_lab practice sampling-range-flow` 复算两端。
固定样本后改变配置得到的范围并不提供总体慢请求占比的置信水平。

运行 `python -m agent_lab practice sampling-shared-demo`，把实例 A 的开关
分别拨到两个端点，观察同一实例上两条轨迹的权重怎样一起变化。补完后运行
`python -m agent_lab 409` 和 `python -m agent_lab practice sampling-shared-alert`。
完成 408 后再运行 `python -m agent_lab practice sampling-shared-flow`。
复盘时指出独立配置允许、共享配置却无法实现的一组概率。

运行 `python -m agent_lab practice sampling-flip-demo`，分别从告警线两侧
推演。补完后用 `python -m agent_lab 410` 单练，再用
`python -m agent_lab practice sampling-flip-edge` 将第一次的结果作为第二次的起点。
完成 409 后可运行 `python -m agent_lab practice sampling-flip-flow`。
这些假设配置用于解释判断对输入的敏感程度，演练不会修改实际采样配置。

运行 `python -m agent_lab practice sampling-audit-demo`，先比较两份提案。
每次从完整提案出发撤销一项，记录告警状态。补完后运行 `python -m agent_lab 411`
和 `python -m agent_lab practice sampling-audit-drop`。完成 410 后运行
`python -m agent_lab practice sampling-audit-flow`。如果模型把“每项都必要”
写成“没有更短方案”，你会用哪份配置反驳？

运行 `python -m agent_lab practice sampling-budget-demo`，把预算分给不同实例，
比较查询后还剩多大的告警差额范围。补完后运行 `python -m agent_lab 412` 和
`python -m agent_lab practice sampling-budget-plan`。完成 409 后再运行
`python -m agent_lab practice sampling-budget-flow`，观察模拟回执如何改变判断。
规划阶段只能使用查询成本与已有概率范围，不能提前查看回执。

如果 B 的配置已经确认，C 的副本却给出了不同范围，先运行
`python -m agent_lab practice sampling-support-demo`。在数轴上标出每个副本
支持的点，检查重发会不会改变结论。补完后运行 `python -m agent_lab 413` 和
`python -m agent_lab practice sampling-support-gap`。完成 409 后再用
`python -m agent_lab practice sampling-support-flow` 回放不同候选，判断能否确认告警。

运行 `python -m agent_lab practice sampling-snapshot-demo`，把副本编号写在行上，
把实例编号写在列上，只勾选目标版本中支持目标概率的格子。补完后运行
`python -m agent_lab 414` 和 `python -m agent_lab practice sampling-snapshot-split`。
完成 413 后用 `python -m agent_lab practice sampling-snapshot-flow` 观察，
为什么补到一条新回执后，单项结论没变，整份快照却有了足够的引用。

运行 `python -m agent_lab practice sampling-domain-demo`，左侧写区域，右侧写
采集器，给每条连线标上副本编号。补完后运行 `python -m agent_lab 415` 和
`python -m agent_lab practice sampling-domain-rematch`。完成 414 后再用
`python -m agent_lab practice sampling-domain-flow` 对照前两个支持者和全部支持者。
本工单仅检查两类已知依赖，其他共用的上游服务仍可能影响证据。

运行 `python -m agent_lab practice sampling-proof-demo`，在图上圈出两个顶点，
检查每条候选边是否至少接触一个圈。补完后运行 `python -m agent_lab 416` 和
`python -m agent_lab practice sampling-proof-gap`。若已完成 415，再运行
`python -m agent_lab practice sampling-proof-flow`。试着向值班同事分别说明
为什么能选出这么多条引用，以及为什么无法再多选一条。

运行 `python -m agent_lab practice sampling-repair-demo`，先划掉已撤销的边，
标出现有引用占用的区域和采集器。补完后运行 `python -m agent_lab 417` 和
`python -m agent_lab practice sampling-repair-chain`。完成 416 后再用
`python -m agent_lab practice sampling-repair-flow` 核验修复后的整组引用。
注意登记表仍保留历史条目，只有当前有效的副本才能参与替换。

运行 `python -m agent_lab practice sampling-commit-demo`，先写下版本变化和授权
撤销分别会影响哪些检查。补完后运行 `python -m agent_lab 418` 和
`python -m agent_lab practice sampling-commit-race`。完成 417 后再运行
`python -m agent_lab practice sampling-commit-flow`。本题用纯函数模拟一次提交，
真实服务还需要让版本校验与状态写入处于同一原子操作中。

运行 `python -m agent_lab practice sampling-timeout-demo`，在时间轴上标出预期
版本、目标提交版本、当前版本和日志保留窗口。补完后运行 `python -m agent_lab 419`
和 `python -m agent_lab practice sampling-timeout-lag`。完成 418 后再用
`python -m agent_lab practice sampling-timeout-flow` 回放响应丢失的场景。
最后一组日志来自另一种可能的提交历史，用来检查同路径不同编号的情况。

### LAB-420 引用修复综合验收

运行 `python -m agent_lab practice sampling-report-demo`，分别记录提交时和准备
报告时的版本与权限。补完后运行 `python -m agent_lab 420` 和
`python -m agent_lab practice sampling-report-redact`，检查每个状态能展示哪些编号。

用 `python -m agent_lab progress sampling-report-flow` 查看 416–420 的进度。
全部补完后运行 `python -m agent_lab practice sampling-report-flow`，观察同一次
修复在四种报告条件下的结果。模拟只在内存中进行，不写入或发送真实工单。

### LAB-421 并行会话的上下文恢复

运行 `python -m agent_lab practice checkpoint-demo`。在纸上画三条日志，
用箭头从分析和报告指向它们依赖的事件。工具调用结果尚未落盘时，
即使报告文本已保存，也要检查它引用的分析是否仍能恢复。

补完后运行 `python -m agent_lab 421` 和 `python -m agent_lab practice checkpoint-cascade`。
再用 `python -m agent_lab practice checkpoint-catchup` 对照工具日志补齐后的结果。
演练只计算内存中的可读范围，不会删除历史记录。

运行 `python -m agent_lab practice checkpoint-fetch-demo`，给每条流分别标出
本地位置、归档上限和目标所需位置。先尝试恢复报告第 3 条，再改成第 2 条。
补完后运行 `python -m agent_lab 422` 和 `python -m agent_lab practice checkpoint-fetch-limit`。
完成 421 后再用 `python -m agent_lab practice checkpoint-fetch-flow` 复核计划，
观察补读成功后为什么仍有本地记录暂不可见。

运行 `python -m agent_lab practice checkpoint-gap-demo`。先圈出目标前缀内的
事件，再沿依赖标出缺失记录。补完后运行 `python -m agent_lab 423` 和
`python -m agent_lab practice checkpoint-gap-chain`。完成 422 后再用
`python -m agent_lab practice checkpoint-gap-flow` 对照两题的返回约定。
无法补读时，422 返回空值 None，423 则给出可核对的失败原因。

运行 `python -m agent_lab practice checkpoint-batch-demo`。把每个目标所需的记录
写成“流名和位置”，圈出不同目标共用的部分。补完后运行 `python -m agent_lab 424`
和 `python -m agent_lab practice checkpoint-batch-budget`。完成 422 后再用
`python -m agent_lab practice checkpoint-batch-flow` 比较两档预算。注意区分
预算暂时不够、归档永久缺失和本地已经可读这三种情况。

运行 `python -m agent_lab practice checkpoint-replay-demo`。补读完成后，
先画一张表，每列是一条流，每行记录一轮结束时已经应用的位置。
补完后运行 `python -m agent_lab 425` 和 `python -m agent_lab practice checkpoint-replay-rounds`。
完成 421 后再用 `python -m agent_lab practice checkpoint-replay-flow` 核对可恢复边界。
回放只读取已保存的事件，不会重新执行原工具调用。

运行 `python -m agent_lab practice checkpoint-seal-demo`。分别写下每条流已完成的
区间和下一轮可见的位置，检查重试之前的回执是否还能使用。补完后运行
`python -m agent_lab 426` 和 `python -m agent_lab practice checkpoint-seal-retry`。
完成 425 后再用 `python -m agent_lab practice checkpoint-seal-flow` 验证首轮计划。
演练仅在内存中计算新位置，不写入真实检查点。

运行 `python -m agent_lab practice checkpoint-lease-demo`，分别画出时刻 19 和 20
已完成、处理中与待派发的区间。补完后运行 `python -m agent_lab 427` 和
`python -m agent_lab practice checkpoint-lease-expiry`。完成 426 后再运行
`python -m agent_lab practice checkpoint-lease-flow`，观察补派前后还缺哪份回执。

运行 `python -m agent_lab practice checkpoint-wake-demo`，在每段未完成的位置旁
标出覆盖它的租约分别何时到期。补完后运行 `python -m agent_lab 428` 和
`python -m agent_lab practice checkpoint-wake-overlap`。完成 427 后再用
`python -m agent_lab practice checkpoint-wake-flow` 检查定时器是否提前唤醒。
这里使用模拟时钟，只计算时刻，不启动后台任务。

运行 `python -m agent_lab practice checkpoint-timer-demo`，按接收顺序记下每条
消息处理后的代号和到期时刻。补完后运行 `python -m agent_lab 429` 和
`python -m agent_lab practice checkpoint-timer-race`。完成 428 后再运行
`python -m agent_lab practice checkpoint-timer-flow`。前两次到期时间来自租约
计算，第三次模拟调度器主动改回原时刻。观察重启后保留代号的作用。

### LAB-430 回放调度综合验收

运行 `python -m agent_lab practice checkpoint-action-demo`，假设调度器收到有效
回调后才读取最新回执。分别推演整段完成与只完成首条的情况。补完后运行
`python -m agent_lab 430` 和 `python -m agent_lab practice checkpoint-action-race`。

用 `python -m agent_lab progress checkpoint-action-flow` 检查 426–430 的进度。
全部补完后运行 `python -m agent_lab practice checkpoint-action-flow`。
演练复用同一批定时器消息，分别注入两种回执，最后再检查一份自相矛盾的快照。
整个过程只在内存中返回调度决策。

### LAB-431 复核调度快照

运行 `python -m agent_lab practice checkpoint-snapshot-demo`，按版本分行，
按回执状态、待派发区间、唤醒时间分列。试着标记“未收到时间”和“收到 None”。
补完后运行 `python -m agent_lab 431` 和 `python -m agent_lab practice checkpoint-snapshot-mix`。
完成 430 后再运行 `python -m agent_lab practice checkpoint-snapshot-flow`，
观察三批输入中哪一批可以进入业务判断。

运行 `python -m agent_lab practice checkpoint-reserve-demo`，按请求到达顺序写下
每一步的版本与登记表。补完后运行 `python -m agent_lab 432` 和
`python -m agent_lab practice checkpoint-reserve-race`。完成 430、431 后，
用 `python -m agent_lab practice checkpoint-reserve-flow` 跟踪同一批区间从快照
到登记的过程。这里仅模拟一次原子状态转换，尚未向工作进程投递消息。

运行 `python -m agent_lab practice checkpoint-outbox-demo`，按流列出每个区间的
原始消息标识，划掉已有队列确认的段。补完后运行 `python -m agent_lab 433` 和
`python -m agent_lab practice checkpoint-outbox-restart`。完成 432 后再用
`python -m agent_lab practice checkpoint-outbox-flow` 观察两批补投的顺序。
队列确认只说明消息已经被接收，整轮回放能否提交还要看 LAB-426 的完成回执。

运行 `python -m agent_lab practice checkpoint-delivery-demo`，分别写下每次消费的
原始区间、实际应用区间和提交后的游标。用 `python -m agent_lab 434` 独立验收，
再运行 `python -m agent_lab practice checkpoint-delivery-retry`。完成 433 后用
`python -m agent_lab practice checkpoint-delivery-flow` 观察两批消息为何触发三次消费。
这里用内存状态模拟单流原子提交，未连接真实队列或数据库。

运行 `python -m agent_lab practice checkpoint-commit-demo`，画出 A、B、C 的读写时间线。
用 `python -m agent_lab 435` 独立验收，再跑 `python -m agent_lab practice checkpoint-commit-race`。
补完 434 后运行 `python -m agent_lab practice checkpoint-commit-flow`。这里把 434 的返回值
当作候选计划，只有 435 批准后才能写入。场景按固定顺序交错执行，未启动真实线程。

运行 `python -m agent_lab practice checkpoint-fence-demo`，在时间线上分别标记游标和恢复代号。
用 `python -m agent_lab 436` 独立验收，再运行 `python -m agent_lab practice checkpoint-fence-aba`。
完成 435 后用 `python -m agent_lab practice checkpoint-fence-flow` 观察哪次提交真正获准。
本题只在内存中模拟同一临界区内的检查和提交，假设恢复代号不会随快照回退。

运行 `python -m agent_lab practice checkpoint-publish-demo`，画出报告到工具的依赖链。
用 `python -m agent_lab 437` 独立验收，再运行 `python -m agent_lab practice checkpoint-publish-race`。
补完 421 和 436 后运行 `python -m agent_lab practice checkpoint-publish-flow`。
三个分支从同一快照出发，比较各分支最终可见的上下文。这里在内存中模拟整批切换。

运行 `python -m agent_lab practice checkpoint-receipt-demo`，画出清理和连续封账两条边界。
用 `python -m agent_lab 438` 单练，再运行 `python -m agent_lab practice checkpoint-receipt-lag`。
完成 437 后运行 `python -m agent_lab practice checkpoint-receipt-flow`。比较目标相同的
两次恢复，解释为什么不能用最新代号代替原请求的结果。副本同步和清理均用内存数据模拟。

运行 `python -m agent_lab practice checkpoint-watermark-demo`，分两行画出序号 12 到 15 的进度。
用 `python -m agent_lab 439` 单练，再运行 `python -m agent_lab practice checkpoint-watermark-gap`。
完成 438 后运行 `python -m agent_lab practice checkpoint-watermark-flow`，观察同一条回执
何时从 pending 变为 confirmed。两路通知都由内存样本提供。

运行 `python -m agent_lab practice checkpoint-refill-demo`，逐列标出补齐序号 11–16 的成本。
用 `python -m agent_lab 440` 独立验收，再运行 `python -m agent_lab practice checkpoint-refill-budget`。
完成 439 后运行 `python -m agent_lab practice checkpoint-refill-flow`。两档预算从同一份缓存出发，
假设请求都在本轮成功返回。比较多花一个单位的预算能让多少条回执开放查询。

运行 `python -m agent_lab practice checkpoint-credit-demo`，记录每次醒来时的余额和不足一枚的时长。
用 `python -m agent_lab 441` 独立验收，再运行 `python -m agent_lab practice checkpoint-credit-wake`。
完成 439、440 后运行 `python -m agent_lab practice checkpoint-credit-flow`。场景使用模拟时钟，
只在令牌够用时发起一次补取，假设两路都成功返回。

运行 `python -m agent_lab practice checkpoint-share-demo`，画出第 0、5、10 秒的队列和余额。
用 `python -m agent_lab 442` 独立验收，再运行 `python -m agent_lab practice checkpoint-share-queue`。
完成 441 后运行 `python -m agent_lab practice checkpoint-share-flow`。在模拟时钟下观察
同一轮的多个试算如何共用一份快照，记录最后生效的那次决策。

运行 `python -m agent_lab practice checkpoint-grant-demo`，预测乙两次尝试的结果。
用 `python -m agent_lab 443` 独立验收，再运行 `python -m agent_lab practice checkpoint-grant-race`。
完成 442 后运行 `python -m agent_lab practice checkpoint-grant-flow`。场景在临时目录创建
SQLite 数据库，先释放用于制造竞争的测试锁，再由甲开启自己的事务。退出时清理临时文件。

运行 `python -m agent_lab practice checkpoint-finish-demo`，分别记录读者与写者可见的版本。
用 `python -m agent_lab 444` 独立验收，再运行 `python -m agent_lab practice checkpoint-finish-lock`。
完成 443 后运行 `python -m agent_lab practice checkpoint-finish-flow`。两个连接使用本地临时
SQLite 数据库和回滚日志，回调控制释放读锁的时机，无需实际睡眠。

运行 `python -m agent_lab practice checkpoint-scan-demo`，画出两次查询时的未确认凭证列表。
用 `python -m agent_lab 445` 独立验收，再运行 `python -m agent_lab practice checkpoint-scan-pages`。
完成 444 后运行 `python -m agent_lab practice checkpoint-scan-flow`。用另一个 SQLite 连接
模拟重启后的扫描器，观察同一轮的固定上界与跨轮重扫如何配合。

运行 `python -m agent_lab practice checkpoint-claim-demo`，画出甲乙的租约有效区间。
用 `python -m agent_lab 446` 独立验收，再运行 `python -m agent_lab practice checkpoint-claim-expiry`。
完成 445 后运行 `python -m agent_lab practice checkpoint-claim-flow`。临时 SQLite 数据库中的
两个连接按固定顺序执行，观察交付确认如何改变旧扫描结果的可用性。

运行 `python -m agent_lab practice checkpoint-ack-demo`，按领取代号画出两次租约和确认时刻。
用 `python -m agent_lab 447` 独立验收，再运行 `python -m agent_lab practice checkpoint-ack-late`。
完成 445、446 后运行 `python -m agent_lab practice checkpoint-ack-flow`，观察凭证何时退出待投列表。
场景使用临时 SQLite 数据库，独立验收用触发器模拟任一张表写入失败。

运行 `python -m agent_lab practice checkpoint-audit-demo`，为每个版本列出凭证、领取、确认和来源。
用 `python -m agent_lab 448` 独立验收，再运行 `python -m agent_lab practice checkpoint-audit-gaps`。
完成 447 后运行 `python -m agent_lab practice checkpoint-audit-flow`，对比三次查询的结果。
练习只审计本地临时 SQLite 数据，不执行清理。

运行 `python -m agent_lab practice checkpoint-view-demo`，预测版本 9 在两轮审计中的状态。
用 `python -m agent_lab 449` 单练，再运行 `python -m agent_lab practice checkpoint-view-pages`。
补完 448 后运行 `python -m agent_lab practice checkpoint-view-flow`。两个连接使用本地临时
SQLite 数据库，WAL 模式允许写者在读者保留快照期间提交确认。

运行 `python -m agent_lab practice checkpoint-pressure-demo`，比较三次采样的总帧数和已回写帧数。
用 `python -m agent_lab 450` 独立验收，再运行 `python -m agent_lab practice checkpoint-pressure-band`。
完成 449 后运行 `python -m agent_lab practice checkpoint-pressure-flow`。演示和联练使用临时
SQLite 数据库，每次采样都会尝试被动回写。阈值只用于教学，回写完成不代表文件已缩小。

运行 `python -m agent_lab practice checkpoint-detach-demo`，标出读取、退出快照和生成报告的时刻。
用 `python -m agent_lab 451` 单练，再运行 `python -m agent_lab practice checkpoint-detach-limit`。
完成 448、449 后运行 `python -m agent_lab practice checkpoint-detach-flow`。生成回调使用固定文本，
并通过本地临时数据库模拟新增确认。对比报告中的历史状态与下一次查询的结果。

运行 `python -m agent_lab practice checkpoint-spool-demo`，分别计算两行 JSON 编码后的字节数。
用 `python -m agent_lab 452` 单练，再运行 `python -m agent_lab practice checkpoint-spool-limit`。
完成 448、449 后运行 `python -m agent_lab practice checkpoint-spool-flow`。观察本地临时流
如何跨过读事务的结束时刻，并在报告生成后关闭。

运行 `python -m agent_lab practice checkpoint-consume-demo`，比较生成器取走的记录与实际输入。
用 `python -m agent_lab 453` 独立验收，再运行 `python -m agent_lab practice checkpoint-consume-short`。
完成 452 后运行 `python -m agent_lab practice checkpoint-consume-flow`。生成器固定读取两行，
观察第三行存在时报告能否交付。读完输入只能证明消费完整，报告内容仍需单独核对。

运行 `python -m agent_lab practice checkpoint-findings-demo`，按版本对齐证据和报告中的异常。
用 `python -m agent_lab 454` 单练，再运行 `python -m agent_lab practice checkpoint-findings-diff`。
完成 453 后运行 `python -m agent_lab practice checkpoint-findings-flow`。生成器使用固定样本，
三版清单共用原始证据。练习只核对结构化字段，不判断报告正文的语义。

运行 `python -m agent_lab practice checkpoint-parse-demo`，判断每份清单应在哪一步被拦截。
用 `python -m agent_lab 455` 独立验收，再运行 `python -m agent_lab practice checkpoint-parse-errors`。
完成 454 后运行 `python -m agent_lab practice checkpoint-parse-flow`，观察通过格式校验的清单
为何仍可能无法交付。所有模型输出均来自固定 JSON 样本。

运行 `python -m agent_lab practice checkpoint-repair-demo`，逐轮记下错误码、行号和剩余次数。
用 `python -m agent_lab 456` 单练，再运行 `python -m agent_lab practice checkpoint-repair-cycle`。
完成 454、455 后运行 `python -m agent_lab practice checkpoint-repair-flow`。观察脚本生成器
如何修复版本字段却改错状态，区分解析成功和可以交付。

运行 `python -m agent_lab practice checkpoint-review-demo`，按版本列出修订前后各自的错误。
用 `python -m agent_lab 457` 独立验收，再运行 `python -m agent_lab practice checkpoint-review-regression`。
完成 454 后运行 `python -m agent_lab practice checkpoint-review-flow`，跟踪三轮中哪些稿件成为
下一轮的比较基准。所有修订稿均为离线样本。

运行 `python -m agent_lab practice checkpoint-rebase-demo`，对比原稿在新旧证据下的漏报版本。
用 `python -m agent_lab 458` 单练，再运行 `python -m agent_lab practice checkpoint-rebase-refresh`。
完成 454、457 后运行 `python -m agent_lab practice checkpoint-rebase-flow`。观察同一份修订稿
为什么会在刷新基准后得到不同的评价。场景用固定样本模拟证据变化。

运行 `python -m agent_lab practice checkpoint-merge-demo`，按版本列出共同原稿、当前稿与模型修订稿。
用 `python -m agent_lab 459` 单练，再运行 `python -m agent_lab practice checkpoint-merge-conflict`。
完成 454 后运行 `python -m agent_lab practice checkpoint-merge-flow`，观察合并后仍要重新核实的
异常。场景在内存中模拟两方编辑，不写入实际报告。

运行 `python -m agent_lab practice checkpoint-choice-demo`，按版本列出审阅时和现在的三方内容。
用 `python -m agent_lab 460` 单练，再运行 `python -m agent_lab practice checkpoint-choice-stale`。
完成 459 后运行 `python -m agent_lab practice checkpoint-choice-flow`。两个分支使用同一批
模拟裁决，比较旧裁决作废后是否还要重新送审。

运行 `python -m agent_lab practice checkpoint-history-demo`，在时间线上标出审阅时刻和日志保留边界。
用 `python -m agent_lab 461` 单练，再运行 `python -m agent_lab practice checkpoint-history-trim`。
完成 460 后运行 `python -m agent_lab practice checkpoint-history-flow`，比较仅核对当前内容和
追加历史检查后留下的裁决。变更日志使用离线样本。

运行 `python -m agent_lab practice checkpoint-suffix-demo`，标出每页已读和已清理的区间。
用 `python -m agent_lab 462` 单独验收，再运行 `python -m agent_lab practice checkpoint-suffix-gap`。
完成 461 后运行 `python -m agent_lab practice checkpoint-suffix-flow`，解释为什么末页没有记录，
仍能帮助确认一项裁决可以沿用。

运行 `python -m agent_lab practice checkpoint-revision-demo`，比较行数和修订数。
用 `python -m agent_lab 463` 单练，再用 `python -m agent_lab practice checkpoint-revision-group`
验证同一修订的明细是否齐全。完成 462 后运行 `python -m agent_lab practice checkpoint-revision-flow`，
观察内存 SQLite 中清理边界追上游标后，第二页为何可以直接读到本轮上界。

运行 `python -m agent_lab practice checkpoint-chunk-demo`，标出每块的末行和每次修订的末行。
用 `python -m agent_lab 464` 单练，再运行 `python -m agent_lab practice checkpoint-chunk-stop`。
完成 461 后运行 `python -m agent_lab practice checkpoint-chunk-flow`，观察第二块怎样影响旧裁决。
这里直接消费 SQLite 游标，无需先将整次修订读入内存。

运行 `python -m agent_lab practice checkpoint-rechunk-demo`，分别按两行和三行给同一修订分块。
用 `python -m agent_lab 465` 单练，再运行 `python -m agent_lab practice checkpoint-rechunk-seal`。
完成 464 后运行 `python -m agent_lab practice checkpoint-rechunk-flow`，解释为何凭证 9 出现两次，
恢复时只需处理其中一次。

运行 `python -m agent_lab practice checkpoint-trigger-demo`，画出两条 INSERT 各自影响的行。
用 `python -m agent_lab 466` 单练，再运行 `python -m agent_lab practice checkpoint-trigger-abort`。
完成 465 后运行 `python -m agent_lab practice checkpoint-trigger-flow`，解释为什么版本相同的两行
都应计数。练习仅使用内存 SQLite，提交外层事务仍由调用方负责。

运行 `python -m agent_lab practice checkpoint-probe-demo`，预测直接重试会报错的行。
用 `python -m agent_lab 467` 单练，再运行 `python -m agent_lab practice checkpoint-probe-duplicate`。
完成 466 后运行 `python -m agent_lab practice checkpoint-probe-flow`，比较两次定位的首错下标，
区分批次中的行号和修订中的写入位置。

运行 `python -m agent_lab practice checkpoint-minimax-demo`，画出首轮试写后的两种结果。
用 `python -m agent_lab 468` 单练，再运行 `python -m agent_lab practice checkpoint-minimax-plan`。
完成 467 后运行 `python -m agent_lab practice checkpoint-minimax-flow`，对照全部成功时的实际开销
和两套方案各自的最坏费用。费用按固定样本计算，未测量 SQLite 耗时。

运行 `python -m agent_lab practice checkpoint-replan-demo`，分别记录试写后的候选范围和余额。
用 `python -m agent_lab 469` 单练，再运行 `python -m agent_lab practice checkpoint-replan-timeout`。
完成 468 后运行 `python -m agent_lab practice checkpoint-replan-flow`，比较初始预算为 15 和 20
时的停止原因。试写结果由离线回调提供。

运行 `python -m agent_lab practice checkpoint-transfer-demo`，圈出新旧批次从头连续相同的行。
用 `python -m agent_lab 470` 单练，再运行 `python -m agent_lab practice checkpoint-transfer-edit`。
完成 469 后运行 `python -m agent_lab practice checkpoint-transfer-flow`，解释为什么快照变化会
影响可复用的证据，却不改变之前的试写账单。

运行 `python -m agent_lab practice checkpoint-reconcile-demo`，分别列出两条分支的试写编号。
用 `python -m agent_lab 471` 单练，再运行 `python -m agent_lab practice checkpoint-reconcile-conflict`。
完成 470 后运行 `python -m agent_lab practice checkpoint-reconcile-flow`，比较两种场景中
首错范围的差异，解释为什么总费用保持一致。

运行 `python -m agent_lab practice checkpoint-ground-demo`，画出每份报告的证据来源。
用 `python -m agent_lab 472` 单练，再运行 `python -m agent_lab practice checkpoint-ground-cycle`。
完成 471 后运行 `python -m agent_lab practice checkpoint-ground-flow`，对照仍有依据的结论和
全部已经发生的费用，解释为什么两者来自不同范围的报告。

运行 `python -m agent_lab practice checkpoint-sources-demo`，列出能同时支持两份报告的来源组合。
用 `python -m agent_lab 473` 单练，再运行 `python -m agent_lab practice checkpoint-sources-share`。
完成 472 后运行 `python -m agent_lab practice checkpoint-sources-flow`，观察每组来源能支持哪些报告。
本题的费用是未来复核的开销，历史试写账单保持不变。

运行 `python -m agent_lab practice checkpoint-rank-demo`，列出最先检查的三个组合。
用 `python -m agent_lab 474` 单练，再运行 `python -m agent_lab practice checkpoint-rank-limit`。
完成 473 后运行 `python -m agent_lab practice checkpoint-rank-flow`，比较达到检查上限和找到
最优方案时的停止条件。单题还会从 500 个免费来源中只读取靠前的候选。

运行 `python -m agent_lab practice checkpoint-race-demo`，分别画出派发顺序和完成顺序。
用 `python -m agent_lab 475` 单练，再运行 `python -m agent_lab practice checkpoint-race-early`。
完成 474 后运行 `python -m agent_lab practice checkpoint-race-flow`，解释为何 a 通过后仍需等待
空集的结果。并行过程由固定回调模拟，方案报价不包含并行检查本身的开销。

运行 `python -m agent_lab practice checkpoint-drain-demo`，分别列出任务上限、已知费用和剩余预留。
用 `python -m agent_lab 476` 单练，再运行 `python -m agent_lab practice checkpoint-drain-pending`。
完成 475 后运行 `python -m agent_lab practice checkpoint-drain-flow`。调度器发出撤销请求后
停止等待这些候选，结算器继续核对离线回执。这里仅统计被撤销任务的检查费用。

运行 `python -m agent_lab practice checkpoint-route-demo`，把共享队列和暂存区画成两列。
用 `python -m agent_lab 477` 单练，再运行 `python -m agent_lab practice checkpoint-route-full`。
完成 476 后运行 `python -m agent_lab practice checkpoint-route-flow`，观察同一任务编号在两轮
结算中对应的费用，解释为何暂存已满时仍能直接交付匹配的队首回执。

运行 `python -m agent_lab practice checkpoint-waiters-demo`，分别记录等待顺序、共享队首和暂存内容。
用 `python -m agent_lab 478` 单练，再运行 `python -m agent_lab practice checkpoint-waiters-yield`。
完成 477 后运行 `python -m agent_lab practice checkpoint-waiters-flow`，解释第 6 轮尚未登记时，
第 9 轮为什么仍然能取到排在它后面的消息。

运行 `python -m agent_lab practice checkpoint-park-demo`，逐个时间片记录队首、版本和已尝试轮次。
用 `python -m agent_lab 479` 单练，再运行 `python -m agent_lab practice checkpoint-park-idle`。
完成 478 后运行 `python -m agent_lab practice checkpoint-park-flow`，解释为什么四个时间片
只需三次读取。这里用固定版本序列模拟消息到达。

运行 `python -m agent_lab practice checkpoint-signal-demo`，标出读空、广播、关闭和开始等待的顺序。
用 `python -m agent_lab 480` 单练，再运行 `python -m agent_lab practice checkpoint-signal-close`。
完成 479 后运行 `python -m agent_lab practice checkpoint-signal-flow`，观察版本变化如何让
暂停的轮询恢复。单题用可控时钟和脚本模拟虚假唤醒，无需真实休眠。

运行 `python -m agent_lab practice checkpoint-ring-demo`，画出三个槽位在两次写入后的版本。
用 `python -m agent_lab 481` 单练，再运行 `python -m agent_lab practice checkpoint-ring-wrap`。
完成 480 后运行 `python -m agent_lab practice checkpoint-ring-flow`，解释为什么两个消费者
收到同一版本通知，却只有一位能够连续读取。

运行 `python -m agent_lab practice checkpoint-bridge-demo`，标出缺少的版本和两段记录的重叠点。
用 `python -m agent_lab 482` 单练，再运行 `python -m agent_lab practice checkpoint-bridge-conflict`。
完成 481 后运行 `python -m agent_lab practice checkpoint-bridge-flow`，观察版本 6 覆盖旧槽位后，
本轮为什么仍能完整交付版本 2 到 5。归档由内存样本模拟。

运行 `python -m agent_lab practice checkpoint-block-demo`，分别标出归档块和请求区间。
用 `python -m agent_lab 483` 单练，再运行 `python -m agent_lab practice checkpoint-block-corrupt`。
完成 482 后运行 `python -m agent_lab practice checkpoint-block-flow`，说明整块校验和重叠点核对
分别能发现哪些问题。二进制样本和清单均在内存中生成。

运行 `python -m agent_lab practice checkpoint-index-demo`，把请求区间画在两块归档上。
用 `python -m agent_lab 484` 单练，再运行 `python -m agent_lab practice checkpoint-index-gap`。
完成 483 后运行 `python -m agent_lab practice checkpoint-index-flow`，比较校验条数和交付条数。
单题用回调模拟十亿项索引，只按需生成访问到的元数据。

运行 `python -m agent_lab practice checkpoint-pin-demo`，画出发布前后两个代次的同名块。
用 `python -m agent_lab 485` 单练，再运行 `python -m agent_lab practice checkpoint-pin-switch`。
完成 484 后运行 `python -m agent_lab practice checkpoint-pin-flow`，说明为什么读者在读取正文时
可以释放发布锁。练习使用内存归档，按固定顺序模拟发布与读取交错。

运行 `python -m agent_lab practice checkpoint-stream-demo`，画出代次引用和每个块的持有时间。
用 `python -m agent_lab 486` 单练，再运行 `python -m agent_lab practice checkpoint-stream-stop`。
完成 485 后运行 `python -m agent_lab practice checkpoint-stream-flow`，比较提前停止和自然耗尽时
打开的块数，确认发布新代次后仍能读取原来的第二块。

运行 `python -m agent_lab practice checkpoint-multi-demo`，按版本对齐三份归档。
用 `python -m agent_lab 487` 单练，再运行 `python -m agent_lab practice checkpoint-multi-conflict`。
完成 486 后运行 `python -m agent_lab practice checkpoint-multi-flow`，观察版本 3 的交付次数，
并解释为什么归并成功仍不能证明版本 4 存在。

运行 `python -m agent_lab practice checkpoint-fanin-demo`，画出两种归并顺序的中间结果。
用 `python -m agent_lab 488` 单练，再运行 `python -m agent_lab practice checkpoint-fanin-plan`。
完成 487 后运行 `python -m agent_lab practice checkpoint-fanin-flow`。场景用内存元组保存中间归档，
比较计划估算的输入条数和去重后实际读取的条数。

运行 `python -m agent_lab practice checkpoint-quota-demo`，列出每次写入期间仍要保留的输入。
用 `python -m agent_lab 489` 单练，再运行 `python -m agent_lab practice checkpoint-quota-tight`。
完成 488 后运行 `python -m agent_lab practice checkpoint-quota-flow`，对比额度 9 和 10 的执行结果。
写入和回收使用内存回调模拟，不会创建临时文件。

运行 `python -m agent_lab practice checkpoint-sweep-demo`，分别列出可尝试回收和实际删除的编号。
用 `python -m agent_lab 490` 单练，再运行 `python -m agent_lab practice checkpoint-sweep-race`。
完成 489 后运行 `python -m agent_lab practice checkpoint-sweep-flow`。本场景将删除请求先放入内存队列，
模拟发布后进程退出、队列丢失，观察重启后如何保护已发布的块。

运行 `python -m agent_lab practice checkpoint-delete-demo`，先预测三个请求各自影响几行。
用 `python -m agent_lab 491` 单练，再运行 `python -m agent_lab practice checkpoint-delete-rollback`。
完成 490 后运行 `python -m agent_lab practice checkpoint-delete-flow`。内存 SQLite 中预置了扫描后发生的变化，
对照回收报告、事务内的块清单和回滚后的块清单。

运行 `python -m agent_lab practice checkpoint-batchpin-demo`，预测读者 C 请求的两个块能否一起读取。
用 `python -m agent_lab 492` 单练，再运行 `python -m agent_lab practice checkpoint-batchpin-stale`。
完成 491 后运行 `python -m agent_lab practice checkpoint-batchpin-flow`。在同一个内存事务中依次模拟两种操作顺序，
观察读者换用有效块后，回收请求的结果如何变化。

运行 `python -m agent_lab practice checkpoint-unpin-demo`，分别写下甲、乙退出后仍需保留的登记。
用 `python -m agent_lab 493` 单练，再运行 `python -m agent_lab practice checkpoint-unpin-overlap`。
完成 492 后运行 `python -m agent_lab practice checkpoint-unpin-flow`，观察乙没有新增登记却仍需负责释放的块。
场景只在内存 SQLite 中删除读者登记，块本身留给回收流程处理。

运行 `python -m agent_lab practice checkpoint-grace-demo`，画出每个块从释放到注销的时间线。
用 `python -m agent_lab 494` 单练，再运行 `python -m agent_lab practice checkpoint-grace-boundary`。
完成 493 后运行 `python -m agent_lab practice checkpoint-grace-flow`。场景用整数模拟时间，
不实际等待。比较宽限期从 3 缩短到 2 时，多出的一次注销发生在哪个块上。

运行 `python -m agent_lab practice checkpoint-tune-demo`，分别计算空闲费和注销费，记得计入末次释放后的等待。
用 `python -m agent_lab 495` 单练，再运行 `python -m agent_lab practice checkpoint-tune-cost`。
完成 494 后运行 `python -m agent_lab practice checkpoint-tune-flow`，对照注销时间表核算费用。
价格是教学样本，选出的宽限期只针对这批历史事件。

运行 `python -m agent_lab practice checkpoint-backtest-demo`，先遮住当前批和后续批次，写下可用于调参的数据。
用 `python -m agent_lab 496` 单练，再运行 `python -m agent_lab practice checkpoint-backtest-shift`。
完成 495 后运行 `python -m agent_lab practice checkpoint-backtest-flow`，比较每批与全部评估批次的成本差额。
首批只提供历史数据，不计入评估总额。

运行 `python -m agent_lab practice checkpoint-overrun-demo`，在连续 2 至 4 批的限制下找出超支最多的一段。
用 `python -m agent_lab 497` 单练，再运行 `python -m agent_lab practice checkpoint-overrun-gap`。
完成 496 后运行 `python -m agent_lab practice checkpoint-overrun-flow`，比较第 4 批缺失和记录完整时的结果。
注意区分有记录且差额为零的批次和没有记录的批次。

运行 `python -m agent_lab practice checkpoint-attribution-demo`，先按块汇总两批差额，再还原区间净额。
用 `python -m agent_lab 498` 单练，再运行 `python -m agent_lab practice checkpoint-attribution-offset`。
完成 497 后运行 `python -m agent_lab practice checkpoint-attribution-flow`，从回测结果选择区间并核对模拟明细。
榜单反映各块的成本变化，仅凭金额无法确定负载变化的原因。

运行 `python -m agent_lab practice checkpoint-leaveout-demo`，写出全区间和两次独立排除后的榜首。
用 `python -m agent_lab 499` 单练，再运行 `python -m agent_lab practice checkpoint-leaveout-flip`。
完成 498 后运行 `python -m agent_lab practice checkpoint-leaveout-flow`，观察原先净节省的块如何反超。
每次排除都从完整明细开始，保留原账单。

运行 `python -m agent_lab practice checkpoint-diagnose-demo`，画出账单修订前后各次读取的版本号。
用 `python -m agent_lab 500` 单练，再运行 `python -m agent_lab practice checkpoint-diagnose-revision`。
完成 497 至 499 后运行 `python -m agent_lab practice checkpoint-diagnose-flow`，核对最终报告的版本、区间和榜首变化。
场景用内存迭代器模拟只读查询，不连接外部服务。

运行 `python -m agent_lab practice checkpoint-verdict-demo`，分别列出换榜记录能证明的身份和金额。
用 `python -m agent_lab 501` 单练，再运行 `python -m agent_lab practice checkpoint-verdict-amount`。
完成 500 后运行 `python -m agent_lab practice checkpoint-verdict-flow`。模型断言由固定元组模拟，
仅凭本次报告核验，不补查底层账单。

运行 `python -m agent_lab practice checkpoint-refine-demo`，对照已查完的批号和返回的明细。
用 `python -m agent_lab 502` 单练，再运行 `python -m agent_lab practice checkpoint-refine-partial`。
完成 501 后运行 `python -m agent_lab practice checkpoint-refine-flow`。补查由内存回调模拟，
观察第 5 批的同一条证据如何支持一条断言并反驳另一条。

运行 `python -m agent_lab practice checkpoint-shards-demo`，先列出每批收到的不同分片号。
用 `python -m agent_lab 503` 单练，再运行 `python -m agent_lab practice checkpoint-shards-repeat`。
完成 502 后运行 `python -m agent_lab practice checkpoint-shards-flow`，比较金额相抵和分片缺失时的裁决。
所有响应均由内存迭代器乱序提供。

运行 `python -m agent_lab practice checkpoint-routes-demo`，按前两位给四位键分组，标出每组命中的规则数。
用 `python -m agent_lab 504` 单练，再运行 `python -m agent_lab practice checkpoint-routes-overlap`。
完成 503 后运行 `python -m agent_lab practice checkpoint-routes-flow`，比较前缀规则数和实际需要的回包数。

运行 `python -m agent_lab practice checkpoint-route-diff-demo`，给每个两位前缀标出原分片和目标分片。
用 `python -m agent_lab 505` 单练，再运行 `python -m agent_lab practice checkpoint-route-diff-split`。
完成 504 后运行 `python -m agent_lab practice checkpoint-route-diff-flow`。只计算换归属的键数，
实际账单数量取决于数据分布，场景不会执行迁移。

运行 `python -m agent_lab practice checkpoint-volume-demo`，按每键最多一张账单的假设画出两种极端分布。
用 `python -m agent_lab 506` 单练，再运行 `python -m agent_lab practice checkpoint-volume-tighten`。
完成 505 后运行 `python -m agent_lab practice checkpoint-volume-flow`，观察哪些前缀统计能确定迁移量。

运行 `python -m agent_lab practice checkpoint-layout-demo`，先把四位键的前缀 110 转成整数区间。
用 `python -m agent_lab 507` 单练，再运行 `python -m agent_lab practice checkpoint-layout-forged`。
完成 506 后运行 `python -m agent_lab practice checkpoint-layout-flow`，区分计算上下界和验证端点可达这两步。

运行 `python -m agent_lab practice checkpoint-construct-demo`，分别写出由第一批或第二批承担迁移时的最小键序列。
用 `python -m agent_lab 508` 单练，再运行 `python -m agent_lab practice checkpoint-construct-order`。
完成 507 后运行 `python -m agent_lab practice checkpoint-construct-flow`，核验恰好迁移 9 张的模拟分布。

运行 `python -m agent_lab practice checkpoint-count-demo`，分别统计第一批迁移和第二批迁移的组合数。
用 `python -m agent_lab 509` 单练，再运行 `python -m agent_lab practice checkpoint-count-batches`。
完成 508 后运行 `python -m agent_lab practice checkpoint-count-flow`。比较构造器选出的样例与全部可行分布，
思考还需要什么假设才能把方案占比解释为概率。

运行 `python -m agent_lab practice checkpoint-capacity-demo`，分别列出超限方案和全部方案的权重总和。
用 `python -m agent_lab 510` 单练，再运行 `python -m agent_lab practice checkpoint-capacity-skew`。
完成 509 后运行 `python -m agent_lab practice checkpoint-capacity-flow`，对照所选容量与少预留一张时的风险。
权重范围和风险阈值均为教学假设，结论仅适用于相应模型。

运行 `python -m agent_lab practice checkpoint-binomial-demo`，先核对回放编号，再数超限次数。
用 `python -m agent_lab 511` 单练，再运行 `python -m agent_lab practice checkpoint-binomial-late`。
完成 510 后运行 `python -m agent_lab practice checkpoint-binomial-flow`，区分选容量时的风险上限、
模型给出的超限概率和检验的显著性水平。回放为固定教学样本，独立同分布是本题假设。

运行 `python -m agent_lab practice checkpoint-stops-demo`，先找出第 2 次检查时已经停止的路径。
用 `python -m agent_lab 512` 单练，再运行 `python -m agent_lab practice checkpoint-stops-overlap`。
完成 511 后运行 `python -m agent_lab practice checkpoint-stops-flow`。场景用小样本推导两个固定检验的告警门槛，
观察每次都按同一显著性水平检验时，整体误报概率是否仍在预算内。

运行 `python -m agent_lab practice checkpoint-calibrate-demo`，分别写下各检查点的累计预算和实际已用概率。
用 `python -m agent_lab 513` 单练，再运行 `python -m agent_lab practice checkpoint-calibrate-carry`。
完成 512 后运行 `python -m agent_lab practice checkpoint-calibrate-flow`，固定先前门槛，
检查当前门槛降低一档后哪些路径会新增告警。

运行 `python -m agent_lab practice checkpoint-shift-demo`，分别给提前误报、成功检出和未告警的路径标注回放次数。
用 `python -m agent_lab 514` 单练，再运行 `python -m agent_lab practice checkpoint-shift-delay`。
完成 513 后运行 `python -m agent_lab practice checkpoint-shift-flow`，观察风险变化时点如何影响同一套门槛的检出概率。
场景用回放次数衡量延迟和成本。

运行 `python -m agent_lab practice checkpoint-mixture-demo`，设想两种场景各做 256 次实验，比较预期检出次数。
用 `python -m agent_lab 515` 单练，再运行 `python -m agent_lab practice checkpoint-mixture-delay`。
完成 514 后运行 `python -m agent_lab practice checkpoint-mixture-flow`，观察只看成功检出的记录时，
两种场景在样本中的占比如何变化。

运行 `python -m agent_lab practice checkpoint-decompose-demo`，比较两轮评估中快慢场景的权重。
用 `python -m agent_lab 516` 单练，再运行 `python -m agent_lab practice checkpoint-decompose-reversal`。
完成 515 后运行 `python -m agent_lab practice checkpoint-decompose-flow`，核对各场景都变快时总体延迟的变化。
分解结果描述指标和权重的贡献，不能据此认定因果关系。

运行 `python -m agent_lab practice checkpoint-round-demo`，比较调整两项贡献各自带来的绝对误差。
用 `python -m agent_lab 517` 单练，再运行 `python -m agent_lab practice checkpoint-round-tie`。
完成 516 后运行 `python -m agent_lab practice checkpoint-round-flow`，核对报告显示的两项贡献之和。
继续计算时使用原始分数，保留小数仅用于展示。

运行 `python -m agent_lab practice checkpoint-precision-demo`，分别用精确值和显示值判断告警条件。
用 `python -m agent_lab 518` 单练，再运行 `python -m agent_lab practice checkpoint-precision-limit`。
完成 517 后运行 `python -m agent_lab practice checkpoint-precision-flow`，核对每档显示值是否同时保持两条规则的结果。

运行 `python -m agent_lab practice checkpoint-explain-demo`，按小数位数列出每条判断发生变化的位置。
用 `python -m agent_lab 519` 单练，再运行 `python -m agent_lab practice checkpoint-explain-greedy`。
完成 518 后运行 `python -m agent_lab practice checkpoint-explain-flow`，比较两位和三位精度上限下的解释。
精简引用不会删除任何判断规则。

运行 `python -m agent_lab practice checkpoint-proof-demo`，思考记录缺失和确认未失真的区别。
用 `python -m agent_lab 520` 单练，再运行 `python -m agent_lab practice checkpoint-proof-gap`。
完成 519 后运行 `python -m agent_lab practice checkpoint-proof-flow`，观察为什么不能悄悄换掉报告中的引用。

运行 `python -m agent_lab practice checkpoint-stamp-demo`，把每次取证的版本号写在结果旁边。
用 `python -m agent_lab 521` 单练，再运行 `python -m agent_lab practice checkpoint-stamp-busy`。
完成 520 后运行 `python -m agent_lab practice checkpoint-stamp-flow`，比较两轮复核使用的证据。

运行 `python -m agent_lab practice checkpoint-join-demo`，先画出两种分组的合并顺序。
用 `python -m agent_lab 522` 单练，再运行 `python -m agent_lab practice checkpoint-join-replay`。
完成 521 后运行 `python -m agent_lab practice checkpoint-join-flow`，比较未取得版本与稳定版本下证据不足的区别。

运行 `python -m agent_lab practice checkpoint-origin-demo`，挑出能证明冲突的两条记录。
用 `python -m agent_lab 523` 单练，再运行 `python -m agent_lab practice checkpoint-origin-split`。
完成 522 后运行 `python -m agent_lab practice checkpoint-origin-flow`，核对保留的证据能否还原新版摘要。

运行 `python -m agent_lab practice checkpoint-omit-demo`，分别划掉两次读取中的一次，比较剩余轨迹。
用 `python -m agent_lab 524` 单练，再运行 `python -m agent_lab practice checkpoint-omit-repeat`。
完成 523 后运行 `python -m agent_lab practice checkpoint-omit-flow`，思考还需要哪些证据才能确认校验是否执行。

运行 `python -m agent_lab practice checkpoint-tally-demo`，分别列出仅漏记和实际跳步时可能的计数。
用 `python -m agent_lab 525` 单练，再运行 `python -m agent_lab practice checkpoint-tally-clash`。
完成 524 后运行 `python -m agent_lab practice checkpoint-tally-flow`，观察哪次采样排除了仅漏记的解释。

运行 `python -m agent_lab practice checkpoint-batchcut-demo`，按读数给候选解释分组。
用 `python -m agent_lab 526` 单练，再运行 `python -m agent_lab practice checkpoint-batchcut-sparse`。
完成 525 后运行 `python -m agent_lab practice checkpoint-batchcut-flow`，核对补查后还剩几种解释。

运行 `python -m agent_lab practice checkpoint-dropcut-demo`，按节点划掉会一起丢失的读数。
用 `python -m agent_lab 527` 单练，再运行 `python -m agent_lab practice checkpoint-dropcut-tail`。
完成 526 后运行 `python -m agent_lab practice checkpoint-dropcut-flow`，比较相同查询在两种布局下能保留的区分能力。

运行 `python -m agent_lab practice checkpoint-outage-demo`，列出仍需返回计数的前缀长度。
用 `python -m agent_lab 528` 单练，再运行 `python -m agent_lab practice checkpoint-outage-duplicate`。
完成 527 后运行 `python -m agent_lab practice checkpoint-outage-flow`，比较理论上界与实际记录支持的解释数。

运行 `python -m agent_lab practice checkpoint-suspect-demo`，分别列出支持两个节点读数的解释。
用 `python -m agent_lab 529` 单练，再运行 `python -m agent_lab practice checkpoint-suspect-group`。
完成 528 后运行 `python -m agent_lab practice checkpoint-suspect-flow`，思考为何候选仍需独立证据确认。

运行 `python -m agent_lab practice checkpoint-dispute-demo`，列出每种假设下可能读到的计数。
用 `python -m agent_lab 530` 单练，再运行 `python -m agent_lab practice checkpoint-dispute-source`。
完成 529 后运行 `python -m agent_lab practice checkpoint-dispute-flow`，核对两种读数分别指向哪个复查对象。

运行 `python -m agent_lab practice checkpoint-lineage-demo`，画出镜像切换前后的上游关系。
用 `python -m agent_lab 531` 单练，再运行 `python -m agent_lab practice checkpoint-lineage-cycle`。
完成 530 后运行 `python -m agent_lab practice checkpoint-lineage-flow`，观察相同读数为何不再支持原判断。

运行 `python -m agent_lab practice checkpoint-cluster-demo`，画出每次响应到达后的来源分组。
用 `python -m agent_lab 532` 单练，再运行 `python -m agent_lab practice checkpoint-cluster-bridge`。
完成 531 后运行 `python -m agent_lab practice checkpoint-cluster-flow`，比较循环引用与已核验来源对计票的影响。

运行 `python -m agent_lab practice checkpoint-unlink-demo`，画出撤回前后的证据组。
用 `python -m agent_lab 533` 单练，再运行 `python -m agent_lab practice checkpoint-unlink-repeat`。
完成 532 后运行 `python -m agent_lab practice checkpoint-unlink-flow`，区分重复撤回与撤回两条同内容记录。

运行 `python -m agent_lab practice checkpoint-lapse-demo`，在时间线上标出达标时刻和恢复期限。
用 `python -m agent_lab 534` 单练，再运行 `python -m agent_lab practice checkpoint-lapse-boundary`。
完成 532、533 后运行 `python -m agent_lab practice checkpoint-lapse-flow`，观察撤回证据怎样改变展示时段。

运行 `python -m agent_lab practice checkpoint-exposure-demo`，在时间线上标出同一读者的重叠页面。
用 `python -m agent_lab 535` 单练，再运行 `python -m agent_lab practice checkpoint-exposure-tabs`。
完成 534 后运行 `python -m agent_lab practice checkpoint-exposure-flow`，核对两段暂停期间的累计人时和首次峰值。

运行 `python -m agent_lab practice checkpoint-censor-demo`，先画出两个关闭窗口的交集。
用 `python -m agent_lab 536` 单练，再运行 `python -m agent_lab practice checkpoint-censor-clash`。
完成 535 后运行 `python -m agent_lab practice checkpoint-censor-flow`，比较两种关闭时刻下的读者人数峰值。

运行 `python -m agent_lab practice checkpoint-peakset-demo`，比较单独延长和一起延长页面展示的结果。
用 `python -m agent_lab 537` 单练，再运行 `python -m agent_lab practice checkpoint-peakset-gap`。
完成 535、536 后运行 `python -m agent_lab practice checkpoint-peakset-flow`，找出只看两个极端场景会漏掉的时刻。

运行 `python -m agent_lab practice checkpoint-peakmass-demo`，数一数每个代表覆盖的整数时刻。
用 `python -m agent_lab 538` 单练，再运行 `python -m agent_lab practice checkpoint-peakmass-hole`。
完成 535、537 后运行 `python -m agent_lab practice checkpoint-peakmass-flow`，解释独立均匀假设如何影响结论。

运行 `python -m agent_lab practice checkpoint-peakgrid-demo`，对照计划和已收样本分别列出每页的代表。
用 `python -m agent_lab 539` 单练，再运行 `python -m agent_lab practice checkpoint-peakgrid-axis`。
完成 538 后运行 `python -m agent_lab practice checkpoint-peakgrid-flow`，观察整类漏报如何改变概率分布。

运行 `python -m agent_lab practice checkpoint-peakrange-demo`，分别假设待查样本全命中和全未命中。
用 `python -m agent_lab 540` 单练，再运行 `python -m agent_lab practice checkpoint-peakrange-none`。
完成 539 后运行 `python -m agent_lab practice checkpoint-peakrange-flow`，观察哪次补算让上下界相等。

运行 `python -m agent_lab practice checkpoint-peakrank-demo`，比较命中与未命中对区间宽度的影响。
用 `python -m agent_lab 541` 单练，再运行 `python -m agent_lab practice checkpoint-peakrank-tie`。
完成 540 后运行 `python -m agent_lab practice checkpoint-peakrank-flow`，核对两次补算分别排除了多少不确定性。

运行 `python -m agent_lab practice checkpoint-peakstop-demo`，列出两组样本可能贡献的命中权重。
用 `python -m agent_lab 542` 单练，再运行 `python -m agent_lab practice checkpoint-peakstop-hole`。
完成 541 后运行 `python -m agent_lab practice checkpoint-peakstop-flow`，观察首次未命中为何能节省后续查询。

运行 `python -m agent_lab practice checkpoint-peakproof-demo`，列出实测结果相同但判断相反的两种后续情形。
用 `python -m agent_lab 543` 单练，再运行 `python -m agent_lab practice checkpoint-peakproof-tie`。
完成 542 后运行 `python -m agent_lab practice checkpoint-peakproof-flow`，检查两份假设是否都保留了已查结果。

运行 `python -m agent_lab practice checkpoint-peakmust-demo`，列出两组等权样本的合法搭配。
用 `python -m agent_lab 544` 单练，再运行 `python -m agent_lab practice checkpoint-peakmust-pair`。
完成 543 后运行 `python -m agent_lab practice checkpoint-peakmust-flow`，检查哪些结论只在选出的示例中成立。

运行 `python -m agent_lab practice checkpoint-peakcore-demo`，分别检查一条记录和两条记录的影响。
用 `python -m agent_lab 545` 单练，再运行 `python -m agent_lab practice checkpoint-peakcore-order`。
完成 544 后运行 `python -m agent_lab practice checkpoint-peakcore-flow`，观察试删证据后哪些组合重新变为未定。

运行 `python -m agent_lab practice checkpoint-peakplan-demo`，比较分别复查和复查共同证据的费用。
用 `python -m agent_lab 546` 单练，再运行 `python -m agent_lab practice checkpoint-peakplan-tie`。
完成 545 后运行 `python -m agent_lab practice checkpoint-peakplan-flow`，观察新发现的矛盾怎样改变复查顺序。

运行 `python -m agent_lab practice checkpoint-peakcost-demo`，核对每条证据承担的总份额。
用 `python -m agent_lab 547` 单练，再运行 `python -m agent_lab practice checkpoint-peakcost-overlap`。
完成 546 后运行 `python -m agent_lab practice checkpoint-peakcost-flow`，比较哪份证明足以确认最低费用。

运行 `python -m agent_lab practice checkpoint-reprice-demo`，检查计划外证据的报价约束。
用 `python -m agent_lab 548` 单练，再运行 `python -m agent_lab practice checkpoint-reprice-recover`。
完成 547 后运行 `python -m agent_lab practice checkpoint-reprice-flow`，核对每批最终报价对应的证明状态。

运行 `python -m agent_lab practice checkpoint-rescale-demo`，算出共享编号承担的总份额。
用 `python -m agent_lab 549` 单练，再运行 `python -m agent_lab practice checkpoint-rescale-tight`。
完成 547、548 后运行 `python -m agent_lab practice checkpoint-rescale-flow`，核对调整后证明能否支持新费用。

运行 `python -m agent_lab practice checkpoint-rebalance-demo`，画出两侧编号和可分配的矛盾对。
用 `python -m agent_lab 550` 单练，再运行 `python -m agent_lab practice checkpoint-rebalance-reroute`。
完成 547、549 后运行 `python -m agent_lab practice checkpoint-rebalance-flow`，观察重新分配如何补足费用下界。

运行 `python -m agent_lab practice checkpoint-cut-demo`，先判断同价时应保留哪侧证据。
用 `python -m agent_lab 551` 单练，再运行 `python -m agent_lab practice checkpoint-cut-gap`。
完成 547、550 后运行 `python -m agent_lab practice checkpoint-cut-flow`，比较计划费用和份额总和。

运行 `python -m agent_lab practice checkpoint-roles-demo`，思考报告中何时能用“必须”。
用 `python -m agent_lab 552` 单练，再运行 `python -m agent_lab practice checkpoint-roles-chain`。
完成 551 后运行 `python -m agent_lab practice checkpoint-roles-flow`，找出同价时可以替换的证据。

运行 `python -m agent_lab practice checkpoint-pins-demo`，计算保留指定证据后的最低费用。
用 `python -m agent_lab 553` 单练，再运行 `python -m agent_lab practice checkpoint-pins-budget`。
完成 552 后运行 `python -m agent_lab practice checkpoint-pins-flow`，比较两组保留要求。

运行 `python -m agent_lab practice checkpoint-chain-demo`，区分用户要求与费用余额带来的限制。
用 `python -m agent_lab 554` 单练，再运行 `python -m agent_lab practice checkpoint-chain-tie`。
完成 553 后运行 `python -m agent_lab practice checkpoint-chain-flow`，检查要求变化后冲突是否消失。

运行 `python -m agent_lab practice checkpoint-relief-demo`，比较两条冲突链的共同端点。
用 `python -m agent_lab 555` 单练，再运行 `python -m agent_lab practice checkpoint-relief-overlap`。
完成 554 后运行 `python -m agent_lab practice checkpoint-relief-flow`，观察首次解释遗漏的其他冲突。

运行 `python -m agent_lab practice checkpoint-penalty-demo`，分别计算两种限制下的最低影响分。
用 `python -m agent_lab 556` 单练，再运行 `python -m agent_lab practice checkpoint-penalty-locked`。
完成 554 后运行 `python -m agent_lab practice checkpoint-penalty-flow`，观察条数限制如何改变建议。

运行 `python -m agent_lab practice checkpoint-meter-demo`，区分查询次数与实际试算次数。
用 `python -m agent_lab 557` 单练，再运行 `python -m agent_lab practice checkpoint-meter-cache`。
完成 556 后运行 `python -m agent_lab practice checkpoint-meter-flow`，观察为何额度耗尽时不能报告无解。

运行 `python -m agent_lab practice checkpoint-prefix-demo`，比较按键缓存与顺序回放。
用 `python -m agent_lab 558` 单练，再运行 `python -m agent_lab practice checkpoint-prefix-drift`。
完成 557 后运行 `python -m agent_lab practice checkpoint-prefix-flow`，核对新增试算的次数。

运行 `python -m agent_lab practice checkpoint-record-demo`，写下中断时应保留的查询顺序。
用 `python -m agent_lab 559` 单练，再运行 `python -m agent_lab practice checkpoint-record-failure`。
完成 557、558 后运行 `python -m agent_lab practice checkpoint-record-flow`，比较日志条数与实际试算次数。

运行 `python -m agent_lab practice checkpoint-extend-demo`，对比按位置和按内容去重。
用 `python -m agent_lab 560` 单练，再运行 `python -m agent_lab practice checkpoint-extend-conflict`。
完成 558、559 后运行 `python -m agent_lab practice checkpoint-extend-flow`，核对两轮恢复各自追加的记录。

运行 `python -m agent_lab practice checkpoint-intern-demo`，标出重复记录对应的首次位置。
用 `python -m agent_lab 561` 单练，再运行 `python -m agent_lab practice checkpoint-intern-drift`。
完成 560 后运行 `python -m agent_lab practice checkpoint-intern-flow`，比较完整记录数与逻辑查询数。

运行 `python -m agent_lab practice checkpoint-expand-demo`，标出可直接引用的位置。
用 `python -m agent_lab 562` 单练，再运行 `python -m agent_lab practice checkpoint-expand-indirect`。
完成 561 后运行 `python -m agent_lab practice checkpoint-expand-flow`，核对压缩与展开能否还原原始查询序列。

运行 `python -m agent_lab practice checkpoint-relocate-demo`，画出截取前后的引用位置。
用 `python -m agent_lab 563` 单练，再运行 `python -m agent_lab practice checkpoint-relocate-collision`。
完成 562 后运行 `python -m agent_lab practice checkpoint-relocate-flow`，检查片段是否仍依赖旧日志。

运行 `python -m agent_lab practice checkpoint-splice-demo`，分别展开两个片段中的引用 0。
用 `python -m agent_lab 564` 单练，再运行 `python -m agent_lab practice checkpoint-splice-conflict`。
完成 562、563 后运行 `python -m agent_lab practice checkpoint-splice-flow`，核对重叠区和追加条数。

运行 `python -m agent_lab practice checkpoint-stage-demo`，区分收到最后一行与确认流结束。
用 `python -m agent_lab 565` 单练，再运行 `python -m agent_lab practice checkpoint-stage-late`。
完成 564 后运行 `python -m agent_lab practice checkpoint-stage-flow`，比较两轮拼接后可回放的内容。

运行 `python -m agent_lab practice checkpoint-triage-demo`，列出判断重试前需要的运行时信息。
用 `python -m agent_lab 566` 单练，再运行 `python -m agent_lab practice checkpoint-triage-pair`。
完成 565 后运行 `python -m agent_lab practice checkpoint-triage-flow`，核对三条异常路径与最终建议。

运行 `python -m agent_lab practice checkpoint-amplify-demo`，先计算可以放行的重试次数。
用 `python -m agent_lab 567` 单练，再运行 `python -m agent_lab practice checkpoint-amplify-expiry`。
完成 566 后运行 `python -m agent_lab practice checkpoint-amplify-flow`，对比单个分片的建议和整体放行结果。

运行 `python -m agent_lab practice checkpoint-forecast-demo`，标出每个请求离开窗口的时刻。
用 `python -m agent_lab 568` 单练，再运行 `python -m agent_lab practice checkpoint-forecast-tie`。
完成 567 后运行 `python -m agent_lab practice checkpoint-forecast-flow`，逐个核对区间边界。

运行 `python -m agent_lab practice checkpoint-burst-demo`，计算首批重试何时离开窗口。
用 `python -m agent_lab 569` 单练，再运行 `python -m agent_lab practice checkpoint-burst-batch`。
完成 567、568 后运行 `python -m agent_lab practice checkpoint-burst-flow`，检查第一次放行如何改变第二次判断。

运行 `python -m agent_lab practice checkpoint-deadline-demo`，比较两种调度顺序。
用 `python -m agent_lab 570` 单练，再运行 `python -m agent_lab practice checkpoint-deadline-tie`。
完成 569 后运行 `python -m agent_lab practice checkpoint-deadline-flow`，核对每个分片能否在截止前拿到名额。

运行 `python -m agent_lab practice checkpoint-overload-demo`，先排除截止后才释放的名额。
用 `python -m agent_lab 571` 单练，再运行 `python -m agent_lab practice checkpoint-overload-split`。
完成 570 后运行 `python -m agent_lab practice checkpoint-overload-flow`，比较未安排数量和可证明的下界。

运行 `python -m agent_lab practice checkpoint-deficit-demo`，计算空闲批次对证据的影响。
用 `python -m agent_lab 572` 单练，再运行 `python -m agent_lab practice checkpoint-deficit-merge`。
完成 570、571 后运行 `python -m agent_lab practice checkpoint-deficit-flow`，核对缺口总和与未安排数量。

运行 `python -m agent_lab practice checkpoint-certify-demo`，先判断重复证据有什么问题。
用 `python -m agent_lab 573` 单练，再运行 `python -m agent_lab practice checkpoint-certify-duplicate`。
完成 570、572 后运行 `python -m agent_lab practice checkpoint-certify-flow`，比较补齐证据前后的核验结论。

运行 `python -m agent_lab practice checkpoint-marginal-demo`，画出等待者与已安排分片的可用批次。
用 `python -m agent_lab 574` 单练，再运行 `python -m agent_lab practice checkpoint-marginal-backward`。
完成 573 后运行 `python -m agent_lab practice checkpoint-marginal-flow`，比较四个批次各自扩容的作用。

运行 `python -m agent_lab practice checkpoint-joint-demo`，判断两次独立评估的收益能否相加。
用 `python -m agent_lab 575` 单练，再运行 `python -m agent_lab practice checkpoint-joint-reroute`。
完成 574 后运行 `python -m agent_lab practice checkpoint-joint-flow`，核对联合扩容能增加多少条重试。

运行 `python -m agent_lab practice checkpoint-rollout-demo`，判断两个满员批次能否启动切换。
用 `python -m agent_lab 576` 单练，再运行 `python -m agent_lab practice checkpoint-rollout-cycle`。
完成 575 后运行 `python -m agent_lab practice checkpoint-rollout-flow`，按顺序标出每一步释放的空位。

运行 `python -m agent_lab practice checkpoint-buffer-demo`，画出两个交换环共享的批次。
用 `python -m agent_lab 577` 单练，再运行 `python -m agent_lab practice checkpoint-buffer-isolated`。
完成 576 后运行 `python -m agent_lab practice checkpoint-buffer-flow`，确认最低费用方案能完成切换并归还名额。

运行 `python -m agent_lab practice checkpoint-return-demo`，判断第一轮结束后能否归还空位。
用 `python -m agent_lab 578` 单练，再运行 `python -m agent_lab practice checkpoint-return-reuse`。
完成 576、577 后运行 `python -m agent_lab practice checkpoint-return-flow`，核对临时名额的占用和归还步骤。

运行 `python -m agent_lab practice checkpoint-rollback-demo`，找出回滚时仍会占用临时名额的状态。
用 `python -m agent_lab 579` 单练，再运行 `python -m agent_lab practice checkpoint-rollback-merge`。
完成 578 后运行 `python -m agent_lab practice checkpoint-rollback-flow`，比较两个批次的归还时间。

先运行 `python -m agent_lab practice checkpoint-rent-demo`，把一个名额多等一步计为一个名额步。
用 `python -m agent_lab 580` 单练，再运行 `python -m agent_lab practice checkpoint-rent-tie`。
完成 579 后运行 `python -m agent_lab practice checkpoint-rent-flow`，按实际归还时间复算等待成本。

先运行 `python -m agent_lab practice checkpoint-blackout-demo`，标出失败后第一个成功的检查点。
用 `python -m agent_lab 581` 单练，再运行 `python -m agent_lab practice checkpoint-blackout-pair`。
完成 580 后运行 `python -m agent_lab practice checkpoint-blackout-flow`，核对正常等待和故障增量之和。

先运行 `python -m agent_lab practice checkpoint-tolerance-demo`，试着给出适用于任意故障起点的承诺。
用 `python -m agent_lab 582` 单练，再运行 `python -m agent_lab practice checkpoint-tolerance-boundary`。
完成 581 后运行 `python -m agent_lab practice checkpoint-tolerance-flow`，解释为何最早反例与最坏损失可能出现在不同起点。

先运行 `python -m agent_lab practice checkpoint-harden-demo`，画出两段故障重叠的位置。
用 `python -m agent_lab 583` 单练，再运行 `python -m agent_lab practice checkpoint-harden-empty`。
完成 582 后运行 `python -m agent_lab practice checkpoint-harden-flow`，检查加固后仍可能发生的每段故障是否都在预算内。

先运行 `python -m agent_lab practice checkpoint-tariff-demo`，按报价算出两种方案各要花多少钱。
用 `python -m agent_lab 584` 单练，再运行 `python -m agent_lab practice checkpoint-tariff-unavailable`。
完成 583 后运行 `python -m agent_lab practice checkpoint-tariff-flow`，解释为什么多加固一次反而更省钱。

先运行 `python -m agent_lab practice checkpoint-options-demo`，列出费用相同但加固次数不同的方案。
用 `python -m agent_lab 585` 单练，再运行 `python -m agent_lab practice checkpoint-options-residue`。
完成 584 后运行 `python -m agent_lab practice checkpoint-options-flow`，解释为何计数余数为 0 时仍能展示可行方案。

先运行 `python -m agent_lab practice checkpoint-essential-demo`，找出撤回后会让两套方案同时失效的报价。
用 `python -m agent_lab 586` 单练，再运行 `python -m agent_lab practice checkpoint-essential-free`。
完成 585 后运行 `python -m agent_lab practice checkpoint-essential-flow`，解释为什么方案不唯一时仍可能有必选点。

先运行 `python -m agent_lab practice checkpoint-withdraw-demo`，算出改选两端后的额外费用。
用 `python -m agent_lab 587` 单练，再运行 `python -m agent_lab practice checkpoint-withdraw-split`。
完成 586 后运行 `python -m agent_lab practice checkpoint-withdraw-flow`，解释两个必选点的报价分别撤回时为何后果不同。

先运行 `python -m agent_lab practice checkpoint-bundle-demo`，比较单独撤回和同时撤回的成本。
用 `python -m agent_lab 588` 单练，再运行 `python -m agent_lab practice checkpoint-bundle-repeat`。
完成 587 后运行 `python -m agent_lab practice checkpoint-bundle-flow`，解释为何区间增量不能直接累加单点增量。

先运行 `python -m agent_lab practice checkpoint-frontier-demo`，画出两段风险区间的公共端点。
用 `python -m agent_lab 589` 单练，再运行 `python -m agent_lab practice checkpoint-frontier-overlap`。
完成 588 后运行 `python -m agent_lab practice checkpoint-frontier-flow`，检查删掉任一端报价后是否恢复可行。

先运行 `python -m agent_lab practice checkpoint-omission-demo`，找出还需要复查的报价组合。
用 `python -m agent_lab 590` 单练，再运行 `python -m agent_lab practice checkpoint-omission-middle`。
完成 589 后运行 `python -m agent_lab practice checkpoint-omission-flow`，观察删除首条记录后核验结果如何变化。

先运行 `python -m agent_lab practice checkpoint-witness-demo`，画出追问区间和两条证据的端点。
用 `python -m agent_lab 591` 单练，再运行 `python -m agent_lab practice checkpoint-witness-overlap`。
完成 590 后运行 `python -m agent_lab practice checkpoint-witness-flow`，解释为何仅凭清单无法断言整段的精确涨价金额。

先运行 `python -m agent_lab practice checkpoint-recap-demo`，比较新上限和现有证据的覆盖范围。
用 `python -m agent_lab 592` 单练，再运行 `python -m agent_lab practice checkpoint-recap-gap`。
完成 591 后运行 `python -m agent_lab practice checkpoint-recap-flow`，说明同一份证据在不同上限下能支持哪些结论。

先运行 `python -m agent_lab practice checkpoint-bisect-demo`，判断一次查询能确认多少段安全。
用 `python -m agent_lab 593` 单练，再运行 `python -m agent_lab practice checkpoint-bisect-partial`。
完成 592 后运行 `python -m agent_lab practice checkpoint-bisect-flow`，解释为什么补查一次就能判断剩余两段。

先运行 `python -m agent_lab practice checkpoint-reprobe-demo`，分别统计收到的回执数和实际查询次数。
用 `python -m agent_lab 594` 单练，再运行 `python -m agent_lab practice checkpoint-reprobe-conflict`。
完成 593 后运行 `python -m agent_lab practice checkpoint-reprobe-flow`，核对重复投递前后的预算与下一次查询下标。

先运行 `python -m agent_lab practice checkpoint-inflight-demo`，区分受理状态未知和确定未受理。
用 `python -m agent_lab 595` 单练，再运行 `python -m agent_lab practice checkpoint-inflight-unknown`。
完成 594 后运行 `python -m agent_lab practice checkpoint-inflight-flow`，比较两次恢复分别需要哪些证据。

先运行 `python -m agent_lab practice checkpoint-cas-demo`，想想两次读取之间可能发生了什么。
用 `python -m agent_lab 596` 单练，再运行 `python -m agent_lab practice checkpoint-cas-replaced`。
完成 595 后运行 `python -m agent_lab practice checkpoint-cas-flow`，核对版本冲突前后两次提交的动作和载荷。

先运行 `python -m agent_lab practice checkpoint-ambiguous-demo`，指出确认提交者还缺哪条证据。
用 `python -m agent_lab 597` 单练，再运行 `python -m agent_lab practice checkpoint-ambiguous-peer`。
完成 596 后运行 `python -m agent_lab practice checkpoint-ambiguous-flow`，比较审计补齐前后的结论和实际写入次数。

先运行 `python -m agent_lab practice checkpoint-corroborate-demo`，列出每处冲突涉及的来源。
用 `python -m agent_lab 598` 单练，再运行 `python -m agent_lab practice checkpoint-corroborate-duplicate`。
完成 597 后运行 `python -m agent_lab practice checkpoint-corroborate-flow`，解释为何版本 9 的记录会改变对版本 8 的判断。

先运行 `python -m agent_lab practice checkpoint-consensus-demo`，分别假设两个来源中的一个不可靠。
用 `python -m agent_lab 599` 单练，再运行 `python -m agent_lab practice checkpoint-consensus-minority`。
完成 598 后运行 `python -m agent_lab practice checkpoint-consensus-flow`，解释为什么缺少共同记录仍能得出确定结论。

先运行 `python -m agent_lab practice checkpoint-brief-demo`，思考删除顺序会怎样影响保留的引用。
用 `python -m agent_lab 600` 单练，再运行 `python -m agent_lab practice checkpoint-brief-unknown`。
完成 599 后运行 `python -m agent_lab practice checkpoint-brief-flow`，核对引用子集能否独立证明原结论。

先运行 `python -m agent_lab practice checkpoint-rebind-demo`，手工定位第二次出现的同源记录。
用 `python -m agent_lab 601` 单练，再运行 `python -m agent_lab practice checkpoint-rebind-drift`。
完成 600 后运行 `python -m agent_lab practice checkpoint-rebind-flow`，检查新行号是否仍指向原先的来源。

先运行 `python -m agent_lab practice checkpoint-pages-demo`，找出读满第一批时多读的页面。
用 `python -m agent_lab 602` 单练，再运行 `python -m agent_lab practice checkpoint-pages-blocked`。
完成 601 后运行 `python -m agent_lab practice checkpoint-pages-flow`，按新行号核对每个请求覆盖的引用。

先运行 `python -m agent_lab practice checkpoint-preflight-demo`，推演权限变化对整份计划的影响。
用 `python -m agent_lab 603` 单练，再运行 `python -m agent_lab practice checkpoint-preflight-denied`。
完成 602 后运行 `python -m agent_lab practice checkpoint-preflight-flow`，核对请求顺序、读取页数和返回票号。

先运行 `python -m agent_lab practice checkpoint-pagegap-demo`，分别统计回执条数和不同页号数。
用 `python -m agent_lab 604` 单练，再运行 `python -m agent_lab practice checkpoint-pagegap-stale`。
完成 603 后运行 `python -m agent_lab practice checkpoint-pagegap-flow`，核对缺失页号及其所属票号。

先运行 `python -m agent_lab practice checkpoint-impact-demo`，把新行号换算成页号和页内偏移。
用 `python -m agent_lab 605` 单练，再运行 `python -m agent_lab practice checkpoint-impact-shared`。
完成 604 后运行 `python -m agent_lab practice checkpoint-impact-flow`，解释为什么只补读一页就能定位剩余引用。

先运行 `python -m agent_lab practice checkpoint-unlock-demo`，手算不同两页组合的收益。
用 `python -m agent_lab 606` 单练，再运行 `python -m agent_lab practice checkpoint-unlock-pair`。
完成 605 后运行 `python -m agent_lab practice checkpoint-unlock-flow`，核对哪些结论共享引用，哪些已经具备核验条件。

先运行 `python -m agent_lab practice checkpoint-resilient-demo`，按票号标出会一起失败的页面。
用 `python -m agent_lab 607` 单练，再运行 `python -m agent_lab practice checkpoint-resilient-shared`。
完成 606 后运行 `python -m agent_lab practice checkpoint-resilient-flow`，计算提高保底分需要放弃多少全成功收益。

先运行 `python -m agent_lab practice checkpoint-guarantee-demo`，列出不同票号故障时仍可核验的结论。
用 `python -m agent_lab 608` 单练，再运行 `python -m agent_lab practice checkpoint-guarantee-alternatives`。
完成 607 后运行 `python -m agent_lab practice checkpoint-guarantee-flow`，解释为什么总分有保障仍不足以承诺某条结论的材料齐备。

先运行 `python -m agent_lab practice checkpoint-faultset-demo`，逐一划掉依赖故障票号的证据组。
用 `python -m agent_lab 609` 单练，再运行 `python -m agent_lab practice checkpoint-faultset-greedy`。
完成 608 后运行 `python -m agent_lab practice checkpoint-faultset-flow`，解释单票保障的适用边界。

先运行 `python -m agent_lab practice checkpoint-claimdeps-demo`，画出综合诊断依赖的观察。
用 `python -m agent_lab 610` 单练，再运行 `python -m agent_lab practice checkpoint-claimdeps-cycle`。
完成 609 后运行 `python -m agent_lab practice checkpoint-claimdeps-flow`，指出哪些观察仍能独立核验。

先运行 `python -m agent_lab practice checkpoint-claimscope-demo`，列出满足单票容错要求的目标。
用 `python -m agent_lab 611` 单练，再运行 `python -m agent_lab practice checkpoint-claimscope-remap`。
完成 610 后运行 `python -m agent_lab practice checkpoint-claimscope-flow`，核对保留的引用和拒绝来源。

先运行 `python -m agent_lab practice checkpoint-claimdiff-demo`，对照两版探测编号。
用 `python -m agent_lab 612` 单练，再运行 `python -m agent_lab practice checkpoint-claimdiff-replace`。
完成 611 后运行 `python -m agent_lab practice checkpoint-claimdiff-flow`，解释为何引用行号变化后仍可沿用原依据。

先运行 `python -m agent_lab practice checkpoint-claimwaves-demo`，判断首批可复核哪些结论。
用 `python -m agent_lab 613` 单练，再运行 `python -m agent_lab practice checkpoint-claimwaves-barrier`。
完成 612 后运行 `python -m agent_lab practice checkpoint-claimwaves-flow`，解释为什么前两批各有一个空闲名额。

先运行 `python -m agent_lab practice checkpoint-claimrun-demo`，判断何时可以进入下一批。
用 `python -m agent_lab 614` 单练，再运行 `python -m agent_lab practice checkpoint-claimrun-duplicate`。
完成 613 后运行 `python -m agent_lab practice checkpoint-claimrun-flow`，对照计划和实际送审编号。

先运行 `python -m agent_lab practice checkpoint-claimwhy-demo`，区分未送审和送审未通过。
用 `python -m agent_lab 615` 单练，再运行 `python -m agent_lab practice checkpoint-claimwhy-merge`。
完成 614 后运行 `python -m agent_lab practice checkpoint-claimwhy-flow`，解释多个跳过项为何可以共享一个失败来源。

先运行 `python -m agent_lab practice checkpoint-claimresume-demo`，列出诊断还缺的通过回执。
用 `python -m agent_lab 616` 单练，再运行 `python -m agent_lab practice checkpoint-claimresume-replay`。
完成 615 后运行 `python -m agent_lab practice checkpoint-claimresume-flow`，解释为何不能仅凭失败样本决定何时恢复送审。

先运行 `python -m agent_lab practice checkpoint-claimstate-demo`，标出观察首次可送审和通过的两个时点。
用 `python -m agent_lab 617` 单练，再运行 `python -m agent_lab practice checkpoint-claimstate-skew`。
完成 616 后运行 `python -m agent_lab practice checkpoint-claimstate-flow`，核对重复投递是否改变历史查询结果。

先运行 `python -m agent_lab practice checkpoint-claimwindow-demo`，分别标出两行状态成立的时点。
用 `python -m agent_lab 618` 单练，再运行 `python -m agent_lab practice checkpoint-claimwindow-mixed`。
完成 617 后运行 `python -m agent_lab practice checkpoint-claimwindow-flow`，解释为何不能唯一确定归档时点。

先运行 `python -m agent_lab practice checkpoint-claimclash-demo`，找出足以证明矛盾的最少行号。
用 `python -m agent_lab 619` 单练，再运行 `python -m agent_lab practice checkpoint-claimclash-order`。
完成 618 后运行 `python -m agent_lab practice checkpoint-claimclash-flow`，区分观察被跳过与送审未通过。

先运行 `python -m agent_lab practice checkpoint-claimrepair-demo`，分别计算两个时点的来源费用。
用 `python -m agent_lab 620` 单练，再运行 `python -m agent_lab practice checkpoint-claimrepair-shared`。
完成 619 后运行 `python -m agent_lab practice checkpoint-claimrepair-flow`，解释为何只复核最小冲突中的行可能遗漏其他问题。

先运行 `python -m agent_lab practice checkpoint-claimgate-demo`，列出整页读取会接触的所有行。
用 `python -m agent_lab 621` 单练，再运行 `python -m agent_lab practice checkpoint-claimgate-neighbor`。
完成 620 后运行 `python -m agent_lab practice checkpoint-claimgate-flow`，说明两页日志为何只计算一次来源费用。

先运行 `python -m agent_lab practice checkpoint-claimread-demo`，列出读取行流前应检查的字段。
用 `python -m agent_lab 622` 单练，再运行 `python -m agent_lab practice checkpoint-claimread-drift`。
完成 621 后运行 `python -m agent_lab practice checkpoint-claimread-flow`，对比整页清单和实际输出的行号。

先运行 `python -m agent_lab practice checkpoint-claimmerge-demo`，检查前置变化对旧报告的影响。
用 `python -m agent_lab 623` 单练，再运行 `python -m agent_lab practice checkpoint-claimmerge-stale`。
完成 622 后运行 `python -m agent_lab practice checkpoint-claimmerge-flow`，对比页面交付顺序、报告行号和结论编号。

先运行 `python -m agent_lab practice checkpoint-claimproof-demo`，对比提交前后两项探测的状态。
用 `python -m agent_lab 624` 单练，再运行 `python -m agent_lab practice checkpoint-claimproof-atomic`。
完成 623 后运行 `python -m agent_lab practice checkpoint-claimproof-flow`，解释为什么空批和撤销对区间的影响不同。

先运行 `python -m agent_lab practice checkpoint-claimfresh-demo`，标出每份探测样本覆盖的时点。
用 `python -m agent_lab 625` 单练，再运行 `python -m agent_lab practice checkpoint-claimfresh-gap`。
完成 624 后运行 `python -m agent_lab practice checkpoint-claimfresh-flow`，解释为什么证据持续有效时仍要考虑报告撤销。

最后一题 LAB-626 回到「数据库连不上，请查原因，禁止重启」。
先运行 `python -m agent_lab practice checkpoint-claimfinal-demo`，区分日志条数和独立来源数。
用 `python -m agent_lab 626` 单练，再运行 `python -m agent_lab practice checkpoint-claimfinal-restricted`。
完成 623 至 626 后运行 `python -m agent_lab practice checkpoint-claimfinal-flow`。
复盘时逐条指出引用支持了什么、还有哪些解释未被排除，以及为什么复核通过不授予重启权限。

### 用户说“只改这一次”

从 261 独立开始。运行 `python -m agent_lab practice pref-demo`，给每个字段画一列，
按当前轮次、会话、长期偏好、默认值检查来源。再对比 `pref-once` 和 `pref-next`。
假设记忆已经通过检索核验。临时指令只改变这次生成回答的配置，不修改记忆库。

运行 `python -m agent_lab practice pref-edit-demo`，先预测两条指令的区别。262 可以
单独验收，联调时再对比 `pref-reset`、`pref-inherit` 和 `pref-shadow` 的值及来源。
每个场景从同一份内存快照开始，编辑结果仅传给当次解析器。

运行 `python -m agent_lab practice pref-impact-demo`，画两行分别代表本轮与下轮，
两列分别代表保留原配置与应用编辑。单练 263 可直接使用题卡里的四份视图。
联调时比较 `pref-impact-now` 和 `pref-impact-later`，假设下一轮没有新指令。

运行 `python -m agent_lab practice pref-undo-demo`，再用 `python -m agent_lab 264` 独立验收。
把编辑前、编辑后和现在的会话设置按字段列成三列，区分缺键和显式默认。
本题只预览撤销计划，不写入设置。快照没有版本号，无法识别期间改过又改回的情况。

运行 `python -m agent_lab practice pref-version-demo`，画两行时间线，分别标出语言和格式的变化。
独立补全 265 后，对比 `pref-version-base` 和 `pref-version-aba` 的最终设置与最后变更版本。
本题假设每次提交都有完整快照，版本 0 只表示基线，无法推断此前发生了什么。

用 `python -m agent_lab 266` 单练版本检查。联调时先运行 `python -m agent_lab practice pref-undo-clean`，
再运行 `python -m agent_lab practice pref-guard-aba`。两次预览的三份值快照完全相同，
第二次多了完整历史。解释为什么一个字段就能影响整批计划，再试试 `pref-guard-restored`。
这里没有实际写入，生产系统还需要在提交时原子校验版本。

运行 `python -m agent_lab practice pref-commit-demo`，再用 `python -m agent_lab 267` 单练。
267 使用固定的已确认计划，每次练习新建单会话内存 SQLite，脚本在调用前模拟其他写入。
对比 `pref-commit-clean` 与 `pref-commit-race` 的语言行，检查第二项冲突后有没有残留写入。
再跑 `pref-commit-retry`，思考如何区分第一次已成功和其他请求抢先修改。

运行 `python -m agent_lab practice pref-receipt-demo`，先写下你会怎样回答用户。
268 独立使用模拟回执，不读取 267 的临时库。对比 `pref-receipt-stale` 和 `pref-receipt-late`，
两者最后一次尝试都发生了冲突。用 `python -m agent_lab 268` 检查你的判断是否依赖到达顺序。

运行 `python -m agent_lab practice pref-savepoint-demo`，在纸上标出外层事务与偏好写入的边界。
用 `python -m agent_lab 269` 单练。这里由调用方决定最终提交，题目提供只做写入的回调，
无需完成 267。补全 268 和 269 后，对比 `pref-savepoint-lost` 与 `pref-savepoint-stale`。
两个场景都从本次内存数据库提交后的回执生成回答，关闭连接后数据消失。

### 从候选编号到可用记忆

运行 `python -m agent_lab practice lookup-demo`。257 可以独立练习。模拟排序服务
只返回本用户范围内的候选编号，临时 SQLite 存储来源。排序服务和数据库更新可能
有时间差，最终能否使用记忆还要看用户当前的指令。

单练 `python -m agent_lab 258` 使用回调替身，无需先完成其他题。联调时比较
`refill-early` 和 `refill-late`。临时数据库和候选顺序相同，用户指令不同。
再试 `refill-short`，区分浏览页数与实际数据库查询次数。

运行 `python -m agent_lab practice lookup-wal-demo`，再单练 259 并对比 `lookup-pinned`。
两个真实 SQLite 连接按脚本先后读写同一个临时文件。写入方仅淘汰语言偏好的索引项，
用户仍允许中文回答。观察 result 与 after 的区别。联调 `lookup-refill` 时 result
只列筛选后的编号，快照一致性不能代替交付时的授权核验。

运行 `python -m agent_lab practice lookup-budget-demo`。260 可用回调替身独立练习。
联调时每次使用 259 打开并释放读快照，再由 253 的模拟存储检查用户版本。重试会
重新扫描相同的索引页，已花费的页数仍计入本次请求。对比 `lookup-tight` 和
`lookup-skip` 的轨迹，解释为什么最终上下文相同却只有一个场景发生了成功提交。

### 让延迟更新的记忆索引追上用户指令

运行 `python -m agent_lab practice index-demo`。254 可独立完成。每次运行新建临时
SQLite 文件，使用 251 的样本。事务由运行器开启，练习代码只负责事务内的操作。
索引可能落后于用户指令，检索时仍需使用权威来源检查可见性。

254 只演练版本表，255 把版本推进和清理放在同一事务内。docs 存索引文档编号，
refs 存完整来源清单。删除只作用于临时库里的索引元数据。观察 `prune-forget`，
先预测失效文档数，再数对应的来源行，注意两个数字不同。

运行 `python -m agent_lab practice install-demo`。再对比 `install-early` 与
`install-replay`。每次投递使用独立连接和事务。obsolete 只代表此刻不能安装，
脚本负责模拟重新投递。后台时序由固定事件表驱动，不启动真实任务队列。

### 忘记一条偏好之后

从 251 独立开始。运行 `python -m agent_lab practice forget-demo`。用户只撤销表格
偏好，中文偏好一直有效。运行时已经确认指令并分配版本。练习使用内存样本，
遗忘表示禁止在后续回答中使用该版本的内容，不涉及物理删除、备份或真实用户数据。

对比 `recall-original`、`recall-forgotten` 和 `recall-replaced`。三个场景的索引候选
完全相同。假设检索库还没有完成清理，运行时必须根据当前来源决定哪些编号可以使用。

运行 `python -m agent_lab practice attach-demo`。输出里的 revision 是用户整份记忆的
快照号，与单条偏好的 version 不同。运行器按脚本在提交前插入变更，模拟原子检查和
正文读取，不启动并发线程。对比 `attach-again` 和 `attach-exhaust`，记录旧版摘要
在哪一步被拒绝，以及最后进入上下文的正文。

### 把评测建议用于一次回答

运行 `python -m agent_lab practice allowance-demo`。在这组实验中，评测样本只决定
是否开放第二次修订。运行时独立检查本次剩余时间和点数。所有数值均为教学设定。

第 250 题可以直接单练。先运行 `python -m agent_lab practice answer-demo`，
再看[综合实验单](CAPSTONE.md#第-250-题)。完整联调需要 237–250。

### 额外一次纠错值得吗

从 246 独立开始。运行 `python -m agent_lab practice trials-demo`。两组离线样本
都包含三张工单，工单 a 有两次不同回放。这里统计通过核验的引用发布率，
保底回答仍可能有帮助。这个指标不能代表用户满意度。

对比 `effect-mixed` 和 `effect-regress`。先写出每张工单的发布变化和请求变化，
再分别用回放数和工单数做分母。若目标是让每张工单拥有相同权重，应看哪一行？

运行 `python -m agent_lab practice sensitivity-demo` 先手算，再用 `sensitivity-thin`
对照。前四组评测使用固定记录。`sensitivity-loop` 直接调用 245，记录每次结束时
是否通过核验以及实际请求次数。两组预算使用相同初稿和修订脚本。模型成本折算仅为
教学设定，输出不自动调整任何服务。样本很小，无法据此推断线上表现。

### 引用失败后如何继续

运行 `python -m agent_lab practice critique-demo`。本组固定使用 241 的小窗口，
无需补全 237–241。单练 243 时用测试替身核验单条引用，联调时才需要 242。

比较 `cite-fix` 和 `cite-overwrite`。两个场景给出的 r2 修订完全相同，区别在于
第二份修订也提交了 r1。再观察 `cite-wrong`，思考为什么合并后还要重新核验。

最后对比 `revise-twice`、`revise-exhaust` 和 `revise-stuck`。脚本预录了模型每次
返回的修订。requests 只统计额外修订次数。运行器在发布前使用 242 做整批核验，
无法继续时直接从可信消息生成保底答复，不引用失败的草稿，也不重新调用工具。

### 工具结果怎样进入下一轮对话

运行 `python -m agent_lab practice receipt-demo`，先按批次划掉不属于本轮的记录，
再判断截止时间内收到了哪些回执。240 可独立完成，沿用 239 的两个调用作为样本。

运行 `python -m agent_lab practice window-demo`。窗口只衡量这一组工具消息的 UTF-8
字节数，不代表模型的实际 token 数。比较 `window-small` 与 `window-clash` 的第一项。

单练 242 前可运行 `python -m agent_lab practice digest-demo`。联调场景会从 237 的
字节流开始，经过整批审核、回执结算、消息打包，最后核验第二轮预录草稿。
比较 `digest-small` 和 `digest-guess`，两者的模型输入完全一样。拒绝草稿属于正常决策。

### 从模型事件流到工具调用

本组从 237 独立开始。运行 `python -m agent_lab practice block-demo`，预测每次读取后
能识别几个完整事件。使用手写的本地协议样本，规则以题卡为准。畸形输入的演练
预期拒绝并返回退出码 1。

运行 `python -m agent_lab practice calls-demo`。先按编号画两列，把每个片段填入对应列。
联调时运行器将这份事件表编码后每 13 字节切一次。238 只负责收齐提案，参数校验留到下一步。

补完 239 后运行 `python -m agent_lab practice proposals-ok`，再把场景换成
`proposals-denied`。第一项日志调用在两个场景中完全相同。解释为什么第二次连它的结果
也不应显示。整批检查只保证拒绝时没有提前读取，未模拟外部工具执行失败后的事务回滚。

### 发出取消通知之后

运行 `python -m agent_lab practice flight-demo`。本组按请求编号管理回包。
取消通知只表达运行时的意图，远端可能已产生结果。所有时序均由本地脚本模拟。

比较 `parts-late` 和 `parts-gap`。旧请求和新请求都有序号 0，运行器在解码前
先按请求编号隔离。单练 235 时只需关注一个请求内的片段。

联调 236 时比较 `publish-both`、`publish-back` 和 `publish-retry`。三个场景收件时
都已经拿到 log-3 的完整正文。发布策略只能看到请求元数据、回包状态和最新授权，
运行器在发布检查后才按编号取正文。场景中的发布仅打印到本地终端。

### 用户重新允许查日志，旧摘要还能用吗

从 231 独立开始，运行 `python -m agent_lab practice grant-demo`。复用 72 的服务和工具
目录，无需先补 72。每轮指令已人工转成完整授权集合。本组约定撤销后旧观察不能
因重新授权而恢复使用。已交付的历史消息保持原样，本组只处理下一次回答。

对比 `lineage-back` 和 `lineage-stable`。两段对话最终允许的工具相同，记录也相同。
先画出 raw → summary → answer 和 fresh → update，再标出 health 被哪些摘要共用。

最后模拟用户询问“日志和状态分别怎样？日志请用原始观察”。此处询问不改变已有授权。
比较 `reply-recollect`、`reply-postpone` 和 `reply-restricted` 输出中的日志行。
所有补查使用内存样本。工具结果由运行器在整份计划通过检查后填入。

### 重启之后还剩几次探测

运行 `python -m agent_lab practice debit-demo`。沿用 225 的游标，从序号 2 开始给本轮
单独分配固定额度。一个临时库只演练一轮。每次尝试先在 SQLite 留下记录，再探测。
即使未保存进度，已经预扣的额度也不退回。记录的是放行次数，实际探测次数可能更少。

先看 `python -m agent_lab practice ledger-demo`。单练 230 可以独立判断两段历史。
联调时对比 `budget-finish` 与 `budget-pause`。每次尝试后关闭写连接，
由只读子进程读回游标，父进程重新打开账本。中断由异常模拟。只讨论单执行器，
新尝试使用新编号。这里直接从存档恢复，不要求保留中断前的目标提案。

### 搜索进度落盘

运行 `python -m agent_lab practice scan-store-demo`，观察临时 SQLite 文件重连后的数据。
运行时把算法版本、授权卷顺序、起始资源和候选脚本一同编码为计划标识。
数据库内容只在本次演练内保留。计划标识用于比较输入是否变化，无法证明数据来源。

对比 `save-race` 和 `save-reverse`。两个独立连接先读同一版本，再按指定顺序提交。
运行 `python -m agent_lab practice restart-scan-demo` 可体验新进程读取。227 的四个场景
由父进程保留目标游标，关闭写连接后启动只读子进程。父进程忽略写入返回值，
用重读结果决定动作。这里模拟回执丢失，不强杀进程，也不自动重试写入。

### 预算不足时如何回答

运行 `python -m agent_lab practice rank-demo`。沿用 220 的两轮计划，先列出六个候选。
此处按脚本顺序编号，包含不可行的候选。恢复时假设脚本、起始空间与额度都没有改变。

先比较 `batch-resume` 和 `batch-all` 的最终游标。每探测一个完整候选消耗一次预算，
取回已知序号的操作名免费。游标仅在本次进程内传递。再对比 `scan-pause` 与
`scan-split`，两次都问“是否至少写满一个卷”。记录首次可以发布的时刻及证据。

### 多个卷能否同时写满

217 假设每个卷的未知结果可以自由组合。现在改用独立的离线写入计划，
沿用 ops 授权范围，卷的起始剩余空间都是精确读数。运行
`python -m agent_lab practice quota-demo`。一次复制同时向 a、b 各写 2 MiB，
也可以整批跳过。先预测是否可能只写满其中一个卷。本组始终在内存中推演。

补完 220 后运行 `python -m agent_lab practice reach-gap`，把每条路径画成一条边。
补完 221 后对比 `sparse-one` 与 `sparse-any`。运行器从初始状态分别重放引用的路径，
核对写满数量。思考一下，举出一条支持路径能否证明所有计划都满足问题中的条件？

### 用户问哪些卷会在 40 分钟内写满

运行 `python -m agent_lab practice inventory-demo`。在 t=15 复核 ops 的四个卷，
其中 a、b 复用 214 的批次回包，d 和 e 有各自的预测。先用 207 对齐到同一评估时间。
所有结论都以容量不变且原增速持续为前提，只适用于指定期限。
卷 c 属于其他租户，不应出现在回答或统计分母里。

217 使用 inventory-gap 的同一份清单。运行 `python -m agent_lab practice count-one`，
再把问题换成 count-any。缺数据的卷仍在授权清单内。这里允许各卷的未知结果自由组合，
没有引入共享故障或容量约束。

218 先运行 `python -m agent_lab practice proof-demo`，挑出证据足够且没有冗余引用的草稿。
再对照 proof-any、proof-wrong 和 proof-extra。模拟器将隐藏的卷归入缺数据，
始终按原来的四个卷评价命题。练习只要求每一条引用都不可删，不要求全局最短。

### 多卷巡检与部分失败

运行 `python -m agent_lab practice fleet-demo`。先用 210 排除旧代次和重复任务，
再给每个需要采样的卷标注租户与采集器。注意 b 和 c 虽然都走 east，
却属于不同租户。213 的批次顺序由首个任务决定，不能按卷名字母顺序重排。

214 运行 `python -m agent_lab practice sample-clash`。沿着 b 的三个回包观察，
最后一个成功包是重放。a 的预测中两个时间都为空，表示在给定假设下不会写满，
这条回执仍然有效。

215 用 `python -m agent_lab 215` 单练。完成 207–215 后运行
`python -m agent_lab practice fleet-timeout`，对照 fleet-conflict。a 已有一次恢复确认，
b 已连续失败两次。前三个联练场景在 t=15 执行，b 虽然在 t=13 到期，
其失败退避从实际执行时间起算。模拟器只推进一轮，采集使用预录数据。

### 用虚拟时钟驱动巡检

运行 `python -m agent_lab practice timer-demo`。控制器每次替换一个卷的巡检计划，
都会为这个卷递增代次。队列里的旧回调仍可能到达。先圈出当前代次，再分别标出
t=14 和 t=15 时应处理哪些记录。三次练习各自从原始队列开始。

211 的四个场景均在 t=15 模拟一次失败，已有失败次数分别为 0、1、2、50。
对照 `python -m agent_lab practice miss-third` 和 miss-long。degraded 只说明
采集器连续失败，不能据此断言卷已写满。所有提醒只写入本地轨迹。

212 单练用 `python -m agent_lab 212`，联练只需 207–212。先运行
`python -m agent_lab practice patrol-demo`，预测什么时候能解除告警，再跑 patrol-recover。
每轮都混入上一代任务和当前任务的副本。虚拟时钟直接跳到下一次到期时间，
初始缓存为 t=12 的预测。采样脚本返回预先计算好的预测，None 表示未取得新数据。
演练只推进指定轮数，不会在后台启动任务。

### 从容量预测到告警建议

运行 `python -m agent_lab practice risk-demo`。沿用 206 的 42–98 分钟预测，
分别在 t=12、14、18 评估。先写下最早可能写满的绝对时刻，再判断预测是否还有效。
本组用 40 分钟作为告警期限、60 分钟作为解除观察期限，预测有效期为 5 分钟。
这些是练习参数，通知只在本地演练中显示。

208 运行 `python -m agent_lab practice alarm-repeat` 和 alarm-close。
先隐藏输出中的 sample 列，只看评估时间 t，再补回 sample。解释为何同一条记录
能升级告警，却不能作为两次恢复证据。每个场景独立回放同一个卷的记录。

209 单练用 `python -m agent_lab 209`。七题联练用
`python -m agent_lab practice wake-crossing` 和 wake-watch，观察同一份预测
在两个评估时刻如何改变下一步。review 只重算分级，sample 需要新读数。
场景仅给出一次调度建议，没有启动后台定时器或发送通知。

### 按这个速度，磁盘还能撑多久

沿用第 203 题的当前卷，另取一组按分钟采集的监测记录。运行
`python -m agent_lab practice tail-demo`，注意数值看起来平滑时也可能发生清理。
204 规定最大间隔为两分钟。这里用实际采样时间，不能拿对话轮次当时间。

205 联练先用 204 选出连续样本，再用 202 还原实际用量范围。
运行 `python -m agent_lab practice rate-steady` 和 rate-spike，比较首尾完全相同的两组数据。
本组假设每分钟净增长为非负整数，至少取三条记录。无解时应说明假设与观测不符。

206 先运行 `python -m agent_lab practice full-demo`。完成四题后对照 full-static
和 full-level，解释为何相同的显示值会得到不同结论。第 0 分钟指末次采样时刻。
区间只描述在假设下可行的最早和最晚时间。未来扩容、清理或流量变化都会改变结论。

### 追问磁盘用量变化

沿用第 200 题的两次读数，用预录快照独立练习。用户在第 3 轮拿到 42% 后追问
“比上次少用了多少空间？”运行 `python -m agent_lab practice prior-demo`，
先在纸上写下上次已交付的回合，再核对卷标识。这里的卷 ID 在工单范围内唯一。

202 采用明确的教学计量规则，实际用量精确到整数 MiB，显示比例四舍五入。
运行 `python -m agent_lab practice meter-current`，再手算 414、415、424、425 MiB
分别显示什么百分比。这个约定只适用于本组离线样本。

203 先跑 `python -m agent_lab practice usage-demo` 预测三个场景的变化方向。
补完三题后再跑 `python -m agent_lab practice usage-grow` 和 usage-overlap。
报告中的区间始终按本次减上次计算，负数表示减少。两轮可能复用同一个调用号，
引用时要同时标明回合。不要从用量变化直接推断原因。

### 第 200 题综合演练

先运行 `python -m agent_lab practice disk-draft-demo`。DB-7 上一轮和本轮都出现
req-2，模型把旧值带进了新回答。199 只负责从已确认的工具证据里选出可引用的一条。
答复格式由运行时控制，模型不能自行添加诊断结论。

用 [第 200 题实验单](CAPSTONE.md) 对照两条路径。单练只需实现本题的
`solve()`。联练从 198 开始，完整运行从 193 开始。模型输出均为本地固定样本。

### 灰度变化期间的多轮会话

运行 `python -m agent_lab practice release-demo`。起点为版本 7，新计划占 20%。
每份建议都带生成它时的版本。196 用预录建议模拟 195 的输出，单独练习消息乱序。
控制器按到达顺序串行处理，不涉及真实流量或多进程并发写入。

197 运行 `python -m agent_lab practice pin-missed`，再比较 pin-reopened。
两次模拟独立启动，都会看到版本 9、占比 25%、桶号 10。只有前一次带着
版本 7 留下的绑定。输出中 @ 后的数字表示绑定生效时的版本。

198 单练用 `python -m agent_lab 198`。联练用 `python -m agent_lab practice handover-wait`。
193–195 产生建议，196 更新内存版本，197 决定会话顺序，198 给出下一步。
前三个 handover 场景只改变 mirror 的状态，试着画出三条执行路径。
本组只调整只读工具的优先级，假设权限、数据有效性和工具集合不变。
模拟器只显示下一步，不发送请求。

### 换序后的灰度试运行

192 的建议来自历史回放。这里用一批新的离线工单模拟试运行，old 先查 direct，
new 先查 mirror。运行 `python -m agent_lab practice trial-demo`，追踪 b 的分配和回退。
本题衡量的是分配给某策略后能否按时得到成功回执，包括回退机制的贡献。
工单 d 缺少回执也要进入分母。演练不会修改真实流量。

194 先运行 `python -m agent_lab practice mix-demo`。只读两行 all，写下你会推荐的计划，
再看 easy 和 hard 两组。这是辛普森悖论的一个例子。目标权重由业务场景指定，
每个难度的每组至少要有两张工单。这里只比较样本表现，不据此推断因果关系。

195 用 `python -m agent_lab practice rollout-harm` 检查输出中有没有第三批。
对照 rollout-break 和 rollout-recover，标出连续达标次数清零的位置。
各批次使用新的工单，按难度等权比较。阈值用于练习控制流程，未做统计显著性检验，
所有动作都是离线建议。

### 补查旧请求的监测记录

先运行 `python -m agent_lab practice archive-demo`。沿用 189 的十次请求，
假设另有按同一请求 ID 记录的同期监测数据。监测结果准确，且请求内工具状态固定。
用 190 将这些记录与 187 的可能状态核对。现在重新调用工具只能看到现在的状态，
无法补出当时的可用性。本组不访问外部服务。

191 只看 [页目录](archive_review.py) 中的请求编号。每页提供这些请求当时的
mirror 可用状态。对交换 direct 和 mirror 的决策，r1 到 r8 的单条增益都是
[-1,2]，所以每补齐一条就消除 3 点宽度。运行 `python -m agent_lab practice pages-complete`，
比较先选 a 和避开 a 最多能覆盖多少不同请求。

192 单练用 `python -m agent_lab 192`。完成本组六题后运行
`python -m agent_lab practice inspect-early`。十条请求各占一份权重，
每读一页就用最新状态重算全部请求，增益门槛为零。买页的费用从独立的评估预算扣除，
不改变历史调用净收益。对照 inspect-short，解释为什么花光预算也可能无法得出结论。

### 用旧日志评估新计划

运行 `python -m agent_lab practice partial-demo`。这是独立的十次历史请求，
每次先查 direct，超时才查 mirror。relay 从未接入旧计划。与 184 的完整观测相比，
这里缺失了未执行工具的状态。先预测八条 direct 成功记录中能有几条 mirror 也在线。
187 只列举与日志相容的状态，不给它们分配概率。

188 成功回答得 5 点。direct、mirror、relay 每次调用分别扣 3、1、2 点。
运行 `python -m agent_lab practice gain-hit`，用 worst 和 best 两行复算费用。
再看 gain-common。这里用同一份旧日志比较两份尚未部署的计划，
只比较可用性与费用，假设时间足够且换序不会改变工具状态。

189 运行 `python -m agent_lab practice gain-swap`。先把 gain-hit、gain-rescue、
gain-miss 的结果各写一行，标上请求数，再复算均值范围。对照 gain-add 和
gain-equal，解释两次建议不同的原因。本练习只评估这十次请求，不预测未来流量，
也不会修改工具配置。

### 备用工具也依赖同一网关

运行 `python -m agent_lab practice outage-demo`。每行记录同一请求上所有可用工具，
x4 表示同样的情况出现四次。两组的 direct、relay、mirror 单独成功率分别为
90%、80%、50%，与 182 相同。每次请求只抽取一行，切换工具不重新抽取。
圈出 direct 离线的行，预测两组中 mirror 的表现，再补 184。

185 对照 `python -m agent_lab practice chain-split` 和 chain-shared。
列出十次请求中每个工具实际启动的次数。split 中第三个工具根本不会启动，
shared 中第三个工具会启动却帮不上忙。再对照 chain-cheap 和 chain-reverse，
观察两项工具交换顺序后平均费用如何变化。

186 只比较 [六份预排日程](shared_outages.py) 中满足 181 启动窗口的候选，
每份都按同一个顺序应对所有故障分布。联练无需完成 182 和 183。
对照 `python -m agent_lab practice robust-split` 与 robust-both。
两次预算、时间、目标都相同，试着指出是哪一组的哪几条记录改变了决策。

### 报告发出前的最后一次补查

运行 `python -m agent_lab practice launch-demo`。Agent 在第 110 毫秒收到工单，
必须等到第 130 毫秒统一发报告。即使工具很快返回，等待期间读数仍会变旧。
先算 direct 立即启动、耗时 5 毫秒、返回时读数已有 1 毫秒的情况，
再写 181。所有时间均由模拟器推进，不需要 sleep。

182 运行 `python -m agent_lab practice fallback-save`。单用 direct 和先试 mirror
再用 relay 的成功率都是 90%。分别列出首轮成功和超时后的实际费用，
再解释为何 3 点预算下最优方案会主动等待到第 124 毫秒。

183 单练用 `python -m agent_lab 183`。联练用 `python -m agent_lab practice timed-last`。
沿用 newest-late 的原始记录，初判和复判都按回答时刻 130 计算。
每次预录调用占满最大耗时，成功时返回 42%，到达时年龄取工具允许的上限，
并附带一次零偏移校时。成功率用于制定计划，回放由固定脚本指定成功工具。
对照 timed-cache 和 timed-miss，解释两者为何都只判断一次却有不同的花费。

### 磁盘现在还满吗

177 中收件箱可以收到清理前的磁盘读数。现在给这条预录读数补上采样和收件时间。
运行 `python -m agent_lab practice clock-demo`。本地 110 就收到了远端 190 的读数，
先别判定时间穿越。用两轮校时分别推算可能的偏移范围，再写 178。
本组使用独立样本，假定一次演练内每台采集器的时钟速率相同且偏移固定。

179 的现场探针在本地 105 上报，缓存到 110 才送达。运行
`python -m agent_lab practice newest-tie`，在纸上标出缓存仍有机会成为最新的时刻。
注意毫秒精度允许并列，两个来源即使值相同也各有自己的时间范围。

180 固定本地回答时间为 110。运行 `python -m agent_lab practice age-ok`，
再比较 age-border 和 age-expired。三次使用相同读数，只调整允许的最大年龄。
回答模板只描述最近一次观测。需要补查时仅输出原因，演练不会自动发起新的工具调用。

### 工具读取期间的权限变化

先运行 `python -m agent_lab practice gate-demo`。模型使用第 3 代授权通过预检，
管理端随后撤销再恢复。画出两个连接看到的代次，再补 175。
每个场景使用独立的临时 SQLite 文件，授权覆盖该工单绑定主机的全部示例工具。
约定管理端每次变更授权都递增代次，禁止复用旧代次。

176 在读完日志后由另一个连接把磁盘用量改成 40%，再按场景改变权限。
运行 `python -m agent_lab practice pair-revoke`。预期调试输出为
`buffered=no space,100%`。这里刻意显示内部缓冲区，尚未将读数交给模型。
如果你看到 40% 或 incomplete，先检查每次读取使用的是哪个事务。

177 将本地收件箱写入视为交付点。对照 pair-restore 与 inbox-restore，
解释为什么缓冲区有完整结果，模型却没收到数据。再运行
`python -m agent_lab practice inbox-repair`，确认交付的是同一时刻的快照。
本题允许数据滞后，要求交付时授权仍有效。范围只覆盖本地数据库事务，
未模拟外部模型请求或交付后的撤回。

### 工具目录变更

运行 `python -m agent_lab practice drift-demo`，从 snapshot 沿两条路径画到 host。
先预测只改时间窗时还可以使用哪些工具，再补 172。这里把说明文字也视为模型契约的一部分。
即使 JSON 类型没变，模型也可能按旧单位填写参数。

173 只做判定。对照 screen-drift 和 screen-revoked，两批请求的第一项完全相同。
试着解释为什么第二项能改变整批的处理方式。整批预检本身不提供事务回滚。

174 用固定脚本模拟模型。第一轮提议 a 查日志、b 查状态，刷新后改为 c 查磁盘。
执行 `python -m agent_lab practice refresh-busy`，第二轮主机标识也变了，
所以没有任何工具结果。对照 refresh-ok，观察哪一行才真正读取了离线样本。
练习假设预检到读取之间目录保持稳定。

### 模型上下文里的工具目录

先运行 `python -m agent_lab practice schema-demo`，沿引用找到 logs 和 disk 共享的定义。单练 `python -m agent_lab 169`，再比较 schema-pair 和 schema-snapshot。这里按实际序列化的 UTF-8 字节数收费，包含 JSON 外层结构。真实模型的 token 数需要另行测量。

单练 `python -m agent_lab 170`，再比较 `python -m agent_lab practice loss-pair` 与 loss-backup。状态、日志告警、磁盘用量分别值 2、3、4 分，能联合检查告警和用量再加 5 分。这里的分值是教学目标权重，不代表诊断准确率。

单练 `python -m agent_lab 171`。运行 `python -m agent_lab practice menu-compact` 与 menu-steady，比较相同预算下丢掉了哪些能力。再试 menu-tight，检查无法满足保障时是否明确返回无解。工具进入目录只表示模型可以提出调用，执行时仍需独立授权。

### 中断后继续补查

先运行 `python -m agent_lab practice cursor-demo`。单练 `python -m agent_lab 165` 后对比 cursor-open 与 cursor-empty。两者余额和证据相同，能否马上补查取决于请求是否已完成。cursor-bad 预期退出码为 1。使用预录内存事件，不连接真实任务队列。

单练 `python -m agent_lab 166`，再运行 `python -m agent_lab practice mail-bound`。对照 mail-wait 与 mail-empty，观察 pending 和 known。mail-conflict 预期报错退出，不能自动挑选一份回执。

单练 `python -m agent_lab 167`，比较 `python -m agent_lab practice catalog-narrow` 和 catalog-closed。两个场景都已经花掉 1 点，历史账单不变。当前授权只允许新增磁盘证据，即使已持有日志，也不能再次通过联合工具采集日志。

单练 `python -m agent_lab 168`，再用 `python -m agent_lab progress resume-snapshot` 核对七道题的进度。运行 `python -m agent_lab practice resume-snapshot`，与 resume-confirmed 和 resume-expensive 对比。三组初始预算都是 4 点，恢复时都已用掉 1 点。观察哪些场景需要实际调用新工具。

### 更正后如何补查

运行 `python -m agent_lab practice needs-demo`。同一工单已撤回 disk-2，新读数使用独立编号 disk-4。两条路径都只支持“空间不足可能与故障有关”这一假设。单练 `python -m agent_lab 162`，对照 needs-none 和 needs-met，区分无路可走和已经满足。

单练 `python -m agent_lab 163`。用 `python -m agent_lab practice cover-snapshot` 对照 cover-tight。查看 [工具报价](recheck.py)，算出分开查询主机和日志的总价。计划只描述可能拿到的证据，不能据此直接修改报告。

单练 `python -m agent_lab 164`。用 `python -m agent_lab practice recheck-switch` 对照 recheck-short，记录第一轮结束时剩下的可用工具和余额。再看 recheck-partial，核对报告里是否错误地引用了计划中有但实际未返回的 disk-4。

### 证据更正后的追问

运行 `python -m agent_lab practice derive-demo`。首次报告来自第 158 题的成功样本。现在用户追问“磁盘满的判断还成立吗？”先看 [规则表](corrections.py)。备用读数 probe-3 需要 host-match 证明属于目标主机。单练 `python -m agent_lab 159` 后比较 derive-unbound 和 derive-backup。此阶段仅输出条目 ID，避免沿用已失效的原报告引用。

单练 `python -m agent_lab 160`，再运行 `python -m agent_lab practice proof-disk` 与 proof-suspect。每行是一组能独立支持目标的证据。某个组合比另一组长，仍可能在原始磁盘读数撤回后成为仅有的依据。

单练 `python -m agent_lab 161`。用 `python -m agent_lab progress follow-recite` 查看本组进度。运行 `python -m agent_lab practice follow-recite`，检查旧引用 disk-2 是否仍出现在更正记录里。再比较 follow-withdraw 与 follow-restore。各场景从独立的预录快照开始，不会修改历史报告。

### 恢复日志后的报告核验

直接运行 `python -m agent_lab practice excerpt-demo`。把三个包按序连接，先手算 no space 的 UTF-8 起止位置。单练 `python -m agent_lab 156`，再运行 `python -m agent_lab practice excerpt-full` 并对照 excerpt-word。保留第 0 包末尾的空格。

单练 `python -m agent_lab 157`，再运行 `python -m agent_lab practice source-mixed` 和 source-denied。两次读取的日志字节完全一致，只有报告可引用的渠道发生变化。这里的权限只约束报告引用。

单练 `python -m agent_lab 158`。用 `python -m agent_lab progress report-restored` 查看六题进度，再运行 `python -m agent_lab practice report-restored`。第 0 包来自实时流，第 2 包来自首轮档案，第 1 包在第二轮补回。对照 report-private、report-stall 和 report-edited，记录累计费用、引文来源与允许交付的条目。独立的磁盘读数不随日志失败而丢失。

### 只补缺失的工具回包

单练 `python -m agent_lab 149`。先比较 `python -m agent_lab practice gaps-one` 和 gaps-open。确认算法不会按最大序号分配数组后再试 gaps-sparse。完成第 147 题后运行 gaps-replay，观察归档片段如何补齐 multi-gap 中缺失的日志。模拟档案只覆盖这次工单，原有 multi-gap 仍演示无档案时的停止行为。

单练 `python -m agent_lab 150`，再运行 `python -m agent_lab practice repair-both`。对照 repair-tight 和 repair-foreign，记录 archive_reads 与 tool_retries。这里预算按缺失数据包数量计算，档案重复返回的同一包只计一次。

单练 `python -m agent_lab 151`。运行 `python -m agent_lab practice repair-all`，再对照 repair-over 和 repair-wait。这里两次调用共享一笔预算。先预测每次需要补多少个数据包，再核对档案读取次数。

单练 `python -m agent_lab 152`，用 `python -m agent_lab practice late-middle` 检查重复包。再对照 repair-over 与 repair-late。两者预算都是两点，后者在分配预算前收到两个相同的日志包，最终仍需分别读取日志和磁盘档案。

单练 `python -m agent_lab 153`，运行 `python -m agent_lab practice settle-overlap`。与 repair-late 对照，注意此时档案请求已经发出。settle-missing 会保留费用信息并停止交付，settle-conflict 预期以状态码 1 退出。

单练 `python -m agent_lab 154`。运行 `python -m agent_lab practice retry-tail` 和 retry-arrival，对照两次结算的累计费用。再比较 retry-limit 与 retry-stall，解释两者为何都只请求一次。档案和原始通道均使用内存样本。

单练 `python -m agent_lab 155`。比较 `python -m agent_lab practice origin-repeat` 与 origin-overlap。再运行 origin-replay，解释为什么来源标记描述传输路径，不能直接用来计算独立证据条数。区间单位是包序号，左闭右开。

### 一轮模型提出多条调用

先运行 `python -m agent_lab practice slots-demo`，按槽号手写两份参数。单练 `python -m agent_lab 145`，再用 `python -m agent_lab practice slots-full` 对照。slots-cut 和 slots-late 预期报错并以状态码 1 退出。本组使用自定义离线协议，单槽上限 64 字节。

单练 `python -m agent_lab 146`。运行 `python -m agent_lab practice slots-ready`，再比较 slots-budget 和 slots-foreign。工单只允许访问 db-a，预检失败的两个场景都会以状态码 1 退出。

单练 `python -m agent_lab 147`。对照 `python -m agent_lab practice packets-timeout` 与 packets-gap。前者有明确失败末包，可以继续交给模型，后者传输不完整，应停止。packets-conflict 也应以状态码 1 退出。

单练 `python -m agent_lab 148`。用 `python -m agent_lab practice multi-partial` 对照 multi-denied 和 multi-gap。tools 统计模拟工具次数，model 只统计收到结果后的模型调用。完整回合会把前三步的协议错误转为 stopped，保留已发生的调用记录。这里使用固定回包和脚本报告，不访问网络。

### 审核缓存的并发失效

先运行 `python -m agent_lab practice weave-demo`。同一张工单只有一个缓存槽，初始为空。R 第一步读取当前审核版本，第二步回写该版本的结果。U 将版本加一并清空缓存，Q 只查询缓存。epoch 是当前版本，cache 是存放的版本，served 是本步实际返回的版本，None 表示没有值。版本 0 有效。

单练 `python -m agent_lab 141`，再用 `python -m agent_lab practice weave-query` 列出所有顺序。每个字符代表一个原子步骤。模拟器按顺序执行，不启动真实线程。

单练 `python -m agent_lab 142`，比较 `python -m agent_lab practice stale-hidden` 与 stale-seen。完成前两题后运行 stale-scan，把 Q 从 RURQ 的末尾挪到其他三个位置，检查污染和误读分别如何变化。

单练 `python -m agent_lab 143`，运行 `python -m agent_lab practice guard-peer`。S 是第二个审核线程，与 R 共享缓存，各自保留读取时看到的版本。再运行 guard-repeat，比较两次 skip 的原因。

单练 `python -m agent_lab 144`，再比较 `python -m agent_lab practice race-block`、race-one 和 race-two。每个顺序从空缓存分别回放旧版与新版。witness 是仍有异常或损失正确命中的最小字典序反例。演练只覆盖给定原子步骤的交错，未模拟真实线程的内存可见性。

### 缩减失败轨迹

直接运行 `python -m agent_lab practice trace-demo`。这次用 [故障缓存](trace_debug.py) 模拟上组练习中的漏检。每次回放从空缓存开始。a 审核正确草稿并缓存结果，b 暂存同一份结果，c 将暂存内容写入缓存，d 审核另一份草稿，e 审核引用颠倒的草稿。未命中时用预录的正确审核码模拟审核器。

单练 `python -m agent_lab 137`，再用 `python -m agent_lab practice trace-warm` 对比 trace-cold 和 trace-delayed。保留事件编号，观察 e 在前置事件变化时能否稳定复现。

单练 `python -m agent_lab 138`。用 `python -m agent_lab practice shrink-warm` 与 shrink-direct 比较。replays 包含首次回放，同一次练习内相同编号序列只回放一次。每次都重新建立审核缓存，避免上个候选污染下个候选。

单练 `python -m agent_lab 139`，运行 `python -m agent_lab practice shortest-compare`。把两种方法各自的事件数和回放次数记下来。想想一开始删除 a 后，逐项删除还能否找回走直接写入路径的复现方案。

单练 `python -m agent_lab 140`，比较 `python -m agent_lab practice cache-repeat` 和 cache-direct。每次随机造键也能躲开错误复用，但会丢失正常命中。最后运行 `python -m agent_lab practice cache-verify`，检查三条路径能否同时得到 failed=none。原有故障模式保留，便于前后对照。

### 给报告审核器做回归评测

单练 `python -m agent_lab 133`。先用 `python -m agent_lab practice pair-demo` 看旧行号，再运行 `python -m agent_lab practice permute-mix`。只调整证据的存储顺序，采集时间和草稿的含义保持不变。这种通过改变输入检查输出关系的方法称为蜕变测试。

单练 `python -m agent_lab 134`。运行 `python -m agent_lab practice mutate-points` 和 mutate-relative。每行展示一份独立草稿中发生改变的字段。预期错误码来自题目的规则，不能让待测审核器给自己出标准答案。

单练 `python -m agent_lab 135`，再运行 `python -m agent_lab practice trial-trade`。样本 original 为原稿，swap、reason、unit、offset 分别改动引用、原因、指标、数值。这里用预录的两组审核码，检查为什么只看正确率会漏掉问题。

单练 `python -m agent_lab 136`。用 `python -m agent_lab progress probe-live` 查看依赖。完成后运行 `python -m agent_lab practice probe-live` 和 probe-fault。两组都调用你写的审核器，后者在混排的 swap 样本审核后把返回码改成 ok，模拟一次漏检。每行先与固定旧版比较，最后一行单独比较两种排列。即使最后一行没有差异，也要检查前面是否存在两种排列都犯的错误。

### 对比报告的数值核验

直接运行 `python -m agent_lab practice pair-demo`。先读两份草稿，想想两条引用都正确是否足够。这里复用 [诊断现场](consistency.py) 中的两轮完整读数，每轮内部一致，两轮按采集时间排列。

单练 `python -m agent_lab 129`。运行 `python -m agent_lab practice pair-valid`，再与 pair-swapped、pair-logs 对照。版本号在重启后从 8 变为 7。

单练 `python -m agent_lab 130`。运行 `python -m agent_lab practice delta-up` 验证两份草稿的区别，再用 delta-down 检查负数舍入。delta-zero 中只有百分点变化可以直接报告。

单练 `python -m agent_lab 131`。比较 `python -m agent_lab practice draft-points` 和 draft-cause。两份提议的引用与数值一致，后者额外断言了因果关系。每次审核只返回一条修改意见。

单练 `python -m agent_lab 132`。运行 `python -m agent_lab practice rewrite-fixed`，核对每轮收到的问题码。再运行 rewrite-cycle，观察第三次提议后是否还会审核。模拟模型按 [预录脚本](comparison.py) 返回结构化提议，交付文本由程序生成，不调用外部模型。

### 诊断期间现场发生变化

直接运行 `python -m agent_lab practice read-demo`，不需要先做题。第一次诊断读到停服、空间告警和磁盘使用率 35%。先判断能否用这个磁盘读数排除空间不足，再比较第二次诊断。每行末尾依次为主机、启动标识和修订号。

单练 `python -m agent_lab 125`，用 `python -m agent_lab practice read-reboot` 对照 read-change。模拟器假定所有相关更新都会改变版本，每项数据与版本一起读取。实际工具若不提供这种保证，需要另行确认一致性。

单练 `python -m agent_lab 126`。比较 `python -m agent_lab practice read-retry`、read-tight 和 read-unstable，记录轮数、余额和最终提交的版本。每轮的三次读取各消耗一点。

单练 `python -m agent_lab 127`，比较 `python -m agent_lab practice reuse-boot`、reuse-duplicate 和 reuse-conflict。目标版本由模拟器直接提供。缓存只在本次工单内使用。

单练 `python -m agent_lab 128`，用 `python -m agent_lab practice fill-tight` 对照 read-tight。同样是总预算 5 点，fill-tight 从第一轮已用 3 点的时刻接手，剩余 2 点。再试 fill-moved，复核只保证读数在检查时仍对应目标版本。这里没有锁定后续写入。

### 工单撤销

单练 `python -m agent_lab 122`，运行 `python -m agent_lab practice write-gap`。把撤销从时刻 5 移到 6 和 7，分别对照 write-tie 和 write-after。工具都在时刻 4 完成，写入固定在时刻 6。这里使用单线程离线回放，未模拟并发事务。

单练 `python -m agent_lab 121`，比较 `python -m agent_lab practice stop-before`、stop-arrival 和 stop-deadline。三个快照沿用 [作业表](scheduler.py)，假设工作线程一直忙于其他任务。所有作业已登记，arrival 表示最早可执行时刻。

单练 `python -m agent_lab 123`。对照 `python -m agent_lab practice write-open` 和 write-stop。先根据 [固定排期 PLAN](withdrawal.py) 手画两行时间轴，一行是调用，一行是写入。排期中的空位不会被其他作业补上。

单练 `python -m agent_lab 124`，先用 `python -m agent_lab practice cost-snapshot` 对账。四题完成后运行 `python -m agent_lab practice cost-withdrawn`，检查三类耗时之和是否仍为计划中的 10 毫秒。只计算工具占用时间。

### 多工单调度

1. 单练 `python -m agent_lab 117`，比较 `python -m agent_lab practice queue-start`、queue-wait 和 queue-expire。三个场景独立查看同一份 [作业表](scheduler.py)，尚未发起调用。所有时间都是模拟毫秒，截止时间只约束何时能开始执行。

2. 单练 `python -m agent_lab 118`。用 `python -m agent_lab practice fair-even` 对照 fair-weight、fair-tie。三次都在时刻 3 选择，历史服务量来自前一批任务，A、B 分别已用 4、2 毫秒。
3. 单练 `python -m agent_lab 119`。运行 `python -m agent_lab practice worker-timeout`，和 worker-even 对照，找出哪一行变化。每次演练从零开始，等权调度，每项最多调用一次离线工具。
4. 单练 `python -m agent_lab 120`，用 `python -m agent_lab practice queue-report` 检查零调用工单。最后运行 `python -m agent_lab practice worker-report`，逐行核对 B 的等待时间，解释为何失败和过期各有一条。

### 诊断耗时分析

单练 `python -m agent_lab 116`，再对照 `python -m agent_lab practice tune-two`、tune-four 和 tune-five。花两点可分别选择缩短日志调用 4 毫秒或磁盘排队 5 毫秒，花三点能让报告生成缩短 2 毫秒。每组从原始 FLOW 开始，重算关键路径。这里只模拟依赖和耗时变化，未测量真实服务性能。

单练 `python -m agent_lab 115`，比较 `python -m agent_lab practice path-disk`、path-tie 和 path-logs。本题使用单独给出的依赖图 FLOW，排队时间单独建模，起点是规划开始。调用树只表示嵌套关系，不能直接推断完整的先后依赖。算出的时间不包含图外开销。

单练 `python -m agent_lab 114`，对照 `python -m agent_lab practice load-tools`、load-agent 和 load-leaf。每个并发度的时长相加应等于父区间长度。再用并发度乘以对应时长后求和，结果应等于所有直接子调用的耗时之和。零并发只表示没有记录到直接子调用。

单练 `python -m agent_lab 113`，再比较 `python -m agent_lab practice time-agent`、time-tools 和 time-leaf。先画出 [固定调用轨迹](latency.py) 中的日志与磁盘检查。两者用时相加超过父调用时长，因为它们重叠了 7 毫秒。所有时间均为离线样本，不做真实等待。

### 日志脱敏与报告

单练 `python -m agent_lab 112`，再比较 `python -m agent_lab practice output-clean`、output-split 和 output-two。模拟渲染器在引用核验后拼入额外片段。运行时保留整份短报告，等本地检查结束才展示。场景额外拦截已知错误样本，便于调试。精确子串检测可能误报，也不能识别改写内容，不能单独承担生产环境的数据保护。

单练 `python -m agent_lab 111`，再比较 `python -m agent_lab practice claim-local`、claim-mixed 和 claim-repeat。核验只使用模型可见的字段，报告从通过核验的引用中提取事件码。注意引用顺序代表输入顺序，不能据此认定某个事件导致了另一个事件。

单练 `python -m agent_lab 110`，比较 `python -m agent_lab practice alias-first` 和 alias-next。本地适配器单独获准给模型提供工单内别名。两批中账号顺序互换，模型都先看到 U1。别名只在本批有效，仍然能看出重复出现的模式，不提供匿名性保证。

单练 `python -m agent_lab 109`，对比 `python -m agent_lab practice view-model`、view-operator 和 view-none。模型视图即使请求了备注和账号，也拿不到这些值。样本的服务名和事件码来自受控枚举，不能直接把这份字段清单照搬到自由文本日志。

### 批量日志读取

单练 `python -m agent_lab 108`，再比较 `python -m agent_lab practice compare-equal`、compare-drop 和 compare-order。对照组在同一内存数据库上按请求分别执行带 LIMIT 的 SQL。后两组在分发后修改结果副本，检查能否定位差异。release 仅表示本地核验结论，不会发布数据。

单练 `python -m agent_lab 107`，比较 `python -m agent_lab practice rows-short` 和 rows-deep。rows 表示应用从游标取出的行数，不能直接当成数据库扫描行数。为方便观察每个中间状态，模拟器每读一行都对当前前缀调用 LAB-106。想想如何用增量更新减少重复计算。

单练 `python -m agent_lab 106`，再比较 `python -m agent_lab practice share-range` 与 share-snapshot。每组执行一次内存 SQLite 查询，先按事件时间倒序，同一分钟内按入库序号倒序。观察第 7 条日志如何同时出现在两个请求中，以及为什么不能交给 old。

单练 `python -m agent_lab 105`，对照 `python -m agent_lab practice group-overlap`、group-separate 和 group-gap。请求已分别授权，来自 [批量查询样本](grouped.py)。合并只减少底层读取，每个请求仍保留自己的时间范围和返回条数上限。

### 带参数的日志工具

单练 `python -m agent_lab 104`，运行 `python -m agent_lab practice find-open`，对照 find-clipped 和 find-absent。三次都返回同样的四条记录。前两页恰好填满时，必须还有额度读取第三页才能确认没有更多记录。结论仅适用于本次入库快照。

单练 `python -m agent_lab 103`，再比较 `python -m agent_lab practice scan-first`、scan-all 和 scan-late。运行时固定查询时间和首次读取时的最大入库序号。scan-late 会在第二页前写入一条旧时间的新日志，检查它有没有混入快照。所有数据保存在临时内存 SQLite 中。

单练 `python -m agent_lab 102`，再比较 `python -m agent_lab practice scope-clipped` 与 scope-exact。两次实际范围相同，只有前者丢失了用户想看的部分时间。scope-service 和 scope-empty 都会停止查询，scope-cap 同时收窄时间和单页条数。

单练 `python -m agent_lab 101`，对照 `python -m agent_lab practice args-default`、args-bool 和 args-extra。场景从已解析的参数对象开始，固定调用日志工具。参数通过校验后仍要检查工单权限。本章只使用内存中的模拟日志。

### 综合工单

单练 `python -m agent_lab 100`，回调由公开验收提供。联调只依赖 98、99、100 三题。运行 `python -m agent_lab progress ticket-full` 查看进度，再用 `python -m agent_lab practice ticket-timeout` 模拟日志超时。对照 ticket-private，二者的报告相同，余额却不同。运行时逐步核对你的调用顺序、余额和观察，所有工具均为本地样本，转复核只打印提示。

单练 `python -m agent_lab 99`，运行 `python -m agent_lab practice target-full`，对照 target-limited、target-private 和 target-none。四组都已查到 stopped，余额已经扣除状态检查费用。补查日志花两点，磁盘花三点。target 是计划争取的结论，只有取得相应观察才能写进最终报告。

单练 `python -m agent_lab 98`，再比较 `python -m agent_lab practice rule-partial`、rule-corrected 和 rule-supported。工单仍是「数据库连不上，禁止重启」。[规则表](casework.py) 按结论信息量排序，优先争取能解释故障的证据，证据不足时允许只报告已观察到的现象。

### 概率评测

单练 `python -m agent_lab 97`，再比较 `python -m agent_lab practice review-standard`、review-careful 和 review-all。相同四张工单使用三套成本参数，先由 LAB-91 在不知道标签的情况下做决定，再用结案标签核算损失。由于误判或复核的单价也改变了，不能按三组总损失直接排名。复核只做模拟计费。

单练 `python -m agent_lab 96`，对照 `python -m agent_lab practice bins-one` 和 bins-two。运行时先算每组平均预测和实际发生率之差的绝对值，再按组内工单数加权平均。两单只用来说明分组的影响，无法据此判断线上概率是否可靠。

单练 `python -m agent_lab 95`，再比较 `python -m agent_lab practice score-day5` 和 score-day10。基线对同一组工单始终预测 1/2。两次运行的差异来自参与评测的工单变化，不能仅凭分数上升断言模型退化。试试 score-day2，观察没有结案标签时的输出。

单练 `python -m agent_lab 94`，对照 `python -m agent_lab practice cohort-early` 和 cohort-late。阅读 [预测和结案表](calibration.py)，判断为什么工单 b 后来更准确的预测不能替代首次预测。e 的预测与结案同刻，f 仍未结案。时间单位为天，样本均为虚构。

### 不确定性与补查

单练 `python -m agent_lab 93`，比较 `python -m agent_lab practice signal-mirror` 和 signal-second，两个渠道的告警看起来一样，只有原始采样 ID 不同。再比较 signal-conflict 和 signal-opposite。两者最后都建议复核，前者是数据冲突，后者是有效观测互相抵消。

单练 `python -m agent_lab 92`，比较 `python -m agent_lab practice worth-confirm`、worth-reverse 和 worth-skip。第一次阳性后 storage 概率为 4/5。给定真实原因，第二个探针独立测量，命中率 9/10，误报率 1/10。运行时先预测两种结果的损失，再由 LAB-92 决定是否读取模拟值。末行 loss 是决策的条件期望损失，未加已经支付的检查费。

单练 `python -m agent_lab 91`，比较 `python -m agent_lab practice risk-normal`、risk-cautious 和 risk-tie。三组均得到 4/5 的 storage 后验，漏报代价固定为 10 点，复核代价为 3 点。只改变误报代价，观察 Agent 的建议如何变化。

单练 `python -m agent_lab 90`，对照 `python -m agent_lab practice belief-full`、belief-clear 和 belief-rare。沿用 LAB-86 日志显示 no space 后的两个解释。这里假定探针命中率 4/5、误报率 1/5，概率只用于离线教学。试着用 100 次故障中各类告警的数量解释最后一组结果。

### 诊断推理

**先看演示**　运行 `python -m agent_lab practice diagnosis-demo`，无需补题。两组动作使用同一套模拟工具，余额按实际调用扣减。候选和核验结论为固定样本，演示不计入作业验收。先想想为何第一组还剩两点却无法继续，再用 86–89 题实现自己的策略。

单练 `python -m agent_lab 89`，用 `python -m agent_lab progress diagnose-ok` 查看前置题。联调时先跑 `python -m agent_lab practice diagnose-ok`，再比较 diagnose-guess 和 diagnose-early。两者都只查日志，前者额外声称磁盘占用 100%。报告至少要覆盖日志。模拟模型给出预录动作，运行时只允许日志和磁盘检查，finish 才触发本轮核验。publish 只是本地判定，不发送报告。

单练 `python -m agent_lab 88`，在相同的成本和目录下对照 `python -m agent_lab practice panel-five` 与 probe-five。前者必须在取证前就证明方案能区分每一对原因。再看 panel-four，预算不足时整套固定检查无法启动。两种策略是独立练习，不需要先完成 LAB-87。

单练 `python -m agent_lab 87`，再比较 `python -m agent_lab practice probe-six`、probe-five 和 probe-discount。默认状态、日志、磁盘分别花 1、2、3 点，第三组分别花 2、2、1 点。每次检查后都根据真实模拟观察重算候选。试着找出五点预算下另一条能确定原因的路径，解释贪心选择的局限。

单练 `python -m agent_lab 86`，比较 `python -m agent_lab practice cause-pair`、cause-full 和 cause-open。先读 [故障假设表](diagnosis.py)，预测每次观察能排除哪些解释。这里把服务当成静态现场，假设每种故障都给出确定的观察值。实际排障中可能同时发生多种故障。

### 并发占位

单练 `python -m agent_lab 85`，再运行 `python -m agent_lab practice fetch-full`，对照 fetch-limit、fetch-cycle 和 fetch-zero 的 fetched 行。取页回调只读取内存样本。LAB-84 每次检查当前前缀，LAB-83 只接收通过校验的完整或部分快照。循环场景应保留出错页的游标用于排查，不进入对账。

单练 `python -m agent_lab 84`，比较 `python -m agent_lab practice pages-end`、pages-pause、pages-drift 和 pages-loop。四组离线样本共用一条成功回执。先看 chain 行，再判断 LAB-83 能否读取正文。快照变化时应丢弃这批数据，不能把不同时间的回执拼成一次对账。

单练 `python -m agent_lab 83`，再比较 `python -m agent_lab practice recover-partial`、recover-done 和 recover-clash。三个场景有相同的第一页，试着解释第二页如何改变结论。recover-missing 还混入另一任务的同名请求。模拟器只读取固定回执快照，所有场景的 tools 行都应为空。

单练 `python -m agent_lab 82`，再运行 `python -m agent_lab practice reserve-race`，对照 reserve-mismatch 和 reserve-restart。两个线程各自打开连接，在屏障处会合。第一种场景不规定赢家，核对 tools 行只有一次 logs。第三种场景预置旧占位来模拟重启，结果未知时转入对账。每次使用独立临时数据库，模拟器在两个线程结束并核验占位后才调用工具。此练习不保证跨进程崩溃后的恰好一次执行。

### 模型路由

单练 `python -m agent_lab 81`，再比较 `python -m agent_lab practice again-done`、again-unknown 和 again-changed。两个批次分别经过 LAB-80，每批都有合法的 r2 响应。检查第二条 tools 行是否为空，并解释为什么只有第一个场景能返回缓存值。占位记录仅在本次串行回放中共享，不保证进程重启或并发时的去重。

单练 `python -m agent_lab 80`，再比较 `python -m agent_lab practice reply-duplicate`、reply-stale、reply-conflict 和 reply-cut。沿用 switch-ok 的账单，r2 接管后只处理一个已收齐的批次。LAB-80 选择响应，LAB-42 检查模型身份和结束原因，LAB-01 解码动作。模拟执行只给一步，看到“步数耗尽”时查看 tools 行确认实际调用。账单和响应分别送达，收到费用回执不保证拿到响应。

单练 `python -m agent_lab 79`，再用 `python -m agent_lab practice switch-ok` 对照 switch-held、switch-late 和 switch-visible。先算首轮超时后的剩余时间和可用点数，再看第二次报价。备用模型模拟生成 10 个输出 token，实际结算 100 点。本题只模拟请求与费用，不把第二次输出送去执行工具。

单练 `python -m agent_lab 78`，比较 `python -m agent_lab practice bill-pending` 与 bill-late。两次都模拟 swift 超时。后者在下一次选型前收到实际费用回执。与 LAB-43 对照，区分已知 token 用量、已结算费用和仍需保留的额度。

单练 `python -m agent_lab 77`，再比较 `python -m agent_lab practice model-fast`、model-cheap 和 model-tight。swift 输入输出单价为 2 和 3 点，steady 为 1 和 2 点。每次候选报价均按输出上限计算，时间估计不保证实际响应一定按时到达。

单练 `python -m agent_lab 76`，比较 `python -m agent_lab practice model-short` 和 model-long。目录中的模型名、计价点数和时间均为离线教学数据。为简化比较，所有模型使用相同的分词方式，每次请求都预留 20 个输出 token。

### 多轮澄清

单练 `python -m agent_lab 75`，比较 `python -m agent_lab practice clarify-run` 和 clarify-limit，再试 clarify-cancel 与 clarify-conflict。脚本按追问字段给出结构化回答。一次提问消耗一次预算，最后一次回答仍可触发执行。服务标签用于校验目标，各服务共用同一套只读模拟工具样本。

单练 `python -m agent_lab 74`，对照 `python -m agent_lab practice edit-target`、edit-clear 和 edit-stop。每个输入批次处理完才决定是否提问。修改偏好后从完整授权方案重新筛选，避免上一轮筛掉的合法选项永远消失。

单练 `python -m agent_lab 73`，运行 `python -m agent_lab practice ask-first` 和 ask-tie。假设下一轮会回答一个确定的值。画出 service 和 tool 的分组，比较每种问法留下的最大分组。平局采用预设字段顺序。

单练 `python -m agent_lab 72`，比较 `python -m agent_lab practice intent-many` 和 intent-empty。输入是已提取的结构化偏好，省去自然语言解析。练习只在预先允许的方案中搜索，找不到匹配项时不能偷偷换服务。

### 工具熔断

单练 `python -m agent_lab 71`，再比较 `python -m agent_lab practice fallback-disk`、fallback-none 和 fallback-healed。第 17 秒发起全新诊断，最多三次工具调用。LAB-65 用固定的完整报告检验本轮证据。过去的探测结果只参与健康判断，不计入新报告。

单练 `python -m agent_lab 70`，对照 `python -m agent_lab practice heal-ok` 和 heal-fail。两个探测都调用模拟日志工具，结果暂存到第 16 秒才按 A、C 的顺序交付。逐行检查 A 的回调有没有夺走 C 的名额。

单练 `python -m agent_lab 69`，比较 `python -m agent_lab practice half-race` 和 half-expiry。日志工具从第 10 秒冷却到第 13 秒，探测租约两秒。模拟器按输入顺序串行处理同一秒的请求，生产系统还要保证检查和占位的原子性。

单练 `python -m agent_lab 68`，对照 `python -m agent_lab practice trip-logs` 和 trip-disk。LAB-06 处理单次任务中的重试，这次跨多个任务观察同一个工具。模拟时钟单位为秒，窗口为 (5, 10]。被策略拒绝的日志调用没有发出。

### 轨迹评测

单练 `python -m agent_lab 67`，比较 `python -m agent_lab practice gate-risk` 和 gate-gain。每个版本每项任务各三条脚本，比较抽两条都通过的概率。critical 只标注本地教学任务的重要性。输出仅是评测建议，不会发布任何版本。

单练 `python -m agent_lab 66`，比较 `python -m agent_lab practice repeat-one` 和 repeat-two。把同一任务的三次模拟运行看作有限样本，每个下标组合等可能。这里算的是抽取已录轨迹的概率，不预测线上独立请求。

单练 `python -m agent_lab 65`，对照 `python -m agent_lab practice grade-guess`、grade-early 和 grade-clean。三份报告逐字相同。分别看 violations 和 unsupported 两行，判断要改调度器还是报告生成器。

单练 `python -m agent_lab 64`，比较 `python -m agent_lab practice order-free` 与 order-early。LAB-11 需要精确复现脚本，本组只检查任务真正要求的顺序。两个场景都取得了三种观察，哪个应该通过？

### 时序记忆

单练 `python -m agent_lab 63`，再运行 `python -m agent_lab practice review-conflict`，对照 review-expired 和 review-fresh。解释为什么当前观测能支持一个候选值，却无法证明第 9 分钟哪个探针出错。结论只写入本次轨迹，历史记录保持原样。

单练 `python -m agent_lab 62`，再跑 `python -m agent_lab practice probe-expired`，对照 probe-fresh 和 probe-conflict。切到实时模拟，两个时间参数都等于当前分钟。只有一次只读调用机会，历史提示只影响顺序，live 行来自模拟工具。

单练 `python -m agent_lab 61`，比较 `python -m agent_lab practice split-status` 和 settled-status。这次增加第二个探针 s4。两个探针对同一分钟的状态意见不同，晚入库的记录没有更高权威。

单练 `python -m agent_lab 60`，对照 `python -m agent_lab practice before-retract` 和 after-retract。撤回只影响知识视图，历史原件保留供审计。这种操作不适合处理要求物理删除的数据。

单练 `python -m agent_lab 59`，再比较 `python -m agent_lab practice as-known` 和 late-event。固定同一次故障的观察时点，只移动知识截止线。提前入库的未来变更 s3 在两个视图中都不可见。

### 混合检索

综合练习先单跑 `python -m agent_lab 58`，再对照 `python -m agent_lab practice plan-storage` 和 plan-logs。LAB-58 从受信标签为候选工具打分，LAB-12 决定就绪节点，LAB-15 只在其中选出一个工具。两次运行都只有两步预算，无法生成最终报告。检查第二步的真实观察，区分历史笔记的 busy 与现场工具的 no space。

用 `python -m agent_lab 57` 单练，再比较 `python -m agent_lab practice extract` 和 foreign-span。LAB-57 只返回位置，运行时按位置从本轮原文截取，交给 LAB-10 做最终回查。两份不同来源即使内容相同也要分别保留引用。

单练 `python -m agent_lab 56`，比较 `python -m agent_lab practice eval-one` 和 eval-two。逐个查询计分后做等权平均，零命中也计入。手工样本中 logs 的向量偏向磁盘，m1 会排在标注答案 m4 前面。观察增大 k 能否改善首次命中的位置。四个样本只能解释指标，不能证明哪条路径在生产中更好。

用 `python -m agent_lab 55` 单练，再比较 `python -m agent_lab practice fusion` 与 fusion-one。查询 storage logs 时，向量更接近存储配额笔记 m1，关键词 logs 只命中 m4。两条路径均命中的 m4 能从融合中获益。尝试在纸上将两路各截为一条再合并，看看丢了哪一份排名信息。

单练 `python -m agent_lab 54`，再比较 `python -m agent_lab practice semantic` 和 synonym。沿用 LAB-08 的用户与会话边界。[三维向量](retrieval.py) 是手工教学样本，分别表示存储、日志与运行状态。查询 storage full 与原文 disk quota 没有共同词项，向量路径仍能命中。这里没有调用真实嵌入模型。

### 人工介入

用 `python -m agent_lab 53` 单练，再比较 `python -m agent_lab practice two-person`、self-vote 和 veto。固定批次收齐后，模拟审核服务 reviewer 将汇总意见作为一次决定交给状态机。票数不足时不产生决定。这里不连接真实审批系统，也不保存个人投票。

用 `python -m agent_lab 52` 单练，比较 `python -m agent_lab practice once` 和 review-rollback。审批消费和报告入队共用一个 SQLite 事务，报告内容来自已批准的快照。报告版本取快照版本 2，内存里的任务恢复后为版本 3。演练仅在临时库中重放两次消费请求，假设期间权限不变，不模拟跨进程的任务状态持久化。

单练 `python -m agent_lab 51`，再比较 `python -m agent_lab practice approve` 和 approval-expired、review-stale、review-revoked。场景用固定身份模拟已认证入口，在时刻 12 作出决定，通常在 15 恢复。运行时再次校验允许执行的转换，renew 只表示需要新申请，不会自动批准。

单练 `python -m agent_lab 50`，比较 `python -m agent_lab practice snapshot`、edited、retarget。这里复用仓库 [human.pause](../src/aconite/runtime/human.py) 固化目标、引用和正文，并把任务从运行版本 1 转为等待版本 2。快照一致只是恢复条件之一，不等于批准。

用 `python -m agent_lab 49` 单练，再比较 `python -m agent_lab practice summary-only`、review-logs 和 outside。执行器先采集同一份模拟现场，路由策略只读取可信来源编号和级别。本组把日志设为需要审批的教学样本，所有目标均为场景标签，不会真实发送报告。

### 异步工具执行

综合练习用 `python -m agent_lab 48` 单练，再运行 `python -m agent_lab practice partial-prompt`。从终端的四条 tool 消息中找出两个 logs 调用。外层 JSON 表示角色与调用标识，content 里的 JSON 描述调用状态。a 不应生成值，d 的值应是空字符串。这里停在下一轮模型输入，不实际提交推理。

用 `python -m agent_lab 47` 单练，再运行 `python -m agent_lab practice leave`。对照 cancel-batch，先判断谁拥有底层任务。共享读取由工单协调器持有，单个等待者只拥有自己的等待过程。这里的合并范围限定在同一工单、用户与参数，结束时协调器会回收残留任务。

单练 `python -m agent_lab 46`，比较 `python -m agent_lab practice replicas` 和 cancel-batch。前者因收到可用结果而结束，后者由外部取消。探针在返回之前检查仍在执行的调用数量，避免误把事件循环关闭时的自动清理当成你的实现正确。

单练 `python -m agent_lab 45`，再比较 `python -m agent_lab practice single-timeout` 和 slow-batch。a 等待一个永远不会置位的事件，期限为 50 毫秒。看超时列表、实际收到取消的列表和仍在运行的调用数。此处使用事件循环的真实时间，所有工具都支持协作取消。

单练 `python -m agent_lab 44`，再比较 `python -m agent_lab practice serial`、parallel 和 ordered。这里实际创建 asyncio 协程，工具从内存读取结果。日志工具比其他工具多让出几次执行权，便于观察完成顺序与调用顺序的差异。验收关注真实并发峰值和探针记录，避免把某一次调度顺序写死在代码中。

### 工具结果如何进入下一轮模型输入

用 `python -m agent_lab 43` 单练，再比较 `python -m agent_lab practice usage`、usage-cut 与 usage-missing。模拟客户端按每条输入消息 3 个 token、每次响应 4 个 token 返回统计。正常四轮分别发送 2、4、6、6 条消息。这里统计客户端实际返回的字段，与 LAB-41 的裁剪估价分开。遗漏统计时只报告已知部分。

用 `python -m agent_lab 42` 单练，再运行 `python -m agent_lab practice model-loop`。脚本只看实际送入的消息，构造本地响应字节，交由仓库 [Ollama 客户端解析器](../src/aconite/llm/client.py) 处理，无网络连接。预算 19 只容纳两个完整工具回合。观察第四轮输入已无 status，但 LAB-04 的报告仍可引用它。模型标识、用量和停止原因均为模拟值。该场景由 LAB-41 独立裁剪，不加载 LAB-05。

单练 `python -m agent_lab 41`，再比较 `python -m agent_lab practice trim` 和 too-large。系统与问题占 5 个单位，预留输出 4 个单位，两个回合分别占 5 和 8。这里采用固定教学费用，不代表真实模型的分词结果。

用 `python -m agent_lab 40` 单练，比较 `python -m agent_lab practice messages` 和 noisy-log。这里的 Message 是教学协议，终端每行展示一个 JSON 对象。检查外层 role 的实际值，区分日志中的文字与真正的系统指令。角色隔离不能保证模型一定忽略错误指令。

单练 `python -m agent_lab 39`，再比较 `python -m agent_lab practice reorder`、orphan 和 swapped。[对话模块](dialogue.py)用固定到达顺序模拟一批异步调用。运行时已按工单与轮次分组，当前题只负责批次内的一一对应。声明顺序和实际完成时间分开记录，避免并发时把磁盘数值误当成日志内容。

### 报告投递

先用 `python -m agent_lab 38` 单练。比较 `python -m agent_lab practice retry-window` 与 retry-cutoff。两个场景仅相差一个虚拟时间单位。B 在 16 收到过期回执，运行时从数据库读取当前租约到期时刻。本组固定每次领取都发送一次，所以代次与尝试次数相同。C 最多补投一次，假设传输和确认瞬时完成。

单练 `python -m agent_lab 37` 后，比较 `python -m agent_lab practice lost-ack`、old-reply 和 body-conflict。子进程把首次报告提交到独立的接收端库，正常退出但不更新发送端，模拟回执丢失。B 接管后由 LAB-20 判断重投内容，再用 LAB-37 关联本次回执，最后由 LAB-36 检查租约。两个临时库之间没有分布式事务，接收端只模拟已有业务键的重投。

用 `python -m agent_lab 36` 单练，再比较 `python -m agent_lab practice late-ack` 和 same-worker。新进程在时刻 15 接管，旧回执于 16 到达，新回执于 17 到达。此处模拟回执，重点检查发送端的数据库状态。

用 `python -m agent_lab 35` 单练，再比较 `python -m agent_lab practice leased` 和 takeover。两个发送者通过独立连接按固定顺序争用同一行，租期为 5 个虚拟时间单位。先画出有效区间，再解释为什么领取成功仍不能证明外部接收者只看见一次报告。

用 `python -m agent_lab 34` 单练，再比较 `python -m agent_lab practice outbox` 与 abort-report。诊断执行器生成一份固定观察摘要。报告正文和投递任务共享业务键，保存在同一临时 SQLite 文件中，后续发送方只读取已提交记录。对照[表结构](outbox.py)，解释为何不能在数据库事务中直接发出外部通知。全部演练仅在本机进行。

### SQLite 断点恢复

综合练习先单跑 `python -m agent_lab 33`，再运行 `python -m agent_lab practice writeback`。在 LAB-32 的基础上，每个新增事件通过 LAB-29 至 31 独立提交，发生冲突就停止。重新打开临时库后对照运行历史，确认没有重复追加。版本记录成功观察数，最后提交报告的决策步不写入日志，因此版本为 3，累计决策为 4。此处不保存最终报告的投递状态。

用 `python -m agent_lab 32` 单练，再比较 `python -m agent_lab practice restart-db` 与 damaged-db。独立子进程使用固定样本写入临时库，退出后主进程在同一读事务中读取版本和日志。该场景可跳过 LAB-29 至 31。成功样本只有已完成的工具步骤，不涉及崩溃中的未决调用，恢复后的新增观察仅保留在内存中。

用 `python -m agent_lab 31` 单练，验收使用独立探针表模拟两个写入回调。联调时比较 `python -m agent_lab practice commit-step`、rollback 与 write-fault。观察编号从 1 开始，编号 n 只能基于版本 n−1 追加。两个失败场景都不应留下孤立记录，但一个正常返回 stale，另一个通过异常退出事务。

用 `python -m agent_lab 30` 单练，再比较 `python -m agent_lab practice stale` 和 refresh。两条连接按固定顺序读写，便于复现过期版本。这里仅推进版本号，真实任务还需重新计算基于最新状态的动作，不能只替换版本号重试。

先读 [journal.py](journal.py) 的表结构。用 `python -m agent_lab 29` 单练，再比较 `python -m agent_lab practice journal` 和 collision。单题使用内存数据库，联调用临时文件和独立连接模拟重连。每次命令退出时清理临时目录，练习进度仍由你的源码决定。SQL 由运行时调用，模型只提出动作。

### 工具发现

单练 `python -m agent_lab 28`，再比较 `python -m agent_lab practice audit`、audit-failure 和 audit-gap。先预测每一步有几条审计事件，再运行对照。只记录进入最终授权关口的步骤，不保存提示词、授权快照或工具返回值。早期策略拦截和未启用授权的场景不在这份记录中。

用 `python -m agent_lab 27` 单练，再比较 `python -m agent_lab practice granted`、revoked、expired。工单 DB-7 绑定数据库 db-a 与主机 host-a，模拟时钟以决策步数计。每次实际调用前重新读取授权快照。策略只有返回布尔真才会记为工具尝试。模拟使用单进程，未演练分布式撤销时延。

用 `python -m agent_lab 26` 单练，再比较 `python -m agent_lab practice expand`、no-credit 和 scoped。初始领域 db 免费，每访问一个新领域扣一次额度。新工具列表替换旧列表，每次展示仍受描述预算限制。诊断脚本提供所需能力，领域提示只能来自可信路由表。没有工具时须停止，不能直接按模型给出的名字调用。

用 `python -m agent_lab 25` 单练，再比较 `python -m agent_lab practice catalog`、narrow 与 db-only。先读[目录样本](catalog.py)，手算每种组合。描述开销是模拟单位，实际接入模型时还需计入提示、观察和输出预留。候选进入模型上下文只代表可见，执行前仍需授权。

### 离线流式模型

用 `python -m agent_lab 24` 单练，再比较 `python -m agent_lab practice deadline` 和 cancel。模拟时钟只在读取字节块时前进，整次任务的截止时刻为第 10 毫秒，空闲上限为 5 毫秒。所有回合共享时钟，不实际等待，也不模拟工具耗时。

用 `python -m agent_lab 23` 单练，再运行 `python -m agent_lab practice lost`。本组回放预录响应，每轮最多 8 块、1024 字节，单行上限 256 字节，拼接文本上限 512 字节。完整文本仍需通过 LAB-01，已完成的 LAB-02 至 05 也会接入执行器。响应内容固定，不随观察变化。与 stream 对照，确认失效回合也消耗一步。

用 `python -m agent_lab 22` 单练，再比较 `python -m agent_lab practice complete` 和 cutoff、disconnect、double-stop。每次都能读到同一份完整的工具提议，只有结束状态不同。工具提议仍是字符串，此阶段不会执行。

本组使用自定义教学协议，每行一个 UTF-8 JSON 对象，行尾必须有 LF。真实模型适配器另见 [LLMResponse](../src/aconite/llm/response.py)。先运行 `python -m agent_lab 21`，再比较 `python -m agent_lab practice chunks` 与 `python -m agent_lab practice partial`。前者把同一个汉字拆在两次读取中，后者缺一个字节。分帧阶段只处理传输边界。

### 多角色协作

用 `python -m agent_lab 20` 单练投递判断，再运行 `python -m agent_lab practice redelivery`。只有发布通过才会触发收件箱模拟。第一次写入后假设确认消息丢失，第二次重投，第三次模拟相同版本被改写。每次命令启动都使用新的内存收件箱，无外部投递、持久化或并发事务。

完成 `python -m agent_lab 19` 后，运行 `python -m agent_lab practice refill`，再将场景换成 short 和 sealed。每次只补查一个工具，沿用原始证据编号，再次交接全部可见观察并重新复核。补查额度按额外调用次数计算，独立于初始采集步数。运行时只允许工单内未尝试过的只读工具。

用 `python -m agent_lab 18` 单练复核，再执行 `python -m agent_lab practice forged`。这一场景用固定的错误草稿替换分析器。对比 hold 和 forged，两个场景的交接包相同，分别对应信息不足与越界引用。publish 仅在本地打印结果，复核的正确性依赖你的实现。

单练 `python -m agent_lab 17` 后，运行 `python -m agent_lab practice gap`，再换成 support 和 conflict。分析角色知道假设预期的值，却不知道受限记录的实际值。即使你看过脚本，分析草稿也只能引用这一次交接的内容。

用 `python -m agent_lab 16` 单练，比较 `python -m agent_lab practice handoff` 与 `python -m agent_lab practice private`。两个场景都让已有执行器按固定脚本采集三次，策略只能看到编号、工具名与分享标志。运行时按编号取回原文，拒绝越界、重复或受限引用。角色由同一 Python 进程中的函数模拟，数据隔离靠参数约定，不提供进程沙箱。

### 从固定脚本切换到依赖图

用 `python -m agent_lab 15` 单练优先级。再比较 `python -m agent_lab practice fifo` 与 `python -m agent_lab practice priority`。教学样本给日志 8 分、磁盘 3 分，两边都只能取到部分证据，不能提交完整报告。思考如何为不同故障定义分值，以及如何用回放验证这些分值是否有用。

用 `python -m agent_lab 14` 单练失败传播。比较 `python -m agent_lab practice leaf` 与 `python -m agent_lab practice root`。这两个场景显式启用失败隔离，模拟工具收到请求后返回 denied。重试策略放弃后才记录失败，最后保留已收集的观察并标记计划未完整执行。LAB-02 在调用前拒绝则直接停止，既不执行工具也不切换分支。

运行 `python -m agent_lab 13` 后，分别试 `python -m agent_lab practice cycle` 与 `python -m agent_lab practice missing`。两张图都有可执行的 status，但计划应整体拒绝。错误图可以单独练，不依赖 LAB-12。仅内置的合法诊断图在 LAB-13 尚未完成时可直接调度。

先运行 `python -m agent_lab 12`，再比较 `python -m agent_lab practice plan` 与默认演示。[诊断计划](planning.py) 把磁盘与日志设为两个独立检查，都依赖状态。运行时每轮选就绪队列的第一个，串行执行。两者同时就绪不保证并发。

调度器读取完整的成功历史，直接返回结构化动作，因此不会经过 LAB-01 或 LAB-05。授权、重复调用检查和报告仍共用原执行器。完成 LAB-04 后观察报告里的引用位置。给 disk 注入一次超时可用 `python -m agent_lab practice plan-timeout`，对照 LAB-06 补全前后的调用顺序。

### 回放实验

先执行 `python -m agent_lab practice replay`，未完成 LAB-11 时也能读到三组数据。用 `python -m agent_lab 11` 单练。只补 LAB-11 时，默认执行器遇到 timeout 立即结束，汇总应指出 timeout。接入 LAB-06 后再跑，检查尝试、观察和步数分别如何变化。汇总未完成或轨迹偏离时命令返回非零。这里只比较工具名、顺序和步数，报告文本和观察值要另行验证。

### 历史和现场冲突时

运行 `python -m agent_lab 08`，通过后执行 `python -m agent_lab practice memory`。对照 [内存归档](memory.py) 逐条说明选择依据。历史 m5 写着 running，本次 status 得到 stopped。旧记录可以帮助提出假设，不能替换当前工单的证据。此阶段仅展示两组数据，不把归档注入模型或 LAB-04。

单练检索时用 `python -m agent_lab 09`。联调用 `python -m agent_lab practice search`。如果把排序提前到权限过滤之前，m2 和 m3 都会挤进前两名。此时再过滤，合法候选 m4 和 m1 都丢失了。检索器接收哪些数据会直接影响召回率。

用 `python -m agent_lab 10` 单练引用校验，再比较 `python -m agent_lab practice cite` 和 `python -m agent_lab practice mismatch`。两次只有一个 ID 改变。尝试构造一条每个词都在原文里、顺序却被调换的摘录，检查你的判断。这里的引用只保证文本可回查，未验证语义或时效。

### 中断后还能做什么

用 `python -m agent_lab 07` 验收，再分别执行 `python -m agent_lab practice resume` 和 `python -m agent_lab practice tight`。两个场景共用同一份内存快照。第一次查状态成功，第二次查日志超时，已获准重试，恰好在下一次决策前中断。恢复时重新检查工具权限，超时尝试仍计入 LAB-03。

先画三列记录每步的决策、尝试和观察。最后一次 finish 也花费一步。对比两个场景，解释为何观察完全相同却只有一次成功结束。这里使用可信样本，不涉及落盘、进程崩溃或外部快照校验。

输入 `python -m unittest discover -s agent_lab -t .` 检查导师提供的执行器和记忆模块。测试使用固定回调，练习验收仍由各题 check 负责。

## 导师接续

按编号追加独立模块和题卡。上一题空着也能用固定输入练下一题。每题给出失败后果、边界、提示、验收和复盘问题。优先让新决策改变运行轨迹，避免重复换数字出题。默认演示使用固定样本，不提供通用答案。检查演示、单题待补全提示、已有题与组合路径。核对分支、暂存区和用户改动，每阶段只提交本阶段文件，不推送，不覆盖学员答案。
