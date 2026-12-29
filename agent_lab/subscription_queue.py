"""在两次轮询之间回放窗口变更，全程使用内存快照。"""

from dataclasses import dataclass, replace

from .answer_signals import READER, Subscription


@dataclass(frozen=True)
class SubscriptionWindow:
    token: str
    sub: Subscription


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
