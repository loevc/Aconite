"""LAB-129 · 绑定对比报告中的两条引用。

versions 按采集先后给出两个版本，必须是同一主机的两个不同版本。
refs 是从 1 开始的两个原始行号，只接受真正的 int，允许历史行乱序。
两行分别匹配前后版本，工具都为 disk，值都为 0% 至 100% 的 ASCII
十进制整数字符串，除 0% 外不允许前导零。不得有空白或符号前缀。
返回去掉百分号的整数对。任何条件不满足均返回 None，不自动替换引用。
提示　类比 Java 中由外部传入的列表下标。Python 负下标也能取值。
复盘　为何不能跨启动直接按 revision 排序？
"""

from .consistency import Reading, Version
from .runtime import Event

HOOK = "disk_pair"


def solve(history: tuple[Reading, ...], versions: tuple[Version, Version],
          refs: tuple[int, ...]) -> tuple[int, int] | None:
    raise NotImplementedError("TODO LAB-129")


def check():
    a, b = Version("x", "old", 9), Version("x", "new", 1)
    rows = (Reading(b, Event("disk", "0%")), Reading(a, Event("disk", "100%")),
            Reading(a, Event("logs", "10%")))
    assert solve(rows, (a, b), (2, 1)) == (100, 0)
    for refs in ((), (2,), (2, 1, 3), (1, 2), (2, 2), (3, 1), (2, True), (2, -2), (2, 0), (4, 1)):
        assert solve(rows, (a, b), refs) is None, f"检查行号 {refs}"
    for value in ("01%", "101%", "1", "１%", "5%\n", "-1%", "+5%", " 5%", "5.0%"):
        bad = (Reading(a, Event("disk", value)), rows[0])
        assert solve(bad, (a, b), (1, 2)) is None, repr(value)
    for v in (a, Version("y", "new", 1)):
        assert solve((rows[1], Reading(v, rows[0].event)), (a, v), (1, 2)) is None
