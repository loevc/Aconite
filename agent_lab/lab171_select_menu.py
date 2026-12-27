"""LAB-171 · 在上下文预算和最低保障约束下选择目录。

names 是已授权的唯一工具名，最多 10 项。inspect 接收按字典序排列的
工具名子集元组，返回整个目录的字节数和 Score。共享定义会影响价格，
不可按单件累加。空目录也是候选，仍有外层 JSON 开销。
选择字节数不超过 budget 且 worst 至少为 floor 的候选。优先 normal 高，
再选 worst 高，再选字节数少，最后取名称元组字典序最小者。无解返回 None。
预算和最低保障均非负。检查同一个子集至多一次。返回名称元组或 None。
提示　对照 LAB-25，考虑哪些量取决于整个工具组合。
复盘　当所有工具都可用时，提高最低保障可能损失哪些诊断目标？
"""

from collections.abc import Callable

from .tool_menu import Score

HOOK = "select_menu"
Names = tuple[str, ...]


def solve(names: Names, budget: int, floor: int,
          inspect: Callable[[Names], tuple[int, Score]]) -> Names | None:
    raise NotImplementedError("TODO LAB-171")


def check():
    prices = {(): (2, Score(0, 0)), ("a",): (5, Score(4, 0)), ("b",): (5, Score(4, 0)),
              ("z",): (6, Score(4, 0)), ("a", "b"): (8, Score(8, 4)),
              ("a", "z"): (9, Score(8, 5)), ("b", "z"): (9, Score(9, 3)),
              ("a", "b", "z"): (11, Score(10, 8))}
    seen = set()

    def measure(keys):
        assert keys in prices and keys not in seen, f"重复或非法的组合 {keys}"
        seen.add(keys)
        return prices[keys]

    for cap, floor, expected in ((1, 0, None), (2, 0, ()), (6, 0, ("a",)), (8, 4, ("a", "b")),
                                 (9, 0, ("b", "z")), (9, 4, ("a", "z")), (9, 6, None)):
        seen.clear()
        assert solve(("z", "b", "a"), cap, floor, measure) == expected, f"{cap=} {floor=}"
    assert solve((), 2, 0, prices.__getitem__) == ()
