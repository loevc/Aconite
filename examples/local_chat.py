"""用 Python 标准库向 WSL 中的 Ollama 发送一次对话请求。"""

import argparse
import json
from collections.abc import Iterator
from http.client import HTTPConnection, HTTPException


def stream_chat(prompt: str, model: str) -> Iterator[str]:
    """按接收顺序逐段返回模型生成的文本。"""
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "stream": True,
        "think": False,  # Qwen3 的快速回答模式
    }
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")

    # Windows 可以通过本机回环地址访问 WSL 转发的端口。
    conn = HTTPConnection("127.0.0.1", 11434, timeout=180)
    try:
        conn.request("POST", "/api/chat", body, {"Content-Type": "application/json"})
        response = conn.getresponse()
        if response.status != 200:
            raise RuntimeError(json.load(response).get("error", response.reason))

        # Ollama 每行发送一个 JSON 对象，最后一行带有 done=true。
        for line in response:
            if not line.strip():
                continue
            chunk = json.loads(line)
            if "error" in chunk:
                raise RuntimeError(chunk["error"])
            content = chunk.get("message", {}).get("content")
            if content:
                yield content
            if chunk.get("done"):
                return
        raise RuntimeError("响应提前中断，未收到结束标记")
    finally:
        conn.close()


def chat(prompt: str, model: str) -> str:
    """需要完整回答时，合并所有片段。"""
    return "".join(stream_chat(prompt, model))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prompt", nargs="?", default="请用一句中文解释什么是 AI Agent。")
    parser.add_argument("--model", default="qwen3:14b", help="Ollama 模型名")
    args = parser.parse_args()
    try:
        for content in stream_chat(args.prompt, args.model):
            print(content, end="", flush=True)
        print()
    except (OSError, HTTPException, RuntimeError, json.JSONDecodeError) as exc:
        raise SystemExit(f"调用失败，请检查 WSL 中的 Ollama 服务和模型名。具体错误为 {exc}")
