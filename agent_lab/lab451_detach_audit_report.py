"""LAB-451 报告生成很慢，怎样让 SQLite 早点释放读快照？

source 是只能进入一次的上下文管理器。进入后得到 (版本上界, 证据迭代器)。
每行是 LAB-448 的 (版本, 状态)，按版本递增，可能跳号。迭代器只能在
上下文内读取。limit 是可暂存的最大行数，非负。render(上界, 证据元组)
模拟耗时的报告生成，返回文本。输入可信。

在快照内按原顺序收集证据。若发现第 limit + 1 行，立即停止读取，
退出上下文后返回 ("overflow", None)，不能生成部分报告。恰好满额和空集
都可以生成。完整读取后先退出上下文，再调用一次 render，返回
("ready", 文本)。进入、迭代、退出或生成时的异常原样传播。读取失败
或快照退出失败时不能调用 render。不得自行查询数据库或重开快照。

提示　类比 Go 的 sql.Rows。迭代器依赖连接，报告只需要不可变数据。
思考如何用 itertools.islice 限制读取量，以及 with 块内 return 表达式
和 __exit__ 的执行顺序。复盘　超出内存预算时，怎样临时保存完整证据，
并保证报告生成失败时也能清理临时文件？
"""

from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager, contextmanager

HOOK = "detach_audit_report"
Row = tuple[int, str]
Source = AbstractContextManager[tuple[int, Iterator[Row]]]


def solve(source: Source, limit: int,
          render: Callable[[int, tuple[Row, ...]], str]) -> tuple[str, str | None]:
    raise NotImplementedError("TODO LAB-451")


def check():
    events = []
    rows = ((2, "pending"), (8, "legacy"))
    error = RuntimeError("模拟故障")

    @contextmanager
    def source(data, failure=None):
        def read():
            for item in data:
                events.append(item)
                yield item
            if failure == "read":
                raise error

        events.append("enter")
        try:
            yield 10, read()
        finally:
            events.append("exit")
            if failure == "exit":
                raise error

    def render(high, evidence):
        assert events[-1] == "exit"
        events.append((high, evidence))
        return "报告"

    for data, limit in ((rows, 2), (rows, 3), ((), 0)):
        events.clear()
        assert solve(source(data), limit, render) == ("ready", "报告")
        assert events == ["enter", *data, "exit", (10, data)]
    for limit in (0, 1):
        events.clear()
        assert solve(source(rows, "read"), limit, render) == ("overflow", None)
        assert events == ["enter", *rows[:limit + 1], "exit"]
    for failure in ("read", "exit"):
        events.clear()
        try:
            solve(source(rows, failure), 2, render)
        except RuntimeError as caught:
            assert caught is error and events == ["enter", *rows, "exit"]
        else:
            raise AssertionError("快照异常必须传播")

    def fail_render(high, evidence):
        assert events[-1] == "exit"
        raise error

    events.clear()
    try:
        solve(source(rows), 2, fail_render)
    except RuntimeError as caught:
        assert caught is error and events == ["enter", *rows, "exit"]
    else:
        raise AssertionError("报告异常必须传播")
