"""LAB-42 · 响应解析成功后，这段文本能否进入动作解码器？

输入为项目现有 LLMResponse。仅当 model_name 与 expected_model 精确匹配、
done_reason 是 DoneReason.STOP 且 content 不是空白时，原样返回 content。
其他情况抛 ValueError。Token 统计可缺失，不得据此推断结束原因。
此层不解析动作 JSON，结构错误交由 LAB-01 处理。
提示　查看 src/aconite/llm/client.py 里的 _parse_response，区分 done 与 done_reason。
复盘　拒绝长度截断的动作后，为什么还应该记下本次 token 消耗？
"""

from dataclasses import replace

from src.aconite.llm.response import DoneReason, LLMResponse

HOOK = "accept"


def solve(reply: LLMResponse, expected_model: str) -> str:
    raise NotImplementedError("TODO LAB-42")


def check():
    valid = LLMResponse("local", ' {"tool":"logs"} ', done_reason=DoneReason.STOP)
    assert solve(valid, "local") == valid.content, "保留原文，允许缺失统计"
    assert solve(replace(valid, content="{"), "local") == "{", "分层校验"
    for reply in (replace(valid, done_reason=DoneReason.LENGTH, output_tokens=1),
                  replace(valid, done_reason=DoneReason.UNKNOWN, output_tokens=0),
                  replace(valid, content=" \n"), replace(valid, model_name="Local"),
                  replace(valid, model_name="local ")):
        try:
            solve(reply, "local")
        except ValueError:
            continue
        raise AssertionError("不应交付该响应")
