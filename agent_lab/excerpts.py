"""核对恢复后的日志引用。偏移使用原始 UTF-8 字节，报表只展示已核验内容。"""

from dataclasses import dataclass

from .multiplex import Packet, Settlement
from .runtime import Policies, SAMPLES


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
REPORTS = {"report-restored": (ALERT, BOTH, False), "report-private": (ALERT, frozenset({"live"}), False),
           "report-stall": (ALERT, BOTH, True), "report-edited": (QUOTES["excerpt-fake"], BOTH, False)}
CASES.update({case: (153, 154, 155, 156, 157, 158) for case in REPORTS})
CLAIMS = {"disk-full": "磁盘使用率 100% [disk-2]",
          "space-alert": "日志出现空间不足告警 [logs-1]",
          "suspect": "空间不足可能与故障有关，需要复核。",
          "unknown": "现有证据不足以判断故障原因。"}


def report(policy, quote, allowed, stall):
    if any(hook is None for hook in (policy.settle_repair, policy.retry_missing, policy.packet_origins,
                                     policy.locate_quote, policy.quote_source, policy.report_claims)):
        raise ValueError("需要 LAB-153 至 158")
    live, stored, requests = [], [], []

    def fetch(wanted):
        if len(requests) >= 2 or wanted != ((0, 1, 2) if not requests else (1,)):
            raise ValueError("请求必须对应当前缺口")
        requests.append(wanted)
        if len(requests) == 1:
            return (LOG[0],), (LOG[2],)
        return (), () if stall else (LOG[1],)

    def reconcile(arrivals, archive):
        live.extend(arrivals)
        stored.extend(archive)
        return policy.settle_repair(LOG[0].key, (0, 1, 2), tuple(live), tuple(stored))

    result = policy.retry_missing((0, 1, 2), 2, fetch, reconcile)
    if not isinstance(result, Settlement) or len(requests) != 2:
        raise ValueError("请完成两轮结算")
    channel = None
    if not result.missing:
        if result.merged != LOG or stall:
            raise ValueError("日志与本轮原始样本不符")
        channel = attribute(policy, result.merged, tuple(live), tuple(stored), quote, allowed)
    codes = policy.report_claims(SAMPLES["disk"], quote.text, channel)
    if not isinstance(codes, tuple) or not codes or any(c not in CLAIMS for c in codes):
        raise ValueError("需要已登记的报告条目")
    if ("space-alert" in codes or "suspect" in codes) and (channel is None or quote != ALERT or allowed != BOTH):
        raise ValueError("缺乏获准的日志证据")
    return (f"rounds={len(requests)} billed={result.billed} source={channel or '-'}",
            *(CLAIMS[c] for c in codes))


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
    if case in REPORTS:
        return report(policy, *REPORTS[case])
    if case in CHANNELS:
        live, stored, allowed = CHANNELS[case]
        channel = attribute(policy, LOG, tuple(LOG[i] for i in live),
                            tuple(LOG[i] for i in stored), ALERT, allowed)
        return (f"source={channel or 'denied'}",)
    if case == "excerpt-demo":
        return tuple(f"seq={p.seq} bytes={len(p.text.encode('utf-8'))} text={p.text!r}" for p in LOG)
    refs = locate(policy, LOG, QUOTES[case])
    return ("rejected" if refs is None else "refs=" + ",".join(map(str, refs)),)
