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


def execute(policy: Policies, plan: tuple[Step, ...], *, limit=6, failures=None) -> Run:
    if policy.validate is not None:
        verdict = policy.validate(plan)
        if verdict != "ok":
            if verdict not in ("duplicate", "missing", "cycle"):
                raise ValueError("计划校验器返回未知错误码")
            return Run(result=f"计划拒绝 {verdict}")
    elif plan != DIAGNOSIS:
        raise ValueError("自定义计划需要先完成 LAB-13")
    if policy.ready is None:
        raise ValueError("调度场景需要先完成 LAB-12")

    def select(events):
        done = frozenset(event.tool for event in events)
        if len(done) == len(plan):
            return None
        batch = policy.ready(plan, done)
        if type(batch) is not tuple or not batch:
            raise ValueError("计划未完成且没有就绪步骤")
        first = batch[0]
        step = next((item for item in plan if item.name == first), None)
        if step is None or first in done or not done.issuperset(step.needs):
            raise ValueError("调度器选择了不可执行的步骤")
        return first

    return run(policy, select=select, limit=limit, failures=failures)
