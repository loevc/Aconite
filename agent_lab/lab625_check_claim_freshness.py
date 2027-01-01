"""LAB-625 报告连续匹配多个批次，证据也一直有效吗？

时点是 0 到 last 的整数。matches 是报告与提交历史相符的最大闭区间
流，按时间升序，互不相邻且不重叠。ttl 为每个必需来源指定正整数
有效期，单位是批次。samples 是按时点非降序到达的 (时点, 来源)
流，允许同一时点重复采样。输入时点均合法，忽略非必需来源。
时点 t 的样本覆盖 t 到 t + ttl[来源] - 1，边界包含在内。同一
来源的有效期可以衔接或重叠。空批次也推进时点，不自动刷新证据。

返回 (状态, 起点)。若 last 不在匹配区间内，返回 ("unmatched", None)。
否则若末时点有必需来源缺样或过期，返回 ("stale", None)。其余情况
求截至 last 的最长连续时段，要求每个时点报告匹配且所有必需来源
均有效。若时段长度达到正整数 minimum，状态为 "current"，否则为
"warming"，起点均为该时段首个时点。无必需来源时只看报告匹配。
只判定时效，不推断诊断正确性。无需完成 LAB-624。

两条流只能各读一次。输入总长度 N，必需来源数 S，目标期望时间
O(N+1)，额外空间 O(S+1)。last 可达 10**15。提示　类比 Go 服务
接收心跳。每个来源的最近一段连续覆盖从何时开始？考虑样本恰在
上一段结束的下一时点到达的情况。复盘　只保留最新采样时间，
能区分持续有效和刚恢复的证据吗？
"""

from collections.abc import Iterable

HOOK = "check_claim_freshness"


def solve(
    last: int, matches: Iterable[tuple[int, int]], ttl: dict[str, int],
    samples: Iterable[tuple[int, str]], minimum: int,
) -> tuple[str, int | None]:
    raise NotImplementedError("TODO LAB-625")


def check():
    def run(windows, ttl, samples, minimum=3, last=6):
        return solve(last, iter(windows), ttl, iter(samples), minimum)

    full = ((0, 6),)
    both = {"log": 3, "probe": 2}
    readings = ((0, "log"), (1, "probe"), (3, "probe"), (3, "log"),
                (4, "probe"), (4, "probe"), (5, "log"), (6, "probe"))
    assert run((), both, ()) == ("unmatched", None)
    assert run(((0, 5),), both, readings) == ("unmatched", None)
    assert run(full, both, ((6, "log"), (6, "other"))) == ("stale", None)
    assert run(full, both, readings[:-1]) == ("stale", None)
    assert run(full, both, readings, 6) == ("current", 1)
    assert run(full, both, readings[3:], 4) == ("warming", 4)
    assert run(((0, 3), (5, 6)), both, readings) == ("warming", 5)
    assert run(full, {"log": 3}, ((0, "log"), (4, "log"))) == ("current", 4)
    assert run(((0, 0),), {}, (), 1, 0) == ("current", 0)
    end = 10**15
    assert run(((0, end),), {"log": end}, ((1, "log"),), end, end) == ("current", 1)
