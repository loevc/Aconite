"""LAB-144 · 审核并发修复的效果和代价。

每行是 (调度字符串, 旧结果, 新结果)，各含一次查询。返回 Summary。
fixed 统计旧版存在误读且新版没有误读的行数，查询未命中也算消除误读。
dirty、wrong 分别统计新版存在缓存污染、存在误读的行数。两者可以重叠。
lost 统计旧版有正确命中而新版失去正确命中的行数。异常字段是首次发生
位置，None 表示没有。witness 取计入 dirty、wrong 或 lost 的调度中字典序
最小的一个，无则 None。输入顺序不限，不要把步骤编号当次数相加。
提示　类比 Go 的回归测试，除了检查错误率，还要核对正常路径是否退化。
复盘　若每次都拒绝写入，会有哪项指标暴露问题？
"""

from .interleaving import RunResult, Summary

HOOK = "race_summary"


def solve(rows: tuple[tuple[str, RunResult, RunResult], ...]) -> Summary:
    raise NotImplementedError("TODO LAB-144")


def check():
    hit = RunResult(None, None, True)
    miss = RunResult(None, None, False)
    wrong = RunResult(3, 4, False)
    dirty = RunResult(4, None, False)
    assert solve(()) == Summary(0, 0, 0, 0, None)
    assert solve((("A", wrong, miss), ("B", hit, hit))) == Summary(1, 0, 0, 0, None)
    assert solve((("Z", hit, miss),)) == Summary(0, 0, 0, 1, "Z")
    rows = (("Z", hit, wrong), ("C", wrong, dirty), ("A", miss, hit), ("B", wrong, wrong))
    assert solve(rows) == Summary(1, 3, 2, 1, "B")
    assert solve(rows[::-1]) == solve(rows)
