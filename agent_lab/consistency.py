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
MIXED = BATCHES["read-reboot"]
FRESH = sample(NEW, NEW, NEW)
RETRIES = {"read-retry": (6, (MIXED, FRESH)), "read-tight": (5, (MIXED,)),
           "read-unstable": (6, (BATCHES["read-change"], sample(EDIT, NEW, NEW)))}
CASES.update({case: (125, 126) for case in RETRIES})
CONFLICT = (*FRESH, Reading(NEW, Event("disk", "99%")))
CACHES = {"reuse-boot": MIXED, "reuse-duplicate": (*FRESH, FRESH[0]), "reuse-conflict": CONFLICT}
CASES.update({case: (127,) for case in CACHES})
NEXT = Version("db-a", "boot2", 8)
FILLS = {"fill-tight": (2, NEW), "fill-short": (1, NEW), "fill-moved": (2, NEXT)}
CASES.update({case: (125, 127, 128) for case in FILLS})


def fill(policy, budget, final):
    if policy.fill_reads is None or policy.batch_state is None:
        raise ValueError("需要 LAB-125、127、128")
    kept = reuse(policy, MIXED, NEW)
    calls = []
    checked = []

    def read(tool):
        if checked or tool not in TOOLS or tool in calls or len(calls) >= budget:
            raise ValueError("非法、重复、超预算或复核后的读取")
        calls.append(tool)
        return FRESH[TOOLS.index(tool)]

    def current():
        if checked:
            raise ValueError("只能复核一次")
        checked.append(final)
        return final

    selected = policy.fill_reads(TOOLS, kept, NEW, budget, read, current, policy.batch_state)
    if not isinstance(selected, tuple):
        raise ValueError("需要读数元组")
    if selected and (checked != [NEW] or selected != FRESH or
                     any(r not in kept and r.event.tool not in calls for r in selected)):
        raise ValueError("结果必须来自本次读取或缓存，并通过最终版本复核")
    return ("calls=" + ",".join(calls), f"remaining={budget - len(calls)}",
            *(describe(selected) if selected else ("inconclusive",)))


def reuse(policy, cache, target):
    if policy.reuse_reads is None:
        raise ValueError("需要 LAB-127")
    kept = policy.reuse_reads(TOOLS, cache, target)
    if not isinstance(kept, tuple) or any(r not in cache or r.version != target for r in kept):
        raise ValueError("只能复用已有的目标版本读数")
    names = tuple(r.event.tool for r in kept)
    if names != tuple(t for t in TOOLS if t in names):
        raise ValueError("请按工具顺序返回唯一读数")
    return kept


def describe(batch):
    return tuple(f"{r.event.tool}={r.event.value} @ {r.version.host}/{r.version.boot}/{r.version.revision}"
                 for r in batch)


def retry(policy, budget, batches):
    if policy.retry_batch is None or policy.batch_state is None:
        raise ValueError("需要 LAB-125、126")
    history = []

    def fetch():
        if (len(history) + 1) * len(TOOLS) > budget or len(history) >= len(batches):
            raise ValueError("超出读取预算或样本范围")
        batch = batches[len(history)]
        history.append(batch)
        return batch

    selected = policy.retry_batch(TOOLS, budget, fetch, policy.batch_state)
    if selected and (not history or selected != history[-1]):
        raise ValueError("只能提交最后一轮的完整读数")
    if not isinstance(selected, tuple):
        raise ValueError("需要读数元组")
    return (f"rounds={len(history)} remaining={budget - len(history) * len(TOOLS)}",
            *(describe(selected) if selected else ("inconclusive",)))


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case in FILLS:
        return fill(policy, *FILLS[case])
    if case in CACHES:
        kept = reuse(policy, CACHES[case], NEW)
        return ("reuse=" + ",".join(r.event.tool for r in kept),)
    if case in RETRIES:
        return retry(policy, *RETRIES[case])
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
