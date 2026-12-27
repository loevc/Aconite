"""离线模拟诊断期间的状态变化。每个工具返回读取时的版本和样本。"""

from dataclasses import dataclass

from .runtime import Event, Policies


@dataclass(frozen=True)
class Version:
    host: str
    boot: str
    revision: int


@dataclass(frozen=True)
class Reading:
    version: Version
    event: Event


TOOLS = ("status", "logs", "disk")
OLD = Version("db-a", "boot1", 7)
EDIT = Version("db-a", "boot1", 8)
NEW = Version("db-a", "boot2", 7)
VALUES = {OLD: ("stopped", "no space", "100%"), EDIT: ("running", "healthy", "20%"),
          NEW: ("running", "healthy", "35%")}


def sample(*versions):
    return tuple(Reading(v, Event(tool, VALUES[v][i]))
                 for i, (tool, v) in enumerate(zip(TOOLS, versions, strict=True)))


BATCHES = {"read-steady": sample(OLD, OLD, OLD), "read-change": sample(OLD, EDIT, EDIT),
           "read-reboot": sample(OLD, OLD, NEW)}
CASES = {case: (125,) for case in BATCHES}
CASES["read-demo"] = ()


def describe(batch):
    return tuple(f"{r.event.tool}={r.event.value} @ {r.version.host}/{r.version.boot}/{r.version.revision}"
                 for r in batch)


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case == "read-demo":
        return ("第一次诊断", *describe(BATCHES["read-reboot"]),
                "第二次诊断", *describe(sample(NEW, NEW, NEW)))
    if policy.batch_state is None:
        raise ValueError("需要 LAB-125")
    batch = BATCHES[case]
    verdict = policy.batch_state(batch, TOOLS)
    if verdict not in ("accept", "retry", "reject"):
        raise ValueError("未知的批次判定")
    return (*describe(batch), verdict)
