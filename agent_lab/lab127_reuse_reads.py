"""LAB-127 · 在已知目标版本时复用部分读数。

required 不含重复项。cache 来自同一工单、授权范围与参数，顺序任意。
按 required 顺序为每个工具最多保留一条主机、启动标识和修订号都与
target 相同的读数。完全相同的副本可以合并。若同一工具在目标版本
有不同值，该工具的所有副本都放弃。其他版本的值不参与冲突判定。
提示　类比 Java Map，对一个键连续执行 put 会丢失哪些冲突信息？
复盘　如果同一个工具接受不同时间窗口，缓存键还需要什么？
"""

from .consistency import Reading, Version
from .runtime import Event

HOOK = "reuse_reads"


def solve(required: tuple[str, ...], cache: tuple[Reading, ...], target: Version) -> tuple[Reading, ...]:
    raise NotImplementedError("TODO LAB-127")


def check():
    v = Version("x", "one", 2)
    a, b = Reading(v, Event("a", "1")), Reading(v, Event("b", "2"))
    other = Reading(v, Event("a", "3"))
    stale = tuple(Reading(w, other.event) for w in (Version("y", "one", 2),
                  Version("x", "two", 2), Version("x", "one", 1)))
    pair = ("a", "b")
    assert solve(pair, stale, v) == ()
    assert solve(pair, (b, a, *stale, b), v) == (a, b)
    assert solve(pair, (a, other, b, a), v) == (b,), "第三条副本不能抹掉冲突"
    assert solve(("b",), (a, b), v) == (b,)
    assert solve((), (a,), v) == ()
    assert solve(pair, (), v) == ()
