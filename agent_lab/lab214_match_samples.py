"""LAB-214 采集器返回部分结果时逐卷核对。

group 是一个非空批次，卷名唯一。回包乱序，先核对批次号、完整 Endpoint、卷名及
卷对应的代次。任一不匹配都忽略。按请求顺序返回字典，每个卷都必须有键。
匹配包的 span 为预测或 None（明确失败）。完全重复无影响，同卷匹配包不同则冲突，
即使后面再次收到成功也不能覆盖冲突。缺失、失败和冲突统一返回 None。
Horizon(None, None) 是有效预测。其他卷的结果不受影响。输入只读。

提示：类比 Java Map.get 可能返回 null，需要区分从未出现、明确失败和已冲突。
复盘：如果只按卷名关联，上一批延迟的成功回包会怎样影响退避计数？
"""

from dataclasses import replace

from .disk_alarm import SAFE, SOON
from .disk_horizon import Horizon
from .fleet import ACK_A, ACK_B, B, FRESH, PRIMARY, ROUTES, Endpoint, Packet
from .patrol import Timer

HOOK = "match_samples"


def solve(key: str, endpoint: Endpoint, group: tuple[Timer, ...],
          packets: tuple[Packet, ...]) -> dict[str, Horizon | None]:
    raise NotImplementedError("TODO LAB-214")


def check():
    group = (B, FRESH)
    result = solve("q1", PRIMARY, group, (ACK_A, ACK_B, ACK_A))
    assert tuple(result.items()) == (("b", SOON), ("a", SAFE))
    assert solve("q1", PRIMARY, group, ()) == {"b": None, "a": None}
    for bad in (replace(ACK_A, generation=3), replace(ACK_A, batch="other"),
                replace(ACK_A, endpoint=ROUTES["c"]), replace(ACK_A, endpoint=ROUTES["d"]),
                replace(ACK_A, volume="e")):
        assert solve("q1", PRIMARY, group, (bad, ACK_B)) == {"b": SOON, "a": None}
    for span in (SOON, None):
        clash = replace(ACK_A, span=span)
        for packets in ((clash, ACK_A, ACK_B), (ACK_A, clash, ACK_B, ACK_A)):
            assert solve("q1", PRIMARY, group, packets) == {"b": SOON, "a": None}
