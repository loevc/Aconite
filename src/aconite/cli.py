import argparse

from .llm.client import LLMClient, LLMError
from .llm.response import DoneReason


def main() -> None:
    parser = argparse.ArgumentParser(description="向 Ollama 提问一次并显示服务端统计")
    parser.add_argument("prompt", nargs="?", help="省略时从终端读取问题")
    parser.add_argument("--host", default="127.0.0.1", help="Ollama 主机名或 IP")
    parser.add_argument("--port", type=int, default=11434)
    parser.add_argument("--model", default="qwen3:14b")
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("端口必须在 1 到 65535 之间")

    prompt = args.prompt if args.prompt is not None else input("请输入问题：")
    if not prompt.strip():
        parser.error("问题不能为空")

    client = LLMClient(host=args.host, port=args.port, model=args.model)
    try:
        result = client.chat(prompt)
    except LLMError as exc:
        raise SystemExit(str(exc)) from exc

    # 单轮终端允许人查看片段。先说明限制，避免把未生成的后半句当成模型已经回答。
    if result.done_reason is DoneReason.LENGTH:
        print("注意：生成触及长度限制，以下内容可能不完整。")
    elif result.done_reason is DoneReason.UNKNOWN:
        print("提示：无法确认本次生成的停止原因。")
    print(result.content)
    print(f"模型：{result.model_name}")
    print(f"输入 Token：{result.input_tokens if result.input_tokens is not None else '未提供'}")
    print(f"输出 Token：{result.output_tokens if result.output_tokens is not None else '未提供'}")
    duration = result.total_duration_ms
    print("服务端总耗时：", "未提供" if duration is None else f"{duration:.3f} ms", sep="")
