"""LAB-433 登记成功后进程崩溃，重启时该补投哪些消息？

ledger 为同一任务的成功登记表。每个请求编号对应 (预期版本, 区间元组)，
每段为 (流名, 首位置, 末位置)。版本互异，按版本升序表示登记顺序。
一个请求可有同一流的多段，以原始零基下标为序。消息标识固定为
(请求编号, 预期版本, 原始段下标)，重试沿用该标识。输入类型可信。

acks 是持久化的队列确认标识，可能乱序、重复。未知编号、版本不匹配、
负下标和越界下标都不能确认任何段。其余确认按标识去重。
每条流本批只允许选择按登记顺序最早的未确认段，即使批次仍有余量，
也不能越过它继续投递同一流。各流互不阻塞。把候选按 (版本, 原始下标)
升序排列，最多返回 limit 个标识组成的元组。limit 为非负整数。

不得修改输入、展开区间或发送消息。提示　类比 Java 服务的事务发件箱。
确认是针对消息标识的，不能用最大已确认下标代表整个前缀。
复盘　若队列已经接收消息，进程却在确认落盘前退出，消费者该如何应对？
"""

HOOK = "recover_replay_outbox"
Work = tuple[tuple[str, int, int], ...]
Message = tuple[str, int, int]


def solve(ledger: dict[str, tuple[int, Work]], acks: tuple[Message, ...],
          limit: int) -> tuple[Message, ...]:
    raise NotImplementedError("TODO LAB-433")


def check():
    ledger = {"a": (9, (("x", 8, 10**15), ("z", 1, 1))),
              "z": (3, (("x", 1, 3), ("y", 1, 2), ("x", 4, 7)))}
    original = ledger.copy()
    x, y, more = ("z", 3, 0), ("z", 3, 1), ("z", 3, 2)
    last, other = ("a", 9, 0), ("a", 9, 1)
    bad = (("z", 9, 0), ("z", 3, -1), ("z", 3, 3), ("missing", 3, 1))
    assert solve({}, bad, 5) == ()
    assert solve(ledger, (), 0) == ()
    assert solve(ledger, bad, 10) == (x, y, other)
    assert solve(ledger, (more, y, y), 1) == (x,)
    assert solve(ledger, (*bad, x), 5) == (y, more, other)
    assert solve(ledger, (more, x, y), 2) == (last, other)
    assert solve(ledger, (last, other, y, x, more), 5) == ()
    assert ledger == original
