"""LAB-278 缓存恰好补上了回包缺口，可以信任这个回包吗？

span 是合法的请求闭区间。cached 中的本地记录已核实，属于当前问题和报告版本，
序号唯一。page 是同一请求的单次回包，可能乱序或重复。按以下优先级返回字符串：

1. reject。回显区间不匹配、任一事件的问题或版本不符、序号越界或非整数（排除
   bool），或 complete 为 True 但回包自身没有覆盖整个请求区间。重复记录只算一次。
2. conflict。同号内容在回包内不一致，或与缓存中同号记录不同。
3. partial。complete 为 False，即使回包已经覆盖全部序号也要等待结束标记。
4. accept。其余情况。不得修改输入。

除上述异常外，输入类型与选项均合法。区间可能很大，避免展开整个区间。
提示：像核对 Go 批量读取接口一样，先分清本次响应的承诺与本地缓存的覆盖范围。
复盘：若先用缓存覆盖同号回包，再做一致性检查，会遗漏什么？
"""

from dataclasses import replace

from .localized_report import CACHED, CANCEL, CHANGE, FIRST, GOOD_PAGE, LATER, WINDOW, RefillPage, ReplyEvent

HOOK = "inspect_refill"


def solve(question: str, revision: int, span: tuple[int, int], cached: tuple[ReplyEvent, ...],
          page: RefillPage) -> str:
    raise NotImplementedError("TODO LAB-278")


def check():
    def inspect(page):
        return solve("q7", 4, WINDOW, CACHED, page)

    assert inspect(GOOD_PAGE) == "accept"
    assert inspect(replace(GOOD_PAGE, complete=False)) == "partial"
    assert inspect(replace(GOOD_PAGE, events=(*GOOD_PAGE.events, CHANGE))) == "conflict"
    assert inspect(RefillPage(WINDOW, (), False)) == "partial"
    assert inspect(replace(GOOD_PAGE, span=(1, 4))) == "reject"
    assert inspect(RefillPage(WINDOW, (CANCEL, CANCEL, GOOD_PAGE.events[0]), True)) == "reject"
    assert inspect(RefillPage(WINDOW, (CHANGE, CANCEL), False)) == "conflict"
    assert inspect(RefillPage(WINDOW, (CHANGE, CANCEL), True)) == "reject"
    assert inspect(RefillPage(WINDOW, (replace(LATER, reply=FIRST.reply),), False)) == "conflict"
    for bad in (FIRST, replace(LATER, seq=3.0), replace(LATER, reply=replace(LATER.reply, question="other")),
                replace(LATER, reply=replace(LATER.reply, revision=3))):
        assert inspect(RefillPage(WINDOW, (CHANGE, CANCEL, bad), False)) == "reject"
    one = RefillPage((1, 1), (FIRST,), True)
    assert solve("q7", 4, (1, 1), (), one) == "accept"
    assert solve("q7", 4, (1, 1), (), replace(one, events=(replace(FIRST, seq=True),))) == "reject"
