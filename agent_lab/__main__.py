"""从仓库根目录运行 python -m agent_lab。"""

from importlib import import_module
from pathlib import Path
import re
import sys

from .memory import Citation, recall, render_quotes, search
from .planning import CYCLIC, DIAGNOSIS, MISSING, execute
from .replay import replay
from .runtime import Checkpoint, Event, Policies, run
from . import (approval, breaker, calibration, casework, catalog, clarify, diagnosis, dialogue,
               evaluation, grouped, journal, latency, logtool, outbox, parallel, privacy,
               reservation, retrieval, routing, scheduler, streaming, team, timeline, uncertainty,
               withdrawal, consistency, comparison, mutations, trace_debug, interleaving, multiplex, excerpts,
               corrections, recheck, continuation, tool_menu, menu_drift, snapshot_gate, freshness,
               timed_refresh, shared_outages, partial_logs, archive_review, rollout, session_rollout,
               capstone, disk_followup, disk_horizon, disk_alarm, patrol, fleet, risk_answers,
               write_quota, plan_scan, scan_store, scan_budget, scope_history, inflight, model_events,
               tool_receipts, citation_repair, repair_bench, answer_run, memory_forget, memory_index,
               memory_lookup, preferences, localized_report, page_inbox, read_outbox, read_receiver,
               report_verdict, evidence_journal, wake_workers, latency_metrics, pool_trace, joint_diagnosis,
               joint_review, trace_sampling, context_checkpoint)


INTERRUPTED = Checkpoint((Event("status", "stopped"),), ("status", "logs"), 2, 5)
CLAIMS = {
    "cite": (Citation("m4", "logs disk"), Citation("m1", "quota")),
    "mismatch": (Citation("m4", "logs disk"), Citation("m4", "quota")),
}
PRACTICE_MODULES = (
    journal, outbox, dialogue, evaluation, parallel, approval, retrieval, timeline, breaker,
    clarify, routing, reservation, diagnosis, uncertainty, calibration, casework, logtool, grouped,
    privacy, latency, scheduler, withdrawal, consistency, comparison, mutations, trace_debug,
    interleaving, multiplex, excerpts, corrections, recheck, continuation, tool_menu, menu_drift,
    snapshot_gate, freshness, timed_refresh, shared_outages, partial_logs, archive_review, rollout,
    session_rollout, capstone, disk_followup, disk_horizon, disk_alarm, patrol, fleet, risk_answers,
    write_quota, plan_scan, scan_store, scan_budget, scope_history, inflight, model_events,
    tool_receipts, citation_repair, repair_bench, answer_run, memory_forget, memory_index,
    memory_lookup,
    preferences,
    localized_report,
    page_inbox,
    read_outbox,
    read_receiver,
    report_verdict,
    evidence_journal,
    wake_workers,
    latency_metrics,
    pool_trace,
    joint_diagnosis,
    joint_review,
    trace_sampling,
    context_checkpoint,
)
MODULES = {name: module for module in PRACTICE_MODULES for name in module.CASES}
SCENARIOS = {
    **{name: {} for name in MODULES},
    **{name: {} for name in catalog.CASES},
    **{name: {} for name in streaming.CASES},
    **{name: {} for name in team.CASES},
    "plan": {"plan": DIAGNOSIS},
    "fifo": {"plan": DIAGNOSIS, "limit": 2},
    "priority": {"plan": DIAGNOSIS, "limit": 2, "scores": {"disk": 3, "logs": 8}},
    "leaf": {"plan": DIAGNOSIS, "isolate": True, "failures": {"disk": "denied"}},
    "root": {"plan": DIAGNOSIS, "isolate": True, "failures": {"status": "denied"}},
    "cycle": {"plan": CYCLIC},
    "missing": {"plan": MISSING},
    "plan-timeout": {"plan": DIAGNOSIS, "failures": {"disk": "timeout"}},
    **{name: {} for name in CLAIMS},
    "memory": {},
    "search": {},
    "replay": {},
    "resume": {"checkpoint": INTERRUPTED},
    "tight": {"checkpoint": INTERRUPTED, "limit": 4},
    "normal": {},
    "timeout": {"failures": {"logs": "timeout"}},
    "denied": {"failures": {"logs": "denied"}},
    "repeat": {"decide": lambda _: '{"tool":"status"}'},
    "write": {"decide": lambda _: '{"tool":"restart"}'},
    "early": {"decide": lambda _: '{"finish":true}'},
    "invalid": {"decide": lambda _: '{"finish":1}'},
}


def lesson_numbers(scenario: str) -> set[int]:
    """导入前按场景筛选，避免不相关的半成品中断联调。"""
    options = SCENARIOS[scenario]
    if scenario in MODULES:
        return set(MODULES[scenario].CASES[scenario])
    if scenario in catalog.CASES:
        return catalog.lessons(catalog.CASES[scenario])
    if scenario in streaming.CASES:
        return streaming.lessons(streaming.CASES[scenario])
    if scenario in team.CASES:
        return team.lessons(team.CASES[scenario])
    if "plan" in options:
        if options["plan"] != DIAGNOSIS:
            return {13}
        numbers = {2, 3, 4, 12, 13}
        if options.get("isolate"):
            numbers.add(14)
        if "scores" in options:
            numbers.add(15)
    else:
        numbers = {1, 2, 3, 4, 5}
        if "checkpoint" in options:
            numbers.add(7)
        if scenario == "replay":
            numbers.update((6, 11))
        if scenario in ("memory", "search") or scenario in CLAIMS:
            numbers.add(8)
        if scenario == "search" or scenario in CLAIMS:
            numbers.add(9)
        if scenario in CLAIMS:
            numbers.add(10)
    if "failures" in options:
        numbers.add(6)
    return numbers


def lesson_paths(folder: Path) -> list[tuple[int, Path]]:
    items = []
    for path in folder.glob("lab*.py"):
        match = re.fullmatch(r"lab([0-9]{2,})_.+\.py", path.name)
        if match:
            items.append((int(match[1]), path))
    return sorted(items)


def check_lesson(path: Path):
    try:
        lesson = import_module(f".{path.stem}", __package__)
        lesson.check()
    except NotImplementedError:
        print("待补全", path.name)
        return "pending", None
    except Exception as exc:
        print("未通过", path.name, type(exc).__name__, exc)
        return "failed", None
    print("通过", path.name)
    return "passed", lesson


def main(command="demo", scenario=None):
    if scenario is not None and (scenario not in SCENARIOS or command not in ("practice", "progress")):
        print("可用场景 python -m agent_lab practice", " | ".join(SCENARIOS))
        return 2
    policies = Policies()
    paths = lesson_paths(Path(__file__).parent)
    if command == "practice" or (command == "progress" and scenario is not None):
        scenario = scenario or "normal"
        numbers = lesson_numbers(scenario)
        paths = [(n, p) for n, p in paths if n in numbers]
    elif command not in ("demo", "next", "progress"):
        paths = [(n, p) for n, p in paths if f"{n:02d}" == command]
        if not paths:
            print("请使用 demo、practice、next、progress 或题号")
            return 2
    if command == "progress":
        counts = dict(passed=0, pending=0, failed=0)
        first = None
        for number, path in paths:
            status, _ = check_lesson(path)
            counts[status] += 1
            if first is None and status != "passed":
                first = number
        print(f"共 {len(paths)} 题，通过 {counts['passed']}，待补全 {counts['pending']}，未通过 {counts['failed']}")
        if first is not None:
            print(f"建议单练 python -m agent_lab {first:02d}")
        return int(counts["failed"] > 0)
    if command != "demo":
        for _, path in paths:
            status, lesson = check_lesson(path)
            if status == "pending" and command == "practice":
                continue
            if status != "passed":
                return 1
            setattr(policies, lesson.HOOK, lesson.solve)
    scenario = scenario or "normal"
    if command in ("demo", "practice"):
        if scenario in MODULES:
            try:
                print(*MODULES[scenario].play(policies, scenario), sep="\n")
            except ValueError as exc:
                print(exc)
                return 1
            return 0
        if scenario in catalog.CASES or scenario in streaming.CASES or scenario in team.CASES:
            try:
                if scenario in catalog.CASES:
                    lines = catalog.play(policies, catalog.CASES[scenario])
                elif scenario in streaming.CASES:
                    lines = streaming.play(policies, streaming.CASES[scenario])
                else:
                    lines = team.collaborate(policies, team.CASES[scenario])
                for line in lines:
                    print(line)
            except ValueError as exc:
                print(exc)
                return 1
            return 0
        if scenario == "replay":
            trials = replay(policies)
            for trial in trials:
                print(trial.name, "预期", trial.expected, "实际", trial.actual)
            if policies.regressions is None:
                print("回归汇总需要完成 LAB-11")
                return 1
            failed = policies.regressions(trials)
            print("偏离预期的场景", failed)
            return int(bool(failed))
        options = SCENARIOS[scenario]
        if "decide" in options and not policies.decode:
            print("自定义决策场景需要先完成 LAB-01")
            return 1
        if "checkpoint" in options and not policies.remaining:
            print("恢复场景需要先完成 LAB-07")
            return 1
        try:
            state = execute(policies, **options) if "plan" in options else run(policies, **options)
        except ValueError as exc:
            print(exc)
            return 1
        if scenario in ("memory", "search") or scenario in CLAIMS:
            try:
                if scenario == "memory":
                    notes = recall(policies, "lin", "db")
                else:
                    notes = search(policies, "lin", "db", "disk logs", 2)
                if scenario in CLAIMS:
                    print(render_quotes(policies, notes, CLAIMS[scenario]))
                else:
                    for note in notes:
                        print("历史笔记", note.key, note.text)
            except ValueError as exc:
                print(exc)
                return 1
        print("调用顺序", state.attempts)
        if state.failed:
            print("调用失败", state.failed, "依赖阻断", state.skipped)
        for i, event in enumerate(state.events, 1):
            print(i, event.tool, "→", event.value)
        print(state.result, "尝试次数", len(state.attempts), "累计决策步数", state.steps)
    return 0


if __name__ == "__main__":
    if not __debug__:
        sys.exit("公开验收依赖 assert，请关闭 Python 优化模式")
    if len(sys.argv) > 3:
        sys.exit("用法 python -m agent_lab [题号|next|demo|practice|progress] [场景]")
    sys.exit(main(*sys.argv[1:]))
