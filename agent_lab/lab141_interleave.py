"""LAB-141 · 生成所有保留各自内部顺序的并发执行序列。

counts 把单个大写字母映射到该角色的非负步数，总数最多 8。输出每种
合法调度一次，按字符串字典序排列成元组。某角色第 n 次出现就执行其
第 n 步，步骤之间不能交换。总步数为零时，仍有一种空调度。不要改输入。
提示　类比 Go 的多个 goroutine，每个都有自己的程序计数器。
复盘　随机 sleep 测试很难覆盖的顺序，在这里会出现几次？
"""

HOOK = "interleave"


def solve(counts: dict[str, int]) -> tuple[str, ...]:
    raise NotImplementedError("TODO LAB-141")


def check():
    counts = {"Z": 2, "A": 1, "X": 0}
    assert solve(counts) == ("AZZ", "ZAZ", "ZZA")
    assert counts == {"Z": 2, "A": 1, "X": 0}
    assert solve({}) == ("",)
    assert solve({"R": 0}) == ("",)
    assert solve({"B": 2, "A": 2}) == ("AABB", "ABAB", "ABBA", "BAAB", "BABA", "BBAA")
    many = solve({"B": 3, "A": 2, "C": 2})
    assert len(many) == 210 and many == tuple(sorted(set(many)))
    assert all(sorted(order) == list("AABBBCC") for order in many)
