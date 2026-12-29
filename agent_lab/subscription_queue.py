"""在两次轮询之间回放窗口变更，全程使用内存快照。"""

from dataclasses import dataclass, replace

from .answer_signals import READER, Subscription


@dataclass(frozen=True)
class SubscriptionWindow:
    token: str
    sub: Subscription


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
