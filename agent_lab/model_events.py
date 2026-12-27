"""自定义教学事件流。全部字节来自本地样本，不依赖模型服务。"""

from dataclasses import dataclass
import json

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


@dataclass(frozen=True)
class Proposal:
    key: str
    tool: str
    arguments: str


def event(kind, *fields):
    return Event(kind, json.dumps(fields, ensure_ascii=False))


OPEN = event("open", "r2", "logs")
FIRST = event("piece", "r2", '{"service":"')
SECOND = event("piece", "r2", 'api"}')
SEAL = event("seal", "r2")
OTHER = (event("open", "r1", "status"), event("piece", "r1", '{"service":"api"}'), event("seal", "r1"))
DONE = event("done")
PAIR = (OPEN, FIRST, *OTHER, SECOND, SEAL, DONE)
TURNS = {
    "calls-interleave": PAIR,
    "calls-no-end": PAIR[:-1],
    "calls-unsealed": PAIR[:-2] + (DONE,),
    "calls-after": PAIR + (SECOND,),
    "calls-reuse": (OPEN, FIRST, SECOND, SEAL, OPEN, DONE),
}
CASES.update({case: (237, 238) for case in TURNS})
CASES["calls-demo"] = ()


def encode(events):
    wire = "".join(f"event: {e.kind}\ndata: {e.data}\n\n" for e in events).encode()
    return tuple(wire[i:i + 13] for i in range(0, len(wire), 13))


def assemble(policy, events):
    if policy.assemble_calls is None:
        raise ValueError("需要 LAB-238")
    return policy.assemble_calls(decode(policy, encode(events)))


def decode(policy, chunks):
    if policy.event_blocks is None:
        raise ValueError("需要 LAB-237")
    return policy.event_blocks(chunks, 2048)


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case == "calls-demo":
        return tuple(f"{e.kind} {e.data}" for e in PAIR)
    if case in TURNS:
        return tuple(f"{p.key} {p.tool} {p.arguments}" for p in assemble(policy, TURNS[case]))
    if case == "block-demo":
        return tuple(f"read[{i}]={part!r}" for i, part in enumerate(BLOCKS["block-split"]))
    return tuple(repr(event) for event in decode(policy, BLOCKS[case]))
