"""LAB-296 读完报告后权限发生变化，还能把内存中的正文发出去吗？

实现无副作用的授权判断。recipient、key、mark 来自可信任务上下文，分别表示收件人、
(菜单编号, 消息编号) 和完整书签。now 是当前逻辑时刻。current 是刚查询到的授权，
None 表示未获授权。prior 是本次读页通过时留下的授权快照。所有非空快照格式合法。

stage 只能是 read 或 send，now 必须是非负整数且排除 bool，否则先抛 ValueError。
其余情况只返回当前快照或 None。每个用到的快照都必须完整匹配这项任务。

* 两个阶段都要求 current 存在且 now 严格小于 current.expires。
* read 不接受任何 prior。send 要求 prior 存在且与 current 的 epoch 相同。
  同一代次允许连续续期，旧快照到期时间不用于发送判断。撤销再授权会更换代次。
* 通过返回 current 本身，拒绝返回 None。不能读取正文、查询数据库或执行投递。

提示：回顾 LAB-231 的连续授权。类比 Java 后端的权限版本号，区分续期和重新授予。
复盘：若授权恰好在最后一次检查与对方收录之间撤销，还需要哪一端参与检查？
"""

from dataclasses import replace

from .page_inbox import Bookmark
from .read_outbox import GRANT, ReadGrant

HOOK = "guard_read"


def solve(stage: str, recipient: str, key: tuple[str, str], mark: Bookmark, now: int,
          current: ReadGrant | None, prior: ReadGrant | None) -> ReadGrant | None:
    raise NotImplementedError("TODO LAB-296")


def check():
    grant = GRANT
    task = grant.recipient, grant.key, grant.mark
    renewed = replace(grant, expires=19)
    assert solve("read", *task, 0, grant, None) is grant
    assert solve("read", *task, 10, grant, grant) is None
    assert solve("read", *task, 11, grant, None) is None
    assert solve("send", *task, 10, grant, None) is None
    assert solve("send", *task, 11, grant, grant) is None
    assert solve("send", *task, 11, renewed, grant) is renewed
    assert solve("send", *task, 19, renewed, grant) is None
    assert solve("send", *task, 10, replace(grant, epoch=4), grant) is None
    assert solve("send", *task, 10, grant, replace(grant, epoch=2)) is None
    for other in (None, replace(grant, recipient="other"), replace(grant, key=("m4", "c")),
                  replace(grant, key=("m5", "b")), replace(grant, mark=replace(grant.mark, total=9)),
                  replace(grant, mark=replace(grant.mark, next_page=1)),
                  replace(grant, mark=replace(grant.mark, revision=5)),
                  replace(grant, mark=replace(grant.mark, delivery="d8"))):
        assert solve("read", *task, 10, other, None) is None
        assert solve("send", *task, 10, other, grant) is None
        assert solve("send", *task, 10, grant, other) is None
    fresh = ReadGrant("乙", ("m9", "a"), Bookmark("d3", 1, 6, 3), 7, 100)
    assert solve("send", fresh.recipient, fresh.key, fresh.mark, 99, fresh, fresh) is fresh
    for stage, tick in (("finish", 0), ("read", -1), ("send", True), ("read", 0.5)):
        try:
            solve(stage, *task, tick, None, None)
        except ValueError:
            continue
        raise AssertionError("无效阶段或时刻应先报错")
