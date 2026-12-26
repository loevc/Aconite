"""离线流式响应。一个模型回合可包含多次字节读取。"""

from dataclasses import dataclass
import json

from .runtime import Policies


@dataclass(frozen=True)
class Frame:
    kind: str
    value: str


def parse_frame(line: str) -> Frame:
    pairs = json.loads(line, object_pairs_hook=lambda fields: dict(fields) if len(fields) == 1 else None)
    if type(pairs) is not dict:
        raise ValueError("每帧须为单字段对象")
    kind, value = next(iter(pairs.items()))
    if type(value) is not str:
        raise ValueError("帧值须为字符串")
    return Frame(kind, value)


@dataclass(frozen=True)
class StreamCase:
    chunks: tuple[bytes, ...]
    assemble: bool = False


# 首条内容在一个汉字中间分块，第二块末尾还有半个换行符。
TEXT = '{"delta":"查状态"}'
END = '{"done":"stop"}'
WIRE = (TEXT + "\r\n" + END + "\n").encode()
CUT = WIRE.index("查".encode()) + 1
CR = WIRE.index(b"\r") + 1
ACTION = json.dumps({"delta": '{"tool":"status"}'}).encode() + b"\n"
STOP = END.encode() + b"\n"
CASES = {
    "chunks": StreamCase((WIRE[:CUT], WIRE[CUT:CR], WIRE[CR:])),
    "partial": StreamCase((WIRE[:-1],)),
    "complete": StreamCase((ACTION, STOP), True),
    "cutoff": StreamCase((ACTION, b'{"done":"length"}\n'), True),
    "disconnect": StreamCase((ACTION,), True),
    "double-stop": StreamCase((ACTION, STOP, STOP), True),
}


def lessons(case: StreamCase) -> set[int]:
    return {21, 22} if case.assemble else {21}


def play(policy: Policies, case: StreamCase) -> tuple[str, ...]:
    if policy.frames is None:
        raise ValueError("分帧需要先完成 LAB-21")
    try:
        lines = policy.frames(iter(case.chunks), 256)
    except ValueError:
        return ("拒绝不完整或非法的字节流",)
    if case.assemble:
        if policy.assemble is None:
            raise ValueError("组装生成结果需要完成 LAB-22")
        try:
            text = policy.assemble(map(parse_frame, lines), 512)
        except ValueError:
            return ("拒绝异常生成结果",)
        return (f"待解码文本 {text}",)
    return tuple(f"帧 {i} {line}" for i, line in enumerate(lines, 1))
