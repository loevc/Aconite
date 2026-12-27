"""自定义教学事件流。全部字节来自本地样本，不依赖模型服务。"""

from dataclasses import dataclass

from .runtime import Policies


@dataclass(frozen=True)
class Event:
    kind: str
    data: str


SAMPLE = ": ping\r\n\r\nevent: note\r\ndata: 查状态\r\ndata:  保留空格\r\n\r\n".encode()
CUT = SAMPLE.index("查".encode()) + 1
BLOCKS = {
    "block-split": (SAMPLE[:7], SAMPLE[7:CUT], b"", SAMPLE[CUT:]),
    "block-many": (b"event: a\ndata:\n\nevent: b\ndata: x:y\n\n",),
    "block-cut": (SAMPLE, b"event: stop\ndata: ok\n"),
    "block-repeat": (b"event: a\nevent: a\ndata: x\n\n",),
}
CASES = {key: (237,) for key in BLOCKS}
CASES["block-demo"] = ()


def decode(policy, chunks):
    if policy.event_blocks is None:
        raise ValueError("需要 LAB-237")
    return policy.event_blocks(chunks, 2048)


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case == "block-demo":
        return tuple(f"read[{i}]={part!r}" for i, part in enumerate(BLOCKS["block-split"]))
    return tuple(repr(event) for event in decode(policy, BLOCKS[case]))
