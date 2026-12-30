"""LAB-521 两个版本都不支持报告，为什么逐条核验却能通过？

只读 Agent 在内存里复核一份报告。stamp() 返回非递减、不会回绕的
整数版本号。写者串行更新，开始和结束时各加一，奇数表示正在写。
本题假设读写顺序和版本可见性由数据源保证。review() 每次重新读取
证据，返回 (状态, 档位)，例如 ("verified", None)、("gap", 0) 或
("unknown", 1)。无需完成 LAB-520。

attempts 为非负整数。每轮先读一次版本，奇数也消耗一轮，此时不得
调用 review 或再读版本。偶数时调用一次 review，再读一次版本。
只有前后版本一致才能立即返回 (版本号, 本轮原始结果)。其余情况
丢弃本轮结果。轮数耗尽返回 None。任一回调抛错时原样传播，不重试。

提示　类比 Java StampedLock 的乐观读，校验成功前别把结论写入报告。
复盘　为什么稳定版本下的 unknown 和始终读不到稳定版本需要分开处理？
"""

from collections.abc import Callable
from unittest.mock import Mock

HOOK = "read_stable_receipt"
Verdict = tuple[str, int | None]


def solve(
    attempts: int, stamp: Callable[[], int], review: Callable[[], Verdict]
) -> tuple[int, Verdict] | None:
    raise NotImplementedError("TODO LAB-521")


def check():
    ok, gap, missing = ("verified", None), ("gap", 0), ("unknown", 1)

    def run(budget, versions, results, expected, order):
        events = []
        stamps, reviews = iter(versions), iter(results)

        def read(kind, stream):
            events.append(kind)
            return next(stream)

        assert solve(budget, lambda: read("s", stamps), lambda: read("r", reviews)) == expected
        assert "".join(events) == order

    run(0, (), (), None, "")
    run(3, (1, 1, 3), (), None, "sss")
    run(4, (0, 0), (missing,), (0, missing), "srs")
    run(3, (1, 2, 4, 4, 4), (ok, gap), (4, gap), "ssrssrs")
    run(2, (2, 3, 4, 4), (gap, ok), (4, ok), "srssrs")
    run(1, (2, 6), (ok,), None, "srs")
    error = OSError("读取中断")
    for stamp, review in ((Mock(side_effect=[2, error]), Mock(return_value=ok)),
                          (Mock(return_value=2), Mock(side_effect=error))):
        try:
            solve(3, stamp, review)
        except OSError as exc:
            assert exc is error and review.call_count == 1
            assert stamp.call_count == (2 if review.side_effect is None else 1)
        else:
            raise AssertionError("必须传播读取异常")
