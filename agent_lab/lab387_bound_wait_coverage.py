"""LAB-387 只追踪了排名靠前的请求，能代表整个连接池吗？

holders 是 LAB-384 的完整排名，编号唯一。reports 是同一事件的乱序
回执，每条携带请求编号和 LAB-386 的等待分类。目标是最终有同步等待
证据的时长占全池非查询持有时长的比例至少为 target_bp / 10000。
target_bp 须为 1 至 10000 的整数，排除 bool。全程使用整数比较。

忽略排名外来源。排名内每条回执的四项时长必须是非负整数，排除 bool，
总和必须等于对应的 outside_query_ms。相同编号的相同回执只算一次，
内容不同则拒绝。即使已经能够判断结论，也须检查全部回执。违规抛 ValueError。

返回 WaitCoverage。total_ms 为全池非查询持有时长总和，单位为连接·毫秒。
已核对的记录冻结，只有 confirmed_ms 计入可确认时间，冲突单独留待复核。
未返回的请求可以确认零到全部非查询时长。minimum_ms 和 maximum_ms
是所有回执到齐后可确认时间的最小和最大值。missing 按排名原序列出
尚无回执且非查询时长大于零的编号，即使结论已定也保留。

分母为零返回 verdict="no_data"。必达标返回 "met"，必不达标返回
"below"，仍取决于未返回记录则为 "unknown"。本题衡量记录能证明多少，
不预测实际阻塞时长。提示：类比 Go 服务汇总部分成功的批量 RPC。
复盘：为何不能对每个请求的等待比例直接取算术平均？
"""

from .pool_trace import HolderTime, WaitCoverage, WaitEvidence

HOOK = "bound_wait_coverage"


def solve(holders: tuple[HolderTime, ...], reports: tuple[tuple[str, WaitEvidence], ...],
          target_bp: int) -> WaitCoverage:
    raise NotImplementedError("TODO LAB-387")


def check():
    zero = HolderTime("q", 5, 5, 0)
    rows = (HolderTime("z", 9, 2, 7), HolderTime("a", 4, 1, 3), zero)
    z = ("z", WaitEvidence(4, 1, 1, 1))
    a = ("a", WaitEvidence(1, 0, 2, 0))
    other = ("other", WaitEvidence(-1, 0, 0, 0))
    assert solve(rows, (), 1) == WaitCoverage("unknown", 10, 0, 10, ("z", "a"))
    for bp, verdict in ((4000, "met"), (4001, "unknown"), (7000, "unknown"), (7001, "below")):
        assert solve(rows, (z, other, z), bp) == WaitCoverage(verdict, 10, 4, 7, ("a",))
    assert solve(rows, (a, z), 5000) == WaitCoverage("met", 10, 5, 5)
    assert solve((zero,), (), 10000) == WaitCoverage("no_data", 0, 0, 0)
    big = 10**18
    huge = (HolderTime("h", 2 * big + 1, 0, 2 * big + 1),)
    record = ("h", WaitEvidence(big, big + 1, 0, 0))
    assert solve(huge, (record,), 5000).verdict == "below"
    invalid = [((), bp) for bp in (0, True, 10001, 1.0)]
    for bad in (WaitEvidence(7, 0, 0, 0), WaitEvidence(4, True, 1, 1),
                WaitEvidence(4.0, 1, 1, 1), WaitEvidence(-1, 8, 0, 0), WaitEvidence(4, 0, 0, 0)):
        invalid.append(((z, a, ("z", bad)), 1))
    for reports, bp in invalid:
        try:
            solve(rows, reports, bp)
        except ValueError:
            continue
        raise AssertionError("应拒绝非法阈值、矛盾回执或非法时长")
