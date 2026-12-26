"""离线流式响应。一个模型回合可包含多次字节读取。"""

from dataclasses import dataclass

from .runtime import Policies


@dataclass(frozen=True)
class StreamCase:
    chunks: tuple[bytes, ...]


# 首条内容在一个汉字中间分块，第二块末尾还有半个换行符。
TEXT = '{"delta":"查状态"}'
END = '{"done":"stop"}'
WIRE = (TEXT + "\r\n" + END + "\n").encode()
CUT = WIRE.index("查".encode()) + 1
CR = WIRE.index(b"\r") + 1
CASES = {
    "chunks": StreamCase((WIRE[:CUT], WIRE[CUT:CR], WIRE[CR:])),
    "partial": StreamCase((WIRE[:-1],)),
}


def lessons(case: StreamCase) -> set[int]:
    return {21}


def play(policy: Policies, case: StreamCase) -> tuple[str, ...]:
    if policy.frames is None:
        raise ValueError("分帧需要先完成 LAB-21")
    try:
        lines = policy.frames(iter(case.chunks), 256)
    except ValueError:
        return ("拒绝不完整或非法的字节流",)
    return tuple(f"帧 {i} {line}" for i, line in enumerate(lines, 1))
