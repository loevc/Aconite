"""ACN-007 用静态快照重现诊断。没有实际的系统调用，也没有修复工具。"""

from collections.abc import Mapping

from ..tools.registry import Registry, Tool
from .decision import Answer, Call, Observation
from .loop import Run, run

GOAL = "定位 MySQL 停止的原因，仅诊断"
SNAPSHOT = {"wsl": "running", "mysql": "stopped", "logs": "no space", "disk": "100%"}
LABELS = {"wsl": "WSL 状态", "mysql": "MySQL 状态", "logs": "启动日志", "disk": "磁盘占用"}
READ = frozenset(LABELS)


def sensors(snapshot: Mapping[str, str]) -> Registry:
    """复制现场，避免采集中途读到不同版本。默认参数绑定当前键，防止闭包晚绑定。"""
    data = dict(snapshot)
    return Registry(*(Tool(key, label, (), lambda k=key: data.get(k, "unknown"))
                      for key, label in LABELS.items()))


def report(evidence: Mapping[str, str], *, log_source: str = "logs") -> str:
    # 证据和推断分别输出。缺少日志时，磁盘满也无法单独证明停机原因。
    if evidence.get("wsl") == "running" and evidence.get("mysql") == "running":
        conclusion = "服务运行中"
    # ACN-024 允许选择归档，但输出仍引用实际传感器名。
    elif log_source in {"logs", "archive"} and all(
        evidence.get(log_source if k == "logs" else k) == v for k, v in SNAPSHOT.items()
    ):
        conclusion = "疑似磁盘空间不足，建议人工核查可用空间"
    else:
        conclusion = "证据不足，需继续核查"
    sources = "，".join(f"[{key}] {value}" for key, value in evidence.items())
    return f"观察：{sources}。判断：{conclusion}"


def diagnose(goal: str, history: tuple[Observation, ...]) -> Answer | Call:
    """可重复阅读的规则策略，与模型策略共享一个接口，仅支持固定诊断目标。"""
    if goal != GOAL:
        return Answer("超出诊断范围")
    evidence = {o.call.name: o.result for o in history if not o.failed}
    for name, expected in SNAPSHOT.items():
        if name not in evidence:
            return Call(name, {})
        if evidence[name] != expected:
            break
    return Answer(report(evidence))


def investigate(snapshot: Mapping[str, str]) -> Run:
    return run(GOAL, diagnose, sensors(snapshot), READ)


if __name__ == "__main__":
    print(investigate(SNAPSHOT).answer)
