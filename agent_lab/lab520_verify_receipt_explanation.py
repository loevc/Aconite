"""LAB-520 复核精度不足的解释时，一条规则的记录丢失了，还能下结论吗？

limit 为 0 至 6，引用 ids 是严格递增的非负规则编号元组，可能为空。
按档位 0 到 limit、同档按 ids 顺序调用 probe(编号, 档位)，每对至多
一次。True 表示确认该规则失真，False 表示确认未失真，None 表示
记录缺失。回调异常原样传播。无需完成 LAB-519。

同档首次确认失真后停止查该档。若某档所有引用均未失真，立即返回
("gap", 该档位)，说明引用不足，不能推断未引用的规则也全部通过。
若查完仍有档位既没有确认失真，又有记录缺失，返回 ("unknown",
最早这样的档位)。其余情况返回 ("verified", None)。只核验覆盖，
不重新优化引用数。

提示　类比 Java 的可空 Boolean，考虑同档多个结果做逻辑或，再跨档
做逻辑与。复盘　为何一个确定的反例能推翻先前的未知状态？
"""

from collections.abc import Callable

HOOK = "verify_receipt_explanation"


def solve(limit: int, ids: tuple[int, ...], probe: Callable[[int, int], bool | None]
          ) -> tuple[str, int | None]:
    raise NotImplementedError("TODO LAB-520")


def check():
    def run(rows, expected, calls):
        seen = []

        def probe(rule, digits):
            seen.append((rule, digits))
            return rows[digits][(3, 8).index(rule)]

        assert solve(len(rows) - 1, (3, 8), probe) == expected
        assert seen == calls

    run(((None, True), (True, None)), ("verified", None), [(3, 0), (8, 0), (3, 1)])
    run(((None, False), (False, False), (True, True)), ("gap", 1),
        [(3, 0), (8, 0), (3, 1), (8, 1)])
    run(((True, False), (False, None), (None, None)), ("unknown", 1),
        [(3, 0), (3, 1), (8, 1), (3, 2), (8, 2)])
    assert solve(6, (0,), lambda r, d: d < 6) == ("gap", 6)

    def unavailable(rule, digits):
        raise LookupError("记录读取失败")

    assert solve(0, (), unavailable) == ("gap", 0)
    try:
        solve(0, (1,), unavailable)
    except LookupError as exc:
        assert exc.args == ("记录读取失败",)
    else:
        raise AssertionError("回调异常必须原样传播")
