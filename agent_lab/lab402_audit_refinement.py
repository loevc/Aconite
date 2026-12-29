"""LAB-402 审查探测后的结论变化

同一查询、拥堵时段与阈值保持不变，仅缩小偏移域。before 和 after 是
397 的非空结果，两个状态来自 398，限 always、never、mixed。独立结果
结构已校验。按下列顺序返回首个问题，否则返回 "ok"。
1. 最短时长下降或最长时长上升，返回 "expanded"。
2. 某端时长未变，新见证偏移却比原来更小，返回 "tie"。
3. before 的确定状态发生改变，或两个极值时长均未变但状态改变，
   返回 "status"。mixed 变 always 要求最短时长提高，变 never 要求
   最长时长下降，否则也返回 "status"。

提示：想想 SQL 加 WHERE 后 MIN 和 MAX 怎样变化。本题只检查必要条件。
"""

HOOK = "audit_refinement"


def solve(before: tuple[int, int, int, int], after: tuple[int, int, int, int],
          old: str, new: str) -> str:
    raise NotImplementedError("TODO LAB-402")


def check():
    a = (2, 2, 4, -2)
    assert solve(a, (3, -3, 4, -2), "mixed", "always") == "ok"
    assert solve(a, (2, 3, 2, 3), "mixed", "never") == "ok"
    assert solve(a, (1, 1, 4, -4), "always", "never") == "expanded"
    assert solve(a, (2, 1, 4, -2), "mixed", "mixed") == "tie"
    assert solve(a, (2, 2, 4, -3), "mixed", "always") == "tie"
    assert solve(a, (2, 2, 3, -1), "mixed", "always") == "status"
    assert solve(a, (3, -3, 4, -2), "always", "mixed") == "status"
    assert solve(a, a, "mixed", "mixed") == "ok"
