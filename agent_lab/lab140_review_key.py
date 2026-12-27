"""LAB-140 · 修复审核结果的缓存键。

snapshot 唯一标识本工单内有序且不可变的证据表，rule 是审核规则版本。
draft 已通过类型检查。返回可哈希的键，两个键相等当且仅当快照标识、
规则版本和 Draft 的全部字段逐一相等。引用顺序有意义。相同内容的独立
实例必须命中同一个键。不得修改输入或依赖实例地址。不要求跨进程序列化。
提示　类比 Go 中可比较的结构体作为 map 键，先检查 Draft 的定义。
复盘　如果快照标识只在单个工单内唯一，跨工单共享缓存还缺什么？
"""

from collections.abc import Hashable
from dataclasses import replace

from .comparison import Draft

HOOK = "review_key"


def solve(snapshot: str, rule: int, draft: Draft) -> Hashable:
    raise NotImplementedError("TODO LAB-140")


def check():
    base = Draft((3, 6), "points", 15)
    key = solve("s", 1, base)
    saved = {key: "ok"}
    assert saved[solve("s", 1, replace(base))] == "ok"
    keys = [key, solve("t", 1, base), solve("s", 2, base)]
    for change in ({"refs": (6, 3)}, {"cause": "restart"}, {"metric": "relative"}, {"amount": 16}):
        keys.append(solve("s", 1, replace(base, **change)))
    assert len(set(keys)) == len(keys), "快照、规则和草稿各字段必须能独立区分"
    assert solve("s1", 2, base) != solve("s", 12, base), "检查字段拼接是否有歧义"
