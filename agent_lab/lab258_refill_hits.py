"""LAB-258 过滤掉失效摘要后，继续翻页直到名额用完。

pages 按相关性降序排列，可能有空页和跨页重复。limit 为目标条数，budget 为页数上限，
均为非负整数。任一为零时不调用回调。每浏览一页消耗一页预算，包括全重复页。
每页只把首次见到的编号按原顺序组成元组交给 fetch 一次，没有新编号则跳过查询。
即便查无此文档也记为已查。fetch 返回按输入顺序排列的命中元组，快照固定。
每次 fetch 后调用一次 choose，传入截至当前的全部命中，返回至多 limit 个有效编号。
一旦选满立即停止，否则到页数耗尽或无页可读为止。返回 (最后选中的编号元组, 已浏览页数)，
没有选择结果时编号元组为空。输入只读，异常原样抛出。

提示：类比 Go 批量分页，已查编号、数据库命中和最终可见条目分别用什么记录？
复盘：为什么先按 limit 截取候选再做遗忘过滤，可能让 Agent 漏掉仍有效的偏好？
"""

from collections.abc import Callable
from unittest.mock import Mock, call

from .memory_forget import Hit, LANGUAGE, MIXED

HOOK = "refill_hits"
Keys = tuple[str, ...]
Hits = tuple[Hit, ...]


def solve(pages: tuple[Keys, ...], limit: int, budget: int,
          fetch: Callable[[Keys], Hits], choose: Callable[[Hits], Keys]) -> tuple[Keys, int]:
    raise NotImplementedError("TODO LAB-258")


def check():
    pages = (("summary-v1", "gone", "gone"), (), ("gone",), ("lang", "summary-v1"), ("extra",))
    fetch = Mock(side_effect=[(MIXED,), (LANGUAGE,)])
    choose = Mock(side_effect=[(), ("lang",)])
    assert solve(pages, 1, 5, fetch, choose) == (("lang",), 4)
    assert fetch.call_args_list == [call(("summary-v1", "gone")), call(("lang",))]
    assert choose.call_args_list == [call((MIXED,)), call((MIXED, LANGUAGE))]
    for limit, budget in ((0, 3), (1, 0)):
        assert solve(pages, limit, budget, fetch, choose) == ((), 0)
    fetch = Mock(return_value=())
    choose = Mock(return_value=())
    assert solve(pages, 2, 3, fetch, choose) == ((), 3)
    fetch.assert_called_once_with(("summary-v1", "gone"))
    choose.assert_called_once_with(())
    assert solve((("lang",), ()), 2, 5, Mock(return_value=(LANGUAGE,)),
                 Mock(return_value=("lang",))) == (("lang",), 2)
