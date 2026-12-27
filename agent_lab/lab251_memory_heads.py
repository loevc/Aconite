"""LAB-251 用户说忘掉后，延迟到达的旧记忆还能生效吗？

changes 是运行时确认过的用户指令，可能乱序或重复。仅处理 tenant 和 user 都匹配的项。
同一用户每个 slot 的 version 独立递增，允许跳号。source 是非空来源编号，None 表示
用户要求忘记。完全重复的事件只算一次。相同 slot 和 version 有不同 source 时抛
ValueError，即使冲突在历史版本中也一样。其他用户的冲突不影响本用户。
按 slot 返回最高版本的 Head，包括 source 为 None 的遗忘标记。输入只读，期望线性时间。

提示：像 Go 中用复合键记录消费位置。删除一条值和丢弃版本号有什么区别？
复盘：为什么重新记住同类偏好也不能让旧来源重新参与检索？
"""

from dataclasses import replace

from .memory_forget import AGAIN, FORGET, LANG, LIN, OTHER, STYLE, Change, Head, Owner

HOOK = "memory_heads"


def solve(owner: Owner, changes: tuple[Change, ...]) -> dict[str, Head]:
    raise NotImplementedError("TODO LAB-251")


def check():
    assert solve(LIN, ()) == {}
    assert solve(LIN, (FORGET, STYLE, STYLE, LANG, OTHER)) == {
        "style": Head(2, None), "language": Head(1, "m2")}
    assert solve(LIN, (AGAIN, FORGET, STYLE)) == {"style": Head(3, "m3")}
    assert solve(LIN, (OTHER, replace(OTHER, source=None), replace(STYLE, owner=Owner("ops", "yan")))) == {}
    assert solve(OTHER.owner, (STYLE, OTHER)) == {"style": Head(9, "outside")}
    assert solve(LIN, (FORGET, FORGET)) == {"style": Head(2, None)}
    for history in ((STYLE, replace(STYLE, source="different")), (AGAIN, FORGET, replace(FORGET, source="m9"))):
        try:
            solve(LIN, history)
        except ValueError:
            continue
        raise AssertionError("同版本出现冲突，不能按到达顺序选一个")
