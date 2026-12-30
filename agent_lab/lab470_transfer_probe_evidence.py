"""LAB-470 超时后用户改了批次，Agent 还能沿用哪些试写结论？

old 和 new 是两份有序批次，每行是 (修订号, 位置, 凭证版本)。
base 和 current 是两次试写所依赖的数据库快照及约束配置的联合编号。
编号相同保证同一前缀的结果稳定。编号不同则没有任何可复用的证据。
试写从头执行，首错之前的行成功，首错及其之后的前缀都失败。

state 来自 LAB-469，为 (lo, hi, spent)。旧首错的零基下标可能为
闭区间 [lo, hi] 内任意整数，len(old) 表示全部成功。输入保证有效。
返回格式相同，改用 len(new) 表示新批次全部成功。给出仅凭这些证据
能保证的最窄候选区间。费用属于同一次诊断，已花费用始终保留。

只有从开头连续相同的行才共享前缀证据。即使后面某行又相同，
它依赖的先前写入也可能不同。尤其注意删短、追加、空批次和首错行
本身被替换。不要重新试写或复制批次，额外空间 O(1)。

提示　类比 Java 批处理的顺序校验。把“至少成功几行”和“最迟在哪行
失败”分别画在两份批次上，检查两条证据各自依赖哪些行。
复盘　如果数据库快照标识未变，但校验规则升级，复用会有什么风险？
"""

HOOK = "transfer_probe_evidence"
Batch = tuple[tuple[int, int, int], ...]
State = tuple[int, int, int]


def solve(old: Batch, new: Batch, base: int, current: int, state: State) -> State:
    raise NotImplementedError("TODO LAB-470")


def check():
    rows = ((6, 0, 8), (6, 1, 9), (6, 2, 9), (6, 3, 7))
    extra = rows + ((6, 4, 8),)
    assert solve(rows, rows, 1, 1, (1, 3, 8)) == (1, 3, 8)
    assert solve(rows, rows, 1, 2, (3, 3, 8)) == (0, 4, 8)
    assert solve(rows, extra, 1, 1, (4, 4, 8)) == (4, 5, 8)
    assert solve(rows, extra, 1, 1, (1, 3, 8)) == (1, 3, 8)
    assert solve(rows, rows[:2], 1, 1, (2, 3, 8)) == (2, 2, 8)
    assert solve(rows, rows[:2], 1, 1, (1, 3, 8)) == (1, 2, 8)
    for changed in ((7, 2, 9), (6, 1, 9), (6, 2, 8)):
        edited = rows[:2] + (changed,) + rows[3:]
        assert solve(rows, edited, 1, 1, (2, 2, 8)) == (2, 4, 8)
        assert solve(rows, edited, 1, 1, (3, 4, 8)) == (2, 4, 8)
        assert solve(rows, edited, 1, 1, (0, 1, 8)) == (0, 1, 8)
    assert solve(rows, rows[1:], 1, 1, (1, 1, 8)) == (0, 3, 8)
    assert solve(rows, (), 1, 2, (1, 1, 8)) == (0, 0, 8)
    assert solve((), rows, 1, 1, (0, 0, 0)) == (0, 4, 0)
