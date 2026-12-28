"""LAB-299 模型引用“发现磁盘故障”，原文却是“未发现磁盘故障”。如何拦住？

claims 是模型给出的 Citation 元组，key 是本轮来源别名，quote 是候选原文。
sources 是运行时提供的别名到 (菜单编号, 消息编号) 的映射，别名可能指向同一页。
open_page 已绑定当前用户、时刻和本轮只读事务。输入字段类型合法。

先检查整批。仅允许 1 至 5 条，每个别名必须存在，摘录不能全为空白或含 CR、LF。
同一实际页面的相同摘录不能重复。任一违规直接返回 None，不调用 open_page。

按提议顺序逐条核对。每个实际页面在本次调用内最多读取一次，不跨调用缓存。
正文按字面 '\\n' 分行，从 1 编号，空行也占位。摘录必须与其中一整行逐字符相等，
不去空白、不改写、不做子串匹配。遇到多处相同原文用最早行号。页面不可读（None）
或不匹配立即停止，整批返回 None。全部通过返回与输入顺序一致的行号元组。
不修改输入，读取异常原样传播。

提示：类比 Go 请求内缓存，注意别名与实际页面的区别。运行时只根据行号取可信原文。
复盘：逐行匹配可以阻止删掉行首的“未”，但能否发现模型漏引了下一行的限定条件？
"""

from collections.abc import Callable, Mapping
from unittest.mock import Mock, call

from .memory import Citation

HOOK = "verify_lines"
Key = tuple[str, str]


def solve(claims: tuple[Citation, ...], sources: Mapping[str, Key],
          open_page: Callable[[Key], str | None]) -> tuple[int, ...] | None:
    raise NotImplementedError("TODO LAB-299")


def check():
    a, b = ("m1", "b"), ("m2", "b")
    sources = {"A": a, "B": b, "C": a}
    first = Citation("A", "未发现磁盘故障")
    second = Citation("B", "已恢复")
    third = Citation("C", " 原样 ")
    reader = Mock(side_effect=["未发现磁盘故障\n\n 原样 \n 原样 ", "观察\n已恢复"])
    assert solve((first, second, third), sources, reader) == (1, 2, 3)
    assert reader.call_args_list == [call(a), call(b)]
    forbidden = Mock(side_effect=AssertionError("整批预检失败时不能读页"))
    five = tuple(Citation("A", str(i)) for i in range(5))
    assert solve(five, sources, Mock(side_effect=["0\n1\n2\n3\n4"])) == (1, 2, 3, 4, 5)
    for invalid in ((), five + (second,), (first, Citation("X", "未知")), (first, first),
                    (first, Citation("C", first.quote)), (first, Citation("B", " \t")),
                    (first, Citation("B", "多\n行")), (first, Citation("B", "回\r车"))):
        assert solve(invalid, sources, forbidden) is None
    for body in (None, "", "未发现磁盘故障。", " 未发现磁盘故障", "未发现磁盘故障\r\n下一行"):
        reader = Mock(side_effect=[body])
        assert solve((first, second), sources, reader) is None
        reader.assert_called_once_with(a)
    assert solve((Citation("A", "发现磁盘故障"),), sources, Mock(return_value=first.quote)) is None
    reader = Mock(side_effect=[first.quote, None])
    assert solve((first, second), sources, reader) is None
    assert reader.call_args_list == [call(a), call(b)]
    error = OSError("读取失败")
    try:
        solve((first,), sources, Mock(side_effect=error))
    except OSError as exc:
        assert exc is error
    else:
        raise AssertionError("读取异常不得吞掉")
    assert sources == {"A": a, "B": b, "C": a}
