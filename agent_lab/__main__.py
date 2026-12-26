"""从仓库根目录运行 python -m agent_lab。"""

from importlib import import_module
from pathlib import Path
import sys

from .memory import Citation, recall, render_quotes, search
from .planning import CYCLIC, DIAGNOSIS, MISSING, execute
from .replay import replay
from .runtime import Checkpoint, Event, Policies, run
from . import catalog, streaming, team


INTERRUPTED = Checkpoint((Event("status", "stopped"),), ("status", "logs"), 2, 5)
CLAIMS = {
    "cite": (Citation("m4", "logs disk"), Citation("m1", "quota")),
    "mismatch": (Citation("m4", "logs disk"), Citation("m4", "quota")),
}
SCENARIOS = {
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


def main(command="demo", scenario="normal"):
    if scenario not in SCENARIOS or (scenario != "normal" and command != "practice"):
        print("可用场景 python -m agent_lab practice", " | ".join(SCENARIOS))
        return 2
    policies = Policies()
    paths = sorted(Path(__file__).parent.glob("lab[0-9][0-9]_*.py"))
    if command == "practice":
        numbers = lesson_numbers(scenario)
        paths = [p for p in paths if int(p.name[3:5]) in numbers]
    elif command not in ("demo", "next"):
        paths = [p for p in paths if p.name[3:5] == command]
        if not paths:
            print("请使用 demo、practice、next 或两位题号")
            return 2
    if command != "demo":
        for path in paths:
            try:
                lesson = import_module(f".{path.stem}", __package__)
                lesson.check()
            except NotImplementedError:
                print("待补全", path.name)
                if command == "practice":
                    continue
                return 1
            except Exception as exc:
                print("未通过", path.name, type(exc).__name__, exc)
                return 1
            print("通过", path.name)
            setattr(policies, lesson.HOOK, lesson.solve)
    if command in ("demo", "practice"):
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
        sys.exit("用法 python -m agent_lab [题号|next|demo|practice] [场景]")
    sys.exit(main(*sys.argv[1:]))
