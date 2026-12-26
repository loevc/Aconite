"""LAB-13 · 执行第一步前审查整张图。

返回首类错误码，优先级从高到低为 duplicate（节点重名）、missing（依赖未声明）、
cycle（含自环或局部环）。无异常返回 ok，空图也合法。重复依赖视为同一条边。
只分析结构，名称是非空字符串，可以是任意符号，工具白名单由执行器管理。
提示　思考能否在纸上逐轮删去可执行节点。若用深度优先搜索，区分在路径中与已完成。
复盘　看到一个可执行入口，能否证明整个计划一定能完成？
"""

from .planning import CYCLIC, DIAGNOSIS, MISSING, Step

HOOK = "validate"


def solve(plan: tuple[Step, ...]) -> str:
    raise NotImplementedError("TODO LAB-13")


def check():
    assert solve(()) == "ok", "空计划"
    assert solve(DIAGNOSIS) == "ok", "允许前向引用"
    assert solve(CYCLIC) == "cycle", "入口之外的环"
    assert solve(MISSING) == "missing", "缺失依赖"
    assert solve((Step("x", ("x",)),)) == "cycle", "自环"
    assert solve(CYCLIC + MISSING[1:]) == "duplicate", "重名优先"
    assert solve(CYCLIC + (Step("x", ("y",)),)) == "missing", "缺失优先"
    shared = (Step("a"), Step("b", ("a", "a")), Step("c", ("a",)), Step("d", ("b", "c")))
    assert solve(shared) == "ok", "共享前置并非环"
    loop = (Step("a", ("c",)), Step("b", ("a",)), Step("c", ("b",)))
    assert solve(loop) == "cycle", "三节点环"
