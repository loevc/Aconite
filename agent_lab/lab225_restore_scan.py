"""LAB-225 重启后还能使用旧游标吗？

运行时提供可信的 (tenant, task)、计划标识 plan、候选总数 total 与卷数 volumes。
row 缺失、身份或计划不匹配、revision 非正、position 不在 [0,total] 时返回 None。
evidence 必须是 JSON 文本，解码后是由 [写满数量, 候选序号] 组成的数组。
数量在 [0,volumes] 且严格递增，序号在 [0,position) 且互不重复。允许空数组。
所有数值仅接受 int，排除 bool。格式错误也返回 None。合法时返回 Cursor，
证据转为嵌套元组。只校验结构，假设证据由受信执行器采集，无需重跑历史候选。

提示：类似 Go 反序列化后做业务校验，解析成功只是第一步。
复盘：轮次顺序变化但候选数不变，为什么旧序号仍会失效？
"""

from dataclasses import replace

from .plan_scan import Cursor
from .scan_store import BASE, KEY, PLAN, Row

HOOK = "restore_scan"


def solve(row: Row | None, key: tuple[str, str], plan: str, total: int, volumes: int) -> Cursor | None:
    raise NotImplementedError("TODO LAB-225")


def check():
    def load(row):
        return solve(row, KEY, PLAN, 6, 4)

    assert load(BASE) == Cursor(2, ((0, 0),))
    assert load(replace(BASE, position=0, evidence="[]")) == Cursor()
    assert load(replace(BASE, position=6, evidence="[[0,5],[4,0]]")) == Cursor(6, ((0, 5), (4, 0)))
    assert load(None) is None
    for field, value in (("tenant", "dev"), ("task", "other"), ("plan", "v2"), ("revision", 0),
                         ("revision", True), ("position", 7), ("position", 2.0)):
        assert load(replace(BASE, **{field: value})) is None, field
    for raw in ("[", "null", "{}", "[0]", "[[0]]", "[[1,0,1]]", "[[0,2]]", "[[0,-1]]",
                "[[5,0]]", "[[-1,0]]", "[[0,0],[0,1]]", "[[1,1],[0,0]]", "[[0,0],[1,0]]",
                "[[false,0]]", "[[0,1.0]]"):
        assert load(replace(BASE, evidence=raw)) is None, raw
