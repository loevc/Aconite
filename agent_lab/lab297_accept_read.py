"""LAB-297 授权撤销与消息抵达相遇，接收方应先查什么？

调用方已开启 BEGIN IMMEDIATE。两张表见 read_receiver.create_receiver。ticket 是已认证
发送方在发出时持有的 ReadGrant，now 是接收方当前逻辑时刻。所有字段格式合法。

1. 先查本地 grants。收件人、菜单编号、消息编号、完整书签和 epoch 全部匹配，
   且 now 严格小于本地 expires 才允许继续。连续续期只看本地到期时间。
   其余情况返回 denied，不能访问 received，包括已经收录过的请求。
2. 以 (recipient, menu_id, message_id) 查询 received。已存在时，完整书签和正文
   均相同返回 duplicate，否则返回 conflict。授权代次不参与去重。正文保留原始空白。
3. 不存在才插入并返回 accepted。不得修改授权或覆盖旧记录。使用参数化 SQL，
   所有操作使用传入的连接，不提交、不回滚、不关闭，异常原样传播。

提示：类比 Java 服务在同一个事务里检查权限和写业务表。两个写者按拿到写锁的顺序处理。
复盘：如果权限数据只来自另一个服务的延迟缓存，本地事务还能保证什么？
"""

import sqlite3
from contextlib import closing
from dataclasses import replace

from .read_outbox import ReadGrant
from .read_receiver import SENT, create_receiver, records, store_grant, target

HOOK = "accept_read"


def solve(db: sqlite3.Connection, ticket: ReadGrant, body: str, now: int) -> str:
    raise NotImplementedError("TODO LAB-297")


def check():
    ticket = replace(SENT, recipient="甲'乙", key=("m'4", "b"), expires=10)
    current = replace(ticket, expires=20)
    body = "甲'乙\n"
    with closing(sqlite3.connect(":memory:", cached_statements=0)) as db:
        create_receiver(db)
        db.execute("BEGIN IMMEDIATE")
        store_grant(db, current)
        assert solve(db, ticket, body, 12) == "accepted"
        saved = ((*target(ticket), body),)
        assert db.in_transaction and records(db, "received") == saved
        assert solve(db, ticket, body, 13) == "duplicate"
        assert solve(db, ticket, body.strip(), 13) == "conflict"

        def forbid_history(action, table, column, database, source):
            return sqlite3.SQLITE_DENY if table == "received" else sqlite3.SQLITE_OK

        db.set_authorizer(forbid_history)
        try:
            for wrong in (replace(ticket, recipient="乙"), replace(ticket, epoch=4),
                          replace(ticket, key=("x", "b")), replace(ticket, key=("m'4", "y")),
                          replace(ticket, mark=replace(ticket.mark, revision=5)),
                          replace(ticket, mark=replace(ticket.mark, next_page=1)),
                          replace(ticket, mark=replace(ticket.mark, total=3)),
                          replace(ticket, mark=replace(ticket.mark, delivery="d8"))):
                assert solve(db, wrong, body, 13) == "denied"
            assert solve(db, replace(ticket, expires=40), body, 20) == "denied"
        finally:
            db.set_authorizer(None)
        assert records(db, "grants") == ((*target(current), current.epoch, current.expires),)
        renewed = replace(current, epoch=4)
        store_grant(db, renewed)
        assert solve(db, renewed, body, 14) == "duplicate"
        changed = replace(renewed, mark=replace(ticket.mark, revision=5))
        store_grant(db, changed)
        assert solve(db, changed, body, 15) == "conflict"
        assert records(db, "received") == saved
        other = replace(current, recipient="另一位")
        store_grant(db, other)
        assert solve(db, other, body, 16) == "accepted"
        assert len(records(db, "received")) == 2 and db.in_transaction
        db.rollback()
        assert records(db, "received") == ()
