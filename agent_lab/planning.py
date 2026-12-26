"""固定计划只描述依赖。工具由同一个运行时执行。"""

from dataclasses import dataclass

from .runtime import Policies, Run, run


@dataclass(frozen=True)
class Step:
    name: str
    needs: tuple[str, ...] = ()


DIAGNOSIS = (Step("disk", ("status",)), Step("status"), Step("logs", ("status",)))
CYCLIC = (Step("status"), Step("logs", ("disk",)), Step("disk", ("logs",)))
MISSING = (Step("status"), Step("logs", ("network",)))


def execute(policy: Policies, plan: tuple[Step, ...], *, limit=6, failures=None,
            isolate=False, scores=None) -> Run:
    if policy.validate is not None:
        verdict = policy.validate(plan)
        if verdict != "ok":
            if verdict not in ("duplicate", "missing", "cycle"):
                raise ValueError("计划校验器返回未知错误码")
            return Run(result=f"计划拒绝 {verdict}")
    elif plan != DIAGNOSIS:
        raise ValueError("自定义计划需要先完成 LAB-13")
    if isolate and policy.blocked is None:
        raise ValueError("失败隔离需要先完成 LAB-14")
    if scores is not None and policy.priority is None:
        raise ValueError("优先调度需要先完成 LAB-15")
    if policy.ready is None:
        raise ValueError("调度场景需要先完成 LAB-12")

    active = plan

    def isolate_failed(failed):
        nonlocal active
        skipped = policy.blocked(plan, failed)
        names = {step.name for step in plan}
        if (type(skipped) is not tuple or any(type(key) is not str for key in skipped)
                or len(set(skipped)) != len(skipped) or not set(skipped) <= names - failed):
            raise ValueError("无效的阻断集合")
        active = tuple(step for step in plan if step.name not in failed and step.name not in skipped)
        return skipped

    def select(events):
        done = frozenset(event.tool for event in events)
        if not done.issubset(item.name for item in active):
            raise ValueError("阻断集合包含已完成步骤")
        if len(done) == len(active):
            return None
        batch = policy.ready(active, done)
        if type(batch) is not tuple or not batch:
            raise ValueError("计划未完成且没有就绪步骤")
        first = batch[0] if scores is None else policy.priority(batch, dict(scores))
        if type(first) is not str or first not in batch:
            raise ValueError("优先调度不能扩大就绪集合")
        step = next((item for item in active if item.name == first), None)
        if step is None or first in done or not done.issuperset(step.needs):
            raise ValueError("调度器选择了不可执行的步骤")
        return first

    return run(policy, select=select, limit=limit, failures=failures,
               on_failure=isolate_failed if isolate else None)
