"""核对恢复后的日志引用。偏移使用原始 UTF-8 字节，报表只展示已核验内容。"""

from dataclasses import dataclass

from .multiplex import Packet
from .runtime import Policies


@dataclass(frozen=True)
class Quote:
    start: int
    end: int
    text: str


LOG = (Packet("logs-1", 0, "data", "告警 no "), Packet("logs-1", 1, "data", "space"),
       Packet("logs-1", 2, "data", " on db-a"))
ALERT = Quote(7, 15, "no space")
QUOTES = {"excerpt-full": ALERT, "excerpt-word": Quote(10, 15, "space"),
          "excerpt-cut": Quote(1, 6, "警"), "excerpt-fake": Quote(7, 15, "no error")}
CASES = {case: (156,) for case in QUOTES}
CASES["excerpt-demo"] = ()
BOTH = frozenset({"live", "archive"})
CHANNELS = {"source-live": ((0, 1, 2), (0,), BOTH),
            "source-archive": ((0,), (0, 1, 2), BOTH),
            "source-mixed": ((0, 2), (1,), BOTH),
            "source-denied": ((0, 2), (1,), frozenset({"live"}))}
CASES.update({case: (155, 156, 157) for case in CHANNELS})


def attribute(policy, merged, live, stored, quote, allowed):
    refs = locate(policy, merged, quote)
    if refs is None:
        return None
    if policy.packet_origins is None or policy.quote_source is None:
        raise ValueError("需要 LAB-155、157")
    spans = policy.packet_origins(merged, live, stored)
    channel = policy.quote_source(refs, spans, allowed)
    if channel is None:
        return None
    if channel not in ("live", "archive", "mixed"):
        raise ValueError("无效的引用来源")
    return channel


def locate(policy, packets, quote):
    if policy.locate_quote is None:
        raise ValueError("需要 LAB-156")
    refs = policy.locate_quote(packets, quote)
    if refs is None:
        return None
    if (not isinstance(refs, tuple) or not refs or any(type(i) is not int for i in refs)
            or tuple(p.seq for p in packets if p.seq in refs) != refs):
        raise ValueError("引用必须按原始顺序列出有效包号")
    return refs


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case in CHANNELS:
        live, stored, allowed = CHANNELS[case]
        channel = attribute(policy, LOG, tuple(LOG[i] for i in live),
                            tuple(LOG[i] for i in stored), ALERT, allowed)
        return (f"source={channel or 'denied'}",)
    if case == "excerpt-demo":
        return tuple(f"seq={p.seq} bytes={len(p.text.encode('utf-8'))} text={p.text!r}" for p in LOG)
    refs = locate(policy, LOG, QUOTES[case])
    return ("rejected" if refs is None else "refs=" + ",".join(map(str, refs)),)
