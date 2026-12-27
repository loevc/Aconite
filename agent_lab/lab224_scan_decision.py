"""LAB-224 Agent 应继续探测、暂停，还是发布结论？

finding 是 LAB-221 仅基于已探测候选得出的合法结论。remaining 是未探测数，
budget 是剩余次数，均为非负整数。你无法预知未探测结果。返回下列动作之一。

publish 仅在所有候选已查完，或已经同时发现支持和反驳路径时立即发布。
其余情况有预算就 probe，否则 pause 保存进度。即使预算归零也要优先判断能否发布。
结论针对所有候选。允许提前发布时，展示的证据只代表已查部分，后续或有更小的示例。

提示：类比 Java Stream 的短路操作，找出后续输入不可能再改变的答案。
复盘：没有发现可行计划和已经证明无计划可行，需要的搜索进度有什么差别？
"""

from .write_quota import Finding

HOOK = "scan_decision"


def solve(finding: Finding, remaining: int, budget: int) -> str:
    raise NotImplementedError("TODO LAB-224")


def check():
    for finding in (Finding("yes", 0, None), Finding("no", None, 0), Finding("infeasible", None, None)):
        assert solve(finding, 1, 1) == "probe"
        assert solve(finding, 1, 0) == "pause"
        assert solve(finding, 0, 0) == "publish"
        assert solve(finding, 0, 1) == "publish"
    mixed = Finding("unknown", 2, 0)
    assert solve(mixed, 3, 0) == solve(mixed, 3, 3) == "publish"
    assert solve(mixed, 0, 0) == "publish"
