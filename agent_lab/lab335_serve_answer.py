"""LAB-335 综合题：从请求到展示，何时可以返回回答？

实现一次请求的编排。回调已绑定可信身份，分别管理自己的事务。
返回 (状态, 回答或 None)。所有回调异常原样传播，不重试，不等待，不打印草稿。

1. 调用 claim() 一次。wait 返回 pending，review 返回 review，stale 返回
   unavailable，均不带回答。ready 直接进入第 3 步。
2. 如果获得 GenerationClaim，调用 generate(原领取记录) 一次，再调用
   seal(原领取记录, 原草稿) 一次。stored 和 duplicate 进入第 3 步。
   conflict 返回 review，fenced 返回 pending，stale 返回 unavailable。
3. 调用 read() 一次，在新的只读快照中按当前权限读取。返回 None 时给出
   ("unavailable", None)，否则返回 ("answered", 读到的原对象)。
   即使提交刚刚成功也不能直接展示草稿。未知领取或写入状态抛 ValueError。

提示：类比 Go 的短事务服务层，耗时生成发生在两次数据库事务之间。
复盘：为何等待者收到 pending 后应交还调度权？为什么提交异常不能直接重发？
"""

from collections.abc import Callable
from unittest.mock import Mock, call

from .answer_delivery import Audience, GenerationClaim, GenerationLease, Verdict

HOOK = "serve_answer"


def solve(claim: Callable[[], GenerationClaim | str], generate: Callable[[GenerationClaim], Verdict],
          seal: Callable[[GenerationClaim, Verdict], str], read: Callable[[], Verdict | None]
          ) -> tuple[str, Verdict | None]:
    raise NotImplementedError("TODO LAB-335")


def check():
    token = GenerationClaim(Audience("t", "a", "x"), 5, 9, GenerationLease("w", 4, 30))
    draft = ("supported", (42, 71))
    opened = tuple([draft[0], draft[1]])
    for start, save, visible, status in (
        ("ready", None, opened, "answered"), ("ready", None, None, "unavailable"),
        ("wait", None, None, "pending"), ("review", None, None, "review"),
        ("stale", None, None, "unavailable"), (token, "stored", opened, "answered"),
        (token, "duplicate", opened, "answered"), (token, "stored", None, "unavailable"),
        (token, "conflict", None, "review"), (token, "fenced", None, "pending"),
        (token, "stale", None, "unavailable"),
    ):
        ops = Mock()
        ops.claim.return_value = start
        ops.generate.return_value = draft
        ops.seal.return_value = save
        ops.read.return_value = visible
        result = solve(ops.claim, ops.generate, ops.seal, ops.read)
        assert result == (status, visible) and result[1] is visible
        expected = [call.claim()]
        if start is token:
            expected += [call.generate(token), call.seal(token, draft)]
        if start == "ready" or save in ("stored", "duplicate"):
            expected.append(call.read())
        assert ops.mock_calls == expected
    for name in ("claim", "seal"):
        ops = Mock()
        ops.claim.return_value = token
        getattr(ops, name).return_value = "unexpected"
        try:
            solve(ops.claim, ops.generate, ops.seal, ops.read)
        except ValueError:
            ops.read.assert_not_called()
        else:
            raise AssertionError("未知状态必须拒绝")
    for count, name in enumerate(("claim", "generate", "seal", "read"), 1):
        ops = Mock()
        ops.claim.return_value = token
        ops.seal.return_value = "stored"
        fault = OSError(name)
        getattr(ops, name).side_effect = fault
        try:
            solve(ops.claim, ops.generate, ops.seal, ops.read)
        except OSError as exc:
            assert exc is fault and len(ops.mock_calls) == count
        else:
            raise AssertionError("异常不得吞掉")
