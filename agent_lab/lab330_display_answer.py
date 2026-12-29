"""LAB-330 打开历史工单时，能否展示上一次发布的诊断？

db 为调用方开启的只读事务，view 来自该事务的 view_snapshot。answers 表见
answer_delivery.initialize。只读取 version 与 view.version 完全相同的回答，
缺失则返回 None。禁止使用历史版本兜底，也不要在读取时触发重新发布。

先校验存储格式。label 仅可为 supported、conflict、symptom、insufficient，
对应引用数为 2、2、1、0。refs 必须是 JSON 文本，解码为数组，元素为不重复的
正整数（排除 bool、浮点数），每个编号都在 view.slots 中且观察非 None。
任一格式、可见性或解析错误都返回 None，不调用 verify。

通过初检后调用一次可信的 verify(view)，它基于当前观察独立归因。仅当标签和
有序引用完全一致才返回 (标签, 引用编号元组)，否则返回 None。数据库和 verify
的异常原样传播。使用参数化 SQL，不改库、不管理事务、不输出存储的原始字符串。

提示：类比 Java 读取缓存，缓存命中后仍要检查值的类型和使用范围。
复盘：授权撤销又恢复后，为什么观察相同也不能直接降级读取旧版本？
"""

import json
import sqlite3
from collections.abc import Callable
from contextlib import closing
from unittest.mock import Mock

from .answer_delivery import AnswerView, Verdict, initialize, view_snapshot
from .page_inbox import inbox

HOOK = "display_answer"


def solve(db: sqlite3.Connection, view: AnswerView,
          verify: Callable[[AnswerView], Verdict]) -> Verdict | None:
    raise NotImplementedError("TODO LAB-330")


def check():
    with inbox() as path, closing(sqlite3.connect(path)) as db:
        initialize(path)
        db.execute("INSERT INTO answers VALUES (6, 'symptom', '[8]')")
        db.execute("INSERT INTO answers VALUES (9, 'symptom', '[8]')")
        view = view_snapshot(db)
        forbidden = Mock(side_effect=AssertionError("未通过初检不能重算"))

        def read(callback):
            db.execute("PRAGMA query_only=ON")
            try:
                result = solve(db, view, callback)
                assert db.in_transaction
                return result
            finally:
                db.execute("PRAGMA query_only=OFF")

        assert read(forbidden) is None
        for label, raw in (("unknown", "[]"), ("supported", "[42]"), ("conflict", "[42,42]"),
                           ("symptom", "[63]"), ("symptom", "[999]"), ("symptom", "[8.0]"),
                           ("symptom", "[true]"), ("symptom", '["8"]'), ("symptom", "[8"),
                           ("insufficient", "{}"), ("insufficient", None), ("insufficient", b"[]")):
            db.execute("INSERT OR REPLACE INTO answers VALUES (7,?,?)", (label, raw))
            assert read(forbidden) is None
        for expected in (("insufficient", ()), ("symptom", (8,)), ("supported", (42, 71))):
            db.execute("INSERT OR REPLACE INTO answers VALUES (7,?,?)", (expected[0], json.dumps(expected[1])))
            callback = Mock(return_value=expected)
            assert read(callback) == expected
            callback.assert_called_once_with(view)
        for wrong in (("conflict", (42, 71)), ("supported", (71, 42))):
            assert read(Mock(return_value=wrong)) is None
        fault = ValueError("归因失败")
        try:
            read(Mock(side_effect=fault))
        except ValueError as exc:
            assert exc is fault
        else:
            raise AssertionError("不能把回调失败当成 JSON 解析错误")
