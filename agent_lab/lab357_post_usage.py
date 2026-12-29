"""LAB-357 怎样在重复投递和写入中断时保持账户与请求用量一致？

调用方已开启 BEGIN IMMEDIATE。表见 usage_ledger.prepare_ledger。owner 由
可信上下文提供，请求号只在账户内唯一。使用参数化 SQL，按 owner 和
incoming.request 读取 stream_usage。缺少请求抛 KeyError，不调用 reconcile。
将数据库中的 final 转为 bool，构造 UsageRecord，调用一次 LAB-356 的
reconcile(current, incoming)。其返回值可信，可能要求保留原记录。

若保留的记录等于 current，返回 "unchanged"，不执行写入。否则：
1. 新增计入和释放量之和大于零时，先更新对应 wallets 一行。冻结额减少
两者之和，spent 增加 charge，available 增加 release。账户缺失或冻结额
不足时抛 ValueError，不得写入。零增量时跳过账户更新。
2. 更新这条请求的四个用量字段为返回的 record 所示值，包括 final。
即使只有 final 改变也要写入。返回 "applied"。不插入、删除或替换行。

不要结束事务或吞掉异常。调用方负责提交或回滚。提示：类比 Spring 事务，
先想清楚哪些列表示账户合计，哪些列仅属于一条请求。复盘：若回执重投时
使用上次缓存的 current 代替事务内重读，会重复划走哪笔冻结额？
"""

import sqlite3
from collections.abc import Callable
from contextlib import closing
from unittest.mock import Mock

from .page_inbox import inbox
from .token_stream import StreamUsage, UsageRecord, UsageUpdate
from .usage_ledger import ESTIMATE, FINAL, OWNER, ledger_rows, post_once, prepare_ledger

HOOK = "post_usage"


def solve(db: sqlite3.Connection, owner: str, incoming: UsageRecord,
          reconcile: Callable[[UsageRecord, UsageRecord], UsageUpdate]) -> str:
    raise NotImplementedError("TODO LAB-357")


def check():
    with inbox() as path:
        prepare_ledger(path)
        wallets, usage = ledger_rows(path)
        adjust = Mock(return_value=UsageUpdate(FINAL, 5, 5))
        try:
            post_once(path, solve, OWNER, FINAL, adjust, interrupt=True)
        except sqlite3.IntegrityError as exc:
            assert str(exc) == "usage interrupted" and ledger_rows(path) == (wallets, usage)
        else:
            raise AssertionError("第二次写入异常应上抛")
        adjust.assert_called_once_with(ESTIMATE, FINAL)
        assert adjust.call_args.args[0].final is False
        assert post_once(path, solve, OWNER, FINAL, adjust) == ("applied", 2)
        wallets[0] = (OWNER, 55, 10, 35)
        usage[0] = (OWNER, "gen-7", 35, 0, 5, 1)
        assert ledger_rows(path) == (wallets, usage)
        keep = Mock(return_value=UsageUpdate(FINAL, 0, 0))
        assert post_once(path, solve, OWNER, ESTIMATE, keep) == ("unchanged", 0)
        keep.assert_called_once_with(FINAL, ESTIMATE)
        assert keep.call_args.args[0].final is True
        done = UsageRecord("gen-8", StreamUsage(10, 0, 0), True)
        estimate = UsageRecord("gen-8", done.usage, False)
        assert post_once(path, solve, OWNER, estimate, Mock(return_value=UsageUpdate(estimate, 10, 0))) == ("applied", 2)
        assert post_once(path, solve, OWNER, done, Mock(return_value=UsageUpdate(done, 0, 0))) == ("applied", 1)
        assert ledger_rows(path)[1][1] == (OWNER, "gen-8", 10, 0, 0, 1)
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("UPDATE wallets SET held=3 WHERE owner='乙'")
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            missing = Mock()
            try:
                solve(db, "乙", done, missing)
            except KeyError:
                missing.assert_not_called()
            else:
                raise AssertionError("不能借用其他账户的请求")
            try:
                solve(db, "乙", FINAL, Mock(return_value=UsageUpdate(FINAL, 35, 5)))
            except ValueError:
                assert db.total_changes == 0 and db.in_transaction
            else:
                raise AssertionError("冻结额不足不能结算")
