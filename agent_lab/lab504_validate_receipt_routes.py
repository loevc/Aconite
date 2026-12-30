"""LAB-504 所有分片都已回包，为什么仍可能漏算一部分账单？

为 LAB-503 生成 required。batches 是按请求顺序排列的互异批号。
routes 是目标版本下只能读取一次的乱序清单，每项为 (批号, 分片号,
二进制前缀)。每条账单的路由键恰有 width 位，前缀匹配该键开头
的若干位，空串匹配全部。width 是正整数。

每个请求批次的每个可能键都必须恰好匹配一条规则。一个分片可以
拥有多个互不重叠的前缀，回包时会一次性汇总这些前缀。不同批次
互相独立。发现未请求批号、非 0/1 字符、超长前缀、重复规则、
重叠或缺口时抛 ValueError。同一分片内重叠也要拒绝。

返回按请求顺序插入的字典，值为该批所有分片号的 frozenset。
不能枚举全部键，width 可能为 128。无需完成 LAB-503。

提示　类比 Java 路由表中的前缀树。也可把前缀补成等长键，思考
它覆盖的最小值与最大值。复盘　为什么各规则覆盖的键数相加刚好
等于总键数，仍不能证明清单有效？
"""

from collections.abc import Iterable

HOOK = "validate_receipt_routes"
Route = tuple[int, int, str]


def solve(batches: tuple[int, ...], width: int, routes: Iterable[Route]
          ) -> dict[int, frozenset[int]]:
    raise NotImplementedError("TODO LAB-504")


def check():
    routes = ((3, 7, ""), (5, 2, "11"), (5, 1, "0"), (5, 1, "10"))
    for source in (iter(routes), reversed(routes)):
        result = solve((5, 3), 128, source)
        assert tuple(result.items()) == ((5, frozenset({1, 2})), (3, frozenset({7})))
        assert all(isinstance(ids, frozenset) for ids in result.values())
    assert solve((), 1, iter(())) == {}
    deep = tuple((5, 1, "1" * i + "0") for i in range(128))
    assert solve((5,), 128, iter(deep + ((5, 2, "1" * 128),))) == {5: frozenset({1, 2})}
    try:
        solve((5,), 128, iter(deep))
    except ValueError:
        pass
    else:
        raise AssertionError("最后一个键没有归属")
    assert solve((0,), 1, iter(((0, 1, "0"), (0, 2, "1")))) == {0: frozenset({1, 2})}
    for invalid in ((), ((5, 1, "0"), (5, 2, "10")),
                    ((5, 1, "0"), (5, 2, "00"), (5, 3, "11")),
                    ((5, 1, "00"), (5, 1, "0"), (5, 1, "11")),
                    ((5, 1, ""), (5, 1, "")), ((5, 1, ""), (6, 2, "")),
                    ((5, 1, "0"), (5, 2, "2")), ((5, 1, "000"),)):
        try:
            solve((5,), 2, iter(invalid))
        except ValueError:
            continue
        raise AssertionError("应拒绝不合法的路由清单")
