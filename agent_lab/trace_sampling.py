"""订单服务离线样本。一次调用可能被采集器重复投递。"""

from dataclasses import dataclass
from fractions import Fraction


@dataclass(frozen=True)
class SampledCall:
    trace_id: str
    slow: bool
    inclusion: Fraction


@dataclass(frozen=True)
class SamplingRange:
    trace_id: str
    slow: bool
    low: Fraction
    high: Fraction


CASES = {"sampling-demo": (), "sampling-tail": (405,), "sampling-replay": (405,),
         "sampling-impact-demo": (), "sampling-impact-single": (406,),
         "sampling-impact-flow": (405, 406),
         "sampling-size-demo": (), "sampling-size-compare": (407,),
         "sampling-size-flow": (405, 407),
         "sampling-range-demo": (), "sampling-range-alert": (408,),
         "sampling-range-flow": (405, 408),
         "sampling-shared-demo": (), "sampling-shared-alert": (409,),
         "sampling-shared-flow": (408, 409),
         "sampling-flip-demo": (), "sampling-flip-edge": (410,),
         "sampling-flip-flow": (409, 410),
         "sampling-audit-demo": (), "sampling-audit-drop": (411,),
         "sampling-audit-flow": (410, 411),
         "sampling-budget-demo": (), "sampling-budget-plan": (412,),
         "sampling-budget-flow": (409, 412),
         "sampling-support-demo": (), "sampling-support-gap": (413,),
         "sampling-support-flow": (409, 413),
         "sampling-snapshot-demo": (), "sampling-snapshot-split": (414,),
         "sampling-snapshot-flow": (413, 414),
         "sampling-domain-demo": (), "sampling-domain-rematch": (415,),
         "sampling-domain-flow": (414, 415),
         "sampling-proof-demo": (), "sampling-proof-gap": (416,),
         "sampling-proof-flow": (415, 416),
         "sampling-repair-demo": (), "sampling-repair-chain": (417,),
         "sampling-repair-flow": (416, 417),
         "sampling-commit-demo": (), "sampling-commit-race": (418,),
         "sampling-commit-flow": (417, 418),
         "sampling-timeout-demo": (), "sampling-timeout-lag": (419,),
         "sampling-timeout-flow": (418, 419),
         "sampling-report-demo": (), "sampling-report-redact": (420,),
         "sampling-report-flow": (416, 417, 418, 419, 420)}


def order_samples():
    return (SampledCall("s1", True, Fraction(1)),
            SampledCall("s2", True, Fraction(1)),
            SampledCall("f1", False, Fraction(1, 8)))


def impact_scene(policy, case):
    if case == "sampling-impact-demo":
        return ("两个慢请求 s1、s2 各权重 1，普通请求 f1 权重 8，f1 又投递了一次。",
                "如果一条独立轨迹失效，移除哪个编号会让加权慢请求占比变化最大？")
    if policy.most_influential_call is None:
        raise ValueError("需要 LAB-406")
    rows = order_samples()
    replay = (*rows, rows[-1])
    result = policy.most_influential_call(replay)
    if result != ("f1", Fraction(1), Fraction(4, 5)):
        raise ValueError("请按独立请求移除全部副本，再比较占比的绝对变化")
    key, revised, change = result
    if case == "sampling-impact-flow":
        estimate = policy.estimate_slow_share
        if estimate is None:
            raise ValueError("需要 LAB-405")
        original = estimate(replay)
        remaining = estimate(tuple(row for row in replay if row.trace_id != key))
        if original != Fraction(1, 5) or remaining != revised:
            raise ValueError("LAB-405 复算与敏感性分析不一致")
    return (f"假设移除 {key}，估计从 1/5 变为 {revised}，绝对变化为 {change}。",
            "结果对单条轨迹敏感。先核验采样记录，保留原始证据。")


def size_scene(policy, case):
    if case == "sampling-size-demo":
        return ("甲批慢请求权重为 1、1，普通请求权重为 8。乙批慢请求权重为 2，普通请求权重为 4、4。",
                "两批各有三个独立请求，加权慢请求占比均为 1/5。哪批权重更集中？")
    size = policy.effective_sample_size
    if size is None:
        raise ValueError("需要 LAB-407")
    first = order_samples()
    second = (SampledCall("s3", True, Fraction(1, 2)),
              SampledCall("f2", False, Fraction(1, 4)),
              SampledCall("f3", False, Fraction(1, 4)))
    batches = ((*first, first[-1]), second)
    if case == "sampling-size-flow":
        estimate = policy.estimate_slow_share
        if estimate is None:
            raise ValueError("需要 LAB-405")
        if any(estimate(rows) != Fraction(1, 5) for rows in batches):
            raise ValueError("先复核两批慢请求的加权占比")
    a, b = (size(rows) for rows in batches)
    if (a, b) != (Fraction(50, 33), Fraction(25, 9)):
        raise ValueError("检查重复投递，以及平方和与和的平方")
    return (f"甲批有效样本量为 {a}，乙批为 {b}。甲批的权重更集中。",
            "两批加权慢请求占比均为 1/5。仅凭权重分布无法断定哪批更接近真实占比。")


def range_scene(policy, case):
    if case == "sampling-range-demo":
        return ("慢请求 s1 的入样概率在 [1/2, 1]，慢请求 s2 为 1，普通请求 f1 在 [1/8, 1/4]。",
                "配置可独立变化。加权慢请求占比是否一定达到告警阈值 1/3？")
    if policy.bound_slow_share is None:
        raise ValueError("需要 LAB-408")
    rows = (SamplingRange("s1", True, Fraction(1, 2), Fraction(1)),
            SamplingRange("s2", True, Fraction(1), Fraction(1)),
            SamplingRange("f1", False, Fraction(1, 8), Fraction(1, 4)))
    bounds = policy.bound_slow_share(rows)
    if bounds != (Fraction(1, 5), Fraction(3, 7)):
        raise ValueError("请检查慢请求权重变化时，分子与分母是否同步变化")
    if case == "sampling-range-flow":
        estimate = policy.estimate_slow_share
        if estimate is None:
            raise ValueError("需要 LAB-405")
        other = (SampledCall("s1", True, Fraction(1, 2)),
                 SampledCall("s2", True, Fraction(1)),
                 SampledCall("f1", False, Fraction(1, 4)))
        if (estimate(order_samples()), estimate(other)) != bounds:
            raise ValueError("LAB-405 的两组配置未能复现上下界")
    low, high = bounds
    return (f"加权估计从 {low} 到 {high}，跨过告警阈值 1/3。",
            "请先核实采样配置。这个范围只反映配置变化，未计入抽样误差。")


def shared_scene(policy, case):
    if case == "sampling-shared-demo":
        return ("实例 A 有一慢一快，共用入样概率 [1/4, 1]。实例 B 有一条普通请求，必定入样。",
                "加权慢请求占比达到 1/3 就告警。能让 A 的两条轨迹分别取不同的概率吗？")
    classify = policy.classify_shared_sampling
    if classify is None:
        raise ValueError("需要 LAB-409")
    rows = (("A", SamplingRange("s1", True, Fraction(1, 4), Fraction(1))),
            ("A", SamplingRange("f1", False, Fraction(1, 4), Fraction(1))),
            ("B", SamplingRange("f2", False, Fraction(1), Fraction(1))))
    lines = []
    if case == "sampling-shared-flow":
        if policy.bound_slow_share is None:
            raise ValueError("需要 LAB-408")
        independent = policy.bound_slow_share(tuple(row for _, row in rows))
        if independent != (Fraction(1, 6), Fraction(2, 3)):
            raise ValueError("先复核假设各轨迹独立选取概率时的范围")
        lines.append("允许各轨迹独立选取概率时，估计范围为 [1/6, 2/3]，跨过 1/3。")
    for threshold, expected in ((Fraction(1, 3), "always"), (Fraction(4, 9), "mixed"),
                                (Fraction(1, 2), "never")):
        if classify(rows, threshold) != expected:
            raise ValueError(f"请检查共享概率约束与阈值 {threshold} 的等号归属")
    return (*lines, "同实例共用概率时，估计必达 1/3，可能达到 4/9，无法达到 1/2。")


def flip_scene(policy, case):
    if case == "sampling-flip-demo":
        return ("A、B 各有一个慢请求，入样概率均可在 [1/2, 1] 中选取。C 的普通请求固定为 1/4。",
                "占比达到一半就告警。A、B 同为 1 或同为 1/2 时，各要改几个实例才能翻转判断？")
    flip = policy.flip_sampling_alert
    if flip is None:
        raise ValueError("需要 LAB-410")
    one, half, quarter = Fraction(1), Fraction(1, 2), Fraction(1, 4)
    rows = (("B", SamplingRange("s2", True, half, one)),
            ("A", SamplingRange("s1", True, half, one)),
            ("C", SamplingRange("f1", False, quarter, quarter)))
    if case == "sampling-flip-flow":
        if policy.classify_shared_sampling is None:
            raise ValueError("需要 LAB-409")
        if policy.classify_shared_sampling(rows, half) != "mixed":
            raise ValueError("先确认两种告警结果都可达到")
    base = {"A": one, "B": one, "C": quarter}
    changes = flip(rows, half, base)
    if changes != (("A", half), ("B", half)):
        raise ValueError("检查达到阈值所需的实例数量和同分顺序")
    if flip(rows, half, {**base, **dict(changes)}) != (("A", one),):
        raise ValueError("从恰好告警回到严格低于阈值时，只需一个实例")
    return ("从未触发到恰好触发要改两个实例，反向只需一个。",
            "这是配置敏感性分析，未修改采集器。")


def audit_scene(policy, case):
    if case == "sampling-audit-demo":
        return ("三个慢请求 A、B、C 当前权重各为 1，普通请求 D 权重固定为 5。达到一半就告警。",
                "方案一把 A、B 权重各调到 2，方案二只把 C 调到 3。方案一能删掉其中一项吗？")
    audit = policy.audit_sampling_flip
    if audit is None:
        raise ValueError("需要 LAB-411")
    one, half, third, fifth = map(Fraction, ("1", "1/2", "1/3", "1/5"))
    rows = (("A", SamplingRange("s1", True, half, one)),
            ("B", SamplingRange("s2", True, half, one)),
            ("C", SamplingRange("s3", True, third, one)),
            ("D", SamplingRange("f1", False, fifth, fifth)))
    base = {"A": one, "B": one, "C": one, "D": fifth}
    pair = (("A", half), ("B", half))
    if audit(rows, half, base.copy(), pair) != "irreducible":
        raise ValueError("单独撤销 A 或 B 后，请重新判断是否仍然告警")
    if audit(rows, half, base.copy(), (*pair, ("C", third))) != "redundant":
        raise ValueError("检查三项变更中是否有可以撤销的项")
    if case == "sampling-audit-flow":
        if policy.flip_sampling_alert is None:
            raise ValueError("需要 LAB-410")
        best = policy.flip_sampling_alert(rows, half, base.copy())
        if best != (("C", third),) or audit(rows, half, base.copy(), best) != "irreducible":
            raise ValueError("请复核只改变 C 的方案")
        return ("两个方案都无法再删减。只改 C 用了一个实例，比同时改 A、B 更少。",)
    return ("A、B 两项缺一不可。若再加上 C，方案就有冗余。",)


def budget_scene(policy, case):
    if case == "sampling-budget-demo":
        return ("只读预算为 4。查 A 花 3，能消除 4 个单位的告警差额宽度。",
                "查 B、C 各花 2，各消除 5/2。优先选单位成本收益最高的实例会怎样？")
    if policy.plan_sampling_reads is None:
        raise ValueError("需要 LAB-412")
    one, half, sixth = Fraction(1), Fraction(1, 2), Fraction(1, 6)
    rows = (("A", SamplingRange("s1", True, Fraction(1, 9), one)),
            ("B", SamplingRange("s2", True, sixth, one)),
            ("C", SamplingRange("f1", False, sixth, one)),
            ("D", SamplingRange("f2", False, Fraction(1, 4), Fraction(1, 4))))
    selected = policy.plan_sampling_reads(rows, half, {"A": 3, "B": 2, "C": 2}, 4)
    if selected != ("B", "C"):
        raise ValueError("请比较预算内的组合收益，单次读取不能重复计入")
    lines = ("读取 B、C 共花 4，消除 5 个单位的差额宽度。",)
    if case == "sampling-budget-flow":
        classify = policy.classify_shared_sampling
        if classify is None:
            raise ValueError("需要 LAB-409")
        receipts = {"B": sixth, "C": one}
        updated = tuple((key, SamplingRange(row.trace_id, row.slow, receipts[key], receipts[key]))
                        if key in selected else (key, row) for key, row in rows)
        if classify(rows, half) != "mixed" or classify(updated, half) != "always":
            raise ValueError("复核读取前后的告警状态，未查询的 A 仍可变化")
        return (*lines, "模拟回执显示 B 为 1/6、C 为 1。此时无论 A 如何取值，都会触发告警。")
    return lines


def support_scene(policy, case):
    if case == "sampling-support-demo":
        return ("实例 C 的概率在 [1/6, 1]。副本 r1 支持整个范围，r2 只支持 1/6，r3 只支持 1。",
                "至少两个副本支持才采信。r1 重发一次后，能采信 1/2 吗？")
    support = policy.supported_sampling_ranges
    if support is None:
        raise ValueError("需要 LAB-413")
    one, sixth = Fraction(1), Fraction(1, 6)
    reports = (("r1", sixth, one), ("r2", sixth, sixth), ("r3", one, one))
    ranges = support((sixth, one), (*reports, reports[0]), 2)
    if ranges != ((sixth, sixth), (one, one)):
        raise ValueError("检查副本去重和孤立端点，不要填平中间的空档")
    lines = ("C 只有 1/6 和 1 得到足够支持，1/2 仅有一个副本支持。",)
    if case == "sampling-support-flow":
        classify = policy.classify_shared_sampling
        if classify is None:
            raise ValueError("需要 LAB-409")
        fixed = (("A", SamplingRange("s1", True, Fraction(1, 9), one)),
                 ("B", SamplingRange("s2", True, sixth, sixth)),
                 ("D", SamplingRange("f2", False, Fraction(1, 4), Fraction(1, 4))))
        decisions = []
        for low, high in ranges:
            rows = (*fixed, ("C", SamplingRange("f1", False, low, high)))
            decisions.append(classify(rows, Fraction(1, 2)))
        if decisions != ["mixed", "always"]:
            raise ValueError("请分别复核两个候选下的告警，A 的采样配置仍然未知")
        return (*lines, "C 为 1 时必然告警，为 1/6 时还取决于 A。暂时不能断言必然告警。")
    return lines


def snapshot_scene(policy, case):
    if case == "sampling-snapshot-demo":
        return ("版本 7 中，r1、r2 支持 B 的概率为 1/6，r2、r3 支持 C 的概率为 1。",
                "工单要求两个副本各自支持整份配置。r1 对 C 的回执来自版本 6，足够吗？")
    witness = policy.witness_sampling_snapshot
    if witness is None:
        raise ValueError("需要 LAB-414")
    sixth, one = Fraction(1, 6), Fraction(1)
    target = {"B": sixth, "C": one}
    reports = ((7, "r1", "B", sixth, sixth), (7, "r2", "B", sixth, sixth),
               (7, "r2", "C", one, one), (7, "r3", "C", one, one),
               (6, "r1", "C", one, one))
    if case == "sampling-snapshot-flow":
        support = policy.supported_sampling_ranges
        if support is None:
            raise ValueError("需要 LAB-413")
        for key, p in target.items():
            rows = tuple((replica, low, high) for rev, replica, k, low, high in reports
                         if rev == 7 and k == key)
            if support((sixth, one), rows, 2) != ((p, p),):
                raise ValueError(f"先复核实例 {key} 的单项支持范围")
    if witness(target, 7, reports, 2) is not None:
        raise ValueError("单项票数足够，整份快照却只有 r2 支持")
    updated = (*reports, (7, "r1", "C", one, one))
    if witness(target, 7, updated, 2) != ("r1", "r2"):
        raise ValueError("请核对新到回执的版本和共同支持者")
    return ("起初只有 r2 支持整份配置。补到版本 7 的回执后，可同时引用 r1 和 r2。",)


def domain_scene(policy, case):
    if case == "sampling-domain-demo":
        return ("r1 来自东区采集器 X，r2 来自东区采集器 Y，r3 来自西区采集器 X。",
                "工单要求引用的副本既不能同区，也不能共享采集器。先选 r1 会怎样？")
    count = policy.independent_witness_count
    if count is None:
        raise ValueError("需要 LAB-415")
    domains = {"r1": ("east", "X"), "r2": ("east", "Y"), "r3": ("west", "X")}
    candidates = tuple(domains)
    if case == "sampling-domain-flow":
        witness = policy.witness_sampling_snapshot
        if witness is None:
            raise ValueError("需要 LAB-414")
        target = {"B": Fraction(1, 6), "C": Fraction(1)}
        reports = tuple((7, replica, key, p, p) for replica in domains for key, p in target.items())
        confirmed = witness(target, 7, reports, 3)
        if confirmed != candidates:
            raise ValueError("先确认三个副本都支持同一版本的完整快照")
        candidates = confirmed
    if count(candidates[:2], domains) != 1:
        raise ValueError("前两个副本来自同一区域，不能同时计入")
    if count(candidates, domains) != 2:
        raise ValueError("尝试重新安排东区的采集器，给西区留出选择")
    return ("只看前两个副本最多计一份。加入 r3 后，r2 与 r3 可同时计入。",
            "这只能保证已登记的区域和采集器不同，无法排除其他共同依赖。")


def proof_scene(policy, case):
    if case == "sampling-proof-demo":
        return ("东区有 r1 接 X、r2 接 Y、r3 接 Z。西区 r4 和北区 r5 都接 X。",
                "模型选了 r2 和 r4。只检查这两条引用，能证明第三条独立引用不存在吗？")
    verify = policy.verify_witness_certificate
    if verify is None:
        raise ValueError("需要 LAB-416")
    domains = {"r1": ("east", "X"), "r2": ("east", "Y"), "r3": ("east", "Z"),
               "r4": ("west", "X"), "r5": ("north", "X")}
    candidates = tuple(domains)
    chosen = ("r2", "r4")
    partial = (("collector", "Y"), ("collector", "X"))
    complete = (("region", "east"), ("collector", "X"))
    if verify(candidates, domains, chosen, partial) is not False:
        raise ValueError("两项覆盖了已选引用，却漏掉候选 r3")
    if verify(candidates, domains, chosen, complete) is not True:
        raise ValueError("东区与采集器 X 合起来覆盖所有候选")
    if case == "sampling-proof-flow":
        count = policy.independent_witness_count
        if count is None:
            raise ValueError("需要 LAB-415")
        if count(candidates, domains) != len(chosen):
            raise ValueError("最大匹配数量与已核验的上下界不一致")
    return ("r2 和 r4 可以同时引用。所有候选都在东区或使用 X，每类最多选一条。",
            "两条引用可行，三条无法同时独立。")


def repair_scene(policy, case):
    if case == "sampling-repair-demo":
        return ("引用 east-X 已撤销，仍引用 west-Y 和 north-Z。可替补的只有 east-Y 和 west-X。",
                "没有可直接加入的副本。怎样重新安排引用，恢复三份独立证据？")
    repair = policy.repair_witness_path
    if repair is None:
        raise ValueError("需要 LAB-417")
    domains = {"old": ("east", "X"), "keep": ("north", "Z"), "busy": ("west", "Y"),
               "a": ("east", "Y"), "b": ("west", "X")}
    live = ("keep", "busy", "a", "b")
    chosen = ("keep", "busy")
    if repair(live[:-1], domains, chosen) is not None:
        raise ValueError("尚缺 west-X，登记表中的 old 已经撤销")
    path = repair(live, domains, chosen)
    if path != ("a", "busy", "b"):
        raise ValueError("从空闲区域出发，交替使用替补和当前引用")
    if case == "sampling-repair-flow":
        verify = policy.verify_witness_certificate
        if verify is None:
            raise ValueError("需要 LAB-416")
        restored = tuple(sorted(set(chosen).symmetric_difference(path)))
        cover = tuple(("region", region) for region in ("east", "west", "north"))
        if verify(live, domains, restored, cover) is not True:
            raise ValueError("复核替换后的独立引用和区域覆盖")
    return ("保留 north-Z，将 west-Y 替换为 east-Y 和 west-X。恢复三份独立证据。",)


def commit_scene(policy, case):
    if case == "sampling-commit-demo":
        return ("在版本 7 上计划用 a、b 替换 busy。另一个任务先改动引用，又恢复原编号，版本已到 9。",
                "编号看起来一样，旧方案还能提交吗？若版本未变但 b 的授权已撤销呢？")
    apply_repair = policy.apply_witness_repair
    if apply_repair is None:
        raise ValueError("需要 LAB-418")
    domains = {"keep": ("north", "Z"), "busy": ("west", "Y"),
               "a": ("east", "Y"), "b": ("west", "X")}
    live = tuple(domains)
    chosen = ("busy", "keep")
    path = ("a", "busy", "b")
    if case == "sampling-commit-flow":
        if policy.repair_witness_path is None:
            raise ValueError("需要 LAB-417")
        path = policy.repair_witness_path(live, domains, chosen)
        if path != ("a", "busy", "b"):
            raise ValueError("请先核对增广路径")
    if apply_repair(7, 9, live, domains, chosen, path) != ("stale", 9, chosen):
        raise ValueError("引用编号恢复也不能复用旧版本")
    if apply_repair(7, 7, live[:-1], domains, chosen, path) != ("invalid", 7, chosen):
        raise ValueError("末项撤销时不得先删除 busy")
    if apply_repair(7, 7, live, domains, chosen, path) != ("applied", 8, ("a", "b", "keep")):
        raise ValueError("完整替换成功时版本只递增一次")
    return ("三个独立回放中，旧版本和授权撤销均保留原状态。仅有效方案一次更新到版本 8。",)


def timeout_scene(policy, case):
    if case == "sampling-timeout-demo":
        return ("请求 op7 预期从版本 7 写到 8，响应超时。当前版本已到 9，日志只同步到 7。",
                "等日志追上后，如何区分 op7 曾成功、其他请求抢先提交和记录已过期？")
    reconcile = policy.reconcile_repair_timeout
    if reconcile is None:
        raise ValueError("需要 LAB-419")
    path = ("a", "busy", "b")
    revision = 8
    if case == "sampling-timeout-flow":
        if policy.apply_witness_repair is None:
            raise ValueError("需要 LAB-418")
        domains = {"busy": ("west", "Y"), "a": ("east", "Y"), "b": ("west", "X")}
        result = policy.apply_witness_repair(7, 7, tuple(domains), domains, ("busy",), path)
        if result != ("applied", 8, ("a", "b")):
            raise ValueError("先确认服务端完成了一次原子替换")
        revision = result[1]
    request = ("op7", 7, path)
    own = (revision, "op7", path)
    later = (9, "op9", ("extra",))
    for start, end, entries, expected in (
        (7, 7, ((7, "op6", ("busy",)),), "wait"),
        (8, 9, (later, own), "applied"),
        (9, 9, (later,), "unknown"),
        (8, 9, ((8, "other", path), later), "superseded"),
    ):
        if reconcile(request, 9, start, end, entries) != expected:
            raise ValueError(f"请复核日志窗口 [{start}, {end}] 与第 8 版的请求身份")
    return ("日志落后时等待。第 8 版可证明原请求曾成功，即使当前已是第 9 版。",
            "若第 8 版已清理则结果未知。相同路径由其他请求写入时，旧计划已失效。")


def report_scene(policy, case):
    if case == "sampling-report-demo":
        return ("日志证实版本 8 修复成功。此时工单已到版本 9，旧引用 b 的查看权限也被撤销。",
                "能否说修复曾经成功？还能否列出旧引用，或声称当前证据已恢复？")
    summarize = policy.summarize_witness_repair
    if summarize is None:
        raise ValueError("需要 LAB-420")
    refs = ("a", "b", "keep")
    revision, outcome, verified = 8, "applied", True
    if case == "sampling-report-flow":
        if None in (policy.repair_witness_path, policy.apply_witness_repair,
                    policy.reconcile_repair_timeout, policy.verify_witness_certificate):
            raise ValueError("需要 LAB-416 至 LAB-419")
        domains = {"keep": ("north", "Z"), "busy": ("west", "Y"),
                   "a": ("east", "Y"), "b": ("west", "X")}
        live, chosen = tuple(domains), ("busy", "keep")
        path = policy.repair_witness_path(live, domains, chosen)
        if path != ("a", "busy", "b"):
            raise ValueError("LAB-417 未找到预期替换路径")
        result = policy.apply_witness_repair(7, 7, live, domains, chosen, path)
        if result != ("applied", 8, refs):
            raise ValueError("LAB-418 修复后的快照不一致")
        _, revision, refs = result
        request = ("op7", 7, path)
        log = ((revision, "op7", path),)
        outcome = policy.reconcile_repair_timeout(request, revision, revision, revision, log)
        if outcome != "applied":
            raise ValueError("LAB-419 尚未确认提交，暂停生成报告")
        cover = tuple(("region", name) for name in ("north", "west", "east"))
        verified = policy.verify_witness_certificate(live, domains, refs, cover)
        if verified is not True:
            raise ValueError("LAB-416 修复后的引用未通过核验")
    visible = frozenset(refs)
    for current, access, expected in (
        (revision, visible, ("current", refs)),
        (revision + 1, visible, ("historical", ())),
        (revision, visible - {"b"}, ("redacted", ())),
        (revision + 1, visible - {"b"}, ("redacted", ())),
    ):
        if summarize(outcome, revision, current, refs, verified, access) != expected:
            raise ValueError("核对报告版本与查看权限，禁止泄露旧引用或部分引用")
    return ("回放通过。只有当前版本且全部引用可见时，才能列出已核验的引用。",
            "版本更新后只能说明历史结果。权限撤销时隐藏整组引用。未发送报告。")


def play(policy, case):
    if case.startswith("sampling-report-"):
        return report_scene(policy, case)
    if case.startswith("sampling-timeout-"):
        return timeout_scene(policy, case)
    if case.startswith("sampling-commit-"):
        return commit_scene(policy, case)
    if case.startswith("sampling-repair-"):
        return repair_scene(policy, case)
    if case.startswith("sampling-proof-"):
        return proof_scene(policy, case)
    if case.startswith("sampling-domain-"):
        return domain_scene(policy, case)
    if case.startswith("sampling-snapshot-"):
        return snapshot_scene(policy, case)
    if case.startswith("sampling-support-"):
        return support_scene(policy, case)
    if case.startswith("sampling-budget-"):
        return budget_scene(policy, case)
    if case.startswith("sampling-audit-"):
        return audit_scene(policy, case)
    if case.startswith("sampling-flip-"):
        return flip_scene(policy, case)
    if case.startswith("sampling-shared-"):
        return shared_scene(policy, case)
    if case.startswith("sampling-range-"):
        return range_scene(policy, case)
    if case.startswith("sampling-size-"):
        return size_scene(policy, case)
    if case.startswith("sampling-impact-"):
        return impact_scene(policy, case)
    rows = order_samples()
    if case == "sampling-demo":
        return ("订单服务保留全部慢请求，每个普通请求以 1/8 的概率入样。",
                "日志中有两个慢请求和一个普通请求。能直接说约 67% 的订单请求很慢吗？")
    estimate = policy.estimate_slow_share
    if estimate is None:
        raise ValueError("需要 LAB-405")
    if case == "sampling-replay":
        rows = (*rows, rows[0], rows[0])
    result = estimate(rows)
    if not isinstance(result, Fraction) or result != Fraction(1, 5):
        raise ValueError("请检查请求去重、入样概率与加权分母")
    return (f"收到 {len(rows)} 条记录，去重后样本慢请求占比为 2/3。",
            f"按入样概率校正后估计为 {result}。样本很小，不能当作全量实测值。")
