"""LAB-204 预测前可用的连续历史有多长？

一条挂载点的记录按分钟严格递增，max_gap 是允许的最大采样间隔，正整数。
取以最后一条结束的最长连续后缀。相邻记录卷 ID 或容量变化、间隔大于 max_gap，
或后一条带 reset（此次采样前刚清理过）都构成边界。边界后的第一条可以保留。
只按这些元数据切分，百分比下降也不能随意删点。空输入返回 ()。
若时间不严格递增，整批抛 ValueError，包括最终不会保留的部分。

提示：类比 Go 日志轮转。记录上的清理标记描述的是它之前还是之后的操作？
复盘：旧卷又挂回原路径后，为什么不能直接跨过中间的记录拟合趋势？
"""

from dataclasses import replace

from .disk_horizon import GROWING, LAST, SERIES, Sample

HOOK = "stable_tail"


def solve(samples: tuple[Sample, ...], max_gap: int) -> tuple[Sample, ...]:
    raise NotImplementedError("TODO LAB-204")


def check():
    assert solve((), 2) == ()
    assert solve((LAST,), 2) == (LAST,)
    assert solve(SERIES["tail-resize"], 2) == GROWING[1:]
    assert solve(SERIES["tail-remount"], 2) == (LAST,)
    assert solve(SERIES["tail-clean"], 2) == SERIES["tail-clean"][1:]
    assert solve(SERIES["tail-gap"], 2) == GROWING[1:]
    assert solve(SERIES["tail-gap"], 3) == SERIES["tail-gap"]
    falling = (*GROWING[:2], replace(LAST, percent=15))
    assert solve(falling, 2) == falling
    for bad in ((LAST, LAST), (GROWING[1], GROWING[0], replace(LAST, reset=True))):
        try:
            solve(bad, 2)
        except ValueError:
            continue
        raise AssertionError("不能忽略乱序时间")
