"""LAB-85 · 让取页预算真正限制下游调用次数，避免先拉全量再截断。

limit 是非负整数。首次用 "start" 调用 fetch，随后按上一页的 following 取页。
每读一页都必须把已读的完整元组交给 validate 一次，包括最后一个预算名额。
它遵循 LAB-84 的约定。只有 partial 且还有预算才继续；complete 或 invalid
立即停止。返回按读取顺序排列的全部页，包含触发 invalid 的那页，供调用方审计。
零预算返回空元组，不调用任一回调。不要自行读取回执内容或重试。
提示　类比 Go 的分页客户端。用回调记录调用顺序，验证没有多发一次请求。
复盘　如果每次校验都扫描整个前缀，读取 n 页累计要检查多少页？如何改成增量校验？
"""

from collections.abc import Callable

from .reservation import Page

HOOK = "paginate"


def solve(fetch: Callable[[str], Page], validate: Callable[[tuple[Page, ...]], str],
          limit: int) -> tuple[Page, ...]:
    raise NotImplementedError("TODO LAB-85")


def check():
    first = Page("s", "start", "opaque", ())
    end = Page("s", "opaque", None, ())
    loop = Page("s", "opaque", "start", ())
    for limit, second, verdict, expected in (
        (0, end, "complete", ()), (1, end, "complete", (first,)),
        (3, end, "complete", (first, end)), (4, loop, "invalid", (first, loop)),
    ):
        calls = []

        def fetch(cursor):
            calls.append(("fetch", cursor))
            assert len(calls) <= 2 * len(expected), "多发了取页请求"
            return {"start": first, "opaque": second}[cursor]

        def validate(prefix):
            calls.append(("validate", prefix))
            return "partial" if len(prefix) == 1 else verdict

        assert solve(fetch, validate, limit) == expected, "保留实际读到的页"
        wanted = []
        for i, page in enumerate(expected):
            wanted.extend([("fetch", page.cursor), ("validate", expected[:i + 1])])
        assert calls == wanted, "下一次取页前先校验当前前缀"

    bad = Page("s", "start", "start", ())
    cursors = []

    def cyclic(cursor):
        cursors.append(cursor)
        assert len(cursors) == 1, "首页已形成自环"
        return bad

    assert solve(cyclic, lambda _: "invalid", 2) == (bad,)
    assert cursors == ["start"]
