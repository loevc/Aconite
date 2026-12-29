"""LAB-424 多个恢复目标共享归档记录，怎样分配读取预算？

plans 和 values 以目标编号为键，键集合相同。每个计划来自同一快照：
None 表示缺档，不能选择。空元组表示目标已可恢复。其余计划由
(流名, 起点, 终点) 组成，位置为正整数，两端都包含。每个计划每条流
至多一段，所有计划中同一条流的起点相同。不同流的位置互相独立。

每条记录只需读取一次。budget 是非负整数，限制所有入选计划合并后
的记录总数。各目标价值均为正整数，即使共享记录也独立计分。返回
总价值最大的可行目标编号升序元组。平局先选实际读取条数少的，再选
编号元组字典序小的。没有可选目标返回 ()。不得修改输入。

最多 15 个目标，位置可达 10**15。本题不依赖 LAB-422。可以枚举目标
子集，禁止逐条展开归档。提示　类比 Go 后端合并多位消费者的补读请求，
按流记录最远位置。复盘　为什么先独立计算每个目标的费用再做普通背包
会漏掉可行组合？
"""

Span = tuple[str, int, int]
HOOK = "select_recovery_targets"


def solve(plans: dict[str, tuple[Span, ...] | None], values: dict[str, int],
          budget: int) -> tuple[str, ...]:
    raise NotImplementedError("TODO LAB-424")


def check():
    n = 10**15
    assert solve({}, {}, 0) == ()
    assert solve({"missing": None, "local": ()}, {"missing": 50, "local": 1}, 0) == ("local",)
    plans = {"z": (("x", 2, 4),), "b": (("y", 2, 2), ("x", 2, 3)),
             "a": (("y", 2, 5),), "huge": (("x", 2, n),)}
    values = {"a": 7, "b": 4, "z": 4, "huge": 100}
    original = plans.copy()
    assert solve(plans, values, 2) == ()
    assert solve(plans, values, 3) == ("b",)
    assert solve(plans, values, 4) == ("b", "z")
    assert solve(plans, values, n - 1) == ("huge", "z")
    assert plans == original
    cheaper = {"a": (("x", 3, 5),), "z": (("y", 3, 4),)}
    assert solve(cheaper, {"a": 4, "z": 4}, 3) == ("z",)
    assert solve({"p": (), "q": ()}, {"p": 1, "q": 1}, 0) == ("p", "q")
