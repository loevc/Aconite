"""LAB-265 两份设置看起来相同，中间有人改过吗？

history 是同一会话从第 0 版起连续的完整快照，下标就是版本号。
第 0 版是基线，所有目标字段的起始版本均为 0。返回每个目标字段最后一次
状态变化所在的版本号。缺键（继承）、None（默认）、具体字符串是不同状态。
删除设置也算变化，删除后仍保留版本号。连续重复快照不算变化。
忽略非目标字段，不得修改输入。空历史或 slots 重复抛 ValueError。

提示：像 Go 服务回放配置历史一样，逐对看相邻快照。想想为什么只看首尾会漏报。
复盘：如果存储层只保留偶数版本，还能保证识别所有改过又改回的字段吗？
"""

HOOK = "preference_versions"


def solve(slots: tuple[str, ...], history: tuple[dict[str, str | None], ...]) -> dict[str, int]:
    raise NotImplementedError("TODO LAB-265")


def check():
    slots = ("language", "style")
    start = {"style": "列表"}
    middle = {"language": None, "style": "表格"}
    end = {"language": None, "style": "列表"}
    history = (start, middle, end, end.copy())
    copies = tuple(row.copy() for row in history)
    assert solve(slots, history) == {"style": 2, "language": 1}
    assert history == copies
    assert solve(slots, (start,)) == {"style": 0, "language": 0}
    assert solve(slots, (end, start, start)) == {"style": 0, "language": 1}
    assert solve(("style",), (start, end)) == {"style": 0}
    assert solve((), history) == {}
    for targets, rows in ((slots, ()), (("language", "language"), history)):
        try:
            solve(targets, rows)
        except ValueError:
            continue
        raise AssertionError("空历史或重复字段必须拒绝")
