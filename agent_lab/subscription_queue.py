"""在两次轮询之间回放窗口变更，全程使用内存快照。"""

from dataclasses import dataclass, replace

from .answer_signals import READER, Subscription


@dataclass(frozen=True)
class SubscriptionWindow:
    token: str
    sub: Subscription


@dataclass(frozen=True)
class SweepResult:
    pending: tuple[SubscriptionWindow, ...]
    events: tuple[tuple[str, str], ...]
    retry: bool


@dataclass(frozen=True)
class SweepNotice:
    batch_id: str
    window: SubscriptionWindow
    status: str


def redeliver_scene(policy, case):
    if case == "trace-redeliver-demo":
        return ("A 已确认，B 已处理但回执丢失，C 暂时拒收。",
                "发送方只知道 B 超时。下一次应该重试谁？怎样避免 B 被唤醒两次？")
    if policy.deliver_notices is None:
        raise ValueError("需要 LAB-343")
    a, b, c, d = (SubscriptionWindow(t, Subscription(replace(READER, ticket=t), 3, 7, 0))
                  for t in "ABCD")
    current = (a, b, c, d)
    events = (("A", "changed"), ("B", "reset"), ("C", "stale"))
    if case == "trace-redeliver-flow":
        if policy.sweep_step is None:
            raise ValueError("需要 LAB-342")

        def poll(group):
            if group != (b.sub, a.sub, c.sub):
                raise ValueError("查询顺序应为 B A C")
            return ((0, "reset"), (1, "changed"), (2, "stale"))

        result = policy.sweep_step((b, a, c, d), current, 3,
                                   lambda *_: ((1, 0, 2), (d,)), poll)
        if result != SweepResult((d,), (events[1], events[0], events[2]), False):
            raise ValueError("检查 LAB-342 的巡检进度和窗口事件")
        events = result.events
    windows = {w.token: w for w in current}
    batch = tuple(SweepNotice("round-7/1", windows[t], status) for t, status in events)
    attempts = []
    received = set()
    effects = []

    def send(notice):
        token = notice.window.token
        key = (notice.batch_id, token)
        first = notice not in attempts
        attempts.append(notice)
        if first and token == "C":
            return False
        if key not in received:
            received.add(key)
            effects.append(token)
        if first and token == "B":
            raise TimeoutError("回执丢失")
        return True

    retry = policy.deliver_notices(batch, current, send)
    expected = tuple(n for n in batch if n.window.token != "A")
    if tuple(attempts) != batch or retry != expected:
        raise ValueError("超时后继续投递，只保留未确认的原通知")
    reopen = case == "trace-redeliver-reopen"
    live = (c, replace(b, sub=replace(b.sub, epoch=4)) if reopen else b, d)
    remaining = policy.deliver_notices(retry, live, send)
    second = expected[1:] if reopen else expected
    if remaining != () or tuple(attempts) != batch + second or sorted(effects) != ["A", "B", "C"]:
        raise ValueError("重试应保留通知标识并跳过已更换身份的窗口")
    return ("首次 A 确认，B 回执丢失，C 暂拒。",
            "B 已重新授权，只重试 C。" if reopen else "重试 B C，接收端按批次和窗口去重。",
            f"共尝试 {len(attempts)} 次，实际唤醒 {len(effects)} 次。")


def step_scene(policy, case):
    if case == "trace-step-demo":
        return ("首次巡检 A B C，查询 A B 超时。重试时列表变成 X C B A。",
                "如果重新开启巡检，先查的是谁？如果直接采用成功后的剩余名单，又漏掉了谁？")
    if policy.sweep_step is None:
        raise ValueError("需要 LAB-342")
    flow = case == "trace-step-flow"
    if flow and policy.plan_sweep is None:
        raise ValueError("需要 LAB-341")
    a, b, c, x = (SubscriptionWindow(t, Subscription(replace(READER, ticket=t), 3, 7, 0))
                  for t in "ABCX")
    initial = (a, b, c)
    quiet = case == "trace-step-quiet"
    calls = []

    def first_plan(pending, current, limit):
        return (0, 1), (c,)

    def poll(group):
        calls.append(group)
        if quiet:
            return ()
        if len(calls) == 1:
            raise TimeoutError("首次查询超时")
        return ((1, "changed"),)

    plan = policy.plan_sweep if flow else first_plan
    result = policy.sweep_step(None, initial, 2, plan, poll)
    if calls != [(a.sub, b.sub)]:
        raise ValueError("每次调度只允许查询一次，按计划传入订阅")
    if quiet:
        if result != SweepResult((c,), (), False):
            raise ValueError("无变化也是成功，应推进本轮进度")
        return ("A B 均无变化，下一次检查 C。",)
    if result != SweepResult(initial, (), True):
        raise ValueError("首次超时应保留开轮时的完整名单")
    if not flow:
        return ("首次查询超时，保留 A B C，等待下一次调度。",)
    read = replace(a, sub=replace(a.sub, seen=2))
    renewed = replace(b, sub=replace(b.sub, epoch=4))
    current = (x, c, renewed, read)
    result = policy.sweep_step(result.pending, current, 2, plan, poll)
    if calls[1:] != [(read.sub, c.sub)] or result != SweepResult((), (("C", "changed"),), False):
        raise ValueError("重试须重新核对窗口身份、阅读进度及事件归属")
    return ("首次超时保留 A B C。B 重新授权，X 新加入。",
            "重试按最新进度检查 A C，C 收到变化通知，本轮结束。")


def sweep_scene(policy, case):
    if case == "trace-sweep-demo":
        return ("每次查两个窗口。按游标从 A 开始，A B C D 查了 A B，下一位是 C。",
                "改排成 C A B D，查了 C A。再改排成 B A C D，查了 B A。",
                "反复交替后两种排列。D 始终在线，要等多久？")
    if policy.plan_sweep is None:
        raise ValueError("需要 LAB-341")

    def plan(pending, current, limit, expected):
        result = policy.plan_sweep(pending, current, limit)
        if result != expected or any(type(i) is not int for i in result[0]):
            raise ValueError("检查本轮剩余顺序、最新窗口状态和当前快照下标")
        return result

    base = Subscription(READER, 3, 7, 0)
    a, b, c, d, x = (SubscriptionWindow(name, base) for name in "ABCDX")
    original = (a, b, c, d)
    if case == "trace-sweep-churn":
        _, pending = plan(None, original, 1, ((0,), (b, c, d)))
        renewed = replace(b, sub=replace(base, epoch=4))
        read = replace(d, sub=replace(base, seen=2))
        current = (x, read, renewed, c)
        _, pending = plan(pending, current, 1, ((3,), (read,)))
        _, pending = plan(pending, current, 2, ((1,), ()))
        plan(pending, current, 2, ((), ()))
        plan(None, current, 2, ((0, 1), (renewed, c)))
        return ("本轮依次检查 A C D，D 使用最新进度。新窗口 X 和重新授权的 B 从下轮参与。",)
    if case == "trace-sweep-fair":
        _, pending = plan(None, original, 2, ((0, 1), (c, d)))
        plan(pending, (c, a, b, d), 2, ((0, 3), ()))
        return ("第一次检查 A B，重排后检查 C D。四个窗口均已覆盖。",)

    if policy.rotate_subscriptions is None or policy.rebase_cursor is None:
        raise ValueError("需要 LAB-339 和 LAB-340")
    first = tuple(SubscriptionWindow(str(i), replace(base, who=replace(READER, ticket=str(i))))
                  for i in range(34))
    left = (first[32], *first[:32], first[33])
    right = (first[31], *first[:31], first[32], first[33])
    calls = []

    def poll(group):
        calls.append(group)
        return tuple((i, "changed") for i, sub in enumerate(group) if sub.who.ticket == "33")

    previous = first
    cursor = 0
    for current in (first, left, right, left, right):
        if current is not first:
            cursor = policy.rebase_cursor(previous, cursor, current)
        batch = tuple(w.sub for w in current)
        calls.clear()
        cursor, events = policy.rotate_subscriptions(batch, cursor, 1, poll)
        if (cursor, events) != (32, ()) or calls != [batch[:32]]:
            raise ValueError("先复现旧游标策略连续漏查 33 号窗口的场景")
        previous = current

    selected, pending = plan(None, first, 32, (tuple(range(32)), first[32:]))
    poll(tuple(first[i].sub for i in selected))
    selected, _ = plan(pending, left, 32, ((0, 33), ()))
    checked = tuple(left[i] for i in selected)
    (local, _), = poll(tuple(w.sub for w in checked))
    return ("只保留下一个游标，连续五次查询均漏掉 33 号窗口。",
            f"保留本轮待查队列，第二次查询发现窗口 {checked[local].token} 的变化。")


def rebase_scene(policy, case):
    if case == "trace-rebase-demo":
        return ("旧队列 A B C D，下一位是 C。C 关闭，D 已确认一条通知。",
                "新队列 X D B A。沿用旧下标会选中谁？按原来的轮次又该先查谁？")
    if policy.rebase_cursor is None:
        raise ValueError("需要 LAB-340")

    def check(before, cursor, after, expected):
        position = policy.rebase_cursor(before, cursor, after)
        if type(position) is not int or position != expected:
            raise ValueError("按旧队列顺序寻找仍有效的窗口，返回它在新队列中的下标")
        return position

    base = Subscription(READER, 3, 7, 0)
    a, b, c, d, x = (SubscriptionWindow(name, base) for name in "ABCDX")
    if case == "trace-rebase-reorder":
        after = (x, replace(d, sub=replace(base, seen=1)), b, a)
        pos = check((a, b, c, d), 2, after, 1)
        return (f"C 已关闭，下一位是 {after[pos].token}，新下标 {pos}",)
    if case == "trace-rebase-reopen":
        after = (replace(d, sub=replace(base, epoch=4)), b, a, x)
        pos = check((a, b, c, d), 3, after, 2)
        return (f"D 已重新授权，绕回队首找到 {after[pos].token}",)

    if policy.rotate_subscriptions is None:
        raise ValueError("需要 LAB-339")
    before = tuple(SubscriptionWindow(str(i), replace(base, who=replace(READER, ticket=f"T-{i}")))
                   for i in range(35))
    groups = []

    def poll(group):
        groups.append(group)
        return tuple((i, "changed") for i, sub in enumerate(group) if sub.who.ticket == "T-34")

    original = tuple(w.sub for w in before)
    cursor, events = policy.rotate_subscriptions(original, 0, 1, poll)
    if (cursor, events) != (32, ()) or groups != [original[:32]]:
        raise ValueError("首轮应检查 0 到 31 号窗口")
    renewed = replace(before[33], sub=replace(original[33], epoch=4))
    after = (x, before[34], *before[:32], renewed)
    start = check(before, cursor, after, 1)
    current = tuple(w.sub for w in after)
    result = policy.rotate_subscriptions(current, start, 1, poll)
    if result != (33, ((1, "changed"),)) or groups[1:] != [current[1:33]]:
        raise ValueError("第二轮必须使用新快照及其事件下标")
    return ("首轮检查 32 个窗口，32 号关闭，33 号重新授权。",
            "第二轮从新下标 1 开始，34 号窗口收到通知。")
