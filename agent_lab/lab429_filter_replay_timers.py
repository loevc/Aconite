"""LAB-429 定时器改期后，如何过滤迟到和重复的唤醒消息？

模拟同一回放任务的单线程事件处理。generation 是已接受的最大代号，
due 为当前到期时刻，None 表示没有活动定时器。events 已按实际接收顺序
排列，每项为 (动作, 代号, 时刻)。不同动作的时刻含义不同，不可据此排序。

* set 的时刻为新到期时间，None 表示取消。仅当代号严格大于当前代号
  才替换状态。即使重复的 set 携带其他时间，也忽略。允许代号跳跃。
* fire 的时刻为实际收到回调的时间，保证是整数。仅当代号匹配、定时器
  活动且回调时刻不早于到期时间，才触发一次并清空到期时间，保留代号。
  提前回调不消费定时器。未知代号的回调直接丢弃，不预留、不推进代号。

返回 (最终代号, 最终到期时间或 None, 被接受的 fire 在本批中的零基下标元组)。
输入类型和动作可信，时刻 0 合法。要求 O(n) 时间，除输出外使用常量空间。
本题独立于 LAB-428，只返回决策，不创建真实定时器。

提示　类比 Go 中已进入队列的旧回调。取消后要保存什么，才能阻止重放？
复盘　若进程在调度任务后、持久化消费状态前崩溃，单靠代号能保证什么？
"""

HOOK = "filter_replay_timers"
TimerEvent = tuple[str, int, int | None]


def solve(generation: int, due: int | None,
          events: tuple[TimerEvent, ...]) -> tuple[int, int | None, tuple[int, ...]]:
    raise NotImplementedError("TODO LAB-429")


def check():
    assert solve(3, 8, ()) == (3, 8, ())
    assert solve(3, 0, (("fire", 3, 0),)) == (3, None, (0,))
    assert solve(3, 8, (("fire", 3, 7), ("set", 3, 1))) == (3, 8, ())
    events = (("fire", 9, 20), ("set", 4, 21), ("set", 6, 8), ("fire", 3, 22),
              ("fire", 6, 23), ("set", 6, 24), ("fire", 6, 25), ("set", 8, 30),
              ("fire", 8, 29), ("fire", 8, 30), ("fire", 8, 31))
    assert solve(3, 8, events) == (8, None, (4, 9))
    cancelled = (("set", 5, None), ("fire", 3, 10), ("set", 4, 9), ("fire", 4, 11))
    assert solve(3, 8, cancelled) == (5, None, ())
    assert solve(5, None, (("set", 5, 12), ("set", 9, 13))) == (9, 13, ())
