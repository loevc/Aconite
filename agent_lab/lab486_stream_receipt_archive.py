"""LAB-486 只取一条回执就停止，打开的归档块和读者引用由谁释放？

实现可关闭的惰性生成器。首次 next 时进入 pin() 上下文取得代次整数，
再调用一次 keys(generation) 获得有序块名迭代器。对每个块进入
open_block(generation, key) 上下文，按原序逐条产出其中的回执条目。
块可以为空。回调已绑定同一归档，无需完成 LAB-485。

创建生成器不应调用回调。整个遍历只固定一次代次，同一时间最多打开
一个块。当前块退出后才能请求下一个块名。不得预读条目或缓存整块。
自然耗尽、调用 close()、迭代抛错时都要先退出当前块再释放代次，
异常原样传播。未启动就关闭时不应申请资源。上下文均不吞异常。

提示　类比 Java Stream 的 try-with-resources。生成器在 yield 时暂停，
想想此时哪些 with 还要保持有效。调用者提前 break 时可使用
contextlib.closing 明确关闭。复盘　长期不关闭的消费者会怎样影响旧代次回收？
"""

from collections.abc import Callable, Generator, Iterator
from contextlib import AbstractContextManager, contextmanager

HOOK = "stream_receipt_archive"
Entry = tuple[int, tuple[int, str, int]]
OpenBlock = Callable[[int, str], AbstractContextManager[Iterator[Entry]]]


def solve(pin: Callable[[], AbstractContextManager[int]], keys: Callable[[int], Iterator[str]],
          open_block: OpenBlock) -> Generator[Entry, None, None]:
    raise NotImplementedError("TODO LAB-486")


def check():
    events = []
    failure = OSError("归档中断")
    first, last = (1, (2, "running", 1)), (2, (2, "done", 3))

    @contextmanager
    def pin():
        events.append("pin")
        try:
            yield 7
        finally:
            events.append("release")

    def keys(generation):
        assert generation == 7
        for key in ("a", "empty", "b"):
            events.append(key)
            yield key

    @contextmanager
    def block(generation, key):
        assert generation == 7
        events.append("open " + key)

        def read():
            if key == "a":
                events.append("read")
                yield first
                events.append("more")
            if key == "b":
                if broken:
                    raise failure
                yield last

        try:
            yield read()
        finally:
            events.append("close " + key)

    broken = False
    solve(pin, keys, block).close()
    stream = solve(pin, keys, block)
    assert events == []
    assert next(stream) == first
    prefix = ["pin", "a", "open a", "read"]
    assert events == prefix
    stream.close()
    stream.close()
    assert events == prefix + ["close a", "release"]
    full = prefix + ["more", "close a", "empty", "open empty", "close empty",
                     "b", "open b", "close b", "release"]
    events.clear()
    assert tuple(solve(pin, keys, block)) == (first, last)
    assert events == full
    events.clear()
    broken = True
    try:
        tuple(solve(pin, keys, block))
    except OSError as exc:
        assert exc is failure
    else:
        raise AssertionError("归档读取失败必须向调用方传播")
    assert events == full
