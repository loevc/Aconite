"""LAB-355 流式回答交付中断，预留点数能退多少？

plan 是可信的 LAB-352 准入计划，输入已经完成预填充。reserved 包含全部
输入费用和 output 个输出名额，每个输出 token 5 点。教学模型不收其他费用。
返回 StreamUsage(已计点数, 仍冻结点数, 已释放点数)，三者之和等于 reserved。
每次都从原计划计算完整快照，不能把新结果当作增量再扣一次。

observation 记录同一请求成功拉取的 token 数和读者已确认数。所有计数必须为
非负整数，排除 bool。拉取量不能超过 output。沿用 LAB-354 的停止规则：
end 自然结束时拉取量小于上限，limit 恰好到上限，cancel 至少拉取一个。
这三种均已确认全部拉取项。error 表示拉取或交付异常，确认量等于拉取量
或少一个。若全部确认且达到上限，循环已正常停止，不能记为 error。

有最终回执时，request 必须匹配，generated 介于拉取量和上限之间（含端点）。
本题保证 end 没有隐藏输出，generated 必须等于拉取量。任何矛盾、未知原因
均抛 ValueError。请求编号可信。只核对计数，不重试，不修改账本。

输入费始终计入。回执已到时按最终生成量计费，释放未使用名额。缺回执时，
先按成功拉取量计费，end 可释放剩余名额，其余情况冻结所有尚不确定的名额。
提示：类比 Go 流式 RPC，读端提前关闭时发送端可能已有在途数据。
复盘：回执迟迟不到，直接按读者确认量退款会让哪个账户承担差额？
"""

from dataclasses import replace

from .prompt_cache import PrefillPlan
from .token_stream import GenerationReceipt, StreamObservation, StreamUsage

HOOK = "meter_stream"


def solve(plan: PrefillPlan, observation: StreamObservation,
          receipt: GenerationReceipt | None) -> StreamUsage:
    raise NotImplementedError("TODO LAB-355")


def check():
    plan = PrefillPlan("admit", 4, 4, 40)
    error = StreamObservation("r", "error", 2, 1)
    receipt = GenerationReceipt("r", 3)
    assert solve(plan, error, None) == StreamUsage(30, 10, 0)
    assert solve(plan, error, receipt) == StreamUsage(35, 0, 5)
    assert solve(plan, StreamObservation("r", "error", 0, 0), None) == StreamUsage(20, 20, 0)
    assert solve(plan, StreamObservation("r", "error", 4, 3), None) == StreamUsage(40, 0, 0)
    assert solve(plan, StreamObservation("r", "limit", 4, 4), None) == StreamUsage(40, 0, 0)
    assert solve(plan, StreamObservation("r", "cancel", 4, 4), None) == StreamUsage(40, 0, 0)
    assert solve(plan, StreamObservation("r", "cancel", 1, 1), receipt) == StreamUsage(35, 0, 5)
    end = StreamObservation("r", "end", 2, 2)
    assert solve(plan, end, None) == StreamUsage(30, 0, 10)
    assert solve(PrefillPlan("admit", 0, 3, 27), end, replace(receipt, generated=2)) == StreamUsage(22, 0, 5)

    def invalid(obs, final=None):
        try:
            solve(plan, obs, final)
        except ValueError:
            return
        raise AssertionError("异常计数或错配回执不能进入结算")

    for reason, pulled, ack in (("other", 2, 2), ("end", 4, 4), ("limit", 3, 3),
                                ("cancel", 0, 0), ("cancel", 2, 1), ("error", 4, 4),
                                ("error", 2, 0), ("error", 1, 2), ("error", 5, 4)):
        invalid(StreamObservation("r", reason, pulled, ack))
    invalid(end, receipt)
    invalid(error, replace(receipt, request="old"))
    for bad in (-1, True, 1.0):
        invalid(StreamObservation("r", "error", bad, 0))
        invalid(replace(error, acknowledged=bad))
    for bad in (1, 5, 3.0):
        invalid(error, replace(receipt, generated=bad))
    invalid(StreamObservation("r", "cancel", 1, 1), replace(receipt, generated=True))
