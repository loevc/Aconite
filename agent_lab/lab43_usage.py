"""LAB-43 · 计算一整次任务的已知用量和未知项。

每个 LLMResponse 对应一次已返回的模型调用，无论生成是否截断、动作是否被接纳都计入。
分别汇总已知输入和已知输出 token。按轮次从 1 开始列出缺失输入或输出的调用编号，
每轮最多列一次。零是实际测量值。输入已由客户端验证为非负整数或 None。
返回 Usage。不要因相同内容、重复上下文或重试而去重。
提示　和账单对账一样，把已知数值的合计与统计完整性分开。
复盘　一次网络超时没有产生 LLMResponse，本题能证明服务端没有消耗 token 吗？
"""

from src.aconite.llm.response import DoneReason, LLMResponse

from .dialogue import Usage

HOOK = "usage"


def solve(replies: tuple[LLMResponse, ...]) -> Usage:
    raise NotImplementedError("TODO LAB-43")


def check():
    valid = LLMResponse("x", "a", 7, 0, done_reason=DoneReason.STOP)
    cut = LLMResponse("x", "a", 3, 4, done_reason=DoneReason.LENGTH)
    a = LLMResponse("x", "", None, 5)
    b = LLMResponse("x", "", 2, None)
    c = LLMResponse("x", "")
    assert solve(()) == Usage(0, 0, ()), "空记录"
    assert solve((valid, cut, valid)) == Usage(17, 4, ()), "零、截断、重复均计入"
    assert solve((a, valid, b, c)) == Usage(9, 5, (1, 3, 4)), "保留部分统计"
    assert solve((c, c)) == Usage(0, 0, (1, 2)), "缺两个字段仍只列一次"
