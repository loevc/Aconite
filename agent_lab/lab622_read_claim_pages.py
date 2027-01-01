"""LAB-622 复核跨页进行，怎样避免把新版日志拼入旧报告？

requests 是已通过整页授权的 (来源, 页号, 待复核行号元组) 请求流。
每页仅出现一次。versions 给出预检时各来源锁定的版本号，不同来源
可不同。manifest 将 (来源, 页号) 映射到该版本的完整行号集合。
输入三者一致，行号全局唯一。无需完成 LAB-621。

按请求顺序调用本地只读回调 read(来源, 页号, 锁定版本)，每页一次。
回调返回 (实际来源, 实际页号, 实际版本, 一次性行流)。先核对前三项，
任一不符就拒绝，不能迭代该页行流。通过后逐行核对 (行号, 状态)，
顺序任意，必须与该页清单一一对应，不可重复、缺失或夹带其他行。
状态只能是 passed、failed、skipped 或 ready。非目标行也要检查。

任一核对失败抛 ValueError，立即停止后续请求，不重试，不返回部分
结果。全部通过后按请求顺序、再按各请求内行号出现顺序返回
(行号, 状态) 元组组成的元组，仅输出待复核行。无需连接外部服务。

请求流只能读一次。总输入长度 N，目标期望时间和空间 O(N+1)。
提示　类比 Java 服务先核对响应头再消费响应体。原始清单不可修改，
如何另记每页已经读到的编号？复盘　为什么两页版本彼此相同仍可能
不满足预检时的约定？
"""

from collections.abc import Callable, Iterable

HOOK = "read_claim_pages"
Request = tuple[str, int, tuple[int, ...]]
Row = tuple[int, str]
Read = Callable[[str, int, int], tuple[str, int, int, Iterable[Row]]]


def solve(
    requests: Iterable[Request], versions: dict[str, int],
    manifest: dict[tuple[str, int], frozenset[int]], read: Read,
) -> tuple[Row, ...]:
    raise NotImplementedError("TODO LAB-622")


def check():
    requests = (("log", 1, (0, 4)), ("probe", 1, (1,)), ("log", 2, (2,)))
    versions = {"log": 7, "probe": 3}
    pages = {("log", 1): ((4, "ready"), (3, "failed"), (0, "passed")),
             ("probe", 1): ((1, "skipped"),), ("log", 2): ((2, "passed"),)}
    manifest = {key: frozenset(i for i, _ in rows) for key, rows in pages.items()}
    calls = []

    def read(source, page, version):
        calls.append((source, page, version))
        return source, page, version, iter(pages[source, page])

    assert solve(iter(()), versions, manifest, read) == ()
    assert solve(iter(requests), versions, manifest, read) == (
        (0, "passed"), (4, "ready"), (1, "skipped"), (2, "passed"))
    assert calls == [("log", 1, 7), ("probe", 1, 3), ("log", 2, 7)]

    def forbidden():
        raise AssertionError("响应头不符时不得读取行流")
        yield

    def reject(source, page, version):
        calls.append((source, page, version))
        return response

    valid = pages["log", 1]
    for response in (
        ("log", 1, 8, forbidden()), ("probe", 1, 7, forbidden()), ("log", 2, 7, forbidden()),
        ("log", 1, 7, iter(valid + valid[:1])), ("log", 1, 7, iter(valid + ((2, "passed"),))),
        ("log", 1, 7, iter(valid[::2])), ("log", 1, 7, iter(valid[::2] + ((3, "unknown"),))),
    ):
        calls.clear()
        try:
            solve(iter(requests), versions, manifest, reject)
        except ValueError:
            assert calls == [("log", 1, 7)]
        else:
            raise AssertionError("必须拒绝异常页")
