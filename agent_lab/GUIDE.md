# Agent 补全练习导航

在仓库根目录运行命令。每道题都能单独做。文件开头写了输入约定、边界和复盘问题，`check()` 是公开验收。一次只改一处 `solve()`，先预测哪条断言能抓住你的错误，再运行对应题号。

## 今天从哪里开始

| 你想做什么 | 第一步 | 观察重点 |
| --- | --- | --- |
| 只有五分钟 | `python -m agent_lab practice ticket-demo` | 为什么两张报告相同，余额却差两点 |
| 看一次恢复后的完整问答 | `python -m agent_lab practice disk-agent-demo` | 对照 [第 200 题实验单](CAPSTONE.md)，看最后一次额度如何变成带来源的回答 |
| 第一次接触 Agent | `python -m agent_lab`，再读 [01](lab01_decode.py) | 从模型文本到工具调用隔了哪些判断 |
| 继续上次的练习 | `python -m agent_lab next` | 找到编号最小的未通过题 |
| 跳到综合工单 | `python -m agent_lab progress ticket-full` | 只检查 98、99、100，其他题可以先空着 |
| 理解策略差异 | `python -m agent_lab practice diagnosis-demo` | 相同预算下，先检查什么会改变结论 |

上表中的演示使用预录样本。工具来自内存，演示不计入完成进度。进度命令按当前代码重新验收，不依赖完成标记。

## 按后端经验选一条路径

| 主题 | 题号 | 可以带着的问题 |
| --- | --- | --- |
| 请求生命周期 | 01–07 | 解码、鉴权和重试分别由哪一层负责？ |
| 检索与推理 | 08–15 | 排名靠前的记忆是否有权让工具执行？ |
| 多角色协作 | 16–20 | 审核人如何独立复核报告？ |
| 流与工具目录 | 21–28 | 半条消息能否进入执行器？ |
| 事务与消息 | 29–38 | 数据写入成功但消息没发出时怎样恢复？ |
| 模型调用与并发 | 39–48 | 取消一个订阅者是否应取消共享请求？ |
| 审批和知识检索 | 49–58 | 审批过期或者引用错位时如何拦截？ |
| 时序记忆和评测 | 59–67 | 事后补录的数据能否参与当时的判断？ |
| 熔断和澄清 | 68–75 | 何时继续查，何时应该向用户追问？ |
| 模型切换和恢复 | 76–85 | 首次调用超时后，预算、迟到响应和工具执行权如何处理？ |
| 诊断与概率 | 86–97 | 多个原因都符合证据时，补查的代价值得吗？ |
| 完整工单 | 98–100 | 如何重算目标并生成有引用的有限结论？ |
| 日志查询 | 101–104 | 查不到错误时，如何区分空结果和证据不足？ |
| 共享读取 | 105–108 | 合并 SQL 后，如何证明每个请求的结果仍然一致？ |
| 日志隐私 | 109–112 | 跨片段输出会不会还原被隐藏的账号？ |
| 调用耗时 | 113–116 | 优化最慢的工具，一定能缩短报告耗时吗？ |
| 多工单调度 | 117–120 | 为什么没有任何调用的工单也有等待时间？ |
| 工单撤销 | 121–124 | 结果没有进入上下文，是否说明工具没有运行？ |
| 诊断一致性 | 125–128 | 主机重启前后的成功读数能否组合成一份报告？ |
| 报告改稿 | 129–132 | 引用行号都正确，为什么仍要退回草稿？ |
| 审核回归评测 | 133–136 | 正确率一样时，如何定位不同的漏检？ |
| 缩减与修复 | 137–140 | 单独运行就消失的错误，要保留哪些前置事件？ |
| 并发失效 | 141–144 | 如何找出旧审核结果覆盖新版的执行顺序？ |
| 多工具模型回合 | 145–148 | 两条调用的参数交错时，何时可以安全执行？ |
| 缺包恢复 | 149–155 | 如何在补包重试时避免重复计费，并保留原始证据来源？ |
| 引用与报告 | 156–158 | 数据恢复成功后，哪些结论可以写进报告？ |
| 证据更正 | 159–161 | 结论仍然成立时，是否需要更新报告引用？ |
| 更正后补查 | 162–164 | 工具只返回部分证据，如何选择下一步？ |
| 补查恢复 | 165–168 | 请求在途时中断，怎样避免重复调用或重复扣费？ |
| 工具目录预算 | 169–171 | 共享定义节省多少空间，工具失效时还能完成哪些目标？ |
| 工具目录变更 | 172–174 | 模型思考期间工具定义或授权变了，旧提案还有效吗？ |
| 读取与交付 | 175–177 | 快照内部一致，交付时还要重新核对哪些条件？ |
| 观测时效 | 178–180 | 工具回复来得最晚，读数就一定最新吗？ |
| 定时报告 | 181–183 | 为什么主动等待有时比立即补查更可靠？ |
| 共享故障 | 184–186 | 首选超时后，备用服务的历史成功率还能直接用吗？ |
| 不完整调用日志 | 187–189 | 首选成功后没有再调用备用，如何判断交换顺序是否省钱？ |
| 历史记录补查 | 190–192 | 哪些监测记录值得买，什么时候证据已经足够？ |
| 灰度试运行 | 193–195 | 如果新策略总成功率上升，每类工单的表现也都变好了吗？ |
| 会话与灰度回滚 | 196–198 | 离线会话错过回滚后，已经发出的工具调用如何继续？ |
| 综合磁盘问答 | 199–200 | 最后一次调用用完额度后，怎样核验回答并保留来源？ |
| 追问用量变化 | 201–203 | 扩容后占用率降低，实际使用的空间也减少了吗？ |
| 磁盘容量预测 | 204–206 | 连续显示相同比例，能否断言空间不会耗尽？ |
| 容量告警 | 207–209 | 什么时候该复评已有预测，什么时候必须重新采样？ |
| 定时巡检 | 210–212 | 收到重复回调或采集器故障时，怎样避免重复执行和误解除？ |
| 多卷巡检 | 213–215 | 怎样共享采集请求，又让不同租户和卷的失败彼此隔离？ |
| 巡检结果问答 | 216–218 | 少了一条采样，还能证明“至少一个”或“恰好一个”吗？ |
| 共享写入额度 | 219–221 | 多个卷一起写入时，哪些写满数量真正可达？ |
| 限额搜索 | 222–224 | 一次只能查两条，哪些结论可以立即发布？ |
| 搜索进度恢复 | 225–227 | 同一版本被两个执行器读到，回执丢失后该从哪里继续？ |
| 重启与预算 | 228–230 | 进度没有保存，已消耗的探测额度怎么办？ |
| 多轮诊断授权 | 231–233 | 用户重新允许查日志后，旧摘要是否还能放进回答？ |
| 在途工具请求 | 234–236 | 撤销发生在发出请求、接收片段或发布回答之间，结果有何不同？ |
| 模型事件流 | 237–239 | 两次调用交错生成，何时能开始执行第一项？ |
| 回执与模型引用 | 240–242 | 如果模型猜中了窗口外的原文，引用是否成立？ |
| 引用纠错 | 243–245 | 哪些错误可以本地修正，何时应停止请求模型？ |
| 纠错策略评测 | 246–248 | 多给一次修订机会，收益是否只来自同一张工单？ |
| 纠错额度与交付 | 249–250 | 已经纠错成功的回答，交付时为什么还可能不完整？ |
| 用户偏好与遗忘 | 251–253 | 用户要求忘掉偏好后，旧副本和混合摘要还能进入上下文吗？ |
| 异步记忆索引 | 254–256 | 旧清理任务和新摘要交错执行，如何避免误删和旧值复活？ |
| 记忆检索补查 | 257–260 | 旧摘要失效，重新检索的剩余页数够不够找到有效偏好？ |
| 回答格式偏好 | 261–269 | 怎样保护后续修改？响应丢失时凭什么确认撤销成功？ |
| 诊断报告本地化 | 270–282 | 遇到译文缺失或消息长度限制时，怎样保留结论边界和引用？ |
| 分页收件箱 | 283–293 | 并发补发时怎样避免覆盖，跨轮阅读与重启后怎样保持状态一致？ |
| 续读发件箱与接收端 | 294–298 | 重启后怎样补发，发送、收录和打开时分别怎样检查授权？ |
| 回答前核验引用和归因 | 299–300 | 原文是否准确，证据能否支持故障归因？ |
| 补查证据 | 301–306 | 如何选取只读检查，回执迟到时怎样决定重试、换工具或停止？ |
| 补查恢复 | 307–330 | 怎样重建回执、应用裁决，并在发布和读取时核对诊断依据？ |
| 回答访问控制 | 331–340 | 如何隔离缓存、合并请求并轮流检查不同窗口的通知和授权？ |
| 订阅调度 | 341–350 | 队列重排、查询超时或多调度器并发时，如何保存进度并安排重试？ |
| 模型输入缓存与流式生成 | 351–360 | 缓存命中如何影响预算？流中断后怎样核对用量并按权限共享摘要？ |
| 共享报告投递 | 361–370 | 发送超时后，如何处理迟到响应、按预算补齐回执并决定是否允许重新生成？ |
| 数据库查询延迟 | 371–380 | 怎样汇总分片、按预算补查 P95，并审查和修订模型的诊断报告？ |
| 连接池诊断 | 381–390 | 怎样定位连接持有者、核对同步等待，并在引用权限改变后重新核验报告？ |
| 联合诊断 | 391–404 | 时钟偏移和查询重试怎样影响跨工具记录的关联？ |
| 轨迹采样 | 405–420 | 如何从采样估计走到可核验、可授权展示的修复报告？ |
| 上下文恢复 | 421–626 | 多条日志落盘进度不同，重启时怎样保留完整依赖？ |

## 从一次查询到多工单运行

每行是一组独立练习。先运行 `python -m agent_lab progress 场景名` 查看需要补的题，再用 `python -m agent_lab practice 场景名` 对照预测。把命令中的场景名换成表格里的英文名。

| 从哪题开始 | 对照场景 | 复盘时留下什么 |
| --- | --- | --- |
| [101](lab101_arguments.py) | find-absent | 标出查询区间、已读范围和最后一页，解释缺哪一项就不能下结论 |
| [105](lab105_coalesce.py) | compare-equal、compare-order | 对照逐单读取结果，圈出第一处顺序差异 |
| [109](lab109_expose.py) | output-clean、output-split | 画出分片边界，说明在哪一步检查才能发现泄漏 |
| [113](lab113_exclusive.py) | load-tools、tune-four | 分开记录线程工作量和用户等待时间，说明哪个指标能相加 |
| [117](lab117_heads.py) | worker-even、worker-report | 给每个作业标出到达、开始或过期时刻，单独核算 B 的等待 |
| [121](lab121_prune_queue.py) | write-open、cost-withdrawn | 用作业编号连接排期、调用记录和可见结果，核算每毫秒去了哪里 |
| [125](lab125_batch_state.py) | read-demo、read-tight、fill-tight、fill-moved | 先看免补题演示，再对比整批重读与只补缺项的调用次数、余额和版本 |
| [129](lab129_disk_pair.py) | pair-demo、rewrite-fixed、rewrite-cycle | 比较两份草稿的单位，记录每次退回的理由与停止条件 |
| [133](lab133_remap_refs.py) | trial-trade、probe-live、probe-fault | 先看预录结果，再对自己的审核器测试两种排列，区分稳定性与正确性 |
| [137](lab137_fingerprint.py) | trace-demo、shortest-compare、cache-verify | 先看缓存故障，再对照两种缩减方法，最后验证修复 |
| [141](lab141_interleave.py) | weave-demo、stale-scan、race-block、race-two | 画出误读顺序，再检查正常缓存命中是否也得到保留 |
| [145](lab145_collect_slots.py) | slots-demo、multi-partial、multi-gap | 手工拼接调用，再对照超时和缺包时能否继续请求模型 |
| [149](lab149_packet_gaps.py) | gaps-one、repair-both、repair-foreign、repair-over、repair-late、settle-overlap、retry-tail、origin-replay | 标出缺包区间，核对档案读取次数、费用与交付来源 |
| [156](lab156_locate_quote.py) | excerpt-demo、source-mixed、report-restored、report-private | 核对字节位置、获准来源与报告条目，综合演练还需 153–155 |
| [159](lab159_derive_claims.py) | derive-demo、proof-suspect、follow-recite、follow-withdraw | 标记每项判断依赖的证据，比较更新引用和撤回结论 |
| [162](lab162_residual_needs.py) | needs-demo、cover-snapshot、recheck-switch、recheck-partial | 列出剩余路径，比较联合报价，按实际取得的证据重算计划 |
| [165](lab165_replay_probes.py) | cursor-demo、mail-bound、catalog-price、resume-snapshot | 先核对回执，再刷新报价和权限，综合演练还需 162–164 |
| [169](lab169_schema_refs.py) | schema-demo、loss-pair、menu-compact、menu-steady | 先画参数依赖图，再用相同的字节预算比较两种故障保障要求 |
| [172](lab172_schema_drift.py) | drift-demo、screen-revoked、refresh-ok、refresh-busy | 沿定义追踪受影响的工具，再比较撤权与连续变更时的停止条件 |
| [175](lab175_guarded_read.py) | gate-demo、pair-restore、inbox-restore、inbox-repair | 画出两个连接的事务时间线，标出模型真正收到数据的时刻 |
| [178](lab178_sample_window.py) | clock-demo、newest-tie、age-ok、age-border | 将远端采样换算成本地时间，再判断是否有足够新的证据回答用户 |
| [181](lab181_launch_window.py) | launch-demo、fallback-save、timed-last、timed-miss | 按报告时间倒推启动窗口，对比备用调用的预计费用与实际扣费 |
| [184](lab184_after_timeout.py) | outage-demo、chain-shared、robust-split、robust-both | 按请求统计联合故障，再比较同一预算下的备用计划 |
| [187](lab187_compatible_states.py) | partial-demo、gain-hit、gain-swap、gain-add | 从实际执行的前缀找出未知状态，再判断历史数据能否支持更换计划 |
| [190](lab190_narrow_states.py) | archive-demo、pages-complete、inspect-early、inspect-short | 先用请求编号关联旁路记录，再比较提前停止与预算耗尽的结果 |
| [193](lab193_trial_counts.py) | trial-demo、mix-demo、mix-even、rollout-harm | 追踪回退归属，按同一流量构成比较成功率，再判断是否继续试运行 |
| [196](lab196_apply_advice.py) | release-demo、pin-missed、handover-wait、handover-retry | 分别追踪控制器版本、会话绑定版本和已发工具状态 |
| [199](lab199_verify_disk.py) | disk-draft-demo、disk-agent-demo、disk-resume、disk-rollback | 从草稿核验练到八题联调，逐步检查决策与工具记录 |
| [201](lab201_prior_disk.py) | prior-demo、meter-current、usage-demo、usage-grow | 核对上次读数的卷标识，用取整范围比较两轮实际用量 |
| [204](lab204_stable_tail.py) | tail-demo、rate-steady、full-demo、full-level | 复用 202 的取整范围，找出相容的增长速度，再判断能否给出最晚时间 |
| [207](lab207_disk_risk.py) | risk-demo、alarm-repeat、wake-crossing、wake-watch | 区分采样与评估时间，观察风险升级和恢复确认 |
| [210](lab210_due_timers.py) | timer-demo、miss-third、patrol-demo、patrol-recover | 按代次去重，画出采样失败后恢复确认的时间线 |
| [213](lab213_collector_batches.py) | fleet-demo、fleet-split、sample-clash、fleet-timeout | 对比批次顺序和任务顺序，追踪超时后每个卷的下一次采样 |
| [216](lab216_risk_inventory.py) | inventory-demo、count-one、proof-demo、proof-extra | 从授权清单确定分母，再逐项隐藏引用检查结论 |
| [219](lab219_reserve_write.py) | quota-demo、quota-copy、reach-gap、sparse-one、sparse-any | 推演整批复制，重放路径解释结论 |
| [222](lab222_plan_at.py) | rank-demo、batch-resume、scan-pause、scan-split | 比较断点续查与正反例齐全时提前停止 |
| [225](lab225_restore_scan.py) | scan-store-demo、cursor-drift、save-race、restart-further | 比较计划身份与版本，再核对共同范围内的证据 |
| [228](lab228_debit_scan.py) | debit-demo、attempt-probe、ledger-demo、budget-pause、budget-finish | 把尝试次数和持久化的搜索位置分开记录 |
| [231](lab231_grant_epochs.py) | grant-demo、lineage-back、reply-recollect、reply-restricted | 独立小组，追踪授权变化对原始观察、摘要和补查的影响 |
| [234](lab234_flight_actions.py) | flight-demo、flight-back、parts-gap、publish-back、publish-retry | 联调先补 231，按请求编号追踪取消、解码与发布 |
| [237](lab237_event_blocks.py) | block-demo、calls-demo、calls-interleave、proposals-ok、proposals-denied | 独立练习，从字节边界追踪到整批提案审核 |
| [240](lab240_settle_receipts.py) | receipt-demo、window-demo、digest-demo、digest-small、digest-guess | 前三个演示无需补题，最后两个串联 237–242 |
| [243](lab243_citation_issues.py) | critique-demo、cite-overwrite、revise-demo、revise-twice、revise-stuck | 联调从 242 开始，记录每次修订前后的问题编号 |
| [246](lab246_pair_trials.py) | trials-demo、effect-regress、sensitivity-thin、sensitivity-loop | 先用静态记录计算工单等权收益，再用 242–248 回放纠错循环 |
| [250](lab250_delivery_plan.py) | allowance-demo、answer-demo、answer-complete、answer-revoke、answer-local | 按[综合实验单](CAPSTONE.md#第-250-题)分别检查引用和保底路径 |
| [251](lab251_memory_heads.py) | forget-demo、recall-forgotten、attach-demo、attach-again、attach-exhaust | 独立练习，区分偏好版本、摘要来源和用户快照号 |
| [254](lab254_advance_index.py) | index-demo、prune-forget、install-demo、install-replay | 单独练习 SQLite 写事务，逐次记录 heads、docs 和 refs 的变化 |
| [257](lab257_load_hits.py) | lookup-demo、refill-late、lookup-wal-demo、lookup-retry、lookup-tight | 联调复用 251–252，对比页数预算、读快照和用户改口的影响 |
| [261](lab261_resolve_preferences.py) | pref-demo、pref-reset、pref-inherit、pref-impact-later、pref-impact-origin | 对比同一轮编辑前后的值和来源，再预测下一轮 |
| [264](lab264_preference_undo.py) | pref-undo-demo、pref-undo-clean、pref-undo-conflict、pref-undo-repeat | 找出冲突字段，判断整批操作能否撤销 |
| [265](lab265_preference_versions.py) | pref-version-demo、pref-version-base、pref-version-aba、pref-version-delete | 比较同值不同版本的字段，追踪删除时刻 |
| [266](lab266_stale_undo_slots.py) | pref-guard-demo、pref-guard-clean、pref-guard-aba、pref-guard-restored、pref-guard-conflict | 区分值冲突与版本冲突，解释为何已恢复字段可以跳过 |
| [267](lab267_commit_undo.py) | pref-commit-demo、pref-commit-clean、pref-commit-race、pref-commit-aba、pref-commit-retry | 观察第二次条件更新失败时第一行能否回滚 |
| [268](lab268_undo_outcome.py) | pref-receipt-demo、pref-receipt-other、pref-receipt-stale、pref-receipt-late | 从尝试回执判断原请求是否曾经成功 |
| [269](lab269_record_undo.py) | pref-savepoint-demo、pref-savepoint-race、pref-savepoint-lost、pref-savepoint-stale | 比较部分回滚与外层事务整体回滚 |
| [270](lab270_localize_report.py) | local-demo、local-list、local-short、local-fallback、local-next | 将已确认的偏好用于报告，检查缩写前后的证据 |
| [271](lab271_fit_report.py) | local-fit-demo、local-fit-exact、local-fit-table、local-fit-cover、local-fit-en | 比较格式开销，核对可选项新增的证据编号 |
| [272](lab272_paginate_report.py) | local-pages-demo、local-pages-two、local-pages-three、local-pages-stop、local-pages-table | 手算分页边界，检查单独阅读每一页时是否仍有必要说明 |
| [273](lab273_plan_delivery.py) | local-route-demo、local-route-pages、local-route-summary、local-route-ask | 先预测要试算哪些方案，再对比用户授权变化后的回答 |
| [274](lab274_resume_delivery.py) | local-reply-demo、local-reply-full、local-reply-summary、local-reply-changed | 检查回复关联的问题与版本，区分两种临时授权 |
| [275](lab275_reconcile_replies.py) | local-batch-demo、local-batch-gap、local-batch-change、local-batch-stop | 按提交顺序复盘改口和取消，区分缺号与重复投递 |
| [276](lab276_reply_gaps.py) | local-seal-demo、local-seal-open、local-seal-empty、local-seal-sparse、local-seal-review | 区分未知总数、空批和缺号，判断何时可以核对内容 |
| [277](lab277_plan_refill.py) | local-refill-demo、local-refill-cost、local-refill-stop、local-refill-review | 比较调用次数与重读成本，确认补取后未遗漏取消 |
| [278](lab278_inspect_refill.py) | local-check-demo、local-check-hole、local-check-drift、local-check-review | 分开核验回包覆盖范围与缓存内容一致性 |
| [279](lab279_collect_refills.py) | local-collect-demo、local-collect-early、local-collect-late、local-collect-review | 跟踪读取和核验顺序，检查异常后是否交付了半批回复 |
| [280](lab280_deliver_pages.py) | local-send-demo、local-send-lost、local-send-flow、local-send-race | 从回复补取追踪到分页发送，区分未发送与结果未知 |
| [281](lab281_locate_page.py) | local-locate-demo、local-locate-missing、local-locate-unsent、local-locate-flow | 核对原交付编号，比较查询无记录与确定未发送 |
| [282](lab282_resume_pages.py) | local-resume-demo、local-resume-found、local-resume-unsent、local-resume-race | 对照原始页码与局部页码，检查累计确认数 |
| [283](lab283_receive_page.py) | inbox-demo、inbox-race、inbox-conflict、inbox-gap、inbox-repeat | 比较同页重放与内容冲突，观察事务提交后的连续页码 |
| [284](lab284_publish_report.py) | inbox-publish-demo、inbox-publish-hole、inbox-publish-old、inbox-publish-flow | 分开观察已入库页面和整份可见报告 |
| [285](lab285_read_report.py) | inbox-read-demo、inbox-read-next、inbox-read-restart、inbox-read-expired、inbox-read-flow | 比较继续与重新阅读，追踪书签指定的版本 |
| [286](lab286_choose_bookmark.py) | inbox-focus-demo、inbox-focus-named、inbox-focus-break、inbox-focus-done、inbox-focus-flow | 区分点名、紧接上轮和需要澄清的续读请求 |
| [287](lab287_menu_fields.py) | inbox-menu-demo、inbox-menu-same、inbox-menu-grid、inbox-menu-expired、inbox-menu-flow | 排除失效书签，比较同名选项的展示成本 |
| [288](lab288_resolve_menu_pick.py) | inbox-pick-demo、inbox-pick-reorder、inbox-pick-revoked、inbox-pick-flow | 从已展示的序号还原书签，再核对当前可读清单 |
| [289](lab289_parse_menu_reply.py) | inbox-text-demo、inbox-text-negate、inbox-text-range、inbox-text-flow | 判断回复是否明确，再核对菜单编号和对应书签 |
| [290](lab290_advance_menu.py) | inbox-chat-demo、inbox-chat-repeat、inbox-chat-limit、inbox-chat-flow | 对照消息编号与作答次数，验证菜单关闭后不会重复读页 |
| [291](lab291_restore_menu.py) | inbox-restore-demo、inbox-restore-done、inbox-restore-rollback、inbox-restore-flow | 按提交记录恢复预算，确认历史回复不会重新解析 |
| [292](lab292_append_menu.py) | inbox-append-demo、inbox-append-repeat、inbox-append-race、inbox-append-flow | 分辨旧版本和消息重放，核对重启后只有一个终态 |
| [293](lab293_retry_menu.py) | inbox-retry-demo、inbox-retry-limit、inbox-retry-cancel、inbox-retry-flow | 区分作答机会和重试额度，跟踪哪次提议可以执行 |
| [294](lab294_enqueue_read.py) | outbox-demo、outbox-abort、outbox-restart、outbox-replay | 画出事务边界，对比待办写入失败和提交后重启 |
| [295](lab295_deliver_read.py) | outbox-send-demo、outbox-send-lost、outbox-send-conflict、outbox-send-flow | 记录两端各自的状态，判断什么时候可以删除待办 |
| [296](lab296_guard_read.py) | outbox-guard-demo、outbox-guard-owner、outbox-guard-renew、outbox-guard-regrant | 对比连续续期和撤销后再授权，判断原正文能否发出 |
| [297](lab297_accept_read.py) | receive-demo、receive-repeat、receive-race、receive-flow | 在接收事务中先复核授权，再判断重复和冲突 |
| [298](lab298_open_read.py) | receive-open-demo、receive-open-owner、receive-open-snapshot、receive-open-flow | 观察撤销前后的两份快照，区分已收录和当前可读 |
| [299](lab299_verify_lines.py) | receive-quote-demo、receive-quote-negation、receive-quote-revoke、receive-quote-flow | 对比子串与完整行，跟踪别名、真实页和查询次数 |
| [300](lab300_weigh_reports.py) | trace-proof-demo、trace-proof-copy、trace-proof-flow、trace-proof-conflict、trace-proof-revoked | 综合练习，比较同源副本、独立观测、反证和权限失效 |
| [301](lab301_plan_evidence.py) | trace-plan-demo、trace-plan-pair、trace-plan-tight、trace-plan-flow | 比较检查组合的成本，用真实回执修正原结论 |
| [302](lab302_run_evidence.py) | trace-run-demo、trace-run-timeout、trace-run-fallback、trace-run-pass | 跟踪每次实际开销，区分执行超时和故障证据 |
| [303](lab303_reconcile_evidence.py) | trace-reply-demo、trace-reply-conflict、trace-reply-flow、trace-reply-stop | 区分接收顺序与修订顺序，观察更正如何影响重规划 |
| [304](lab304_retry_evidence.py) | trace-retry-demo、trace-retry-recover、trace-retry-withdraw、trace-retry-deadline | 按调用身份匹配回执，跟踪退避、余额和停止原因 |
| [305](lab305_reserve_evidence.py) | trace-reserve-demo、trace-reserve-time、trace-reserve-retry、trace-reserve-flow | 分清预留与消费，结算首项后重新规划 |
| [306](lab306_schedule_evidence.py) | trace-schedule-demo、trace-schedule-short、trace-schedule-switch、trace-schedule-flow | 用真实结算推进循环，核对目录缩小和停止原因 |
| [307](lab307_replay_evidence.py) | trace-resume-demo、trace-resume-rollback、trace-resume-gap、trace-resume-flow | 区分工具结算与内部尝试，恢复后只调度剩余工具 |
| [308](lab308_claim_evidence.py) | trace-claim-demo、trace-claim-repeat、trace-claim-race、trace-claim-flow | 比较同号重投与并发竞争，核对预留金额和已结算余额 |
| [309](lab309_settle_evidence.py) | trace-settle-demo、trace-settle-race、trace-settle-fault、trace-settle-flow | 比较两位恢复者的结果，验证登记与结算一起提交或回滚 |
| [310](lab310_poll_evidence.py) | trace-poll-demo、trace-poll-peer、trace-poll-race、trace-poll-limit | 对照竞争时序，记录查询次数和最早续查时刻 |
| [311](lab311_defer_evidence.py) | trace-wake-demo、trace-wake-restart、trace-wake-race、trace-wake-flow | 观察乱序写入、到期边界与结算时的原子清理 |
| [312](lab312_lease_wakeup.py) | trace-lease-demo、trace-lease-race、trace-lease-next、trace-lease-flow | 比较续查时间与租约到期时间，验证领取顺序和接管代次 |
| [313](lab313_fence_wakeup.py) | trace-fence-demo、trace-fence-generation、trace-fence-delay、trace-fence-flow | 在结算事务内复核当前租约，阻止同名旧执行者提交 |
| [314](lab314_renew_wakeup.py) | trace-renew-demo、trace-renew-cap、trace-renew-takeover、trace-renew-flow | 处理续租上限与到期竞争，用新快照完成结算 |
| [315](lab315_watch_wakeup.py) | trace-watch-demo、trace-watch-flow、trace-watch-long、trace-watch-expired、trace-watch-lost | 安排等待窗口，判断回执、心跳和到期的优先级 |
| [316](lab316_scope_query.py) | trace-scope-demo、trace-scope-queued、trace-scope-running、trace-scope-expired、trace-scope-error、trace-scope-flow | 用 Future 观察取消竞争，保证等待结束后释放订阅 |
| [317](lab317_admit_query.py) | trace-admit-demo、trace-admit-race、trace-admit-queued、trace-admit-running | 区分订阅和后台查询的生命周期，控制实际并发量 |
| [318](lab318_dispatch_queries.py) | trace-dispatch-demo、trace-dispatch-budget、trace-dispatch-resume、trace-dispatch-expire | 保留受阻队首，恢复时检查过期快照和每轮预算 |
| [319](lab319_collect_queries.py) | trace-collect-demo、trace-collect-stale、trace-collect-budget、trace-collect-flow | 消费完成通知，识别已替换的句柄与重复事件 |
| [320](lab320_finish_queries.py) | trace-finish-demo、trace-finish-mixed、trace-finish-flow、trace-finish-rollback | 区分查询异常与事务异常，保留可重试的队首 |
| [321](lab321_reconcile_commit.py) | trace-ack-demo、trace-ack-legacy、trace-ack-lost、trace-ack-retry | 根据只读快照判断确认、重试或人工复核 |
| [322](lab322_recover_reply.py) | trace-restart-demo、trace-restart-missing、trace-restart-staged、trace-restart-saved | 对比两个提交点，在丢失内存状态后重建回执 |
| [323](lab323_promote_staged.py) | trace-promote-demo、trace-promote-changed、trace-promote-rollback、trace-promote-race | 写入前重查暂存，处理并发恢复与清理失败 |
| [324](lab324_stage_reply.py) | trace-stage-demo、trace-stage-repeat、trace-stage-conflict、trace-stage-flow | 暂存首份回执，区分重复投递与结果冲突 |
| [325](lab325_record_ruling.py) | trace-ruling-demo、trace-ruling-stale、trace-ruling-race、trace-ruling-flow | 将审核决定绑定到证据快照，防止重试或并发提交覆盖决定 |
| [326](lab326_apply_ruling.py) | trace-verdict-demo、trace-verdict-stale、trace-verdict-rollback、trace-verdict-flow | 用保存点隔离裁决变更，保护外层事务 |
| [327](lab327_project_ruling.py) | trace-project-demo、trace-project-pending、trace-project-drift、trace-project-pass、trace-project-drop | 只交付已结算观察，对比不同裁决下的诊断与引用 |
| [328](lab328_remap_verdict.py) | trace-remap-demo、trace-remap-gaps、trace-remap-invalid、trace-remap-flow、trace-remap-conflict | 将归因器引用的位置转换为工单编号，拒绝非法引用 |
| [329](lab329_refresh_answer.py) | trace-refresh-demo、trace-refresh-revoke、trace-refresh-churn、trace-refresh-flow | 证据变化时重新生成结论与引用，限制重试轮数 |
| [330](lab330_display_answer.py) | trace-display-demo、trace-display-revoke、trace-display-invalid、trace-display-drift、trace-display-flow | 打开历史工单时复核版本、可见性与诊断结论 |
| [331](lab331_audience_answer.py) | trace-audience-demo、trace-audience-split、trace-audience-regrant、trace-audience-flow | 在打开缓存前核对身份范围、授权代次和证据版本 |
| [332](lab332_fill_answer.py) | trace-fill-demo、trace-fill-regrant、trace-fill-race、trace-fill-rollback、trace-fill-flow | 写入时复核授权，处理竞争、幂等与回滚 |
| [333](lab333_claim_generation.py) | trace-leader-demo、trace-leader-race、trace-leader-split、trace-leader-expiry、trace-leader-flow | 按读者和版本领取生成权，比较并发竞争及到期接管 |
| [334](lab334_seal_generation.py) | trace-seal-demo、trace-seal-stale、trace-seal-replay、trace-seal-race、trace-seal-rollback | 写入前复核读者授权和生成租约，防止迟到草稿覆盖结果 |
| [335](lab335_serve_answer.py) | trace-serve-demo、trace-serve-wait、trace-serve-conflict、trace-serve-revoke、trace-serve-flow | 串联一次请求，比较首次生成、缓存命中和展示前撤权 |
| [336](lab336_await_answer.py) | trace-notify-demo、trace-notify-gap、trace-notify-noise、trace-notify-revoke、trace-notify-flow | 处理提前到达的通知、等待预算和唤醒后的权限复核 |
| [337](lab337_durable_wait.py) | trace-signal-demo、trace-signal-rollback、trace-signal-other、trace-signal-revoke、trace-signal-flow | 用持久序号发现进程退出前已提交的变化 |
| [338](lab338_poll_subscriptions.py) | trace-fanout-demo、trace-fanout-tabs、trace-fanout-regrant、trace-fanout-reset、trace-fanout-flow | 用一次查询区分各个订阅的变化、失效和进度重置 |
| [339](lab339_rotate_subscriptions.py) | trace-rotate-demo、trace-rotate-wrap、trace-rotate-fair、trace-rotate-flow | 限制查询次数，让队尾窗口也能被检查 |
| [340](lab340_rebase_cursor.py) | trace-rebase-demo、trace-rebase-reorder、trace-rebase-reopen、trace-rebase-flow | 窗口增删或重新授权后，在新队列找回轮转位置 |
| [341](lab341_plan_sweep.py) | trace-sweep-demo、trace-sweep-fair、trace-sweep-churn、trace-sweep-flow | 固定本轮待查顺序，防止持续重排导致饥饿 |
| [342](lab342_sweep_step.py) | trace-step-demo、trace-step-timeout、trace-step-quiet、trace-step-flow | 区分查询超时与无变化，重试时按新快照检查原名单 |
| [343](lab343_deliver_notices.py) | trace-redeliver-demo、trace-redeliver-partial、trace-redeliver-reopen、trace-redeliver-flow | 逐条确认通知，重试前核对窗口身份 |
| [344](lab344_accept_notice.py) | trace-receipt-demo、trace-receipt-before、trace-receipt-after、trace-receipt-flow | 用 SQLite 收件箱识别重投和同键冲突，验证提交前后退出 |
| [345](lab345_execute_notice.py) | trace-effect-demo、trace-effect-crash、trace-effect-race、trace-effect-flow | 下游按原键去重，本地在成功后有条件地确认完成 |
| [346](lab346_tick_notices.py) | trace-backoff-demo、trace-backoff-fair、trace-backoff-park、trace-backoff-flow | 按到期时间安排退避，隔离连续失败的通知 |
| [347](lab347_restore_notices.py) | trace-restore-demo、trace-restore-order、trace-restore-corrupt、trace-restore-flow | 合并旧调度记录与收件箱，恢复到期顺序和隔离名单 |
| [348](lab348_save_notices.py) | trace-save-demo、trace-save-merge、trace-save-rollback、trace-save-flow | 合并新旧隔离名单，在同一事务中替换调度快照 |
| [349](lab349_publish_schedule.py) | trace-cas-demo、trace-cas-stale、trace-cas-rollback、trace-cas-flow | 用乐观锁拒绝过期计划，确保版本和快照一起提交 |
| [350](lab350_schedule_cycle.py) | trace-cycle-demo、trace-cycle-refresh、trace-cycle-busy、trace-cycle-flow | 综合联练，版本冲突后重新加载并限制发布尝试次数 |
| [351](lab351_select_prefix.py) | trace-prefix-demo、trace-prefix-edit、trace-prefix-scope、trace-prefix-expiry | 检查授权范围与有效期，按完整块选择可复用的输入前缀 |
| [352](lab352_budget_prefill.py) | trace-prefill-demo、trace-prefill-window、trace-prefill-points、trace-prefill-flow | 同时检查完整输入占用和点数，决定可预留的输出长度 |
| [353](lab353_launch_prefill.py) | trace-pin-demo、trace-pin-evict、trace-pin-revoke、trace-pin-error、trace-pin-flow | 生成前锁定实际可用的前缀，按最新命中量核算并释放资源 |
| [354](lab354_drain_tokens.py) | trace-drain-demo、trace-drain-stop、trace-drain-limit、trace-drain-error、trace-drain-flow | 按需消费模型流，区分取消、输出上限和自然结束 |
| [355](lab355_meter_stream.py) | trace-meter-demo、trace-meter-cancel、trace-meter-late、trace-meter-flow | 区分生成、拉取和确认数量，按最终回执核对预留点数 |
| [356](lab356_reconcile_usage.py) | trace-ledger-delta-demo、trace-ledger-delta-replay、trace-ledger-delta-conflict、trace-ledger-delta-flow | 从累计用量计算增量，处理乱序、重复和冲突回执 |
| [357](lab357_post_usage.py) | trace-post-demo、trace-post-replay、trace-post-rollback、trace-post-flow | 在同一事务中更新账户和请求用量，验证隔离与回滚 |
| [358](lab358_audit_usage.py) | trace-balance-demo、trace-balance-offset、trace-balance-orphan、trace-balance-flow | 只读核对账户差额、孤立请求与终态冻结额 |
| [359](lab359_disclose_usage.py) | trace-disclose-demo、trace-disclose-group、trace-disclose-hidden、trace-disclose-flow | 按全体读者的共同权限筛选异常、隐藏金额并决定分页提示 |
| [360](lab360_deliver_report.py) | trace-share-check-demo、trace-share-check-join、trace-share-check-revoke、trace-share-check-busy、trace-share-check-flow | 按生成时的版本交付，读者变化后重新筛选并生成 |
| [361](lab361_resolve_delivery.py) | trace-ackcheck-demo、trace-ackcheck-gap、trace-ackcheck-conflict、trace-ackcheck-flow | 合并乱序回执，区分送达、拒绝、未知与冲突 |
| [362](lab362_assemble_receipts.py) | trace-ackpage-demo、trace-ackpage-gap、trace-ackpage-overlap、trace-ackpage-flow | 按位置核对重叠页，集齐同一快照后再裁决 |
| [363](lab363_plan_receipt_gaps.py) | trace-ackgap-demo、trace-ackgap-budget、trace-ackgap-expire、trace-ackgap-flow | 合并已收页和在途范围，按查询预算补查缺口 |
| [364](lab364_accept_receipt_page.py) | trace-acklease-demo、trace-acklease-late、trace-acklease-conflict、trace-acklease-flow | 核对迟到页，按请求编号结束租约并保留接手者 |
| [365](lab365_schedule_receipt_scan.py) | trace-acktimer-demo、trace-acktimer-overlap、trace-acktimer-flow | 跳过无效唤醒，响应到达后重新安排补查 |
| [366](lab366_reserve_receipt_batch.py) | trace-ackcap-demo、trace-ackcap-empty、trace-ackcap-flow | 跨快照累计查询成本，限制连续空页重试 |
| [367](lab367_claim_receipt_batch.py) | trace-ackrace-demo、trace-ackrace-lost、trace-ackrace-flow | 两个线程争一个名额，版本冲突后重新计算 |
| [368](lab368_reconcile_receipt_commit.py) | trace-ackwrite-demo、trace-ackwrite-fence、trace-ackwrite-flow | 写入超时后按版本与历史核对登记结果 |
| [369](lab369_select_receipt_dispatch.py) | trace-ackdispatch-demo、trace-ackdispatch-late、trace-ackdispatch-flow | 登记后复核缺口、租期和发送记录 |
| [370](lab370_run_receipt_batch.py) | trace-ackrun-demo、trace-ackrun-timeout、trace-ackrun-flow | 批量补查中断后恢复，依据迟到回执判断投递结果 |
| [371](lab371_normalize_latency.py) | metrics-bucket-demo、metrics-bucket-mixed、metrics-bucket-conflict | 统一耗时单位，核对累计桶并还原区间计数 |
| [372](lab372_locate_percentile.py) | metrics-rank-demo、metrics-rank-tail、metrics-rank-flow | 按名次定位百分位，区分无样本与无上界 |
| [373](lab373_check_latency_target.py) | metrics-target-demo、metrics-target-stale、metrics-target-flow | 最多补查一次，核对采样窗口与延迟目标 |
| [374](lab374_merge_latency_shards.py) | metrics-shard-demo、metrics-shard-replay、metrics-shard-flow | 核对分片清单，合并公共区间后定位全库 P95 |
| [375](lab375_bound_latency_target.py) | metrics-missing-demo、metrics-missing-edge、metrics-missing-flow | 结合缺报总量和跨界桶，计算达标次数的上下界 |
| [376](lab376_plan_latency_probes.py) | metrics-plan-demo、metrics-plan-budget、metrics-plan-flow | 选择预算内能最大幅度缩小达标次数范围的分片组合 |
| [377](lab377_refine_latency_window.py) | metrics-refine-demo、metrics-refine-conflict、metrics-refine-flow | 核对乱序回执，细分原桶并保留追问依据 |
| [378](lab378_execute_latency_plan.py) | metrics-run-demo、metrics-run-timeout、metrics-run-flow | 预检报价，隔离超时和无效回执，核算实际花费 |
| [379](lab379_audit_latency_claim.py) | metrics-audit-demo、metrics-audit-overclaim、metrics-audit-flow | 审查模型草稿的目标、次数、费用与逐分片证据 |
| [380](lab380_revise_latency_claim.py) | metrics-report-demo、metrics-report-loop、metrics-report-flow | 综合诊断与有限次修订，识别循环并扣留未通过稿 |
| [381](lab381_measure_checkout.py) | pool-time-demo、pool-time-replay、pool-time-invalid | 拆分等待与持有时间，核对串行连接上的查询记录 |
| [382](lab382_pool_timeline.py) | pool-load-demo、pool-load-overlap、pool-load-flow | 按事件重建整池时间线，核对并发等待和满池时长 |
| [383](lab383_pool_incidents.py) | pool-alert-demo、pool-alert-gap、pool-alert-flow | 合并短暂中断的拥堵段，计算触发时刻与等待峰值 |
| [384](lab384_rank_pool_holders.py) | pool-holder-demo、pool-holder-gap、pool-holder-flow | 仅统计拥堵时段，按未被查询覆盖的持有时长排序 |
| [385](lab385_trace_holder_activity.py) | pool-activity-demo、pool-activity-overlap、pool-activity-flow | 标注并行外部调用，保留没有记录的时间段 |
| [386](lab386_verify_holder_waits.py) | pool-wait-demo、pool-wait-conflict、pool-wait-flow | 核对同步等待目标，单独统计证据冲突的时长 |
| [387](lab387_bound_wait_coverage.py) | pool-coverage-demo、pool-coverage-partial、pool-coverage-flow | 用全池非查询持有时长核对证据覆盖率的上下界 |
| [388](lab388_investigate_waits.py) | pool-probe-demo、pool-probe-timeout、pool-probe-flow | 逐次选择补查请求，超时后保留不确定性，结论确定即停止 |
| [389](lab389_cite_wait_verdict.py) | pool-cite-demo、pool-cite-below、pool-cite-flow | 精简引用后重新核对全池覆盖率上下界 |
| [390](lab390_release_pool_report.py) | pool-report-demo、pool-report-revoke、pool-report-flow | 从原始申请追踪到报告交付，撤权后重新选证 |
| [391](lab391_bound_window_overlap.py) | joint-time-demo、joint-time-shared、joint-time-independent | 比较共享与独立时钟，求两个窗口重叠时长的上下界 |
| [392](lab392_match_query_span.py) | joint-match-demo、joint-match-retry、joint-match-flow | 核对尝试编号，求完整包含数据库执行记录所需的相对校正量 |
| [393](lab393_reconcile_query_shifts.py) | joint-shift-demo、joint-shift-edge、joint-shift-flow | 检查一批调用能否共用同一校正量，给出冲突来源 |
| [394](lab394_merge_candidates.py) | joint-candidates-demo、joint-candidates | 合并同一调用的备选偏移，保留空洞 |
| [395](lab395_intersect_domains.py) | joint-domains-demo、joint-domains | 求两次调用共同允许的离散范围 |
| [396](lab396_find_congestion.py) | joint-congestion-demo、joint-congestion | 从并发等待事件提取达到阈值的时段 |
| [397](lab397_bound_congestion.py) | joint-overlap-bounds-demo、joint-overlap-bounds | 为最短和最长重叠各找一个可行偏移 |
| [398](lab398_classify_coverage.py) | joint-coverage-demo、joint-coverage | 用精确比例判断重叠时长是否达标 |
| [399](lab399_verify_contrast.py) | joint-contrast-demo、joint-contrast | 验证模型提供的两条覆盖证据 |
| [400](lab400_choose_probe_cut.py) | joint-probe-cut-demo、joint-probe-cut | 在预算内最小化最坏情况下剩余的偏移数 |
| [401](lab401_apply_probe_receipts.py) | joint-probe-receipts-demo、joint-probe-receipts | 按版本和名称关联回执并收窄偏移范围 |
| [402](lab402_audit_refinement.py) | joint-refinement-demo、joint-refinement | 检查范围收窄是否违反极值与判定的单调性 |
| [403](lab403_compile_joint_claim.py) | joint-claim-demo、joint-claim | 拒绝因果推断及缺失、重复或多余引用 |
| [404](lab404_gate_release.py) | joint-release-demo、joint-release | 按权限、快照版本和证据审核结果决定是否放行 |
| 联合验收 | joint-review-demo、joint-review-flow | 串联 394–404，比较三个发布时点 |
| [405](lab405_estimate_slow_share.py) | sampling-demo、sampling-tail、sampling-replay | 按请求去重，用入样概率估计慢请求占比 |
| [406](lab406_most_influential_call.py) | sampling-impact-demo、sampling-impact-single、sampling-impact-flow | 逐一假设轨迹失效，找出占比变化最大的情况 |
| [407](lab407_effective_sample_size.py) | sampling-size-demo、sampling-size-compare、sampling-size-flow | 比较相同慢请求占比下的有效样本量 |
| [408](lab408_bound_slow_share.py) | sampling-range-demo、sampling-range-alert、sampling-range-flow | 计算采样概率不确定时的估计范围，复核告警阈值 |
| [409](lab409_classify_shared_sampling.py) | sampling-shared-demo、sampling-shared-alert、sampling-shared-flow | 按实例合并采样约束，判断告警是否必然触发 |
| [410](lab410_flip_sampling_alert.py) | sampling-flip-demo、sampling-flip-edge、sampling-flip-flow | 找出能翻转告警判断的最少实例，复核反向变化 |
| [411](lab411_audit_sampling_flip.py) | sampling-audit-demo、sampling-audit-drop、sampling-audit-flow | 逐项撤销提案，区分不可删减与全局最少 |
| [412](lab412_plan_sampling_reads.py) | sampling-budget-demo、sampling-budget-plan、sampling-budget-flow | 用有限预算选择只读查询，缩小告警差额范围 |
| [413](lab413_supported_sampling_ranges.py) | sampling-support-demo、sampling-support-gap、sampling-support-flow | 合并副本回执，保留获得足够支持的概率区间 |
| [414](lab414_witness_sampling_snapshot.py) | sampling-snapshot-demo、sampling-snapshot-split、sampling-snapshot-flow | 找出同版本下支持整份配置的副本 |
| [415](lab415_independent_witness_count.py) | sampling-domain-demo、sampling-domain-rematch、sampling-domain-flow | 用二分图匹配计算区域和采集器都不同的副本数 |
| [416](lab416_verify_witness_certificate.py) | sampling-proof-demo、sampling-proof-gap、sampling-proof-flow | 用匹配与顶点覆盖独立核验最大引用数 |
| [417](lab417_repair_witness_path.py) | sampling-repair-demo、sampling-repair-chain、sampling-repair-flow | 用最短增广路径恢复被撤销的独立引用名额 |
| [418](lab418_apply_witness_repair.py) | sampling-commit-demo、sampling-commit-race、sampling-commit-flow | 复核版本、授权与路径，原子更新引用 |
| [419](lab419_reconcile_repair_timeout.py) | sampling-timeout-demo、sampling-timeout-lag、sampling-timeout-flow | 区分日志延迟、过期与请求冲突，判断能否重试 |
| [420](lab420_summarize_witness_repair.py) | sampling-report-demo、sampling-report-redact、sampling-report-flow | 区分历史提交与当前证据，按查看权限生成报告 |
| [421](lab421_consistent_prefixes.py) | checkpoint-demo、checkpoint-cascade、checkpoint-catchup | 从各流的落盘位置求满足跨流依赖的最长前缀 |
| [422](lab422_plan_prefix_fetch.py) | checkpoint-fetch-demo、checkpoint-fetch-limit、checkpoint-fetch-flow | 从恢复目标反推最少补读区间，识别归档缺口 |
| [423](lab423_explain_prefix_gap.py) | checkpoint-gap-demo、checkpoint-gap-chain、checkpoint-gap-flow | 用最短依赖链解释恢复失败，排除目标之外的缺口 |
| [424](lab424_select_recovery_targets.py) | checkpoint-batch-demo、checkpoint-batch-budget、checkpoint-batch-flow | 合并共享补读区间，在预算内选择恢复目标 |
| [425](lab425_schedule_prefix_replay.py) | checkpoint-replay-demo、checkpoint-replay-rounds、checkpoint-replay-flow | 按轮初快照并行回放，避免提前使用其他流的结果 |
| [426](lab426_seal_replay_round.py) | checkpoint-seal-demo、checkpoint-seal-retry、checkpoint-seal-flow | 隔离旧尝试，核验连续覆盖后整轮提交 |
| [427](lab427_pending_replay_spans.py) | checkpoint-lease-demo、checkpoint-lease-expiry、checkpoint-lease-flow | 排除已完成和租约有效的区间，只补派剩余任务 |
| [428](lab428_next_replay_wakeup.py) | checkpoint-wake-demo、checkpoint-wake-overlap、checkpoint-wake-flow | 计算首次可补派时刻，新回执到达后重设计时器 |
| [429](lab429_filter_replay_timers.py) | checkpoint-timer-demo、checkpoint-timer-race、checkpoint-timer-flow | 按定时器代号过滤旧回调，恢复后避免重复唤醒 |
| [430](lab430_decide_replay_action.py) | checkpoint-action-demo、checkpoint-action-race、checkpoint-action-flow | 在回调和回执同时到达时复核下一步行动 |
| [431](lab431_assemble_replay_snapshot.py) | checkpoint-snapshot-demo、checkpoint-snapshot-mix、checkpoint-snapshot-flow | 按版本组装决策输入，隔离缺失和冲突字段 |
| [432](lab432_reserve_replay_dispatch.py) | checkpoint-reserve-demo、checkpoint-reserve-race、checkpoint-reserve-flow | 用幂等键与乐观锁区分竞争请求和成功后的重试 |
| [433](lab433_recover_replay_outbox.py) | checkpoint-outbox-demo、checkpoint-outbox-restart、checkpoint-outbox-flow | 从登记表与队列确认中恢复各流待投递的首段 |
| [434](lab434_apply_replay_delivery.py) | checkpoint-delivery-demo、checkpoint-delivery-retry、checkpoint-delivery-flow | 区分消息重投和日志区间重叠，避免重复应用观察 |
| [435](lab435_commit_replay_delivery.py) | checkpoint-commit-demo、checkpoint-commit-race、checkpoint-commit-flow | 并发消费时重算过期后缀，保留其他消费者的回执 |
| [436](lab436_fence_replay_restore.py) | checkpoint-fence-demo、checkpoint-fence-aba、checkpoint-fence-flow | 恢复历史游标时隔离旧代计划，移除跨界回执 |
| [437](lab437_publish_replay_restore.py) | checkpoint-publish-demo、checkpoint-publish-race、checkpoint-publish-flow | 校验跨流依赖和并发回执，整体发布恢复快照 |
| [438](lab438_resolve_restore_receipt.py) | checkpoint-receipt-demo、checkpoint-receipt-lag、checkpoint-receipt-flow | 从副本同步和清理边界判断恢复结果 |
| [439](lab439_advance_restore_watermark.py) | checkpoint-watermark-demo、checkpoint-watermark-gap、checkpoint-watermark-flow | 合并两路乱序通知，按连续完成进度开放查询 |
| [440](lab440_plan_restore_refill.py) | checkpoint-refill-demo、checkpoint-refill-budget、checkpoint-refill-flow | 在有限窗口和补取预算下推进两路连续进度 |
| [441](lab441_schedule_restore_credit.py) | checkpoint-credit-demo、checkpoint-credit-wake、checkpoint-credit-flow | 跨轮积攒令牌，区分暂时不足和容量不足 |
| [442](lab442_share_restore_credit.py) | checkpoint-share-demo、checkpoint-share-queue、checkpoint-share-flow | 限制小请求越过队首的次数，避免双路补取饥饿 |
| [443](lab443_commit_restore_grant.py) | checkpoint-grant-demo、checkpoint-grant-race、checkpoint-grant-flow | 用两个 SQLite 连接区分写锁竞争与额度版本冲突 |
| [444](lab444_finish_restore_grant.py) | checkpoint-finish-demo、checkpoint-finish-lock、checkpoint-finish-flow | 读锁阻塞提交时保留原事务，限制重试次数 |
| [445](lab445_scan_pending_grants.py) | checkpoint-scan-demo、checkpoint-scan-pages、checkpoint-scan-flow | 按凭证版本分页，避免页间确认造成漏读 |
| [446](lab446_claim_pending_grant.py) | checkpoint-claim-demo、checkpoint-claim-expiry、checkpoint-claim-flow | 用单条 SQLite 写语句领取凭证并处理租约到期 |
| [447](lab447_acknowledge_grant.py) | checkpoint-ack-demo、checkpoint-ack-late、checkpoint-ack-flow | 区分同名旧实例的迟到确认和成功回执的重试 |
| [448](lab448_audit_grant_evidence.py) | checkpoint-audit-demo、checkpoint-audit-gaps、checkpoint-audit-flow | 跨四张表只读核对交付证据，识别残留记录和错配确认 |
| [449](lab449_grant_audit_view.py) | checkpoint-view-demo、checkpoint-view-pages、checkpoint-view-flow | 用 SQLite WAL 读快照保持跨页审计一致 |
| [450](lab450_gate_audit_pressure.py) | checkpoint-pressure-demo、checkpoint-pressure-band、checkpoint-pressure-flow | 观察读快照期间的 WAL 积压，用双阈值控制新审计 |
| [451](lab451_detach_audit_report.py) | checkpoint-detach-demo、checkpoint-detach-limit、checkpoint-detach-flow | 限量暂存证据，释放读快照后生成完整报告 |
| [452](lab452_spool_audit_report.py) | checkpoint-spool-demo、checkpoint-spool-limit、checkpoint-spool-flow | 逐行编码证据，超过内存阈值后转存临时文件 |
| [453](lab453_require_audit_consumption.py) | checkpoint-consume-demo、checkpoint-consume-short、checkpoint-consume-flow | 按需解码证据，拦截生成器提前返回的报告 |
| [454](lab454_compare_audit_findings.py) | checkpoint-findings-demo、checkpoint-findings-diff、checkpoint-findings-flow | 归并核对证据与报告清单，定位四类披露差异 |
| [455](lab455_parse_audit_findings.py) | checkpoint-parse-demo、checkpoint-parse-errors、checkpoint-parse-flow | 校验模型清单的 JSON 结构、字段类型和版本顺序 |
| [456](lab456_repair_audit_findings.py) | checkpoint-repair-demo、checkpoint-repair-cycle、checkpoint-repair-flow | 按首错位置和错误码识别修订循环，限制重试次数 |
| [457](lab457_review_audit_revision.py) | checkpoint-review-demo、checkpoint-review-regression、checkpoint-review-flow | 按版本审查修订稿，防止改坏已核实的记录 |
| [458](lab458_rebase_audit_diffs.py) | checkpoint-rebase-demo、checkpoint-rebase-refresh、checkpoint-rebase-flow | 证据刷新后增量重算原稿差异，避免误判修订退步 |
| [459](lab459_merge_audit_drafts.py) | checkpoint-merge-demo、checkpoint-merge-conflict、checkpoint-merge-flow | 按版本三方合并审计清单，识别删除与修改冲突 |
| [460](lab460_revalidate_audit_choices.py) | checkpoint-choice-demo、checkpoint-choice-stale、checkpoint-choice-flow | 对照三方内容复核旧裁决，区分作废和重新送审 |
| [461](lab461_trace_choice_history.py) | checkpoint-history-demo、checkpoint-history-trim、checkpoint-history-flow | 根据变更日志识别内容恢复和历史缺口 |
| [462](lab462_read_history_suffix.py) | checkpoint-suffix-demo、checkpoint-suffix-gap、checkpoint-suffix-flow | 分页期间遇到日志清理时确定连续区间 |
| [463](lab463_read_revision_page.py) | checkpoint-revision-demo、checkpoint-revision-group、checkpoint-revision-flow | 从 SQLite 按完整修订读取多行变更 |
| [464](lab464_chunk_revisions.py) | checkpoint-chunk-demo、checkpoint-chunk-stop、checkpoint-chunk-flow | 限制单块行数，标记大修订何时读完 |
| [465](lab465_resume_revision.py) | checkpoint-rechunk-demo、checkpoint-rechunk-seal、checkpoint-rechunk-flow | 分块大小改变后按行恢复未完成的修订 |
| [466](lab466_install_revision_trigger.py) | checkpoint-trigger-demo、checkpoint-trigger-abort、checkpoint-trigger-flow | 用 SQLite 触发器同步行记录、复核次数和修订进度 |
| [467](lab467_probe_revision_batch.py) | checkpoint-probe-demo、checkpoint-probe-duplicate、checkpoint-probe-flow | 用有限次前缀试写定位首错，撤销每次试写 |
| [468](lab468_plan_revision_probes.py) | checkpoint-minimax-demo、checkpoint-minimax-plan、checkpoint-minimax-flow | 在试写次数限制下最小化最坏总费用 |
| [469](lab469_run_revision_probes.py) | checkpoint-replan-demo、checkpoint-replan-timeout、checkpoint-replan-flow | 超时扣费后重新规划，保留未排除的首错位置 |
| [470](lab470_transfer_probe_evidence.py) | checkpoint-transfer-demo、checkpoint-transfer-edit、checkpoint-transfer-flow | 批次编辑后按共同前缀和快照复核试写证据 |
| [471](lab471_reconcile_probe_reports.py) | checkpoint-reconcile-demo、checkpoint-reconcile-conflict、checkpoint-reconcile-flow | 合并分支证据，定位冲突并核对共同账单 |
| [472](lab472_ground_probe_reports.py) | checkpoint-ground-demo、checkpoint-ground-cycle、checkpoint-ground-flow | 证据撤回后检查循环引用和备选依据 |
| [473](lab473_select_review_sources.py) | checkpoint-sources-demo、checkpoint-sources-share、checkpoint-sources-flow | 为多个目标选择总复核费用最低的来源组合 |
| [474](lab474_rank_review_sources.py) | checkpoint-rank-demo、checkpoint-rank-limit、checkpoint-rank-flow | 按优先级逐个生成来源组合，允许提前停止 |
| [475](lab475_race_review_sources.py) | checkpoint-race-demo、checkpoint-race-early、checkpoint-race-flow | 限制并行复核窗口，按候选优先级处理乱序结果 |
| [476](lab476_drain_review_cancellations.py) | checkpoint-drain-demo、checkpoint-drain-pending、checkpoint-drain-flow | 撤销后核对迟到回执，结算费用并保留未确认额度 |
| [477](lab477_route_review_receipts.py) | checkpoint-route-demo、checkpoint-route-full、checkpoint-route-flow | 按轮次分发共享队列中的回执，限制暂存总量 |
| [478](lab478_schedule_receipt_waiters.py) | checkpoint-waiters-demo、checkpoint-waiters-yield、checkpoint-waiters-flow | 遇到队首阻塞时重新安排等待顺序，避免无进展轮询 |
| [479](lab479_resume_receipt_poll.py) | checkpoint-park-demo、checkpoint-park-idle、checkpoint-park-flow | 跨时间片记录无进展的轮次，外部变化后恢复读取 |
| [480](lab480_await_receipt_signal.py) | checkpoint-signal-demo、checkpoint-signal-close、checkpoint-signal-flow | 用条件变量等待版本变化，处理提前通知和关闭 |
| [481](lab481_read_receipt_ring.py) | checkpoint-ring-demo、checkpoint-ring-wrap、checkpoint-ring-flow | 读取环形缓冲区，识别慢消费者的回执缺口 |
| [482](lab482_bridge_receipt_gap.py) | checkpoint-bridge-demo、checkpoint-bridge-conflict、checkpoint-bridge-flow | 从归档补齐回执缺口，核对与内存重叠的记录 |
| [483](lab483_decode_receipt_block.py) | checkpoint-block-demo、checkpoint-block-corrupt、checkpoint-block-flow | 校验二进制归档块，按请求范围解码回执 |
| [484](lab484_locate_receipt_blocks.py) | checkpoint-index-demo、checkpoint-index-gap、checkpoint-index-flow | 用有限次索引读取定位跨块请求，检查版本覆盖 |
| [485](lab485_pin_receipt_archive.py) | checkpoint-pin-demo、checkpoint-pin-switch、checkpoint-pin-flow | 固定读者使用的归档代次，最后一位读者退出后回收旧块 |
| [486](lab486_stream_receipt_archive.py) | checkpoint-stream-demo、checkpoint-stream-stop、checkpoint-stream-flow | 按需打开归档块，提前停止或异常时按顺序释放资源 |
| [487](lab487_merge_receipt_streams.py) | checkpoint-multi-demo、checkpoint-multi-conflict、checkpoint-multi-flow | 归并多路有序回执，合并重复版本并拦截冲突 |
| [488](lab488_plan_receipt_merges.py) | checkpoint-fanin-demo、checkpoint-fanin-plan、checkpoint-fanin-flow | 限制每轮输入路数，规划累计费用最低的归并顺序 |
| [489](lab489_execute_receipt_merges.py) | checkpoint-quota-demo、checkpoint-quota-tight、checkpoint-quota-flow | 执行归并计划，预留输出空间并回收中间块 |
| [490](lab490_sweep_receipt_blocks.py) | checkpoint-sweep-demo、checkpoint-sweep-race、checkpoint-sweep-flow | 对照两次扫描，按代次安全回收崩溃遗留块 |
| [491](lab491_remove_idle_receipt.py) | checkpoint-delete-demo、checkpoint-delete-rollback、checkpoint-delete-flow | 用一条条件删除语句复核代次与读者，保留调用方事务 |
| [492](lab492_pin_receipt_batch.py) | checkpoint-batchpin-demo、checkpoint-batchpin-stale、checkpoint-batchpin-flow | 整批登记读者引用，区分缺块、重复申请与新增登记 |
| [493](lab493_plan_receipt_unpins.py) | checkpoint-unpin-demo、checkpoint-unpin-overlap、checkpoint-unpin-flow | 在最后一个任务退出时释放共享引用，保留外部登记 |
| [494](lab494_defer_receipt_unpins.py) | checkpoint-grace-demo、checkpoint-grace-boundary、checkpoint-grace-flow | 在宽限期内复用登记，取消过期的注销请求 |
| [495](lab495_choose_receipt_grace.py) | checkpoint-tune-demo、checkpoint-tune-cost、checkpoint-tune-flow | 权衡空闲占用与注销费用，选择统一宽限期 |
| [496](lab496_backtest_receipt_grace.py) | checkpoint-backtest-demo、checkpoint-backtest-shift、checkpoint-backtest-flow | 用历史窗口调参，在下一批工单上比较实际成本与基线 |
| [497](lab497_find_receipt_overrun.py) | checkpoint-overrun-demo、checkpoint-overrun-gap、checkpoint-overrun-flow | 在指定长度范围内定位连续超支最多的批次，遇到缺批时断开 |
| [498](lab498_attribute_receipt_overrun.py) | checkpoint-attribution-demo、checkpoint-attribution-offset、checkpoint-attribution-flow | 逐批核对两列成本，按归并块解释净超支 |
| [499](lab499_probe_receipt_leader.py) | checkpoint-leaveout-demo、checkpoint-leaveout-flip、checkpoint-leaveout-flow | 逐次排除一批，判断超支榜首是否依赖某批工单 |
| [500](lab500_diagnose_receipt_cost.py) | checkpoint-diagnose-demo、checkpoint-diagnose-revision、checkpoint-diagnose-flow | 账单修订时重新定位超支区间，用同版明细完成归因与稳定性检查 |
| [501](lab501_verify_receipt_claims.py) | checkpoint-verdict-demo、checkpoint-verdict-amount、checkpoint-verdict-flow | 核验模型对榜首和金额的断言，区分证据矛盾与证据不足 |
| [502](lab502_refine_receipt_claims.py) | checkpoint-refine-demo、checkpoint-refine-partial、checkpoint-refine-flow | 合并未知金额的补查，区分零贡献和未完成查询 |
| [503](lab503_assemble_receipt_shards.py) | checkpoint-shards-demo、checkpoint-shards-repeat、checkpoint-shards-flow | 按批核对分片覆盖，处理重投与迟到冲突 |
| [504](lab504_validate_receipt_routes.py) | checkpoint-routes-demo、checkpoint-routes-overlap、checkpoint-routes-flow | 验证前缀路由无重叠、无缺口，再生成必需分片清单 |
| [505](lab505_diff_receipt_routes.py) | checkpoint-route-diff-demo、checkpoint-route-diff-split、checkpoint-route-diff-flow | 比较两版路由的实际归属，合并同向迁移的兄弟前缀 |
| [506](lab506_bound_receipt_moves.py) | checkpoint-volume-demo、checkpoint-volume-tighten、checkpoint-volume-flow | 根据嵌套前缀统计求出账单迁移量的可达上下界 |
| [507](lab507_verify_receipt_layout.py) | checkpoint-layout-demo、checkpoint-layout-forged、checkpoint-layout-flow | 核验候选分布的占用区间、逐项统计和迁移量 |
| [508](lab508_build_receipt_layout.py) | checkpoint-construct-demo、checkpoint-construct-order、checkpoint-construct-flow | 给定迁移量构造可行分布，按占用键序列选择并压缩结果 |
| [509](lab509_count_receipt_layouts.py) | checkpoint-count-demo、checkpoint-count-batches、checkpoint-count-flow | 按迁移量统计可行分布数，合并不同批次的组合 |
| [510](lab510_size_receipt_capacity.py) | checkpoint-capacity-demo、checkpoint-capacity-skew、checkpoint-capacity-flow | 比较权重假设下的最坏超限概率，核验最小可行容量 |
| [511](lab511_test_receipt_risk.py) | checkpoint-binomial-demo、checkpoint-binomial-late、checkpoint-binomial-flow | 按预定样本核对独立回放，用单侧精确二项检验评估模型风险上界 |
| [512](lab512_audit_receipt_stops.py) | checkpoint-stops-demo、checkpoint-stops-overlap、checkpoint-stops-flow | 在共享回放序列上计算首次告警概率，核对整体误报预算 |
| [513](lab513_calibrate_receipt_stops.py) | checkpoint-calibrate-demo、checkpoint-calibrate-carry、checkpoint-calibrate-flow | 按累计误报预算逐点选择最小告警门槛并复核 |
| [514](lab514_evaluate_receipt_shift.py) | checkpoint-shift-demo、checkpoint-shift-delay、checkpoint-shift-flow | 区分提前误报和变化后检出，核算条件延迟与平均回放次数 |
| [515](lab515_mix_receipt_shifts.py) | checkpoint-mixture-demo、checkpoint-mixture-delay、checkpoint-mixture-flow | 合并多个变化场景，按成功检出的样本占比核算延迟 |
| [516](lab516_decompose_receipt_delay.py) | checkpoint-decompose-demo、checkpoint-decompose-reversal、checkpoint-decompose-flow | 交换新旧权重与场景指标，分解总体检出延迟变化 |
| [517](lab517_round_receipt_effects.py) | checkpoint-round-demo、checkpoint-round-tie、checkpoint-round-flow | 调整报告舍入尾差，使显示值合计一致且绝对误差最小 |
| [518](lab518_select_receipt_precision.py) | checkpoint-precision-demo、checkpoint-precision-limit、checkpoint-precision-flow | 选择保持阈值判断的最少小数位，精度不足时暂缓展示 |
| [519](lab519_explain_receipt_precision.py) | checkpoint-explain-demo、checkpoint-explain-greedy、checkpoint-explain-flow | 找到足以排除全部显示精度的最少规则 |
| [520](lab520_verify_receipt_explanation.py) | checkpoint-proof-demo、checkpoint-proof-gap、checkpoint-proof-flow | 记录缺失时区分解释成立、存在反例与证据不足 |
| [521](lab521_read_stable_receipt.py) | checkpoint-stamp-demo、checkpoint-stamp-busy、checkpoint-stamp-flow | 用版本号识别跨版本混读，在预算内重新核验 |
| [522](lab522_join_receipt_reviews.py) | checkpoint-join-demo、checkpoint-join-replay、checkpoint-join-flow | 用交换律、结合律和幂等律检验乱序复核结果的合并 |
| [523](lab523_trace_receipt_conflict.py) | checkpoint-origin-demo、checkpoint-origin-split、checkpoint-origin-flow | 单次扫描保留可复现最新版本冲突的两条记录 |
| [524](lab524_locate_receipt_omission.py) | checkpoint-omit-demo、checkpoint-omit-repeat、checkpoint-omit-flow | 对齐冲突记录的执行轨迹，找出一次漏记的全部可能位置 |
| [525](lab525_audit_receipt_steps.py) | checkpoint-tally-demo、checkpoint-tally-clash、checkpoint-tally-flow | 用独立累计计数区分日志漏记和实际跳步 |
| [526](lab526_plan_receipt_samples.py) | checkpoint-batchcut-demo、checkpoint-batchcut-sparse、checkpoint-batchcut-flow | 一次选出最少的历史采样点，限制补查后剩余的解释数 |
| [527](lab527_bound_receipt_outages.py) | checkpoint-dropcut-demo、checkpoint-dropcut-tail、checkpoint-dropcut-flow | 估算归档节点离线后最多有多少种解释无法区分 |
| [528](lab528_replay_receipt_outage.py) | checkpoint-outage-demo、checkpoint-outage-duplicate、checkpoint-outage-flow | 核对故障记录完整性，复现实际读数支持的解释数 |
| [529](lab529_find_receipt_suspects.py) | checkpoint-suspect-demo、checkpoint-suspect-group、checkpoint-suspect-flow | 逐个排除节点，找出能使剩余读数恢复一致的候选 |
| [530](lab530_choose_receipt_referee.py) | checkpoint-dispute-demo、checkpoint-dispute-source、checkpoint-dispute-flow | 选择能一次区分两个故障假设的最低费用独立查询 |
| [531](lab531_check_receipt_lineage.py) | checkpoint-lineage-demo、checkpoint-lineage-cycle、checkpoint-lineage-flow | 追溯实际取证路径，区分共享上游、循环引用与未获批来源 |
| [532](lab532_track_receipt_groups.py) | checkpoint-cluster-demo、checkpoint-cluster-bridge、checkpoint-cluster-flow | 按共享来源动态合并证据组，更新支持、反对和冲突计数 |
| [533](lab533_replay_receipt_withdrawals.py) | checkpoint-unlink-demo、checkpoint-unlink-repeat、checkpoint-unlink-flow | 逆序补回撤回的证据，用一次计票还原每次拆组后的统计 |
| [534](lab534_receipt_lapses.py) | checkpoint-lapse-demo、checkpoint-lapse-boundary、checkpoint-lapse-flow | 依据事件时间计算报告暂停区间，连续达标后恢复展示 |
| [535](lab535_measure_receipt_exposure.py) | checkpoint-exposure-demo、checkpoint-exposure-tabs、checkpoint-exposure-flow | 按读者去重，统计暂停期间的展示人时和首次峰值 |
| [536](lab536_bound_receipt_exposure.py) | checkpoint-censor-demo、checkpoint-censor-clash、checkpoint-censor-flow | 合并关闭时刻约束，计算累计人时与人数峰值的上下界 |
| [537](lab537_possible_receipt_peaks.py) | checkpoint-peakset-demo、checkpoint-peakset-gap、checkpoint-peakset-flow | 按观察时刻合并等效关闭时间，找全可能的首次峰值 |
| [538](lab538_weight_receipt_peaks.py) | checkpoint-peakmass-demo、checkpoint-peakmass-hole、checkpoint-peakmass-flow | 核验组合完整性，按关闭时间段的整数个数计算首次峰值概率 |
| [539](lab539_find_receipt_gap.py) | checkpoint-peakgrid-demo、checkpoint-peakgrid-axis、checkpoint-peakgrid-flow | 对照独立采样计划定位首个缺失组合，识别整类漏报 |
| [540](lab540_bound_partial_peaks.py) | checkpoint-peakrange-demo、checkpoint-peakrange-none、checkpoint-peakrange-flow | 在补算期间逐条更新首次峰值概率的上下界 |
| [541](lab541_rank_missing_peaks.py) | checkpoint-peakrank-demo、checkpoint-peakrank-tie、checkpoint-peakrank-flow | 在有限预算内优先补算最能缩小概率区间的组合 |
| [542](lab542_stop_peak_review.py) | checkpoint-peakstop-demo、checkpoint-peakstop-hole、checkpoint-peakstop-flow | 检查剩余权重可达性，提前排除不可能的精确概率 |
| [543](lab543_witness_pending_peaks.py) | checkpoint-peakproof-demo、checkpoint-peakproof-tie、checkpoint-peakproof-flow | 保留已查结果，构造分别支持和反驳报告的两种假设 |
| [544](lab544_required_peak_outcomes.py) | checkpoint-peakmust-demo、checkpoint-peakmust-pair、checkpoint-peakmust-flow | 在所有支持报告的假设中找出取值固定的组合 |
| [545](lab545_reduce_peak_conflict.py) | checkpoint-peakcore-demo、checkpoint-peakcore-order、checkpoint-peakcore-flow | 用单调可行性检查精简反驳报告的证据 |
| [546](lab546_plan_peak_rechecks.py) | checkpoint-peakplan-demo、checkpoint-peakplan-tie、checkpoint-peakplan-flow | 逐次发现矛盾，搜索总费用最低的证据复查计划 |
| [547](lab547_verify_peak_cost.py) | checkpoint-peakcost-demo、checkpoint-peakcost-overlap、checkpoint-peakcost-flow | 用矛盾集合给出费用下界，独立核验复查计划的最优性 |
| [548](lab548_reprice_peak_proof.py) | checkpoint-reprice-demo、checkpoint-reprice-recover、checkpoint-reprice-flow | 批量调价后增量判断费用证明是否失效或恢复 |
| [549](lab549_rescale_peak_proof.py) | checkpoint-rescale-demo、checkpoint-rescale-tight、checkpoint-rescale-flow | 等比调整证明份额，找出限制缩放的全部证据编号 |
| [550](lab550_rebalance_peak_proof.py) | checkpoint-rebalance-demo、checkpoint-rebalance-reroute、checkpoint-rebalance-flow | 用二分图最大流重新分配矛盾对的证明份额 |
| [551](lab551_recover_peak_plan.py) | checkpoint-cut-demo、checkpoint-cut-gap、checkpoint-cut-flow | 用残量图判断下界能否达到并恢复最低费用复查计划 |
| [552](lab552_classify_peak_reviews.py) | checkpoint-roles-demo、checkpoint-roles-chain、checkpoint-roles-flow | 判断哪些证据在所有最低费用计划中都必须复查 |
| [553](lab553_constrain_peak_plan.py) | checkpoint-pins-demo、checkpoint-pins-budget、checkpoint-pins-flow | 判断多项复查与保留要求能否在原预算内同时满足 |
| [554](lab554_explain_peak_conflict.py) | checkpoint-chain-demo、checkpoint-chain-tie、checkpoint-chain-flow | 用最短冲突链解释预算内无法满足的要求 |
| [555](lab555_suggest_peak_relief.py) | checkpoint-relief-demo、checkpoint-relief-overlap、checkpoint-relief-flow | 在有限试算次数内找出可单独撤回的要求 |
| [556](lab556_rank_peak_relief.py) | checkpoint-penalty-demo、checkpoint-penalty-locked、checkpoint-penalty-flow | 在条数限制内选择总影响最小的撤回组合 |
| [557](lab557_meter_peak_trials.py) | checkpoint-meter-demo、checkpoint-meter-cache、checkpoint-meter-flow | 限制实际试算次数，区分额度耗尽与确认无解 |
| [558](lab558_replay_peak_trials.py) | checkpoint-prefix-demo、checkpoint-prefix-drift、checkpoint-prefix-flow | 按版本和顺序回放试算记录，发现查询偏移立即停止 |
| [559](lab559_record_peak_trials.py) | checkpoint-record-demo、checkpoint-record-failure、checkpoint-record-flow | 交付前逐条记录逻辑查询，保留中断前的完整历史 |
| [560](lab560_extend_peak_history.py) | checkpoint-extend-demo、checkpoint-extend-conflict、checkpoint-extend-flow | 多次恢复时按位置核对前缀并只追加新记录 |
| [561](lab561_intern_peak_trials.py) | checkpoint-intern-demo、checkpoint-intern-drift、checkpoint-intern-flow | 用首次出现位置压缩重复查询并检测同版结果变化 |
| [562](lab562_expand_peak_trials.py) | checkpoint-expand-demo、checkpoint-expand-indirect、checkpoint-expand-flow | 流式展开压缩日志，在首个非法引用处停止 |
| [563](lab563_relocate_peak_trials.py) | checkpoint-relocate-demo、checkpoint-relocate-collision、checkpoint-relocate-flow | 重定位截取片段中的引用，使其独立回放 |
| [564](lab564_splice_peak_trials.py) | checkpoint-splice-demo、checkpoint-splice-conflict、checkpoint-splice-flow | 核对独立压缩片段的重叠内容并恢复全局引用 |
| [565](lab565_stage_peak_trials.py) | checkpoint-stage-demo、checkpoint-stage-late、checkpoint-stage-flow | 逐行暂存拼接结果，确认流正常结束后一次发布 |
| [566](lab566_triage_peak_failure.py) | checkpoint-triage-demo、checkpoint-triage-pair、checkpoint-triage-flow | 保留嵌套异常路径，结合清理结果判断能否重试 |
| [567](lab567_limit_peak_retries.py) | checkpoint-amplify-demo、checkpoint-amplify-expiry、checkpoint-amplify-flow | 用共享滑动窗口限制多个分片的重试比例 |
| [568](lab568_forecast_peak_retries.py) | checkpoint-forecast-demo、checkpoint-forecast-tie、checkpoint-forecast-flow | 合并过期事件，预测重试可放行的全部时段 |
| [569](lab569_plan_peak_bursts.py) | checkpoint-burst-demo、checkpoint-burst-batch、checkpoint-burst-flow | 规划多批重试并扣除先前批次占用的额度 |
| [570](lab570_assign_peak_bursts.py) | checkpoint-deadline-demo、checkpoint-deadline-tie、checkpoint-deadline-flow | 按就绪与截止时间分配重试名额 |
| [571](lab571_peak_overload.py) | checkpoint-overload-demo、checkpoint-overload-split、checkpoint-overload-flow | 用连续批次的最大名额缺口解释未安排数量的下界 |
| [572](lab572_pack_peak_deficits.py) | checkpoint-deficit-demo、checkpoint-deficit-merge、checkpoint-deficit-flow | 组合互不重叠的区间证据，最大化可证明的缺口总和 |
| [573](lab573_verify_peak_schedule.py) | checkpoint-certify-demo、checkpoint-certify-duplicate、checkpoint-certify-flow | 独立核验重试安排和区间证据能否证明最优 |
| [574](lab574_marginal_peak_slots.py) | checkpoint-marginal-demo、checkpoint-marginal-backward、checkpoint-marginal-flow | 评估各批次单独扩容所需的最少换位数 |
| [575](lab575_joint_peak_slots.py) | checkpoint-joint-demo、checkpoint-joint-reroute、checkpoint-joint-flow | 联合扩容时优先增加重试数量，再减少原计划换位 |
| [576](lab576_rollout_peak_slots.py) | checkpoint-rollout-demo、checkpoint-rollout-cycle、checkpoint-rollout-flow | 规划逐条切换顺序，确保中间状态不超额 |
| [577](lab577_buffer_peak_slots.py) | checkpoint-buffer-demo、checkpoint-buffer-isolated、checkpoint-buffer-flow | 定位无法启动的换位环，选择费用最低的临时名额 |
| [578](lab578_release_peak_slots.py) | checkpoint-return-demo、checkpoint-return-reuse、checkpoint-return-flow | 根据后续占用峰值计算临时名额最早归还步骤 |
| [579](lab579_guard_peak_releases.py) | checkpoint-rollback-demo、checkpoint-rollback-merge、checkpoint-rollback-flow | 按已确认的回滚边界调整临时名额归还计划 |
| [580](lab580_plan_release_marks.py) | checkpoint-rent-demo、checkpoint-rent-tie、checkpoint-rent-flow | 在写入次数限制下选择检查点，减少名额等待成本 |
| [581](lab581_stress_release_marks.py) | checkpoint-blackout-demo、checkpoint-blackout-pair、checkpoint-blackout-flow | 找出连续写入失败造成名额等待增量最大的时段 |
| [582](lab582_release_tolerance.py) | checkpoint-tolerance-demo、checkpoint-tolerance-boundary、checkpoint-tolerance-flow | 给定等待预算，求能保证承受的连续失败次数和最早反例 |
| [583](lab583_harden_release_marks.py) | checkpoint-harden-demo、checkpoint-harden-empty、checkpoint-harden-flow | 选择最少的检查点加固，阻断所有超预算的单段故障 |
| [584](lab584_price_release_barriers.py) | checkpoint-tariff-demo、checkpoint-tariff-unavailable、checkpoint-tariff-flow | 在部分检查点无法加固时求最低加固费用 |
| [585](lab585_count_release_plans.py) | checkpoint-options-demo、checkpoint-options-residue、checkpoint-options-flow | 统计所有最低费用加固方案并判断唯一性 |
| [586](lab586_classify_release_marks.py) | checkpoint-essential-demo、checkpoint-essential-free、checkpoint-essential-flow | 找出所有最低费用方案共享的必选点和可替代点 |
| [587](lab587_quote_withdrawals.py) | checkpoint-withdraw-demo、checkpoint-withdraw-split、checkpoint-withdraw-flow | 批量评估单份报价撤回后的费用增量与可行性 |
| [588](lab588_withdraw_quote_ranges.py) | checkpoint-bundle-demo、checkpoint-bundle-repeat、checkpoint-bundle-flow | 建立可复用索引，查询一段报价同时撤回的代价 |
| [589](lab589_critical_quote_ranges.py) | checkpoint-frontier-demo、checkpoint-frontier-overlap、checkpoint-frontier-flow | 限制查询次数，找出所有极小风险区间 |
| [590](lab590_verify_quote_frontier.py) | checkpoint-omission-demo、checkpoint-omission-middle、checkpoint-omission-flow | 独立核验风险清单的准确性与完整性 |
| [591](lab591_index_quote_risks.py) | checkpoint-witness-demo、checkpoint-witness-overlap、checkpoint-witness-flow | 用已核验的风险清单回答追问并引用最强证据 |
| [592](lab592_reassess_quote_risk.py) | checkpoint-recap-demo、checkpoint-recap-gap、checkpoint-recap-flow | 费用上限变化后，判断旧证据能支持的最强结论 |
| [593](lab593_probe_quote_chain.py) | checkpoint-bisect-demo、checkpoint-bisect-partial、checkpoint-bisect-flow | 在查询预算内缩小嵌套撤回范围的未知部分 |
| [594](lab594_resume_quote_chain.py) | checkpoint-reprobe-demo、checkpoint-reprobe-conflict、checkpoint-reprobe-flow | 回放补查回执，核对精确值并恢复预算和下一步 |
| [595](lab595_reconcile_quote_intent.py) | checkpoint-inflight-demo、checkpoint-inflight-unknown、checkpoint-inflight-flow | 对账未清理的补查意图，避免重复重发和扣费 |
| [596](lab596_commit_quote_recovery.py) | checkpoint-cas-demo、checkpoint-cas-replaced、checkpoint-cas-flow | 通过版本和意图校验防止并发恢复覆盖新进度 |
| [597](lab597_resolve_quote_commit.py) | checkpoint-ambiguous-demo、checkpoint-ambiguous-peer、checkpoint-ambiguous-flow | 用尝试号和版本审计查证超时提交的结果 |
| [598](lab598_corroborate_quote_audit.py) | checkpoint-corroborate-demo、checkpoint-corroborate-duplicate、checkpoint-corroborate-flow | 最多一个来源不可靠时提取各可行解释的共同证据 |
| [599](lab599_infer_quote_outcome.py) | checkpoint-consensus-demo、checkpoint-consensus-minority、checkpoint-consensus-flow | 判断所有可行解释能否证明同一提交结论 |
| [600](lab600_explain_quote_outcome.py) | checkpoint-brief-demo、checkpoint-brief-unknown、checkpoint-brief-flow | 为确定的提交结论挑选最少的可复查引用 |
| [601](lab601_rebind_quote_citations.py) | checkpoint-rebind-demo、checkpoint-rebind-drift、checkpoint-rebind-flow | 核对审计导出内容，按原引用顺序映射新行号 |
| [602](lab602_plan_citation_pages.py) | checkpoint-pages-demo、checkpoint-pages-blocked、checkpoint-pages-flow | 在请求限额内覆盖引用并避开禁读页 |
| [603](lab603_dispatch_citation_pages.py) | checkpoint-preflight-demo、checkpoint-preflight-denied、checkpoint-preflight-flow | 首次读取前核验整份计划的权限、预算和引用覆盖 |
| [604](lab604_collect_citation_pages.py) | checkpoint-pagegap-demo、checkpoint-pagegap-stale、checkpoint-pagegap-flow | 核对分页回执的票号与快照，按请求列出缺页区间 |
| [605](lab605_trace_citation_gaps.py) | checkpoint-impact-demo、checkpoint-impact-shared、checkpoint-impact-flow | 从整批缺页中筛出影响审计引用的页面 |
| [606](lab606_prioritize_citation_pages.py) | checkpoint-unlock-demo、checkpoint-unlock-pair、checkpoint-unlock-flow | 在补读预算内最大化可核验结论的总权重 |
| [607](lab607_hedge_citation_pages.py) | checkpoint-resilient-demo、checkpoint-resilient-shared、checkpoint-resilient-flow | 在同票号页面同时失败时保障最低核验收益 |
| [608](lab608_guarantee_citation_claims.py) | checkpoint-guarantee-demo、checkpoint-guarantee-alternatives、checkpoint-guarantee-flow | 逐条判断备用证据能否抵御单票故障 |
| [609](lab609_minimum_ticket_cut.py) | checkpoint-faultset-demo、checkpoint-faultset-greedy、checkpoint-faultset-flow | 找到阻断全部核验路径的最小故障组合 |
| [610](lab610_propagate_claim_cuts.py) | checkpoint-claimdeps-demo、checkpoint-claimdeps-cycle、checkpoint-claimdeps-flow | 沿诊断结论依赖追溯最小故障组合及来源 |
| [611](lab611_scope_claim_report.py) | checkpoint-claimscope-demo、checkpoint-claimscope-remap、checkpoint-claimscope-flow | 按容错要求裁剪报告并重排引用 |
| [612](lab612_diff_claim_reports.py) | checkpoint-claimdiff-demo、checkpoint-claimdiff-replace、checkpoint-claimdiff-flow | 比较两版报告的引用，找出需要间接复核的结论 |
| [613](lab613_plan_claim_waves.py) | checkpoint-claimwaves-demo、checkpoint-claimwaves-barrier、checkpoint-claimwaves-flow | 按依赖和并发名额分批复核修订后的结论 |
| [614](lab614_run_claim_waves.py) | checkpoint-claimrun-demo、checkpoint-claimrun-duplicate、checkpoint-claimrun-flow | 逐批核对乱序回执，跳过依赖失败结果的结论 |
| [615](lab615_explain_skipped_claims.py) | checkpoint-claimwhy-demo、checkpoint-claimwhy-merge、checkpoint-claimwhy-flow | 追溯跳过原因，合并不同分支共享的复核失败点 |
| [616](lab616_resume_claim_reviews.py) | checkpoint-claimresume-demo、checkpoint-claimresume-replay、checkpoint-claimresume-flow | 逐条处理补审回执，找出刚具备送审条件的结论 |
| [617](lab617_query_claim_state.py) | checkpoint-claimstate-demo、checkpoint-claimstate-skew、checkpoint-claimstate-flow | 按回执时点查询复核状态，避免后续结果影响旧报告 |
| [618](lab618_find_claim_window.py) | checkpoint-claimwindow-demo、checkpoint-claimwindow-mixed、checkpoint-claimwindow-flow | 反查报告各行状态能同时成立的时点区间 |
| [619](lab619_locate_claim_clash.py) | checkpoint-claimclash-demo、checkpoint-claimclash-order、checkpoint-claimclash-flow | 用最少的报告行说明历史状态矛盾 |
| [620](lab620_plan_claim_recheck.py) | checkpoint-claimrepair-demo、checkpoint-claimrepair-shared、checkpoint-claimrepair-flow | 按来源合并费用，选择复核成本最低的时点 |
| [621](lab621_screen_claim_pages.py) | checkpoint-claimgate-demo、checkpoint-claimgate-neighbor、checkpoint-claimgate-flow | 核对复核费用和整页权限，生成只读请求 |
| [622](lab622_read_claim_pages.py) | checkpoint-claimread-demo、checkpoint-claimread-drift、checkpoint-claimread-flow | 锁定来源版本并核对整页清单，只返回复核目标 |
| [623](lab623_merge_claim_states.py) | checkpoint-claimmerge-demo、checkpoint-claimmerge-stale、checkpoint-claimmerge-flow | 按行合并跨页回执，核对重复结论及前置状态 |
| [624](lab624_replay_claim_history.py) | checkpoint-claimproof-demo、checkpoint-claimproof-atomic、checkpoint-claimproof-flow | 按提交批次回放历史，找出报告成立的全部时段 |
| [625](lab625_check_claim_freshness.py) | checkpoint-claimfresh-demo、checkpoint-claimfresh-gap、checkpoint-claimfresh-flow | 核对报告匹配与多来源证据持续有效的时长 |
| [626](lab626_decide_diagnosis.py) | checkpoint-claimfinal-demo、checkpoint-claimfinal-restricted、checkpoint-claimfinal-flow | 收官题，依据时效、反证与披露范围给出只读诊断 |

如果熟悉 Go 的 context，可以先做 [122](lab122_publish_result.py)。如果熟悉 Java 线程池，可以先做 [119](lab119_tick.py)。两道单题均可独立验收，组合场景需要补齐对应策略。

## 三次练习完成一张工单

1. **证据**　完成 [98](lab98_evaluate.py)，运行 `python -m agent_lab 98`。再跑 `python -m agent_lab practice rule-corrected`，尝试解释为什么旧的磁盘读数不再可引用。
2. **规划**　完成 [99](lab99_target.py)，运行 `python -m agent_lab 99`。用 `python -m agent_lab practice target-private` 验证没有日志权限时能给出的结论。
3. **执行**　完成 [100](lab100_orchestrate.py)，运行 `python -m agent_lab 100`。对照下面五个场景，给自己的实现再补一个反例。

将场景名放到 `python -m agent_lab practice` 后面。预计数值来自 [工单样本](casework.py)。

| 场景 | 调用次数 | 成功观察数 | 剩余点数 | 报告能否提出原因 |
| --- | ---: | ---: | ---: | --- |
| ticket-full | 3 | 3 | 0 | 只能提出疑似原因 |
| ticket-timeout | 3 | 2 | 0 | 只报告停服与磁盘状态 |
| ticket-private | 2 | 2 | 2 | 只报告停服与磁盘状态 |
| ticket-tight | 2 | 2 | 0 | 只报告停服与空间告警 |
| ticket-empty | 0 | 0 | 2 | 转复核 |

复盘时把调用次数、观察条数和预算分别记下来。设想把日志超时改成磁盘超时，预测最终会引用哪两个位置，以及哪条结论仍然成立。回到 [场景索引](README.md#故障演练) 可以查看其他组合。
