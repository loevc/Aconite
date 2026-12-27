"""LAB-218 草稿的结论正确，引用也足够且必要吗？

scope 是所有授权卷。先检查 answer 只能是 yes、no、unknown，引用不得重复或越界。
unknown 必须没有引用。结构非法直接返回 False，不能调用 assess。
assess(可见卷名 frozenset) 将未引用卷标记为缺数据，保留全部分母，返回 217 的答案字符串。
全量答案必须与草稿一致。unknown 至此通过。对于 yes 和 no，仅看引用也必须能推出
原答案，且单独去掉任一引用后都不能再推出原答案。空引用也可能足以证明恒真命题。
返回 bool。对同一可见集合至多查询一次，禁止枚举所有子集。回调异常原样传播。

提示：像 Go 单元测试中删去一条前置条件，看断言是否仍成立。用 frozenset 作缓存键。
复盘：为什么隐藏读数时不能直接把该卷从授权清单里删掉？
"""

from collections.abc import Callable
from unittest.mock import Mock

from .risk_answers import Draft

HOOK = "audit_proof"


def solve(scope: frozenset[str], draft: Draft, assess: Callable[[frozenset[str]], str]) -> bool:
    raise NotImplementedError("TODO LAB-218")


def check():
    scope = frozenset("abde")
    unused = Mock(side_effect=AssertionError)
    for bad in (Draft("yes", ("c",)), Draft("yes", ("b", "b")), Draft("unknown", ("a",)), Draft("ok", ())):
        assert solve(scope, bad, unused) is False
    assert solve(scope, Draft("unknown", ()), lambda _: "unknown") is True
    assert solve(scope, Draft("unknown", ()), lambda _: "yes") is False
    assert solve(scope, Draft("yes", ()), lambda _: "yes") is True
    assert solve(scope, Draft("no", ()), lambda _: "yes") is False
    for names, expected in ((("a", "b"), True), (("a",), False), (("a", "d", "b"), False)):
        seen = set()

        def assess(visible):
            assert isinstance(visible, frozenset) and visible <= scope and visible not in seen
            seen.add(visible)
            return "no" if frozenset("ab") <= visible else "unknown"

        assert solve(scope, Draft("no", names), assess) is expected
        assert scope in seen and len(seen) <= len(names) + 2
    full = Mock(side_effect=lambda visible: "yes" if visible == scope else "unknown")
    assert solve(scope, Draft("yes", tuple(sorted(scope))), full) is True
    assert full.call_count == 5
