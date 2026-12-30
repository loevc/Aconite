"""LAB-473 两份报告都要复核，各选最便宜的依据就够了吗？

costs 将可复核的独立来源名映射到非负整数费用，最多 12 个来源。
targets 是必须得到支持的报告名集合。调用 supported(chosen) 时传入
所选来源名的 frozenset，回调返回这些来源共同支持的全部报告名集合。
回调稳定且单调，增加来源不会让报告失去支持。空集也可能支持报告。
有些报告需要多个来源同时出现，不能把单个来源的结果简单合并。

返回 (最低总费用, 按名称升序排列的来源元组)，每个来源只付一次。
费用相同时优先来源较少的方案，再按来源元组字典序选最小者。
无法覆盖全部目标返回 None。目标为空时不调用回调。不得修改输入。

复核本身也消耗资源。按上述优先级从优到劣调用回调，不能重复查询
同一组合，找到可行方案后立即停止。允许跳过由已有结果证明不可行
的组合。无需完成 LAB-472，单题提供离线回调。

提示　类比 Java 服务合并多个审计请求。先列出包含共享来源的组合，
比较组合费用和逐份选择的费用。注意免费来源也参与数量和字典序比较。
复盘　若来源增加到上百个，如何给搜索设置上限并说明结果是否最优？
"""

from collections.abc import Callable

HOOK = "select_review_sources"


def solve(costs: dict[str, int], targets: set[str],
          supported: Callable[[frozenset[str]], set[str]]) -> tuple[int, tuple[str, ...]] | None:
    raise NotImplementedError("TODO LAB-473")


def check():
    def run(costs, targets, rules, expected):
        original = costs.copy(), targets.copy()
        calls = []

        def supported(chosen):
            assert isinstance(chosen, frozenset) and chosen <= costs.keys()
            key = (sum(costs[s] for s in chosen), len(chosen), tuple(sorted(chosen)))
            assert not calls or calls[-1] < key
            calls.append(key)
            assert expected is None or key <= (expected[0], len(expected[1]), expected[1])
            return {name for name, groups in rules.items() if any(group <= chosen for group in groups)}

        assert solve(costs, targets, supported) == expected
        assert (costs, targets) == original
        if not targets:
            assert not calls
        elif expected is not None:
            assert calls[-1][2] == expected[1]

    run({"z": 5, "b": 3, "a": 3}, {"x", "y"},
        {"x": [{"a"}, {"z"}], "y": [{"b"}, {"z"}]}, (5, ("z",)))
    run({"b": 1, "a": 1, "z": 2}, {"x"}, {"x": [{"a", "b"}, {"z"}]}, (2, ("z",)))
    run({"z": 0, "c": 1, "b": 1, "a": 1}, {"x"},
        {"x": [{"a", "c"}, {"a", "b"}]}, (2, ("a", "b")))
    run({"z": 0}, {"x"}, {"x": [{"z"}]}, (0, ("z",)))
    run({}, {"x"}, {"x": [set()]}, (0, ()))
    run({"a": 1}, {"x", "y"}, {"x": [{"a"}]}, None)
    run({"a": 1}, set(), {}, (0, ()))
