"""LAB-449 审计第二页之前有人提交确认，怎样避免报告混用两个时刻？

补全一个上下文管理器。db 是 SQLite WAL 模式的只读查询连接，可能已有
调用方的读事务。进入时若没有活动事务，开启自己的延迟读事务。否则复用
现有事务。进入 with 块之前，在该事务内读取 bucket 中 id=1 的 revision，
将其作为本轮审计上界 yield 一次。若该行缺失，抛出 ValueError。

块内调用方会用同一个连接分页查询，不会管理事务。即使新确认没有改变
revision，各页也必须看到进入时的同一份数据。正常或异常退出时只结束
自己开启的事务，包括读取上界失败时。已有事务必须保持活动，异常原样
传播。不得关闭连接、修改数据、切换日志模式或阻止另一连接提交。

提示　类比 Go 的只读事务。SQLite 的 BEGIN DEFERRED 与第一次实际读取
发生在不同时间，想想首次读取放在 yield 前后有何区别。
复盘　如果生成报告很慢，长时间保留读快照会给 WAL 回收带来什么影响？
"""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager

from .context_checkpoint import grant_audit_store

HOOK = "grant_audit_view"


@contextmanager
def solve(db: sqlite3.Connection) -> Iterator[int]:
    raise NotImplementedError("TODO LAB-449")
    yield  # 保留生成器结构，补全时替换为审计上界


def check():
    with grant_audit_store() as (writer, reader):
        sql = "SELECT count(*) FROM grant_acks"
        with solve(reader) as ceiling:
            assert ceiling == 9 and reader.in_transaction
            with writer:
                writer.execute("INSERT INTO grant_acks VALUES (9, 'A')")
                writer.execute("UPDATE bucket SET revision=10")
            assert reader.execute(sql).fetchone() == (0,)
            with solve(reader) as nested:
                assert nested == 9
            assert reader.in_transaction
        assert not reader.in_transaction and reader.execute(sql).fetchone() == (1,)
        failure = RuntimeError("分页中断")
        for borrowed in (False, True):
            if borrowed:
                reader.execute("BEGIN")
            try:
                with solve(reader) as ceiling:
                    assert ceiling == 10 and reader.in_transaction
                    raise failure
            except RuntimeError as error:
                assert error is failure
            else:
                raise AssertionError("分页异常不能被吞掉")
            assert reader.in_transaction == borrowed
            reader.rollback()
        with writer:
            writer.execute("DELETE FROM bucket")
        for borrowed in (False, True):
            if borrowed:
                reader.execute("BEGIN")
            try:
                with solve(reader):
                    raise AssertionError("缺少上界时不能开始审计")
            except ValueError:
                assert reader.in_transaction == borrowed
            reader.rollback()
