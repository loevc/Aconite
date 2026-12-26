"""LAB-25 · 选择放进模型上下文的工具描述。

候选已通过只读范围和领域过滤，最多 12 张卡，名称唯一。每张可选一次。
cost 为正整数，score 和 budget 为非负整数。总开销不超过预算的组合中，
优先总分最高，再选总开销最低，最后选原始下标元组字典序最小的组合。
按候选原始顺序返回工具名元组。空集也是候选。
提示　类似 0/1 背包。先画一张表，对照单件最高分与两件合计得分。
复盘　如果两张描述提供重复能力，简单相加还能表示组合价值吗？
"""

from .catalog import Card

HOOK = "pack"


def solve(cards: tuple[Card, ...], budget: int) -> tuple[str, ...]:
    raise NotImplementedError("TODO LAB-25")


def check():
    cards = (Card("z", "db", 3, 5), Card("a", "db", 3, 6), Card("b", "host", 5, 9))
    assert solve(cards, 6) == ("z", "a"), "组合胜过单件最高分"
    assert solve(cards, 5) == ("b",), "允许跳过前缀"
    assert solve(cards, 11) == ("z", "a", "b"), "原始顺序"
    assert solve(cards, 0) == () and solve((), 2) == (), "空集"
    tied = (Card("x", "d", 4, 7), Card("z", "d", 3, 7), Card("a", "d", 3, 7))
    assert solve(tied, 4) == ("z",), "先省预算再按下标"
    assert solve((Card("unused", "d", 1, 0),), 3) == (), "零收益"
    pair = (Card("p", "d", 1, 1), Card("q", "d", 2, 2), Card("r", "d", 1, 1))
    assert solve(pair, 2) == ("p", "r"), "比较下标元组"
