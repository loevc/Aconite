"""并行诊断会话的离线恢复。每条流的位置从 1 开始。"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Dependency:
    stream: str
    position: int
    source: str
    required: int


CASES = {"checkpoint-demo": (), "checkpoint-cascade": (421,), "checkpoint-catchup": (421,),
         "checkpoint-fetch-demo": (), "checkpoint-fetch-limit": (422,),
         "checkpoint-fetch-flow": (421, 422),
         "checkpoint-gap-demo": (), "checkpoint-gap-chain": (423,),
         "checkpoint-gap-flow": (422, 423),
         "checkpoint-batch-demo": (), "checkpoint-batch-budget": (424,),
         "checkpoint-batch-flow": (422, 424),
         "checkpoint-replay-demo": (), "checkpoint-replay-rounds": (425,),
         "checkpoint-replay-flow": (421, 425),
         "checkpoint-seal-demo": (), "checkpoint-seal-retry": (426,),
         "checkpoint-seal-flow": (425, 426),
         "checkpoint-lease-demo": (), "checkpoint-lease-expiry": (427,),
         "checkpoint-lease-flow": (426, 427),
         "checkpoint-wake-demo": (), "checkpoint-wake-overlap": (428,),
         "checkpoint-wake-flow": (427, 428)}


def checkpoint_edges():
    return (Dependency("report", 2, "analysis", 3),
            Dependency("analysis", 2, "tools", 4),
            Dependency("report", 1, "tools", 1))


def fetch_scene(policy, case):
    if case == "checkpoint-fetch-demo":
        return ("报告已落盘到第 3 条，只需恢复到第 2 条。它依赖分析第 3 条，分析只落盘了 1 条。",
                "分析第 2 条依赖工具第 4 条，工具已落盘 3 条。报告第 3 条另需工具第 8 条。",
                "归档只有工具前 4 条和分析前 4 条。能否恢复目标？最少要读取哪些记录？")
    plan = policy.plan_prefix_fetch
    if plan is None:
        raise ValueError("需要 LAB-422")
    durable = {"tools": 3, "analysis": 1, "report": 3}
    ceiling = {"tools": 4, "analysis": 4, "report": 3}
    edges = (*checkpoint_edges(), Dependency("report", 3, "tools", 8))
    if plan(durable.copy(), ceiling.copy(), {"report": 3}, edges) is not None:
        raise ValueError("报告第 3 条所需的工具记录已超出归档范围")
    spans = plan(durable.copy(), ceiling.copy(), {"report": 2}, edges)
    if spans != (("analysis", 2, 3), ("tools", 4, 4)):
        raise ValueError("请检查分析前缀的间接依赖，避免多读无关后缀")
    lines = ("只需补读分析第 2 至 3 条和工具第 4 条。",)
    if case == "checkpoint-fetch-flow":
        if policy.consistent_prefixes is None:
            raise ValueError("需要 LAB-421")
        for stream, _, end in spans:
            durable[stream] = end
        if policy.consistent_prefixes(durable, edges) != {"tools": 4, "analysis": 3, "report": 2}:
            raise ValueError("补读后仍须隔离报告第 3 条")
        return (*lines, "目标报告已可恢复。第 3 条虽然在本地，仍缺少上游证据。")
    return lines


def gap_scene(policy, case):
    if case == "checkpoint-gap-demo":
        return ("报告第 2 条需要分析第 3 条。分析第 2 条需要工具第 4 条，归档只到工具第 3 条。",
                "报告第 3 条另需工具第 8 条。只恢复前两条报告时，应该引用哪几条依赖？")
    explain = policy.explain_prefix_gap
    if explain is None:
        raise ValueError("需要 LAB-423")
    edges = (*checkpoint_edges(), Dependency("report", 3, "tools", 8))
    ceiling = {"tools": 3, "analysis": 4, "report": 3}
    target = {"report": 2}
    if case == "checkpoint-gap-flow":
        plan = policy.plan_prefix_fetch
        if plan is None:
            raise ValueError("需要 LAB-422")
        local = {"tools": 3, "analysis": 1, "report": 3}
        if plan(local, ceiling.copy(), target.copy(), edges) is not None:
            raise ValueError("工具第 4 条无法补齐，不能给出部分计划")
    chain = explain(ceiling.copy(), target, edges)
    if chain != (0, 1):
        raise ValueError("目标只要求报告前两条，请从分析前缀追到真正缺失的工具记录")
    if explain(ceiling.copy(), {"report": 3}, edges) != (3,):
        raise ValueError("扩大目标后，已有更短的直接阻断证据")
    if explain({**ceiling, "tools": 4}, {"report": 2}, edges) is not None:
        raise ValueError("归档补齐后，原目标已无缺口")
    return ("恢复前两条报告受阻。报告第 2 条需要分析前 3 条，其中第 2 条需要工具第 4 条。",
            "扩大目标到第 3 条后，可直接指出它需要工具第 8 条。")


def batch_scene(policy, case):
    if case == "checkpoint-batch-demo":
        return ("预算最多补读 3 条。恢复报告前两条需分析第 2、3 条和工具第 4 条。",
                "恢复分析前两条需分析第 2 条和工具第 4 条。报告第 3 条缺档。",
                "哪些目标能一起完成？若预算减到 2 条呢？")
    select = policy.select_recovery_targets
    if select is None:
        raise ValueError("需要 LAB-424")
    plans = {"report": (("analysis", 2, 3), ("tools", 4, 4)),
             "analysis": (("analysis", 2, 2), ("tools", 4, 4)),
             "latest": None, "preview": ()}
    if case == "checkpoint-batch-flow":
        plan = policy.plan_prefix_fetch
        if plan is None:
            raise ValueError("需要 LAB-422")
        local = {"tools": 3, "analysis": 1, "report": 3}
        cap = {"tools": 4, "analysis": 4, "report": 3}
        edges = (*checkpoint_edges(), Dependency("report", 3, "tools", 8))
        targets = {"report": {"report": 2}, "analysis": {"analysis": 2},
                   "latest": {"report": 3}, "preview": {"report": 1}}
        computed = {key: plan(local.copy(), cap.copy(), goal, edges) for key, goal in targets.items()}
        if computed != plans:
            raise ValueError("请先核对各目标的补读计划，区分缺档和本地可读")
        plans = computed
    values = {"report": 5, "analysis": 3, "latest": 20, "preview": 1}
    if select(plans.copy(), values.copy(), 3) != ("analysis", "preview", "report"):
        raise ValueError("同一条记录可以服务多个目标，只占一次预算")
    if select(plans.copy(), values.copy(), 2) != ("analysis", "preview"):
        raise ValueError("预算缩减后仍可保留本地预览和分析")
    return ("补读 3 条可同时恢复报告、分析和预览。预算减到 2 条仍能恢复分析和预览。",
            "最新报告缺档，增加预算也无法补齐。")


def replay_scene(policy, case):
    if case == "checkpoint-replay-demo":
        return ("已应用工具前 3 条、分析第 1 条。还需回放工具第 4 条、分析第 2 至 3 条、报告前 2 条。",
                "分析第 2 条等工具第 4 条。报告前两条分别等工具第 1 条、分析第 3 条。",
                "各流只在轮末共享进度。首轮能并行做哪些工作？分析两条能否放在同一轮？")
    schedule = policy.schedule_prefix_replay
    if schedule is None:
        raise ValueError("需要 LAB-425")
    edges = (*checkpoint_edges(), Dependency("report", 3, "tools", 8))
    start = {"tools": 3, "analysis": 1, "report": 0}
    end = {"tools": 4, "analysis": 3, "report": 2}
    if case == "checkpoint-replay-flow":
        recover = policy.consistent_prefixes
        if recover is None:
            raise ValueError("需要 LAB-421")
        ready = recover({**end, "report": 3}, edges)
        if ready != end:
            raise ValueError("先隔离缺少工具第 8 条的报告后缀")
        end = ready
    rounds = schedule(start, end, edges)
    if rounds != ((("report", 1, 1), ("tools", 4, 4)),
                  (("analysis", 2, 3),), (("report", 2, 2),)):
        raise ValueError("检查轮初可见进度，每条流应连续处理到首个阻塞点")
    return ("首轮并行回放报告第 1 条和工具第 4 条。第二轮连续回放两条分析。",
            "第三轮回放报告第 2 条。回放只重建上下文，不重新调用工具。")


def seal_scene(policy, case):
    if case == "checkpoint-seal-demo":
        return ("首轮需回放报告第 1 条和工具第 4 条。报告已完成，工具任务已从尝试 1 切到尝试 2。",
                "尝试 1 的成功回执现在才到。能否推进任一条流的可见位置？")
    seal = policy.seal_replay_round
    if seal is None:
        raise ValueError("需要 LAB-426")
    start = {"tools": 3, "analysis": 1, "report": 0}
    spans = (("report", 1, 1), ("tools", 4, 4))
    if case == "checkpoint-seal-flow":
        schedule = policy.schedule_prefix_replay
        if schedule is None:
            raise ValueError("需要 LAB-425")
        end = {"tools": 4, "analysis": 3, "report": 2}
        rounds = schedule(start.copy(), end, checkpoint_edges())
        if not rounds or rounds[0] != spans:
            raise ValueError("首轮应并行回放工具和报告")
        spans = rounds[0]
    attempts = {"report": 1, "tools": 2}
    early = (("report", 1, 1, 1), ("tools", 1, 4, 4))
    if seal(start.copy(), spans, attempts.copy(), early) != ("wait", start):
        raise ValueError("旧尝试不能补位，等待期间所有流都应保留轮初位置")
    complete = (*early, ("tools", 2, 4, 4))
    if seal(start.copy(), spans, attempts.copy(), complete) != ("sealed", {**start, "tools": 4, "report": 1}):
        raise ValueError("本轮回执齐全后，工具与报告应一起推进")
    return ("迟到的旧回执未生效。工具尝试 2 完成后，报告和工具同时可见，分析位置不变。",)


def lease_scene(policy, case):
    if case == "checkpoint-lease-demo":
        return ("工具流本轮回放第 4 至 10 条。当前尝试已完成 4 至 5 和 9 至 10，6 至 8 已派发。",
                "派发租约在时刻 20 到期。时刻 19 没有可派发的任务，能提交整轮吗？")
    pending = policy.pending_replay_spans
    if pending is None:
        raise ValueError("需要 LAB-427")
    spans = (("tools", 4, 10),)
    attempts = {"tools": 2}
    receipts = (("tools", 2, 4, 5), ("tools", 2, 9, 10), ("tools", 1, 6, 8))
    leases = (("tools", 2, 6, 8, 20),)
    if pending(spans, attempts.copy(), receipts, leases, 19) != ():
        raise ValueError("租约有效时不要重复派发")
    missing = pending(spans, attempts.copy(), receipts, leases, 20)
    if missing != (("tools", 6, 8),):
        raise ValueError("租约到期立即释放，旧尝试的回执不能补位")
    if case == "checkpoint-lease-flow":
        seal = policy.seal_replay_round
        if seal is None:
            raise ValueError("需要 LAB-426")
        start = {"tools": 3}
        if seal(start.copy(), spans, attempts.copy(), receipts) != ("wait", start):
            raise ValueError("已派发不代表已完成")
        finished = tuple((key, attempts[key], low, high) for key, low, high in missing)
        if seal(start.copy(), spans, attempts.copy(), receipts + finished) != ("sealed", {"tools": 10}):
            raise ValueError("补齐当前尝试的回执后才能提交整轮")
        return ("时刻 19 无需派发，整轮仍等待。时刻 20 重新派发 6 至 8，收到成功回执后推进到 10。",)
    return ("时刻 19 无需派发。时刻 20 租约到期，只补派第 6 至 8 条。",)


def wake_scene(policy, case):
    if case == "checkpoint-wake-demo":
        return ("当前时刻 10，工具流第 1 至 8 条中前两条已完成。第 3 至 8 条的租约在 12 到期。",
                "第 3 至 5 条另有租约到 20，第 6 至 8 条另有租约到 16。最早何时有任务可补派？")
    wake = policy.next_replay_wakeup
    if wake is None:
        raise ValueError("需要 LAB-428")
    spans = (("tools", 1, 8),)
    receipts = (("tools", 2, 1, 2),)
    leases = (("tools", 2, 3, 8, 12), ("tools", 2, 3, 5, 20),
              ("tools", 2, 6, 8, 16), ("tools", 1, 1, 8, 30))
    args = (spans, {"tools": 2}, receipts, leases)
    when = wake(*args, 10)
    if when != 16:
        raise ValueError("时刻 12 仍有其他租约覆盖，请逐段检查最后到期的有效租约")
    if case == "checkpoint-wake-flow":
        pending = policy.pending_replay_spans
        if pending is None:
            raise ValueError("需要 LAB-427")
        if pending(*args, when - 1) != () or pending(*args, when) != (("tools", 6, 8),):
            raise ValueError("请核对唤醒前一刻和到期时刻的待派发区间")
    updated = (*receipts, ("tools", 2, 6, 8))
    if wake(spans, {"tools": 2}, updated, leases, 11) != 20:
        raise ValueError("新回执已覆盖第 6 至 8 条，应重新计算定时器")
    return ("原定时器应设在 16。若时刻 11 收到第 6 至 8 条的成功回执，则改到 20。",)


def play(policy, case):
    if case.startswith("checkpoint-wake-"):
        return wake_scene(policy, case)
    if case.startswith("checkpoint-lease-"):
        return lease_scene(policy, case)
    if case.startswith("checkpoint-seal-"):
        return seal_scene(policy, case)
    if case.startswith("checkpoint-replay-"):
        return replay_scene(policy, case)
    if case.startswith("checkpoint-batch-"):
        return batch_scene(policy, case)
    if case.startswith("checkpoint-gap-"):
        return gap_scene(policy, case)
    if case.startswith("checkpoint-fetch-"):
        return fetch_scene(policy, case)
    if case == "checkpoint-demo":
        return ("工具、分析、报告三条流分别落盘到第 3、4、3 条。",
                "分析第 2 条依赖工具第 4 条，报告第 2 条依赖分析第 3 条。",
                "报告第 1 条只依赖工具第 1 条。重启后每条流最多能读到哪里？")
    recover = policy.consistent_prefixes
    if recover is None:
        raise ValueError("需要 LAB-421")
    edges = checkpoint_edges()
    before = recover({"tools": 3, "analysis": 4, "report": 3}, edges)
    if before != {"tools": 3, "analysis": 1, "report": 1}:
        raise ValueError("分析回退后要重新检查报告，不能留下依赖缺失的后缀")
    lines = ("恢复工具 3 条、分析 1 条、报告 1 条。其余记录仍保留在原日志中。",)
    if case == "checkpoint-catchup":
        after = recover({"tools": 4, "analysis": 4, "report": 3}, edges)
        if after != {"tools": 4, "analysis": 4, "report": 3}:
            raise ValueError("工具日志补齐后，请从原始落盘位置重新计算")
        return (*lines, "工具第 4 条落盘后，分析和报告都能完整恢复。")
    return lines
