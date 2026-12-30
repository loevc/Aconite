"""LAB-461 清单删掉一行又恢复原样，内容相同就能沿用旧裁决吗？

本轮采用更严格的审阅约定，裁决后任一方改过对应版本就要重审。
reviewed 将通过 LAB-460 内容复核的凭证版本映射到审阅时的全局修订号。
每条变更记录为 (修订号, 凭证版本)，包含三方的新增、修改、删除与恢复。
日志可能乱序、重复。所有编号均为非负整数。凭证版本与修订号相互独立。

本地完整保留 floor < 修订号 <= head 的变更，0 <= floor <= head。
区间外的缓存残留和预取记录一律忽略。返回按凭证版本升序排列的
(凭证版本, 判断) 元组，每项按以下优先级判断。
1. 审阅时的修订号大于 head，返回 future，本地尚未追上审阅快照。
2. 保留区间内存在该版本在审阅之后的变更，返回 changed。即使部分
   历史缺失，已经观察到的变更仍然有效。审阅时刻本身的变更已被看过。
3. 审阅时的修订号小于 floor，返回 unknown，历史不足以证明未改动。
4. 其余返回 keep。仅 keep 可以继续沿用，不能把缺失历史当成没有变更。

changes 是单次迭代器，不得保存完整日志或枚举修订号，额外空间与
候选数成正比。提示　类比 Go 消费者读取压缩后的变更日志。想一想，
每个候选只保留哪些信息就能判断是否改过？无关版本的变化不应影响它。
复盘　如果清理边界在扫描日志期间推进，怎样避免给出错误的 keep？
"""

from collections.abc import Iterator

HOOK = "trace_choice_history"


def solve(reviewed: dict[int, int], floor: int, head: int,
          changes: Iterator[tuple[int, int]]) -> tuple[tuple[int, str], ...]:
    raise NotImplementedError("TODO LAB-461")


def check():
    n = 10**15
    reviewed = {8: 12, 2: 5, 3: 6, 4: 4, 1: 4, 9: 10, n: 7}
    original = reviewed.copy()
    log = ((12, 8), (5, 1), (6, 3), (10, 4), (8, n), (8, n),
           (7, n), (11, 2), (10, 9), (9, 77), (3, 1))
    assert solve(reviewed, 5, 10, iter(log)) == (
        (1, "unknown"), (2, "keep"), (3, "keep"), (4, "changed"),
        (8, "future"), (9, "keep"), (n, "changed"))
    assert reviewed == original
    assert solve({}, 0, 0, iter(())) == ()
    assert solve({1: 0, 3: 1, 2: 2}, 1, 1, iter(((1, 1),))) == (
        (1, "unknown"), (2, "future"), (3, "keep"))
    assert solve({4: 0, 5: n - 1}, 0, n, iter(((n, 5),))) == ((4, "keep"), (5, "changed"))
    assert solve({9: 2}, 0, 8, iter(((7, 9), (1, 9)))) == ((9, "changed"),)
