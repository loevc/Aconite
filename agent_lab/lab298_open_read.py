"""LAB-298 历史报告仍在库里，打开链接时还能显示吗？

调用方已开启只读事务。recipient 来自登录会话，key 是链接中的 (菜单编号, 消息编号)，
now 为可信的非负逻辑时刻。表结构见 read_receiver.create_receiver。字段格式合法。

只执行一条参数化查询，让数据库只返回有权展示的正文。grants 和 received 中的收件人、
菜单编号、消息编号都必须匹配请求，两表中完整书签也必须相同，且 now < grants.expires。
本题按打开时的当前授权判断。若重新授予了同一页，允许再次阅读，不依赖发送时的代次。
返回原始正文，保留空白与空字符串。未收录、无权、已过期、书签不一致统一返回 None。
禁止先把候选正文取到 Python 再过滤，不得修改数据、关闭连接或结束事务。异常原样传播。

提示：把它想成 Java 服务的一次带权限过滤的查询。先列出请求条件，再写两表的关联条件。
复盘：为什么一笔只读事务能提供一致视图，却不能跨越两次用户点击复用？
"""

import sqlite3
from contextlib import closing
from dataclasses import replace

from .read_receiver import SENT, create_receiver, query_open, store_grant, target

HOOK = "open_read"


def solve(db: sqlite3.Connection, recipient: str, key: tuple[str, str], now: int) -> str | None:
    raise NotImplementedError("TODO LAB-298")


def check():
    with closing(sqlite3.connect(":memory:")) as db:
        create_receiver(db)
        owner = replace(SENT, recipient="甲'乙", key=("m'4", "b"))
        fixtures = [(owner, " 结论\n"), (replace(owner, recipient="乙"), ""),
                    (replace(owner, key=("m'4", "c")), "另一条"), (replace(owner, key=("m5", "b")), "另一份")]
        for grant, body in fixtures:
            store_grant(db, grant)
            db.execute("INSERT INTO received VALUES (?,?,?,?,?,?,?,?)", (*target(grant), body))
        store_grant(db, replace(owner, key=("empty", "b")))
        db.commit()

        def opened(grant, now=19):
            db.execute("PRAGMA query_only=ON")
            try:
                with db:
                    db.execute("BEGIN")
                    return query_open(db, solve, grant.recipient, grant.key, now)
            finally:
                db.execute("PRAGMA query_only=OFF")

        for grant, body in fixtures:
            assert opened(grant) == body
            assert opened(grant, 20) is None
        assert opened(replace(owner, key=("empty", "b"))) is None
        assert opened(replace(owner, recipient="陌生人")) is None
        for change in (dict(delivery="d8"), dict(revision=5), dict(total=3), dict(next_page=1)):
            with db:
                store_grant(db, replace(owner, mark=replace(owner.mark, **change)))
            assert opened(owner) is None
        with db:
            db.execute("DELETE FROM grants WHERE recipient=? AND menu_id=? AND message_id=?",
                       (owner.recipient, *owner.key))

        def detect_leak(raw):
            value = raw.decode("utf-8")
            if value == fixtures[0][1]:
                raise AssertionError("撤销后仍将原正文取到了 Python")
            return value

        db.text_factory = detect_leak
        try:
            assert opened(owner) is None
        finally:
            db.text_factory = str
        with db:
            store_grant(db, replace(owner, epoch=9, expires=30))
        assert opened(owner, 21) == fixtures[0][1]
