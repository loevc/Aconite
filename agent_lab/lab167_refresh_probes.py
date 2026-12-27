"""LAB-167 · 按恢复时的权限和价格重建候选工具。

cursor 是用旧报价重放得到的状态。catalog 是新目录，名称唯一，工具单价
为正，offers 非空。allowed 是本次允许新采集的证据 ID，不影响已有事实。
有在途请求时返回空元组。否则按新目录原顺序保留满足所有条件的工具：
名称未在 spent_tools 中，单价不超过余额，所有可能产出都在授权范围内，
至少能提供一条已知事实之外的证据。联合工具不能通过删除部分产出来授权。
候选之间不预扣预算，返回 Probe 元组，不改变输入。
提示　类比 Java 服务重启后刷新配置。历史扣款与当前报价分别来自哪里？
复盘　只检查目标证据的权限，为什么可能导致联合查询越权？
"""

from .continuation import Cursor
from .recheck import Probe

HOOK = "refresh_probes"


def solve(cursor: Cursor, catalog: tuple[Probe, ...], allowed: frozenset[str]) -> tuple[Probe, ...]:
    raise NotImplementedError("TODO LAB-167")


def check():
    from dataclasses import replace
    from .continuation import Entry

    state = Cursor(frozenset("a"), frozenset({"used"}), 3, None)
    catalog = (Probe("used", 1, frozenset("b")), Probe("z", 3, frozenset("ab")),
               Probe("known", 1, frozenset("a")), Probe("a", 2, frozenset("b")),
               Probe("cost", 4, frozenset("b")), Probe("extra", 1, frozenset("bc")))
    assert solve(state, catalog, frozenset("ab")) == (catalog[1], catalog[3])
    assert solve(state, catalog, frozenset("b")) == (catalog[3],)
    assert solve(state, catalog, frozenset()) == ()
    assert solve(replace(state, balance=0), catalog, frozenset("abc")) == ()
    pending = replace(state, pending=Entry("r", "used", None))
    assert solve(pending, catalog, frozenset("abc")) == ()
