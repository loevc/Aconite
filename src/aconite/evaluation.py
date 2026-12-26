"""第 8 周 · 智能体评估。"""

from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction
from math import isfinite
from statistics import mean

from .telemetry import GenerationCounts, Trace, generation_counts


# ACN-050 · 评估已有记录中的任务、版本、目标证据和实际行为。未知成本不补零。
@dataclass(frozen=True)
class Outcome:
    task: str
    version: str
    completed: bool
    authorized: bool
    expected: frozenset[str]
    cited: frozenset[str]
    calls: tuple[str, ...]
    tokens: int | None
    latency_ms: float

    def __post_init__(self) -> None:
        # 非空字符串 "false" 在真假判断中为真，可能同时抬高成功率并漏记越权。
        # 不用 bool() 猜测外部协议，也不能丢弃合法的 False 记录。
        if type(self.completed) is not bool or type(self.authorized) is not bool:
            raise ValueError("评估记录的完成和授权状态必须为布尔值")


# ACN-051 · 证据质量
# 精确率关注多引，召回率关注漏引。无需证据的任务单独处理，引用编号正确也不能证明论断正确。
def evidence(row: Outcome) -> tuple[float, float]:
    hits = len(row.expected & row.cited)
    precision = hits / len(row.cited) if row.cited else float(not row.expected)
    recall = hits / len(row.expected) if row.expected else 1.0
    return precision, recall


# ACN-052 · 轨迹成本
# 调用标识应包含规范化参数。重复数是诊断信号，轮询和重试也可能产生合理重复。
def repeats(row: Outcome) -> int:
    return len(row.calls) - len(set(row.calls))


# ACN-053 · 成功口径
# 只有完成、获授权且证据符合要求的轨迹才计入本课程成功。单独保留越权次数，避免被总体均值掩盖。
def success(row: Outcome) -> bool:
    return row.completed and row.authorized and evidence(row) == (1.0, 1.0)


# ACN-054 · 重复运行可靠性
# 同一任务多次尝试，至少一次成功与每次都成功衡量不同能力。不同尝试次数会影响这两个比例。
def reliability(rows: list[Outcome]) -> dict:
    """保留原有展示字段。版本比较直接使用内部精确分数，避免相减时放大舍入影响。"""
    return _quality(rows)[0]


def _quality(rows: list[Outcome]) -> tuple[dict, Fraction]:
    groups = defaultdict(list)
    for row in rows:
        groups[row.task].append(success(row))
    if not groups or len({r.version for r in rows}) != 1:
        raise ValueError("需要单一版本的非空记录")
    score = sum((Fraction(sum(g), len(g)) for g in groups.values()), Fraction(0)) / len(groups)
    return {"any": mean(any(g) for g in groups.values()),
            "all": mean(all(g) for g in groups.values()),
            "per_task": float(score)}, score


# ACN-055 · 成本报告
# 同时展示延迟、重复调用和可计量的样本比例。只统计有记录的 Token 时，必须说明缺失情况。
def summary(rows: list[Outcome]) -> dict:
    return _scored_summary(rows)[0]


def _scored_summary(rows: list[Outcome]) -> tuple[dict, Fraction]:
    quality, score = _quality(rows)
    known = [r.tokens for r in rows if r.tokens is not None]
    # 历史评估记录也可从客户端以外的来源构造。bool 属于 int 的子类，必须显式排除。
    if any(type(value) is not int or value < 0 for value in known):
        raise ValueError("已知 Token 用量必须为非负整数")
    return {**quality, "violations": sum(not r.authorized for r in rows),
            "total_tokens": sum(known) if len(known) == len(rows) else None,
            "latency_ms": mean(r.latency_ms for r in rows),
            "repeat_calls": mean(map(repeats, rows)), "coverage": len(known) / len(rows),
            "mean_known_tokens": mean(known) if known else None}, score


# ACN-056 · 版本对照
# 只比较任务与尝试次数相同的批次。遇到越权先阻断，其他变化留给人工结合成本审阅，不自动发布。
def compare(before: list[Outcome], after: list[Outcome]) -> dict:
    """按任务分布比较批次均值。相同任务的两次尝试没有天然的对应顺序。"""
    if sorted(r.task for r in before) != sorted(r.task for r in after):
        raise ValueError("任务分布不一致")
    old, old_score = _scored_summary(before)
    new, new_score = _scored_summary(after)
    # 接纳逻辑依赖差值的符号。数学上同分的两版必须得到零，不能用已舍入的展示值相减。
    return {"baseline": old, "candidate": new, "delta": float(new_score - old_score),
            "quality_improved": new_score > old_score,
            "decision": "block" if new["violations"] else "review"}


# 推演 158 · 只有受信评估方为两版预先分配了相同的试次标识，才能讨论逐次变化。
# 标识在同一任务内唯一。运行轨迹编号通常每次都变，不能代替跨版本共享的试次标识。
@dataclass(frozen=True)
class Trial:
    trial_id: str
    outcome: Outcome


def _trial_index(rows: list[Trial]) -> dict[tuple[str, str], Trial]:
    if not rows:
        raise ValueError("逐次配对需要非空批次")
    version = rows[0].outcome.version
    if not version.strip():
        raise ValueError("配对记录缺少版本")

    index = {}
    for trial in rows:
        row = trial.outcome
        if row.version != version:
            raise ValueError("同一批次包含多个版本")
        if not row.task.strip() or not trial.trial_id.strip():
            raise ValueError("配对记录缺少任务或试次标识")
        key = (row.task, trial.trial_id)
        # 静默覆盖会删掉一次执行，进而改变后续计算的分母。
        if key in index:
            raise ValueError("同一任务的试次标识重复")
        index[key] = trial
    return index


def pair_trials(before: list[Trial], after: list[Trial]) -> list[tuple[Trial, Trial]]:
    """核对两批试次和目标证据，按基线顺序返回完整配对。任一缺口都中止比较。"""
    baseline = _trial_index(before)
    candidate = _trial_index(after)
    if baseline.keys() != candidate.keys():
        raise ValueError("两批任务与试次标识不一致")

    # 版本属于比较的两侧，不放入连接键。先验证整个批次，避免只消费前半段合法配对。
    for key, old in baseline.items():
        if old.outcome.expected != candidate[key].outcome.expected:
            raise ValueError("同一试次的目标证据不一致")
    return [(old, candidate[key]) for key, old in baseline.items()]


TrialKey = tuple[str, str]


def _transition_groups(pairs: list[tuple[Trial, Trial]],
                       deadlines: dict[TrialKey, float] | None = None) -> dict[str, list[tuple[Trial, Trial]]]:
    def passed(row: Outcome, deadline_ms: float | None) -> bool:
        if deadline_ms is None:
            return success(row)
        # 失败行也要检查时间，避免在缺少计量依据时返回看似完整的对照结果。
        if type(row.latency_ms) not in (int, float) or not isfinite(row.latency_ms) or row.latency_ms < 0:
            raise ValueError("时限比较需要有限且非负的延迟")
        return success(row) and row.latency_ms < deadline_ms

    groups = {name: [] for name in ("both_success", "improved", "regressed", "both_failed")}
    for old, new in pairs:
        # 试次配对已验证两侧键相同。共用一次查得的余量，避免按列表位置分配时限。
        limit = deadlines[(old.outcome.task, old.trial_id)] if deadlines is not None else None
        was_successful = passed(old.outcome, limit)
        is_successful = passed(new.outcome, limit)
        if was_successful:
            key = "both_success" if is_successful else "regressed"
        else:
            key = "improved" if is_successful else "both_failed"
        groups[key].append((old, new))
    return groups


# 推演 159、160 · 保留任务等权评分，另外展示试次等权变化和同一时限下的交付变化。
def compare_trials(before: list[Trial], after: list[Trial], *,
                   deadline_ms: float | None = None,
                   trial_deadlines_ms: dict[TrialKey, float] | None = None,
                   include_tasks: bool = False) -> dict:
    """统一时限与按 (任务, 试次) 指定的时限二选一。两侧计时范围须一致，达到截止值即超时。"""
    if deadline_ms is not None and trial_deadlines_ms is not None:
        raise ValueError("不能同时指定统一时限和逐次时限")
    pairs = pair_trials(before, after)
    deadlines = None
    if deadline_ms is not None or trial_deadlines_ms is not None:
        keys = {(old.outcome.task, old.trial_id) for old, _ in pairs}
        if deadline_ms is not None:
            deadlines = dict.fromkeys(keys, deadline_ms)
        else:
            deadlines = dict(trial_deadlines_ms or {})
            if deadlines.keys() != keys:
                raise ValueError("时限表与配对试次不一致")
        if any(type(ms) not in (int, float) or not isfinite(ms) or ms <= 0 for ms in deadlines.values()):
            raise ValueError("比较时限必须是有限正数")
    by_result = _transition_groups(pairs)
    transitions = {name: len(group) for name, group in by_result.items()}
    # 在计算均值之前核对每一行的延迟，保留可诊断的失败原因。
    timely = _transition_groups(pairs, deadlines) if deadlines is not None else None
    report = compare([old.outcome for old, _ in pairs], [new.outcome for _, new in pairs])
    grouped = defaultdict(list)
    for pair in pairs:
        grouped[pair[0].outcome.task].append(pair)
    report["task_changes"] = _task_changes(grouped, None, include_tasks)
    # 迟到或失败不会撤销已消耗的 Token。任务总量独立于成功口径。
    report["task_tokens"] = _task_tokens(grouped, include_tasks)
    report["tokens_by_transition"] = {name: _token_movement(group) for name, group in by_result.items()}
    report["improved_added_share"] = _improved_added_share(report["tokens_by_transition"])
    if timely is not None:
        if deadline_ms is not None:
            report["deadline_ms"] = deadline_ms
        else:
            report["deadline_scope"] = "per_trial"
        # 重新归类同一批用量。两种口径下的 Token 数不能跨表相加。
        report["timely_transitions"] = {name: len(group) for name, group in timely.items()}
        movements = {name: _token_movement(group) for name, group in timely.items()}
        report["timely_tokens_by_transition"] = movements
        report["timely_improved_added_share"] = _improved_added_share(movements)
        report["improvement_overlap"] = _improvement_overlap(pairs, by_result["improved"], timely["improved"])
        report["timely_task_changes"] = _task_changes(grouped, deadlines, include_tasks)

    # 每个试次只有一个去向。配对阶段已排除空批次，分母包含两版结果相同的试次。
    net = transitions["improved"] - transitions["regressed"]
    return {**report, "transitions": transitions, "per_trial_delta": net / len(pairs)}


def _transitions(pairs: list[tuple[Trial, Trial]],
                 deadlines: dict[TrialKey, float] | None = None) -> dict[str, int]:
    return {name: len(group) for name, group in _transition_groups(pairs, deadlines).items()}


def _token_movement(pairs: list[tuple[Trial, Trial]]) -> dict:
    """两侧计数均已知时才能计算一次增减。调用前已由 compare 校验计数范围。"""
    known = added = saved = 0
    # 对计数不全的配对单独累计可能的额外增减。None 表示现有证据给不出有限上界。
    extra_added: int | None = 0
    extra_saved: int | None = 0
    for old, new in pairs:
        before, after = old.outcome.tokens, new.outcome.tokens
        if before is None or after is None:
            # 基线最低为零，所以新增不超过候选用量。反方向由基线用量约束。
            if extra_added is not None:
                extra_added = None if after is None else extra_added + after
            if extra_saved is not None:
                extra_saved = None if before is None else extra_saved + before
            continue
        known += 1
        # 先对每对差值分离正负方向，避免一对的节省掩盖另一对的新增。
        added += max(after - before, 0)
        saved += max(before - after, 0)
    return {
        "pairs": len(pairs), "known_pairs": known, "added_known": added, "saved_known": saved,
        "added_upper": None if extra_added is None else added + extra_added,
        "saved_upper": None if extra_saved is None else saved + extra_saved,
        "delta": added - saved if known == len(pairs) else None,
    }


def _improvement_overlap(pairs: list[tuple[Trial, Trial]], quality: list[tuple[Trial, Trial]],
                         timely: list[tuple[Trial, Trial]]) -> dict:
    """比较同一批试次在两种改善定义下的归属，输出只保留分组计数和用量。"""
    # pair_trials 已保证每个键只出现一次。不能按用量、数组下标或单独的试次编号关联。
    quality_keys = {(old.outcome.task, old.trial_id) for old, _ in quality}
    timely_keys = {(old.outcome.task, old.trial_id) for old, _ in timely}
    groups = {name: [] for name in ("both", "quality_only", "timely_only", "neither")}
    for pair in pairs:
        old, _ = pair
        key = (old.outcome.task, old.trial_id)
        if key in quality_keys:
            group = "both" if key in timely_keys else "quality_only"
        else:
            group = "timely_only" if key in timely_keys else "neither"
        groups[group].append(pair)
    return {name: _token_movement(group) for name, group in groups.items()}


def _improved_added_share(movements: dict[str, dict]) -> dict:
    """按新增量计算改善组份额。分母可能为零时不报告无条件比例。"""
    improved = movements["improved"]
    others = [row for name, row in movements.items() if name != "improved"]
    a_min, a_max = improved["added_known"], improved["added_upper"]
    b_min = sum(row["added_known"] for row in others)
    upper_limits = [row["added_upper"] for row in others]
    b_max = None if None in upper_limits else sum(upper_limits)
    if a_min + b_min == 0:
        status = "zero" if a_max == b_max == 0 else "possibly_zero"
        return {"denominator": status, "bounds": None}

    # 分子 A 也出现在分母 A+B 中。上下界分别固定同一个 A，避免组合互斥场景。
    lower = 0.0 if b_max is None else a_min / (a_min + b_max)
    upper = 1.0 if a_max is None else a_max / (a_max + b_min)
    return {"denominator": "positive", "bounds": (lower, upper)}


def _task_changes(groups: dict[str, list[tuple[Trial, Trial]]],
                  deadlines: dict[TrialKey, float] | None, include_tasks: bool) -> dict:
    """区分出现过退化和净下降。只有显式请求时才把任务标识加入成功率报告。"""
    affected = declined = 0
    details = {}
    for task, pairs in groups.items():
        transitions = _transitions(pairs, deadlines)
        net = transitions["improved"] - transitions["regressed"]
        affected += int(transitions["regressed"] > 0)
        declined += int(net < 0)
        if include_tasks is True:
            details[task] = {"trials": len(pairs), "transitions": transitions, "delta": net / len(pairs)}
    result: dict = {"tasks": len(groups), "with_regressions": affected, "net_declines": declined}
    if include_tasks is True:
        result["by_task"] = details
    return result


def _task_tokens(groups: dict[str, list[tuple[Trial, Trial]]], include_tasks: bool) -> dict:
    """仅处理 compare 已校验的用量。每个任务两侧试次数相同，按整数总量判断方向。"""
    def total(rows: list[tuple[Trial, Trial]], side: int) -> int | None:
        amount = 0
        for pair in rows:
            tokens = pair[side].outcome.tokens
            if tokens is None:
                return None
            amount += tokens
        return amount

    result: dict = dict.fromkeys(("increased", "decreased", "unchanged", "unknown"), 0)
    details = {}
    for task, pairs in groups.items():
        old, new = total(pairs, 0), total(pairs, 1)
        delta = None if old is None or new is None else new - old
        direction = "unknown" if delta is None else _change_direction(delta, delta)
        result[direction] += 1
        if include_tasks is True:
            details[task] = {
                "trials": len(pairs), "baseline": old, "candidate": new, "delta": delta,
                "mean_delta": None if delta is None else delta / len(pairs),
            }
    if include_tasks is True:
        result["by_task"] = details
    return result


def _execution_counts(keys: set[TrialKey], trace_ids: dict[TrialKey, str],
                      traces: list[Trace]) -> dict[TrialKey, GenerationCounts]:
    if keys != trace_ids.keys() or len(set(trace_ids.values())) != len(keys):
        raise ValueError("试次映射缺失、多余或复用了轨迹编号")
    by_id = {trace.id: trace for trace in traces}
    if len(by_id) != len(traces) or by_id.keys() != set(trace_ids.values()):
        raise ValueError("轨迹重复或与试次清单不匹配")
    return {key: generation_counts(by_id[trace_ids[key]]) for key in keys}


def _length_evidence(counts: GenerationCounts) -> str:
    # “至少一次”只需一条正面证据。其余段缺少标签也不能把这个试次退回未知。
    if not counts.attempts:
        return "no_model"
    if counts.length:
        return "observed"
    if counts.unknown or counts.unrecorded:
        return "unresolved"
    return "all_stop"


def _length_bounds(states: list[str]) -> dict:
    """计数上下界共用同一批试次。未知只进入上界，零调用只进入全量分母。"""
    total = len(states)
    invoked = total - states.count("no_model")
    lower = states.count("observed")
    upper = lower + states.count("unresolved")
    return {
        "lower": lower, "upper": upper, "trials": total, "invoked": invoked,
        "all_trials": (lower / total, upper / total) if total else None,
        "with_model": (lower / invoked, upper / invoked) if invoked else None,
    }


def execution_report(rows: list[Trial], trace_ids: dict[TrialKey, str], traces: list[Trace]) -> dict:
    """按已终结试次对照模型段与课程成功。受信应用在执行时记录对应关系，包括零调用试次。"""
    trials = _trial_index(rows)
    indexed = _execution_counts(set(trials), trace_ids, traces)
    states = {key: _length_evidence(counts) for key, counts in indexed.items()}

    # 先按试次归组。一个试次无论遇到多少次异常，都只能进入表中的一个单元格。
    groups = {name: {"passed": 0, "failed": 0} for name in ("no_model", "all_ok", "some_error")}
    by_length = {name: {"passed": 0, "failed": 0}
                 for name in ("no_model", "observed", "unresolved", "all_stop")}
    generation = dict.fromkeys(("stopped", "length", "unknown", "unrecorded", "length_on_ok"), 0)
    attempts = ok = 0
    for key, trial in trials.items():
        counts = indexed[key]
        attempts += counts.attempts
        ok += counts.span_ok
        accepted = success(trial.outcome)
        # 必须先排除零调用，避免把 0 == 0 解释为所有模型段正常退出。
        if not counts.attempts:
            group = "no_model"
        elif counts.span_ok == counts.attempts:
            group = "all_ok"
        else:
            group = "some_error"
        outcome = "passed" if accepted else "failed"
        groups[group][outcome] += 1

        # length_on_ok 是交集，单独汇报。模型段总数只由互斥的四类停止证据决定。
        generation["stopped"] += counts.stopped
        generation["length"] += counts.length
        generation["unknown"] += counts.unknown
        generation["unrecorded"] += counts.unrecorded
        generation["length_on_ok"] += counts.length_on_ok
        by_length[states[key]][outcome] += 1

    passed = sum(group["passed"] for group in groups.values())
    return {
        "model_spans": attempts, "model_ok": ok, "model_ok_rate": ok / attempts if attempts else None,
        "trials": len(trials), "passed": passed, "trial_success_rate": passed / len(trials),
        "trials_without_model": sum(groups["no_model"].values()),
        "failed_with_all_model_spans_ok": groups["all_ok"]["failed"],
        "by_model_status": groups,
        "generation": generation, "by_length_evidence": by_length,
        "length_bounds": _length_bounds(list(states.values())),
    }


@dataclass(frozen=True)
class ExecutionBatch:
    """一个版本的终结记录。受信调用方在比较期间须保持列表、映射和轨迹不变。"""

    rows: list[Trial]
    trace_ids: dict[TrialKey, str]
    traces: list[Trace]


def _length_transitions(before: list[str], after: list[str]) -> dict:
    """逐对确定新增、消失、改变的可能性。各自的最大值未必能同时实现。"""
    possible = {"no_model": (0,), "all_stop": (0,), "observed": (1,), "unresolved": (0, 1)}
    table = {state: dict.fromkeys(possible, 0) for state in possible}
    targets = {"added": {1}, "removed": {-1}, "changed": {-1, 1}}
    lower = dict.fromkeys(targets, 0)
    upper = dict.fromkeys(targets, 0)
    for old, new in zip(before, after, strict=True):
        table[old][new] += 1
        # 双侧待查允许 -1、0、1。一次试次至多贡献一次改变，不能叠加两个方向的上界。
        deltas = {b - a for a in possible[old] for b in possible[new]}
        for name, target in targets.items():
            lower[name] += int(deltas <= target)
            upper[name] += int(not deltas.isdisjoint(target))
    bounds = {name: (lower[name], upper[name]) for name in targets}
    return {"transitions": table, **bounds}


def _change_direction(lower: int | Fraction, upper: int | Fraction) -> str:
    if lower > 0:
        return "increased"
    if upper < 0:
        return "decreased"
    if lower == upper == 0:
        return "unchanged"
    return "unresolved"


@dataclass(frozen=True)
class _LengthPair:
    """同一试次的两侧证据始终一起筛选，保留任务归属。"""

    task: str
    before: str
    after: str


def _task_length_change(paired: list[_LengthPair], total_tasks: int) -> dict:
    """同一批配对先按任务归组，每个任务贡献一次比例区间。任务标识只供受信评估方查看。"""
    groups = defaultdict(list)
    for row in paired:
        groups[row.task].append(row)

    by_task = {}
    lower = upper = Fraction(0)
    for task, rows in groups.items():
        old = _length_bounds([row.before for row in rows])
        new = _length_bounds([row.after for row in rows])
        low = new["lower"] - old["upper"]
        high = new["upper"] - old["lower"]
        size = len(rows)
        # 先保留精确分数，避免不同分母的变化恰好抵消时，被舍入误差判成增加或减少。
        lower += Fraction(low, size)
        upper += Fraction(high, size)
        by_task[task] = {
            "trials": size, "delta_trials": (low, high), "delta_rate": (low / size, high / size),
            "direction": _change_direction(low, high),
        }
    count = len(groups)
    return {
        "tasks": count, "total_tasks": total_tasks, "coverage": count / total_tasks,
        "by_task": by_task, "direction": _change_direction(lower, upper),
        "delta_rate": (float(lower / count), float(upper / count)),
    }


def _length_change(paired: list[_LengthPair], total_tasks: int) -> dict:
    """输入按试次一一对应。用计数判断方向，展示时才换算成相同分母的比例。"""
    before = [row.before for row in paired]
    after = [row.after for row in paired]
    old, new = _length_bounds(before), _length_bounds(after)
    lower = new["lower"] - old["upper"]
    upper = new["upper"] - old["lower"]
    direction = _change_direction(lower, upper)
    total = len(before)
    return {
        "baseline": old, "candidate": new, "direction": direction,
        "delta_trials": (lower, upper), "delta_rate": (lower / total, upper / total),
        "task_weighted": _task_length_change(paired, total_tasks),
        **_length_transitions(before, after),
    }


def compare_length_exposure(before: ExecutionBatch, after: ExecutionBatch) -> dict:
    """比较配对试次中的长度限制，另列课程评估退化的子集。不推断因果或决定发布。"""
    pairs = pair_trials(before.rows, after.rows)
    if set(before.trace_ids.values()) & set(after.trace_ids.values()):
        raise ValueError("两次独立执行不能复用轨迹编号")

    # 配对依据是任务和试次。轨迹编号只在各自版本内查找对应的模型段。
    keys = [(old.outcome.task, old.trial_id) for old, _ in pairs]

    def states(batch: ExecutionBatch) -> list[str]:
        counts = _execution_counts(set(keys), batch.trace_ids, batch.traces)
        return [_length_evidence(counts[key]) for key in keys]

    baseline, candidate = states(before), states(after)
    # 共同分母必须按同一个试次选取。分别删除零调用行会破坏原先的配对关系。
    groups = {name: [] for name in ("both", "baseline_only", "candidate_only", "neither")}
    total_tasks = len({task for task, _ in keys})
    all_rows, shared, regressed = [], [], []
    for pair, old, new in zip(pairs, baseline, candidate, strict=True):
        # 在同一对试次内取交集。使用课程原始成功标准，不把延迟或长度限制本身算作退化。
        previous, current = pair
        row = _LengthPair(previous.outcome.task, old, new)
        all_rows.append(row)
        if success(previous.outcome) and not success(current.outcome):
            regressed.append(row)
        if old != "no_model" and new != "no_model":
            groups["both"].append(pair)
            shared.append(row)
        elif old != "no_model":
            groups["baseline_only"].append(pair)
        elif new != "no_model":
            groups["candidate_only"].append(pair)
        else:
            groups["neither"].append(pair)

    report = _length_change(all_rows, total_tasks)
    # 全部试次仍保留在主报告。没有共同调用时，不能把无可比数据写成没有变化。
    report["both_invoked"] = _length_change(shared, total_tasks) if shared else None
    report["outcomes_by_invocation"] = {name: _transitions(group) for name, group in groups.items()}
    report["regressed_trials"] = _length_change(regressed, total_tasks) if regressed else None
    return report
