"""LAB-50 · 恢复时核对审批人看到的操作快照。

Ticket.payload 是由运行时保存的可信 JSON 对象。candidate 是准备恢复的操作，
其键均为字符串，值只含 JSON 基本类型、列表或嵌套对象，不含非有限数。
返回两者是否完全一致。对象键顺序无关，数组顺序、字段是否存在、字符串内容与
值类型都要一致，特别要区分 True、1 和 1.0。不得修改任何输入。
提示　阅读 human.pause 保存 payload 的方式。Python 字典相等的语义是否足够严格？
复盘　如果只核对工单号和目标，却允许替换正文，审批实际上约束了什么？
"""

import json

from src.aconite.runtime.human import Ticket

HOOK = "match"


def solve(ticket: Ticket, candidate: dict) -> bool:
    raise NotImplementedError("TODO LAB-50")


def check():
    original = {"refs": [1, 2], "data": {"text": "日志", "copy": False}, "note": None}
    ticket = Ticket("x", "A", 1, "reviewer", json.dumps(original, sort_keys=True), 5)
    reordered = {"note": None, "data": {"copy": False, "text": "日志"}, "refs": [1, 2]}
    assert solve(ticket, reordered) is True, "忽略对象键顺序"
    assert reordered == original, "调用方仍持有原对象"
    for changed in ({"refs": [2, 1]}, {"refs": [True, 2]}, {"refs": [1.0, 2]},
                    {"data": {"text": "日志", "copy": 0}}, {"extra": None},
                    {"data": {"text": "日志 ", "copy": False}}):
        assert solve(ticket, original | changed) is False, changed
    assert solve(ticket, {"refs": [1, 2], "data": original["data"]}) is False, "缺字段"
