"""LAB-329 草稿生成后有证据撤权，展示前如何避免旧结论泄漏？

budget 是允许尝试发布的总轮数。必须为非负整数，排除 bool，非法时先抛 ValueError。
每轮按顺序调用 read() 取得 AnswerView，draft(view) 生成 (标签, 引用编号元组)，
submit(view.version, verdict) 原子检查版本并尝试写入本地回答表。每项各一次。

submit 返回 True 就立即返回 "published"。False 表示版本过期且确认没有写入，
丢弃该草稿，在剩余预算内重新读取并完整重算。即使新旧观察相同也不能复用草稿。
预算耗尽（含起始为零）返回 "deferred"。任何回调抛错都原样传播，不自动重试。
不能自行删引用、改版本、打印草稿或调用外部服务。

提示：类比 Java 乐观锁。更新影响行数为零和数据库连接突然中断，含义相同吗？
复盘：即使旧引用全部仍可见，一条新出现的反证为什么也会让整份草稿失效？
"""

from collections.abc import Callable
from unittest.mock import Mock, call

from .answer_delivery import AnswerView, Verdict
from .report_verdict import DROP

HOOK = "refresh_answer"


def solve(budget: int, read: Callable[[], AnswerView], draft: Callable[[AnswerView], Verdict],
          submit: Callable[[int, Verdict], bool]) -> str:
    raise NotImplementedError("TODO LAB-329")


def check():
    forbidden = Mock(side_effect=AssertionError("不能执行回调"))
    for budget in (False, True, -1, 2.0):
        try:
            solve(budget, forbidden, forbidden, forbidden)
        except ValueError:
            continue
        raise AssertionError("非法预算")
    assert solve(0, forbidden, forbidden, forbidden) == "deferred"
    a = AnswerView(4, ((9, DROP.finding),))
    b = AnswerView(11, a.slots)
    c = AnswerView(15, ((9, None),))
    verdict = ("insufficient", ())
    for budget, decisions, status in ((4, [True], "published"), (2, [False, False], "deferred"),
                                      (3, [False, False, True], "published")):
        ops = Mock()
        ops.read.side_effect = [a, b, c]
        ops.draft.return_value = verdict
        ops.submit.side_effect = decisions
        assert solve(budget, ops.read, ops.draft, ops.submit) == status
        expected = []
        for view in (a, b, c)[:len(decisions)]:
            expected.extend([call.read(), call.draft(view), call.submit(view.version, verdict)])
        assert ops.mock_calls == expected
    for count, name in enumerate(("read", "draft", "submit"), 1):
        ops = Mock()
        ops.read.return_value = a
        ops.draft.return_value = verdict
        error = OSError(name)
        getattr(ops, name).side_effect = error
        try:
            solve(3, ops.read, ops.draft, ops.submit)
        except OSError as exc:
            assert exc is error and len(ops.mock_calls) == count
        else:
            raise AssertionError("不能吞掉回调异常")
