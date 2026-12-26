"""通过 Ollama 的 /api/chat 接口进行单轮、非流式对话。"""

import json
from time import perf_counter_ns
from http.client import HTTPConnection, HTTPException

from .response import DoneReason, LLMResponse


class LLMError(Exception):
    """模型调用失败或服务端返回了无效响应。"""


def _read_stat(data: dict, key: str) -> int | None:
    value = data.get(key)
    if value is None:
        return None
    if type(value) is not int or value < 0:
        raise LLMError(f"Ollama 返回的 {key} 必须是非负整数")
    return value


def _parse_response(body: bytes, elapsed_ms: float | None = None) -> LLMResponse:
    try:
        data = json.loads(body)
    except ValueError as exc:
        raise LLMError("Ollama 未返回有效的 JSON") from exc

    if not isinstance(data, dict):
        raise LLMError("Ollama 响应必须是 JSON 对象")
    if "error" in data:
        raise LLMError(f"Ollama 调用失败：{data['error']}")
    if data.get("done") is not True:
        raise LLMError("Ollama 未返回已完成的回答")

    model = data.get("model")
    message = data.get("message")
    if not isinstance(model, str) or not model.strip():
        raise LLMError("Ollama 响应缺少有效的 model")
    if not isinstance(message, dict) or not isinstance(message.get("content"), str):
        raise LLMError("Ollama 响应缺少有效的 message.content")

    # done 确认收到了最终响应。生成可能触及长度限制，此时仍需交给调用方核算用量。
    # 只保留认识的协议值，避免将任意服务端字符串传入后续日志。
    reason = data.get("done_reason")
    if reason == "length":
        done_reason = DoneReason.LENGTH
    elif reason == "stop":
        done_reason = DoneReason.STOP
    else:
        done_reason = DoneReason.UNKNOWN

    duration_ns = _read_stat(data, "total_duration")
    decode_ns = _read_stat(data, "eval_duration")
    return LLMResponse(
        model_name=model,
        content=message["content"],
        input_tokens=_read_stat(data, "prompt_eval_count"),
        output_tokens=_read_stat(data, "eval_count"),
        total_duration_ms=None if duration_ns is None else duration_ns / 1_000_000,
        generation_ms=None if decode_ns is None else decode_ns / 1_000_000,
        round_trip_ms=elapsed_ms,
        done_reason=done_reason,
    )


class LLMClient:
    def __init__(
        self,
        host: str = "127.0.0.1",
        port: int = 11434,
        model: str = "qwen3:14b",
        timeout: float = 180,
    ) -> None:
        self.host = host
        self.port = port
        self.model = model
        self.timeout = timeout

    def chat(self, prompt: str) -> LLMResponse:
        # ACN-002 保留单轮调用方，共享同一份 HTTP 和错误处理逻辑。
        return self.complete([{"role": "user", "content": prompt}])

    def complete(self, messages: list[dict[str, str]]) -> LLMResponse:
        """调用方决定上下文，客户端不在不同用户之间复用历史。"""
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "think": False,
        }
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        try:
            conn = HTTPConnection(self.host, self.port, timeout=self.timeout)
        except HTTPException as exc:
            raise LLMError(f"Ollama 地址无效：{exc}") from exc
        try:
            # ACN-001 从发起连接到读完整个响应，不含本地 JSON 解析与终端输出。
            start = perf_counter_ns()
            conn.request("POST", "/api/chat", body, {"Content-Type": "application/json"})
            response = conn.getresponse()
            if response.status != 200:
                detail = response.read(4096).decode("utf-8", errors="replace").strip()
                raise LLMError(f"HTTP {response.status} {response.reason} {detail}".rstrip())
            raw = response.read()
            return _parse_response(raw, (perf_counter_ns() - start) / 1_000_000)
        except TimeoutError as exc:
            raise LLMError(f"Ollama 连接或读写超时（{self.timeout} 秒）") from exc
        except (OSError, HTTPException) as exc:
            raise LLMError(f"与 Ollama 通信失败（{self.host}:{self.port}）：{exc}") from exc
        finally:
            conn.close()
